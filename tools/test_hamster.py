"""Hamster Habitat tests on a real server with a pretend player. Each part stands alone, so two can run at the same time:

    python tools/server_slot.py tools/test_hamster.py server_water 19450 --part build
    python tools/server_slot.py tools/test_hamster.py server_animals 19470 --part robbers

    build    the kit in a player's hand, hatches, tubes and rooms in every direction, every kind of room, protection, mending, saving
    care     money every five seconds, food by hand and in bowls, favorites, healthy meals, baths, wheels, food that grows, beds
    robbers  a robber steals a hamster and gets away; the Hamster Rescue; nobody steals the only hamster
    bonk     he is bonked with a hamster on his head, with the Squeaky Hammer and with the Seed Blaster
    spiral   spiral tubes up and down: a player walks through them, so do a hamster and a robber; what they may not cross
    spiral2  spirals in every direction, joined to rooms that are there already; walking them after mending
    land     a brand-new hilly world: a flat field is made first, then the kit is given out and works there
    safety   toy hamsters, honey, alarm, camera, locks, guards, cannons; the game closed in the middle of a raid
    big      thirty rooms with as many hamsters as there can be: do they get everywhere, how smooth, how much work for the game
    hall     the Grand Playroom under the habitat: digging it, every toy, who plays there, robbers, selling
    phones   phones for hamsters, and what they text each other
    rides, rides2, rides3    (a third of them each) every room with a ride or something to bounce on: somebody goes there, really moves, and gets off again
    tubes    the special tubes: fast ones, one that washes, ones that play music; floors and slabs in patterns
    me       the player is a hamster: every kind of place to play
    me2      the paw signs, the wheel, sharing places with hamsters, being a human again, a restart in the middle of a ride
    odd      anomalies: every kind and what gives it away, the Magnifying Glass, the reward, a wrong guess, the book, slipping away, a restart
    huge     as many rooms as there can be, on every floor, with 100 hamsters: saving, the way to each, how much work for the game
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hamster import foods, rooms, rules, toys  # noqa: E402
from hamster_bds import FLOOR, GROUND, HamsterServer  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PART = sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "build"
args = [a for a in sys.argv[1:] if not a.startswith("--") and a != PART]
SERVER, PORT = args[0] if args else "server_water", int(args[1]) if len(args) > 1 else 19450
R = rules.RULES
bad = []


def check(what, ok, got=None):
    print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f"   got: {str(got)[:500]}"), flush=True)
    if not ok:
        bad.append(what)
    return bool(ok)


def dollars(text):
    """ "2.5 trillion  +$8B" -> 2500000000000 """
    n, *more = text.split(" ")
    return round(float(n.replace(",", "")) * {"billion": 1e9, "trillion": 1e12, "quadrillion": 1e15, "quintillion": 1e18, "sextillion": 1e21}.get(more[0] if more else "", 1))


class Game:
    def __init__(self, s):
        self.s = s

    def home(self, GROUND=GROUND):
        """The habitat at 0, 0 with its door to the north (front yard: -z)."""
        self.s.js(f"spawn('Tester', 5.5, {GROUND + 1}, -6.5)")
        self.s.until(lambda: self.s.js("count(P.Tester, 'hamster:home_kit')"), 40, .5)
        check("the first room can be built", self.s.dbg(f"home 0 {GROUND} 0 0 now") == "")
        self.s.until(lambda: self.live(), 20, .5)
        return self.live()[0]["id"]

    def st(self):
        return self.s.dump()["state"]

    def live(self):
        return self.s.dump()["live"]

    def ham(self, i):
        return next(h for h in self.st()["hams"] if h["id"] == i)

    def robbers(self):
        return self.s.dump()["robbers"]

    def money(self, n):
        self.s.cmd(f"scriptevent hamster:money {n} Tester")

    def tube(self, c, d, kind="clear"):
        return self.s.dbg(f"tube {c[0]} {c[1]} {c[2]} {d} {kind}")

    def room(self, c, kind):
        got = self.s.dbg(f"room {c[0]} {c[1]} {c[2]} {kind} now")
        self.s.until(lambda: self.s.dbg("busy") == 0, 10, .2)
        return got

    def at(self, x, y, z, yaw=0, pitch=0):
        self.s.js(f"(P.Tester.teleport({{x:{x},y:{y},z:{z}}},{{rotation:{{x:{pitch},y:{yaw}}}}}),1)")

    def put(self, key, x, y, z):
        """The player (in Creative) places a safety block."""
        self.at(x + .5, y, z - 2 + .5, 0, 45)
        self.s.js(f"give(P.Tester, 'hamster:{key}', 2)")
        self.s.wait(.7)
        self.s.js(f"(tap(P.Tester, {x}, {y - 1}, {z}), 1)")
        self.s.wait(.5)
        return any(b == {"key": key, "x": x, "y": y, "z": z} for b in self.st()["blocks"])

    def grow(self, kinds):
        """Build these rooms wherever there is space, next to what is there. -> what could not be built"""
        todo, left, k = [tuple(r["c"]) for r in self.st()["rooms"]], list(kinds), 0
        seen = set(todo)
        while todo and left:
            c = todo.pop(0)
            for d, (dx, dy, dz) in ((1, (1, 0, 0)), (2, (0, 0, 1)), (3, (-1, 0, 0)), (4, (0, 1, 0)), (0, (0, 0, -1))):
                n = (c[0] + dx, c[1] + dy, c[2] + dz)
                if not left or n in seen or max(abs(n[0]), abs(n[2])) > 2 or n[1] > 5:
                    continue
                if self.tube(c, d, rooms.TUBES[k % len(rooms.TUBES)]["key"]) == "" and self.room(n, left[0]) == "":
                    left.pop(0), seen.add(n), todo.append(n)
                    k += 1
        return left

    def walk(self, n, way):
        """The player walks through spiral tube n. -> (there?, where the player is, where the end is)"""
        s, g = self.s, self
        steps = s.dbg(f"steps {n} {way}")
        g.at(*steps[0])
        s.wait(.4)
        for x, y, z in steps[1:]:
            s.js(f"(P.Tester.moveToLocation({{x:{x},y:{y},z:{z}}}),1)")
            s.wait(.5)
        s.wait(.5)
        at = s.js("v3(P.Tester.location)")
        return max(abs(a - b) for a, b in zip(at, steps[-1])) < .9, at, steps[-1]

    def block(self, x, y, z):
        return self.s.js(f"block({x},{y},{z})")


def build(g):
    s = g.s
    s.js("spawn('Tester', 5.5, -60, -6.5)")
    got = s.until(lambda: s.js("count(P.Tester, 'hamster:home_kit')"), 40, .5)
    inv = s.js("inv(P.Tester)")
    check("a new player gets the kit, the Handbook and some food", got and {"hamster:home_kit", "hamster:handbook"} <= set(inv) and "hamster:carrotx8" in inv, inv)
    check("every block the rooms name is a real block", s.dbg("blocks") == [], s.dbg("blocks"))
    g.at(5.5, FLOOR, -3.5, 0, 40)
    s.js("hold(P.Tester, 'hamster:home_kit')")
    s.wait(.6)
    s.js(f"(tap(P.Tester, 5, {GROUND}, 0), 1)")
    s.until(lambda: g.live(), 20, .5)
    st = g.st()
    check("tapping the ground builds the habitat there, its door toward the player", st["home"] == {"x": 0, "y": GROUND, "z": 0, "front": 0}, st["home"])
    check("the kit is used up", s.js("count(P.Tester, 'hamster:home_kit')") == 0)
    check("one hamster lives there", len(st["hams"]) == 1 and len(g.live()) == 1, st["hams"])
    check(f"you start with ${R['START_MONEY']}", R["START_MONEY"] <= st["money"] <= R["START_MONEY"] + 20, st["money"])
    check("the door is open, 3 x 3", s.js(f"notAir(4,{FLOOR},0,6,{FLOOR + 2},0)") == 0)
    check("the other sides have a green hatch", [g.block(*p) for p in ((10, GROUND + 2, 5), (5, GROUND + 2, 10), (0, GROUND + 2, 5), (9, GROUND + 6, 8))] == ["hamster:port"] * 4)
    h = s.dbg(f"hatch 10 {GROUND + 2} 5")
    check("a hatch knows where it leads", h == {"c": [0, 0, 0], "d": 1, "to": [1, 0, 0], "what": "tube"}, h)
    # paying
    m = g.st()["money"]
    check("a tube can be bought", s.dbg("buy tube clear 0 0 0 1") == "")
    check("it costs its price", m - 25 <= g.st()["money"] <= m - 25 + 16, (m, g.st()["money"]))
    check("the tube is hollow and ends in a hatch", s.js(f"notAir(10,{FLOOR},4,14,{FLOOR + 2},6)") == 0 and g.block(15, GROUND + 2, 5) == "hamster:port")
    check("no second tube there", "already" in s.dbg("buy tube clear 0 0 0 1"))
    check("no tube out of the front door", "front door" in s.dbg("buy tube clear 0 0 0 0"))
    check("too dear: it says so", "Not enough" in s.dbg("buy room cheese 0 0 0 1") or "needs" in s.dbg("buy room cheese 0 0 0 1"))
    check("a room can be bought", s.dbg("buy room kitchen 0 0 0 1") == "")
    s.until(lambda: s.dbg("busy") == 0, 15, .3)
    check("the tube opens into the new room", s.js(f"notAir(10,{FLOOR},4,16,{FLOOR + 2},6)") == 0)
    s.dbg("clock off")
    # a wall in the way, and up
    s.js(f"(ow.getBlock({{x:5,y:{FLOOR},z:20}}).setType('minecraft:oak_planks'),1)")
    g.tube((0, 0, 0), 2)
    got = g.room((0, 0, 1), "bath")
    check("a player's own building is never built over", "in the way: oak planks" in (got or ""), got)
    s.js(f"(ow.getBlock({{x:5,y:{FLOOR},z:20}}).setType('minecraft:air'),1)")
    check("...and with that gone it works", g.room((0, 0, 1), "bath") == "")
    check("a tube goes up", g.tube((0, 0, 0), 4) == "")
    check("its end has a hatch", g.block(9, GROUND + 10, 8) == "hamster:port")
    check("a room upstairs", g.room((0, 1, 0), "burrow") == "")
    check("a ladder leads all the way up", s.js(f"countBlocks('minecraft:ladder',9,{FLOOR},8,9,{GROUND + 10},9)") == 20)
    check("two rooms that are there already are joined", g.tube((1, 0, 0), 4) == "" and g.room((1, 1, 0), "wheel") == "" and g.tube((0, 1, 0), 1) == ""
          and s.js(f"notAir(10,{FLOOR + 10},4,16,{FLOOR + 12},6)") == 0)
    ids = {tuple(r["c"]): r["id"] for r in g.st()["rooms"]}
    check("the shortest way is found, upstairs too", len(s.dbg(f"route {ids[(0, 0, 1)]} {ids[(1, 1, 0)]}")) == 3)
    check("a pool upstairs, right over the bath", g.tube((0, 0, 1), 4) == "" and g.room((0, 1, 1), "pool") == "")
    check("no basement in a world that is too flat for it", "not enough ground" in s.dbg("dig"), s.dbg("dig"))
    # every kind of room
    have = {r["kind"] for r in g.st()["rooms"]}
    left = g.grow([r["key"] for r in rooms.ROOMS if r["key"] not in have])
    check(f"all {len(rooms.ROOMS)} kinds of rooms and {len(rooms.TUBES)} kinds of tubes can be built", not left and {r["kind"] for r in g.st()["rooms"]} == {r["key"] for r in rooms.ROOMS} and len({x["kind"] for x in g.st()["tubes"]}) == len(rooms.TUBES), left)
    s.wait(2)
    w = s.dbg("wrong")
    check("nothing has fallen, melted or withered in any room, upstairs or down", w["n"] == 0, w)
    # protection and mending
    s.js(f"(ow.getBlock({{x:0,y:{FLOOR + 1},z:2}}).setType('minecraft:air'),1)")
    s.js(f"(ow.getBlock({{x:8,y:{FLOOR},z:9}}).setType('minecraft:oak_planks'),1)")
    s.dbg("fix", timeout=60)
    check("mending puts a wall back, and leaves what a player put in a room", g.block(0, FLOOR + 1, 2) == "minecraft:glass" and g.block(8, FLOOR, 9) == "minecraft:oak_planks")
    g.at(3.5, FLOOR, -1.6, 0, 0)
    s.js("(P.Tester.setGameMode('Creative'),1)")
    s.js(f"P.Tester.breakBlock({{x:2,y:{FLOOR + 1},z:0}})")
    s.wait(1.5)
    check("nobody breaks the habitat by accident", g.block(2, FLOOR + 1, 0) == "minecraft:glass")
    # an older habitat, whose floor of sand has fallen onto the room below
    cells = {tuple(r["c"]) for r in g.st()["rooms"]}
    under = lambda r: (r["c"][0], r["c"][1] - 1, r["c"][2]) in cells
    up = max((r for r in g.st()["rooms"] if r["kind"] in ("pool", "bath", "pirate")), key=under)
    print(f"     (the {up['kind']}, {'with' if under(up) else 'WITHOUT'} a room below)")
    s.dbg(f"oldsand {up['id']}")
    x, y, z = up["c"][0] * 16, GROUND + up["c"][1] * 10, up["c"][2] * 16
    hole = g.block(x + 2, y, z + 2)
    ok = s.until(lambda: g.st().get("floors") == 1, 30, .5)
    check("a hole where a floor of sand fell out is mended by itself", hole == "minecraft:air" and ok and s.dbg("wrong")["n"] == 0, (hole, s.dbg("wrong")))
    cold = next(r["c"] for r in g.st()["rooms"] if r["kind"] == "snow")
    q = (cold[0] * 16, GROUND + cold[1] * 10, cold[2] * 16)
    check("the snowman stands still, and the one who walked about is gone", s.js("ents('minecraft:snow_golem')") == [] and g.block(q[0] + 5, q[1] + 1, q[2] + 5) == "minecraft:air", s.js("ents('minecraft:snow_golem')"))
    check("and the sand on the roof below is gone", under(up) and g.block(x + 2, y - 3, z + 2) == "minecraft:air", g.block(x + 2, y - 3, z + 2))
    before = g.st()
    s.restart()
    s.js("spawn('Tester', 5.5, -60, -6.5)")
    s.until(lambda: len(g.live()) == 1, 40)
    after = g.st()
    check("everything is still there after a restart", [r["kind"] for r in after["rooms"]] == [r["kind"] for r in before["rooms"]] and len(after["tubes"]) == len(before["tubes"]) and after["hams"][0]["name"] == before["hams"][0]["name"])
    s.wait(3)
    check("and there is still just one hamster mob", len(s.js("ents('hamster:pet')")) == 1, s.js("ents('hamster:pet')"))


def care(g):
    s = g.s
    first = g.home()
    g.tube((0, 0, 0), 1), g.room((1, 0, 0), "bath")
    p = s.dump()["pay"]
    check("pay = rooms + tubes, times the happy hamsters", p["rooms"] == 7 and p["tubes"] == 1 and p["times"] == 1.05 and p["all"] == 8, p)
    g.tube((1, 0, 0), 1), g.tube((0, 0, 0), 2), g.room((0, 0, 1), "wheel")
    p2 = s.dump()["pay"]
    check("more rooms and tubes earn more", p2["rooms"] == 14 and p2["tubes"] == 3, p2)
    m0, t0 = g.st()["money"], s.tick_now()
    s.wait(16)
    m1, t1 = g.st()["money"], s.tick_now()
    days = (t1 - t0) / 100
    check("money comes every five seconds", (int(days) - 1) * p2["all"] <= m1 - m0 <= (int(days) + 2) * (p2["all"] + 9), (m1 - m0, days, p2))
    s.dbg("clock off")
    # food by hand
    s.dbg(f"fav {first} gouda")
    s.dbg(f"feel {first} 30 60 100")
    tap = lambda: s.dbg(f"tap {first}")
    s.js("give(P.Tester, 'hamster:carrot', 8)")
    check("a carrot by hand", tap() == "feed" and 50 <= g.ham(first)["food"] <= 56 and s.js("count(P.Tester, 'hamster:carrot')") in (7, 15), g.ham(first))
    m = g.st()["money"]
    s.js("give(P.Tester, 'hamster:gouda', 2)"), tap()
    h = g.ham(first)
    check("the favorite food: known now, a tip, lots of joy", h["knows"] and g.st()["money"] == m + R["FAV_TIP"] and h["joy"] > 90, (h, m))
    s.js("give(P.Tester, 'hamster:apple', 2)"), tap()
    m = g.st()["money"]
    s.dbg(f"feel {first} 50 60 100")
    s.js("give(P.Tester, 'hamster:walnut', 2)"), tap()
    check("vegetables, fruit, nuts and cheese make a healthy meal", g.st()["money"] == m + R["BALANCED_TIP"] and g.ham(first)["ate"] == [], g.ham(first))
    s.dbg(f"feel {first} 50 60 100")
    s.js("give(P.Tester, 'minecraft:apple', 3)")
    check("the game's own apples work too", tap() == "feed" and s.js("count(P.Tester, 'minecraft:apple')") == 2)
    ate = g.ham(first)["ate"]
    s.dbg(f"feel {first} 30 40 100")
    s.js("give(P.Tester, 'hamster:mealworm', 2)")
    check("a mealworm: extra joy, and the healthy meal is as before", tap() == "feed" and g.ham(first)["joy"] >= 50 and g.ham(first)["ate"] == ate, g.ham(first))
    s.js("give(P.Tester, 'minecraft:dandelion', 2)")
    check("dandelions from the meadow", tap() == "feed" and s.js("count(P.Tester, 'minecraft:dandelion')") == 1 and g.ham(first)["ate"] == ate, g.ham(first))
    s.js("give(P.Tester, 'minecraft:stick', 1)")
    j = g.ham(first)["joy"]
    check("stroking", tap() == "pet" and g.ham(first)["joy"] > j)
    # bowls
    rid = g.st()["rooms"][0]["id"]
    s.js("give(P.Tester, 'hamster:peas', 8)")
    n = len(g.st()["rooms"][0]["bowls"][0])               # (3 to begin with; it may have had a bite already)
    got = s.dbg(f"fillbowl {rid} 0")
    check("food goes into a bowl", n in (2, 3) and got[0] == 4 and got[1] in (n + 4, n + 3), (n, got))
    s.js(f"(tap(P.Tester, 2, {FLOOR}, 8), 1)")
    s.dbg(f"feel {first} 10 60 100")
    ok = s.until(lambda: g.ham(first)["food"] > 60, 45, .5)
    check("a hungry hamster eats from the bowl by itself", ok and len(g.st()["rooms"][0]["bowls"][0]) < 7, g.ham(first))
    m = g.st()["money"]
    check("fill every bowl", s.dbg("buy fill") == "" and len(g.st()["rooms"][0]["bowls"][0]) == R["BOWL"] and g.st()["money"] < m and g.block(2, FLOOR, 8) == "hamster:bowl_full")
    # bath
    s.dbg(f"feel {first} 100 60 5")
    ok = s.until(lambda: g.ham(first)["clean"] == 100, 45, .5)
    check("a dirty hamster takes a bath by itself", ok, (g.ham(first), g.live()))
    s.dbg(f"feel {first} 100 60 5")
    s.js("give(P.Tester, 'hamster:sponge', 1)")
    check("the sponge washes it at once", tap() == "wash" and g.ham(first)["clean"] == 100)
    # beds, buying, names
    g.money(5000)
    got = [s.dbg("buy hamster panda") for _ in range(6)]
    check("beds: 2 a room, then no more", got[:5] == [""] * 5 and "no bed" in got[5], got)
    s.until(lambda: len(g.live()) == 6, 10, .5)
    names = [h["name"] for h in g.st()["hams"]]
    check("everybody has a name of their own", len(set(names)) == 6, names)
    s.dbg(f"name {first} Mr Fluff")
    check("a new name", g.ham(first)["name"] == "Mr Fluff")
    new = [s.dbg(f"buy food {f['key']}") for f in foods.FOODS if f["group"] not in foods.MEAL]
    check("bags of bugs, greens and grains", new == [""] * 12, new)
    check("bags of food, the mix and the sponge", [s.dbg("buy food swiss"), s.dbg("buy mix"), s.dbg("buy sponge")] == [""] * 3 and s.js("count(P.Tester, 'hamster:swiss')") >= 8)
    # every page of the menu
    g.s.dbg("tube 0 0 0 3 candy")
    broken, icons = [], set()
    for name in ("main", "hamsters", "hamster", "shop", "food", "veg", "fruit", "nut", "cheese", "bug", "green", "rooms", "safety", "call", "hall", "sell", "phones", "odd", "lost", "settings", "help", "tube", "down", "room", "ways", "spiral"):
        q = s.dbg(f"page {name}") or {}
        icons |= set(q.get("icons", []))
        if not q.get("rows") or q.get("bad") or not q.get("body") or q.get("cut"):
            broken.append((name, q))
    check("every page of the menu can be made, and no button has a line that is too long", not broken, broken)
    q = s.dbg("labels")
    check(f"all {q['n']} lines of the shop's buttons fit, so the price is always there", not q["cut"] and "$" in q["last"][-1] and q["fit"].endswith(".."), q)
    q = [s.dbg(f"words {n}") for n in (999999999, 10 ** 9, 2.5e12, 1999999999999, 5e15, 7.5e15, 3e19, 1e23, 2.5e21)]
    check("numbers from a billion on are said in words", q == [["999,999,999"] * 2, ["1 billion", "1B"], ["2.5 trillion", "2.5T"], ["1.999 trillion", "1.9T"], ["5 quadrillion", "5Q"], ["7.5 quadrillion", "7.5Q"], ["30 quintillion", "30Qi"], ["100 sextillion", "100Sx"], ["2.5 sextillion", "2.5Sx"]], q)
    unsorted, sizes = [], {}
    for name in ("shop", "veg", "fruit", "nut", "cheese", "bug", "green", "safety", "tube", "spiral", "room"):
        rows = s.dbg(f"page {name}")["first"]
        cost = [(x, dollars(x.split("\n")[1].split("$")[1])) for x in rows if "\n" in x]
        old, new = [c for x, c in cost if "NEW!" not in x], [c for x, c in cost if "NEW!" in x]
        sizes[name] = (len(new), len(old))
        if old != sorted(old) or new != sorted(new, reverse=True) or any("NEW!" in x for x, _ in cost[len(new):]):
            unsorted.append((name, new, old))
    check("every price list goes from low to high, below what is new", not unsorted and sizes["room"][1] > 50 and sizes["tube"][0] > 0, (sizes, unsorted))
    q = s.dbg("page tube")["first"]
    check("a button has the name on top and the price below, before what it earns", any(x.endswith("Clear Tube\n§2$25  §1+$1") for x in q) and any(x == "Tube of Wonders\n§8$100,000,000 needs 150" for x in q), q)
    lost = [i for i in icons if not (s.addon / f"resource_pack/textures/hamster/items/{i}.png").exists()]
    check(f"all {len(icons)} pictures on them exist", len(icons) > 60 and not lost, lost)
    # wheels
    for h in g.st()["hams"]:
        s.dbg(f"feel {h['id']} 100 90 100")
    ok = s.until(lambda: s.dump()["pay"]["wheel"] >= 3, 60, 1)
    check("somebody runs in a wheel, and that earns more", ok, s.dump()["pay"])
    check("there are three wheels", len(s.js("ents('hamster:wheel')")) == 3)
    step = s.js("biggestStep('hamster:pet', 4)", timeout=60)
    check("hamsters move smoothly", step[1] > 100 and step[0] < .35, step)
    # the bowling alley: two lanes, and somebody plays
    s.dbg("clock off")
    g.money(20000)
    before = {r["id"] for r in g.st()["rooms"]}
    g.tube((1, 0, 0), 2), g.room((1, 0, 1), "bowling")
    bid = next(r["id"] for r in g.st()["rooms"] if r["id"] not in before)
    lanes = s.until(lambda: (lambda x: x if len(x) == 2 else None)(s.js("ents('hamster:lane')")), 20, .5)
    check("the bowling alley has two lanes", lanes, lanes)
    spin = "[...ow.getEntities({type:'hamster:lane'})].map((e) => e.getProperty('hamster:spin'))"
    s.dbg(f"feel {first} 100 90 100"), s.dbg(f"go {first} {bid} s0")
    ok = s.until(lambda: 1 in s.js(spin), 40, .5)
    said = s.until(lambda: "STRIKE" in str(s.dbg(f"says {first}")), 12, .3)
    check("a hamster bowls, and it is a STRIKE", ok and said, (ok, said, s.js(spin)))
    ok = s.until(lambda: s.js(spin) == [0, 0], 60, .5)
    check("afterwards the lane is ready again", ok, s.js(spin))
    # food that grows
    g.tube((0, 0, 1), 3), g.room((-1, 0, 1), "garden")
    gid = next(r["id"] for r in g.st()["rooms"] if r["kind"] == "garden")
    x, z = -16 + 1, 16 + 1
    check("the garden is ripe when it is new", g.block(x, FLOOR, z) == "hamster:veg_patch_ripe")
    g.at(-16 + 4.5, FLOOR, 16 + 3.5)
    s.js("give(P.Tester, 'minecraft:stick', 1)")
    s.wait(1)
    s.js(f"(tap(P.Tester, {x}, {FLOOR}, {z}), 1)")
    s.wait(.7)
    check("tapping picks the vegetables", g.block(x, FLOOR, z) == "hamster:veg_patch" and max(next(r for r in g.st()["rooms"] if r["id"] == gid)["grown"]) == R["GROW"])
    for _ in range(R["GROW"] // 5):
        s.dbg("payday")
    check("and they grow again", g.block(x, FLOOR, z) == "hamster:veg_patch_ripe")


def robbers(g):
    s = g.s
    first = g.home()
    s.dbg("clock off")
    g.money(20000)
    g.tube((0, 0, 0), 2), g.room((0, 0, 1), "kitchen"), g.tube((0, 0, 0), 4), g.room((0, 1, 0), "burrow")
    n0 = lambda: len(g.st()["hams"])
    check("nobody steals the only hamster", s.dbg("raid robber") == 1 and s.until(lambda: not g.robbers(), 90, 1) and n0() == 1)
    s.dbg("buy hamster cream"), s.dbg("buy hamster gray")
    s.until(lambda: len(g.live()) == 3, 10, .5)
    # one steals a hamster and gets away
    s.dbg("raid robber")
    got = s.until(lambda: [r for r in g.robbers() if r["loot"] == "ham"], 90, .5)
    check("a robber comes in and takes a hamster", got, g.robbers())
    held = [h for h in g.live() if h["held"] == "carried"]
    rob = g.robbers()
    check("it rides on his head", held and rob and abs(held[0]["pos"][0] - rob[0]["pos"][0]) < 1.5 and 1.5 < held[0]["pos"][1] - rob[0]["pos"][1] < 2.6, (held, rob))
    s.until(lambda: not g.robbers(), 60, .5)
    st = g.st()
    check("he gets away: the hamster is lost, not gone", n0() == 2 and len(st["lost"]) == 1 and st["raids"]["stolen"] == 1, st["lost"])
    for _ in range(5):
        s.dbg("payday")
    m = g.st()["money"]
    check("the Hamster Rescue brings it home for some money", s.dbg("buy rescue 0") == "" and n0() == 3 and g.st()["money"] == m - st["lost"][0]["price"], st["lost"])
    s.until(lambda: len(g.live()) == 3, 10, .5)
    check("the first hamster still has its own number", any(h["id"] == first for h in g.st()["hams"]))


def bonk(g):
    s = g.s
    g.home()
    s.dbg("clock off")
    g.money(20000)
    g.tube((0, 0, 0), 4), g.room((0, 1, 0), "burrow")
    s.dbg("buy hamster cream"), s.dbg("buy hamster gray")
    s.until(lambda: len(g.live()) == 3, 10, .5)
    n0 = lambda: len(g.st()["hams"])
    ids = {h["id"] for h in g.st()["hams"]}
    # they come by themselves
    check("with robbers switched off none is on the way", s.dbg("raid when") is None)
    s.dbg("raid on")
    s.wait(1.5)
    w = s.dbg("raid when")
    check("the first robber comes by himself after two and a half minutes", w and R["FIRST_RAID"] - 6 <= w <= R["FIRST_RAID"], w)
    s.dbg("raid soon")
    check("when it is time, one is there", s.until(lambda: g.robbers(), 10, .3), g.robbers())
    w = s.dbg("raid when")
    check("and the next one comes four to seven minutes later", w and R["RAID"][0] - 15 <= w <= R["RAID"][1], w)
    s.dbg("raid off")
    check("switching robbers off sends them away", not g.robbers() and s.dbg("raid when") is not False)
    # a player calls them (robbers are switched off here: that does not matter)
    check("a called Robber King comes", s.dbg("call king") == "" and [r["kind"] for r in g.robbers()] == ["king"], g.robbers())
    m = g.st()["money"]
    s.dbg("bonk 10")
    check("in a small habitat he pays no more than a plain robber", g.st()["money"] == m + 25, g.st()["money"] - m)
    s.until(lambda: not g.robbers(), 10, .3)
    a, b, c = s.dbg("call gang"), s.dbg("call gang"), s.dbg("call fast")
    check("two gangs of three, and then it is full", (a, b) == ("", "") and "already" in c and len(g.robbers()) == 6, (a, b, c, len(g.robbers())))
    s.dbg("raid off")
    s.until(lambda: not g.robbers(), 10, .3)
    g.at(400.5, FLOOR, 5.5)
    s.wait(2)
    why = s.dbg("call robber")
    check("from far away it says to go back", "too far" in why, why)
    g.at(5.5, FLOOR, -6.5)
    s.until(lambda: len(g.live()) == 3 and all(h["valid"] for h in g.live()), 20, .5)
    s.wait(2)
    # one is bonked with a hamster on his head
    s.dbg("raid robber")
    s.until(lambda: [r for r in g.robbers() if r["loot"] == "ham"], 90, .3)
    m, caught = g.st()["money"], g.st()["raids"]["caught"]
    a = s.dbg("bonk 2")
    b = s.dbg("bonk 1")
    st = g.st()
    check("three bonks and he gives up, for a reward", a and b and st["raids"]["caught"] == caught + 1 and st["money"] == m + 25, (a, b, st["raids"]))
    check("the hamster is free again", not any(h["held"] == "carried" for h in g.live()) and n0() == 3, g.live())
    s.until(lambda: not g.robbers(), 10, .5)
    # a player hits him, for real
    s.dbg("raid robber")
    s.until(lambda: g.robbers()[0]["pos"][2] > -12, 30, .3)
    s.js("give(P.Tester, 'hamster:hammer', 1)")
    s.js("aim(P.Tester, 'hamster:robber')")
    s.wait(.3)
    s.js("(P.Tester.attackEntity(ow.getEntities({type:'hamster:robber'})[0]), 1)")
    s.wait(.5)
    r = g.robbers()
    check("a blow with the Squeaky Hammer counts double", r and r[0]["hp"] == 1, r)
    s.dbg("bonk 9"), s.until(lambda: not g.robbers(), 10, .5)
    # the blaster
    s.dbg("raid robber")
    s.js("(P.Tester.teleport({x:5.5,y:-60,z:-3.5}), 1)")
    s.until(lambda: g.robbers()[0]["pos"][2] > -20, 30, .3)
    s.js("(P.Tester.lookAtEntity(ow.getEntities({type:'hamster:robber'})[0]), 1)")
    s.wait(.4)
    check("the Seed Blaster hits from far away", s.dbg("shoot") is True and g.robbers()[0]["hp"] == 2, g.robbers())
    s.dbg("bonk 9"), s.until(lambda: not g.robbers(), 10, .5)
    check("the same three hamsters live here as before", {h["id"] for h in g.st()["hams"]} == ids, g.st()["hams"])


def safety(g):
    s = g.s
    g.home()
    s.dbg("clock off")
    g.money(20000)
    g.tube((0, 0, 0), 2), g.room((0, 0, 1), "kitchen")
    s.dbg("buy hamster cream"), s.dbg("buy hamster gray")
    s.until(lambda: len(g.live()) == 3, 10, .5)
    n0 = lambda: len(g.st()["hams"])
    # blocks a player puts down
    s.js("(P.Tester.setGameMode('Creative'),1)")

    put = g.put
    check("a Honey Mat in front of the door", put("honey_mat", 5, FLOOR, -8), g.st()["blocks"])
    check("a Toy Hamster in the first room", put("decoy", 5, FLOOR, 5), g.st()["blocks"])
    check("a Squeaky Alarm and a Security Camera", put("alarm", 12, FLOOR, -3) and put("camera", -3, FLOOR, -3), g.st()["blocks"])
    g.at(20.5, FLOOR, -6.5)
    s.js("(S.t0 = 0, 1)")
    s.dbg("raid sneaky")
    stuck = s.until(lambda: [r for r in g.robbers() if r["stuck"]], 40, .3)
    check("he sticks to the honey", stuck and abs(stuck[0]["pos"][2] + 8) < 1.6, g.robbers())
    check("the camera sees a Sneaky Robber and says where he is", stuck and not stuck[0]["hidden"] and "Camera" in stuck[0]["words"], stuck)
    ok = s.until(lambda: [r for r in g.robbers() if r["loot"] == "decoy"], 60, .5)
    check("he steals the Toy Hamster instead of a real one", ok and n0() == 3 and not any(b["key"] == "decoy" for b in g.st()["blocks"]), g.robbers())
    s.until(lambda: not g.robbers(), 60, .5)
    check("no real hamster is lost", n0() == 3 and not g.st()["lost"])
    # the lock, the guard, the cannon
    for _ in range(3):
        s.dbg("tube 0 0 1 1 clear"), s.dbg("tube 0 0 1 3 clear"), s.dbg("tube 0 0 1 2 clear"), s.dbg("tube 0 0 0 1 clear"), s.dbg("tube 0 0 0 3 clear")
    check("a Strong Lock and Sir Nibbles can be bought", s.dbg("buy door") == "" and s.dbg("buy guard knight") == "", g.st())
    s.until(lambda: len(s.js("ents('hamster:pet')")) == 4, 10, .5)
    s.dbg("raid muscle")
    ok = s.until(lambda: [r for r in g.robbers() if r["state"] == "lock"], 60, .4)
    check("a robber has to pick the lock", ok, g.robbers())
    hp = s.until(lambda: [r for r in g.robbers() if r["hp"] < 8], 20, .4)
    check("Sir Nibbles bonks him", hp, g.robbers())
    s.dbg("bonk 9"), s.until(lambda: not g.robbers(), 10, .5)
    check("a Seed Cannon", put("cannon", 1, FLOOR, -5), g.st()["blocks"])
    g.at(20.5, FLOOR, -6.5)
    c0 = g.st()["raids"]["caught"]
    s.dbg("raid robber")
    s.until(lambda: not g.robbers(), 60, .5)
    check("cannon, lock and guard stop a robber all by themselves", g.st()["raids"]["caught"] == c0 + 1 and n0() == 3, g.st()["raids"])
    s.dbg("raid robber king fast")
    s.wait(4)
    s.restart()
    s.js("spawn('Tester', 5.5, -60, -6.5)")
    s.until(lambda: len(g.live()) == 3, 40)
    s.wait(3)
    check("the game closed in the middle of a raid: no robber left, everybody home", not s.js("ents('hamster:robber')") and n0() == 3 and len(s.js("ents('hamster:pet')")) == 4, s.js("ents('hamster:pet')"))


def spiral(g):
    s = g.s
    first = g.home()
    s.dbg("clock off")
    g.money(20000)
    down = lambda c, d: s.dbg(f"tube {c[0]} {c[1]} {c[2]} {d} candy -1")
    up = lambda c, d: s.dbg(f"tube {c[0]} {c[1]} {c[2]} {d} rainbow 1")
    check("from the ground floor no spiral goes down", "ground floor" in down((0, 0, 0), 1))
    check("none out of the front door", "front door" in up((0, 0, 0), 0))
    g.tube((0, 0, 0), 4), g.room((0, 1, 0), "burrow")
    check("upstairs none goes down to the front yard", "front door" in down((0, 1, 0), 0))
    s.js(f"(ow.getBlock({{x:13,y:{FLOOR + 3},z:5}}).setType('minecraft:oak_planks'),1)")
    why = down((0, 1, 0), 1)
    check("it is never built through what a player built", "oak planks" in why, why)
    s.js(f"(ow.getBlock({{x:13,y:{FLOOR + 3},z:5}}).setType('minecraft:air'),1)")
    m, p = g.st()["money"], s.dump()["pay"]["tubes"]
    got = s.dbg("buy tube clear 0 1 0 1 -1")
    check("a spiral down: twice the price and twice the pay of a straight tube", got == "" and g.st()["money"] == m - 50 and s.dump()["pay"]["tubes"] == p + 2, (got, m, g.st()["money"]))
    check("it ends in a hatch at the bottom", g.block(15, GROUND + 2, 5) == "hamster:port")
    h = s.dbg(f"hatch 15 {GROUND + 2} 5")
    check("the hatch knows its room", h == {"c": [0, 1, 0], "d": 1, "to": [1, 0, 0], "what": "room"}, h)
    why = g.tube((0, 0, 0), 1)
    check("no straight tube through the tower", "Another tube" in why, why)
    check("the room below", g.room((1, 0, 0), "bath") == "" and s.js(f"notAir(15,{FLOOR},4,16,{FLOOR + 2},6)") <= 1)
    check("the tower can't be broken", s.dbg(f"ours 11 {GROUND + 7} 5") == "tube" and s.dbg(f"ours 13 {GROUND + 14} 3") == "tube")

    walk = g.walk
    a = walk(0, "down")
    check("a player walks down it", a[0], a)
    a = walk(0, "up")
    check("and up again, without a jump", a[0], a)
    s.dbg(f"feel {first} 100 60 5")
    s.js("(S.top = 0, 1)")
    ok = s.until(lambda: g.ham(first)["clean"] == 100, 60, .5)
    check("a dirty hamster goes up the ladder and down the spiral to its bath", ok, g.live())
    s.dbg("newham cream")
    s.js("(P.Tester.setGameMode('Creative'),1)")
    check("(a Toy Hamster down there)", g.put("decoy", 21, FLOOR, 5), g.st()["blocks"])
    s.dbg("raid robber")
    ok = s.until(lambda: [r for r in g.robbers() if r["loot"] == "decoy"], 90, .5)
    check("a robber finds the way through it as well", ok, g.robbers())
    s.until(lambda: not g.robbers(), 90, .5)
    # a ladder to the room below, from above
    g.tube((1, 0, 0), 1), g.room((2, 0, 0), "library")
    up2 = [s.dbg("tube 2 0 0 2 clear 1"), g.room((2, 1, 1), "music"), g.tube((2, 1, 1), 1), g.room((3, 1, 1), "kitchen"), g.tube((3, 1, 1), 0), g.room((3, 1, 0), "candy"), g.tube((3, 1, 0), 3), g.room((2, 1, 0), "art")]
    a = (41, GROUND + 10, 8)
    check("a room above one that is there already has a hatch in its floor", up2 == [""] * 8 and g.block(*a) == "hamster:port", (up2, g.block(*a)))
    s.dbg("oldhatches")
    ok = s.until(lambda: g.block(*a) == "hamster:port", 15, .5)
    check("rooms of an older habitat get theirs by themselves", ok, g.block(*a))
    h = s.dbg(f"hatch {a[0]} {a[1]} {a[2]}")
    check("it knows that it leads down", h == {"c": [2, 0, 0], "d": 4, "to": [2, 1, 0], "what": "tube", "down": True}, h)
    got = s.dbg("buy tube clear 2 0 0 4")
    check("the ladder tube joins the two, all the way", got == "" and s.js(f"countBlocks('minecraft:ladder',41,{FLOOR},8,41,{GROUND + 10},9)") == 20 and "already" in s.dbg("buy tube clear 2 0 0 4"), got)
    # (and the other way round: the room below comes later)
    before = g.block(57, GROUND + 10, 8)
    got = [g.tube((2, 0, 0), 1), g.room((3, 0, 0), "ballpit")]
    check("a new room below brings the hatch to the one above", got == [""] * 2 and before != "hamster:port" and g.block(57, GROUND + 10, 8) == "hamster:port", (got, before, g.block(57, GROUND + 10, 8)))


def spiral2(g):
    s = g.s
    g.home()
    s.dbg("clock off")
    walk = g.walk
    down = lambda c, d: s.dbg(f"tube {c[0]} {c[1]} {c[2]} {d} candy -1")
    up = lambda c, d: s.dbg(f"tube {c[0]} {c[1]} {c[2]} {d} rainbow 1")
    g.tube((0, 0, 0), 4), g.room((0, 1, 0), "burrow"), down((0, 1, 0), 1), g.room((1, 0, 0), "bath")
    # up, in every direction, and to rooms that are there already
    check("spirals go up, in all other directions too", [up((1, 0, 0), 2), g.room((1, 1, 1), "library"), up((1, 0, 0), 1), g.room((2, 1, 0), "candy"), g.tube((1, 0, 0), 4), g.room((1, 1, 0), "art"), down((1, 1, 0), 0)] == [""] * 7)
    top = s.dbg("steps 1 up")
    check("the opening upstairs is free", g.block(*(int(v // 1) for v in top[-1])) in ("minecraft:air", "?"), top[-1])
    a = walk(1, "up")
    check("a player walks up that one", a[0], a)
    b0 = len(g.st()["tubes"])
    got = [down((1, 1, 1), 3), g.room((0, 0, 1), "music"), g.tube((0, 0, 0), 2)]
    check("one that turns back toward the first room", got == [""] * 3 and len(g.st()["tubes"]) == b0 + 2, got)
    s.dbg("fix", timeout=60)
    a = walk(0, "down")
    check("after mending everything it still works", a[0], a)


def land(g):
    s = g.s
    s.cmd("tickingarea remove test")
    s.cmd("time set 1000")                 # (the test server's clock stands at 6000 or a little more: that would be an old world)
    s.js("spawn('Tester', 8.5, 100, 8.5)")
    s.until(lambda: s.dump()["land"]["busy"] or s.dump()["land"]["land"], 40, 1)
    done = s.until(lambda: not s.dump()["land"]["busy"] and s.js("count(P.Tester, 'hamster:home_kit')"), 240, 2)
    d = s.dump()["land"]
    check("the land is made, then the player gets the kit", done and d["land"] and d["land"]["done"] and not d["error"], d)
    q = d["land"]
    tops = s.js(f"[-60,-30,0,30,60].flatMap(a=>[-60,0,60].map(b=>ow.getTopmostBlock({{x:{q['x']}+a,z:{q['z']}+b}})?.location.y??null))")
    check("it is flat", all(t in (q["y"], None) for t in tops) and tops.count(q["y"]) >= 3, (q, tops))
    x, y, z = q["x"], q["y"], q["z"]
    g.at(x + .5, y + 1, z - 2.5, 0, 45)
    s.js("hold(P.Tester, 'hamster:home_kit')")
    s.wait(.7)
    s.js(f"(tap(P.Tester, {x}, {y}, {z}), 1)")
    s.until(lambda: g.live(), 30, .5)
    check("the habitat stands on it", len(g.live()) == 1 and g.st()["home"] == {"x": x - 5, "y": y, "z": z, "front": 0}, g.st()["home"])
    s.dbg("newham panda"), s.dbg("raid robber fast")
    ok = s.until(lambda: any(r["room"] for r in g.robbers()), 40, .5)
    check("robbers find the door here as well", ok, g.robbers())


def big(g):
    s = g.s
    g.home()
    g.money(900000)
    kinds = [r["key"] for r in rooms.ROOMS if r["key"] != "home"]
    left = g.grow([kinds[k % len(kinds)] for k in range(29)])
    seen = [r["c"] for r in g.st()["rooms"]]
    check("thirty rooms on three floors", not left and len(seen) == 30 and max(c[1] for c in seen) >= 1, len(seen))
    most = R["MOST_HAMSTERS"]
    for i in range(most - 1):
        s.dbg(f"newham {rules.HAMSTERS[i % len(rules.HAMSTERS)]['key']}")
    check(f"{most} hamsters", s.until(lambda: len(g.live()) == most, 20, .5), len(g.live()))
    full = s.dbg("buy hamster golden")
    check("one more: it says that this is the most there can be", "the most" in full, full)
    hams = g.st()["hams"]
    check("all of them have a name of their own", len({h["name"] for h in hams}) == most, len({h["name"] for h in hams}))
    size = len(json.dumps(hams, separators=(",", ":")))
    check(f"they fit into what the game can save ({size} of 32767 letters)", size < 28000, size)
    s.dbg("buy fill")
    g.at(8.5, FLOOR + 1, -8.5)
    been, a, t0 = {}, s.worked(), s.tick_now()
    end = time.time() + 45
    while time.time() < end:
        for h in g.live():
            been.setdefault(h["id"], set()).add(h["room"])
        time.sleep(1.5)
    b, t1 = s.worked(), s.tick_now()
    ms = s.work(a, b, t1 - t0)
    every = set().union(*been.values())
    ids = [r["id"] for r in g.st()["rooms"]]
    cut = [i for i in ids[1:] if not s.dbg(f"route {ids[0]} {i}")]
    check("tubes lead to every one of the 30 rooms", not cut, cut)
    check("they go all over the place (half of the rooms or so in 45 seconds)", len(every) >= 12 and sum(len(v) > 1 for v in been.values()) >= most * .7, (len(every), sorted(len(v) for v in been.values())))
    check(f"the game has little work with it ({ms:.1f} ms of 50 a tick, {(t1 - t0) / 45:.1f} ticks a second)", ms < 25, ms)
    h = g.live()
    check("nobody is stuck in the ground or in the sky", all(GROUND <= x["pos"][1] <= GROUND + 28 and x["valid"] for x in h), h)
    p = s.dump()["pay"]
    s.dbg("payday")
    names = {h["id"]: h["name"] for h in g.st()["hams"]}
    s.restart()
    s.js("spawn('Tester', 8.5, -59, -8.5)")
    s.until(lambda: len(g.live()) == most, 40)
    check(f"all {most} are still there after a restart", {h["id"]: h["name"] for h in g.st()["hams"]} == names and len(g.live()) == most, len(g.live()))
    check(f"it earns a lot (${p['all']} every five seconds)", p["all"] > 1000, p)


def hall(g):
    s = g.s
    G = -53                                # (a flat world with more ground)
    g.home(G)
    s.dbg("clock off")
    s.js(f"(ow.getBlock({{x:-10,y:{G - 5},z:-10}}).setType('minecraft:chest'),1)")
    m = g.st()["money"]
    why = s.dbg("dig")
    check("nothing is dug away without asking: a chest is in the way", "in the way: chest" in why and len(g.st()["rooms"]) == 1, why)
    check("a small habitat can't have one yet", "needs" in s.dbg("buy hall"), g.st()["money"] - m)
    check("the Grand Playroom is dug", s.dbg("dig anyway") == "")
    s.until(lambda: s.dbg("busy") == 0, 20, .3)
    w = s.dbg("wrong")
    check("every block of it is there", w["n"] == 0, w)
    check("a ladder leads down from the first room", s.js(f"countBlocks('minecraft:ladder',9,{G - 9},8,9,{G},9)") == 20)
    check("the walls are ours, the free floor is not", s.dbg(f"ours -16 {G - 5} 3") == "room" and s.dbg(f"ours 5 {G - 9} 12") is None)
    g.money(400000000)
    p0 = s.dump()["pay"]["rooms"]
    got = [s.dbg(f"buy toy {t['key']}") for t in toys.TOYS]
    check(f"all {len(toys.TOYS)} toys can be bought", not any(got), got)
    check("they earn money", s.dump()["pay"]["rooms"] == p0 + sum(t["pay"] for t in toys.TOYS), s.dump()["pay"])
    w = s.dbg("wrongtoys")
    check("every block of every toy stands where it belongs", w["n"] == 0, w)
    bad = [(k, p) for k in ("hall", "sell") for p in [s.dbg(f"page {k}")] if p["bad"] or p["rows"] < len(toys.TOYS)]
    check("the pages with the toys can be made", not bad, bad)
    m = g.st()["money"]
    check("a second one of a kind costs more", s.dbg("buy toy trampoline") == "" and m - g.st()["money"] == 450, m - g.st()["money"])
    check("three more and the hall is full", [s.dbg("buy toy wheels"), s.dbg("buy toy arcade")] == ["", ""] and "full" in s.dbg("buy toy slide"))
    for i in range(29):
        s.dbg(f"newham {rules.HAMSTERS[i % 13]['key']}")
    for h in g.st()["hams"]:
        s.dbg(f"feel {h['id']} 100 90 100")
    g.at(5.5, G - 9, 5.5)
    seen, stations, high = set(), set(), 0
    hid = next(r["id"] for r in g.st()["rooms"] if r["kind"] == "playroom")
    end = time.time() + 60
    while time.time() < end:
        for h in g.live():
            if h["room"] == hid:
                seen.add(h["doing"])
                if h["doing"] in ("loop", "bounce"):
                    high = max(high, h["pos"][1] - (G - 9))
        time.sleep(1)
    check("hamsters ride, bounce, run and play there", {"loop", "bounce", "run"} <= seen, seen)
    check("some of them get up high", high > 3, high)
    check("four wheels", len(s.js("ents('hamster:wheel')")) == 4)
    signs = s.dbg(f"signs {hid}")
    check("every toy has its paws", {t["name"] for t in toys.TOYS if t["spots"]} <= {q["name"] for q in signs} and len({k for q in signs for k in q["keys"]}) == sum(len(q["keys"]) for q in signs), {q["name"] for q in signs})
    lost = []
    for name in {q["name"] for q in signs}:      # (one ride on every toy)
        q = next(q for q in signs if q["name"] == name)
        g.at(5.5, G - 9, 5.5)
        why = s.dbg(f"playat {hid} {q['keys'][0]}")
        s.wait(1)
        a = s.dump()["me"]["playing"]
        s.dbg("hopoff")
        s.wait(.4)
        out = s.js("v3(P.Tester.location)")
        if why or not a or not a["sits"] or not G - 11 < out[1] < G - 5 or g.block(*(int(v // 1) for v in out)) not in ("minecraft:air", "minecraft:light_block_0"):
            lost.append((name, why, a, out, g.block(*(int(v // 1) for v in out))))
    check("the player can play with every toy and gets off on the floor", not lost, lost)
    g.at(5.5, G - 9, 5.5)
    step = s.js("biggestStep('hamster:pet', 20)", timeout=60)
    check("they move smoothly", step[1] > 100 and step[0] < .5, step)
    n = len(g.st()["hams"])
    s.dbg("raid robber robber robber robber")
    robbed = s.until(lambda: [r for r in g.robbers() if r["loot"] == "ham"], 120, .5)
    check("robbers find them there, too", robbed, g.robbers())
    s.until(lambda: not g.robbers(), 150, 1)
    st = g.st()
    check("and bring them out by the front door", not g.robbers() and len(st["lost"]) >= 2 and len(st["hams"]) + len(st["lost"]) == n, (len(st["lost"]), g.robbers()))
    ferris = next(t for t in st["rooms"][1]["toys"] if t["key"] == "ferris")
    m = st["money"]
    check("a toy can be sold for half its price", s.dbg(f"buy selltoy {ferris['s']}") == "" and g.st()["money"] == m + 60000 and s.dbg("wrongtoys")["n"] == 0, g.st()["money"] - m)
    before = g.st()["rooms"][1]["toys"]
    s.restart()
    s.js(f"spawn('Tester', 5.5, {G + 1}, -6.5)")
    s.until(lambda: g.live(), 40)
    s.dbg("fix", timeout=60)
    check("after a restart and mending it is all there", g.st()["rooms"][1]["toys"] == before and s.dbg("wrong")["n"] == 0 and s.dbg("wrongtoys")["n"] == 0, (s.dbg("wrong"), s.dbg("wrongtoys")))


def phones(g):
    s = g.s
    first = g.home()
    s.dbg("clock off")
    g.money(5000)
    g.tube((0, 0, 0), 1), g.room((1, 0, 0), "burrow")
    s.dbg("newham panda"), s.dbg("newham cream")
    a = s.dbg("alltexts")
    check(f"all {a['n']} texts are filled in, none too long for the screen", not a["bad"] and a["longest"] <= 75, a)
    check("without phones nobody texts", s.dbg("chat any") is False)
    m = g.st()["money"]
    check("one phone: still nobody to text with", s.dbg("buy phones 1") == "" and g.st()["money"] == m - rules.PHONE["PRICE"] and s.dbg("chat any") is False)
    check("phones for everybody", s.dbg("buy phones 9") == "" and s.dbg("texts")["owners"] == 3 and "already" in s.dbg("buy phones 9"))
    t = s.until(lambda: (lambda x: x if len(x["log"]) >= 2 else None)(s.dbg("texts")), 40, .5)
    check("two hamsters text each other by themselves", t and t["log"][0]["from"] == t["log"][1]["to"] and t["log"][0]["to"] == t["log"][1]["from"], t)
    s.dbg("chat dirty")
    t = s.until(lambda: (lambda x: x if x["now"] else None)(s.dbg("texts")), 10, .3)
    check("the text is on the screen", t and t["log"][0]["text"] in t["now"], t)
    s.dbg("raid robber")
    s.until(lambda: any(r["room"] for r in g.robbers()), 40, .5)
    n = s.until(lambda: [x for x in s.dbg("texts")["log"] if "robber" in x["text"].lower()], 60, .5)
    check("when a robber is in the habitat they warn each other", n, s.dbg("texts"))
    s.dbg("raid off")
    had = s.dbg("texts")["owners"]                        # (2 if he got away with one of them)
    s.restart()
    s.js("spawn('Tester', 5.5, -60, -6.5)")
    s.until(lambda: g.live(), 40)
    got = s.dbg("texts")["owners"]
    check("they still have their phones after a restart", had >= 2 and got == had, (had, got))


def rides(g):
    """Every ride and bounce of the rooms (those of the toys: part hall)."""
    s = g.s
    first = g.home()
    s.dbg("clock off")
    g.money(9000000)
    fun = {r["key"]: r for r in rooms.ROOMS if any(x["do"] in ("loop", "bounce") for x in r["spots"])}
    keys = sorted(fun, key=lambda k: -len(fun[k]["spots"]))
    fun = {k: fun[k] for k in keys[("rides", "rides2", "rides3").index(PART)::3]}      # (a third of them in each part: too many hamsters at once to watch them all)
    left = g.grow(list(fun))
    check(f"all {len(fun)} rooms with rides can be built", len(fun) >= 14 and not left, left)
    # (everybody at once, one hamster for each place)
    todo = [(room, k, x) for room in g.st()["rooms"] if room["kind"] in fun for k, x in enumerate(fun[room["kind"]]["spots"]) if x["do"] in ("loop", "bounce")]
    ids = [first] + [s.dbg(f"newham {rules.HAMSTERS[i % len(rules.HAMSTERS)]['key']}") for i in range(len(todo) - 1)]
    s.until(lambda: len(g.live()) == len(ids), 20, .5)
    g.at(5.5, FLOOR, 5.5)
    who = dict(zip(ids, todo))
    go = lambda i: s.dbg(f"go {i} {who[i][0]['id']} s{who[i][1]}")
    for i in ids:
        s.dbg(f"feel {i} 100 90 100"), go(i)
    saw = {i: [] for i in ids}
    end = time.time() + 150
    while time.time() < end and any(len(v) < 12 for v in saw.values()):
        for h in g.live():
            room, k, x = who[h["id"]]
            if h["doing"] == x["do"] and h["goal"] == f"{room['id']}/s{k}":      # (its own place, not another one in the same room)
                o = (room["c"][0] * 16, GROUND + 10 * room["c"][1], room["c"][2] * 16)
                saw[h["id"]].append((h["pose"], *(a - b for a, b in zip(h["pos"], o))))
            elif len(saw[h["id"]]) < 12 and h["doing"] != "walk":              # (somebody else had its place, or it had enough: ask again)
                go(h["id"])
        time.sleep(.25)
    for key, r in fun.items():
        bad_, n = [], 0
        for i, (_, k, x) in ((i, w) for i, w in who.items() if w[0]["kind"] == key):
            v, n = saw[i], n + 1
            pts = [(p["x"], p["y"], p["z"]) for p in x["loop"]] if "loop" in x else [(x["x"], x["y"] + e, x["z"]) for e in (0, 2)]
            wide = max(max(p[a] for p in v) - min(p[a] for p in v) for a in (1, 2, 3)) if v else 0
            inside = all(min(q[a] for q in pts) - .1 <= p[a + 1] <= max(q[a] for q in pts) + .1 for p in v for a in range(3))
            if len(v) < 8 or wide < .8 or not inside or any(p[0] != x.get("pose", "happy") for p in v):
                bad_.append((k, len(v), round(wide, 2), inside, v[:2]))
        check(f"{r['name']}: {n} of them ride or bounce", n and not bad_, bad_)
    step = s.js("biggestStep('hamster:pet', 10)", timeout=60)
    check("they move smoothly", step[1] > 100 and step[0] <= max(x.get("zoom", 1) for x in rooms.TUBES) * R["WALK"] / 20 + .02, step)      # (nothing is faster than the fastest tube)


def tubes(g):
    """The special tubes: fast ones, one that washes, ones that play music; floors and slabs in patterns."""
    s = g.s
    first = g.home()
    s.dbg("clock off")
    g.money(1000)
    row = lambda c, d, kind, way="": s.dbg(f"tube {c[0]} {c[1]} {c[2]} {d} {kind} {way}".strip())
    check("you need a big habitat for the finest tube", "needs" in s.dbg("buy tube wonder 0 0 0 1"))
    got = [row((0, 0, 0), 1, "turbo"), g.room((1, 0, 0), "kitchen"), row((1, 0, 0), 1, "clear"), g.room((2, 0, 0), "burrow"), row((0, 0, 0), 2, "bubble"), g.room((0, 0, 1), "library"),
           row((0, 0, 1), 1, "piano"), g.room((1, 0, 1), "candy"), row((0, 0, 0), 4, "gold"), g.room((0, 1, 0), "music"), row((0, 1, 0), 3, "wonder", "-1"), g.room((-1, 0, 0), "wheel")]
    check("all of them can be built, up and as a spiral too", got == [""] * 12, got)
    by = {t["key"]: t for t in rooms.TUBES}
    want = lambda n: n if ":" in n else f"minecraft:{n}"
    look = [g.block(11 + i, GROUND, 21) for i in range(5)], [g.block(11 + i, FLOOR + 1, 19) for i in range(5)]
    p = by["piano"]
    check("the Piano Tube has white and black keys", look == ([want(p["floor"][i % 2]) for i in range(5)], [want(x) for x in p["glass"]]), look)
    w = by["wonder"]
    ring = [(2, 5), (2, 6), (3, 6), (4, 6), (4, 5), (4, 4), (3, 4), (2, 4)]      # (as in build.js: out from the upper room's west wall, along it)
    got = [g.block(-ring[i % 8][0], GROUND + 10 - i // 2, ring[i % 8][1]) for i in range(1, 20)]
    check("the steps of a spiral have a pattern as well", got == [want(w["slab"][i % 3]) for i in range(1, 20)], got)
    for what, at, kind in (("a fast tube", (13.5, FLOOR, 5.5), "turbo"), ("one to the south", (5.5, FLOOR, 13.5), "bubble"), ("one that goes up", (9.4, FLOOR + 7.5, 9), "gold"), ("the top of a spiral", (-2.5, FLOOR + 10, 5.5), "wonder"),
                           ("its middle", (-2.5, FLOOR + 5, 6.5), "wonder"), ("its bottom", (-2.5, FLOOR, 4.5), "wonder"), ("a room is no tube", (5.5, FLOOR, 5.5), None), ("nor is the meadow", (13.5, FLOOR, 12.5), None), ("nor the air above one", (13.5, FLOOR + 6, 5.5), None)):
        got = s.dbg(f"tubehere {at[0]} {at[1]} {at[2]}")
        check(f"it knows where somebody is: {what}", got == kind, got)
    # the player
    fast = lambda: s.js("(P.Tester.getEffect('speed')?.amplifier ?? -1)")
    g.at(29.5, FLOOR, 5.5)
    s.wait(1.2)
    slow = fast()
    g.at(13.5, FLOOR, 5.5)
    s.wait(.6)
    quick = fast()
    g.at(5.5, FLOOR, 5.5)
    ok = s.until(lambda: fast() == -1, 5, .3)
    check("a player is fast in the Turbo Tube, not in a clear one, and not for long after it", (slow, quick) == (-1, by["turbo"]["zoom"] * 2 - 1) and ok, (slow, quick, fast()))
    g.at(9.5, FLOOR, 21.5)
    s.wait(.5)
    n0 = s.dbg("played")["notes"]
    s.js(f"(P.Tester.moveToLocation({{x:17.5,y:{FLOOR},z:21.5}}),1)")
    s.wait(3)
    n1 = s.dbg("played")["notes"]
    check("the Piano Tube plays a note at every step", 4 <= n1 - n0 <= 7, (n0, n1, s.js("v3(P.Tester.location)")))
    a = g.walk(0, "down")
    check("a player walks down the spiral Tube of Wonders", a[0], a)
    # hamsters
    ids = {tuple(r["c"]): r["id"] for r in g.st()["rooms"]}

    def send(c, clean=100):
        """Send the hamster to a room. -> the answer, [(seconds, x, y, z)] until it is there"""
        said = next((True for k in range(3) if s.dbg(f"go {first} {ids[c]} s{k}") is True), "taken")      # (it may just have chosen one of them itself)
        s.dbg(f"feel {first} 100 90 {clean}")
        seen, end = [], time.time() + 25
        while time.time() < end:
            h, t = g.live()[0], s.js("Date.now()") / 1000
            seen.append((t, *h["pos"]))
            if h["doing"] != "walk":
                break
            time.sleep(.05)
        return said, seen

    def fastest(c):
        """Send it to the room next door -> its longest step on the way there (blocks in one tick, measured in the game itself)"""
        said = next((True for k in range(3) if s.dbg(f"go {first} {ids[c]} s{k}") is True), "taken")
        return s.js("biggestStep('hamster:pet', 9)", timeout=60)[0] if said is True else said
    send((0, 0, 0))
    turbo = fastest((1, 0, 0))
    send((1, 0, 0))
    plain = fastest((2, 0, 0))
    walk = R["WALK"] / 20
    check("a hamster zooms through the Turbo Tube and walks through a clear one", abs(turbo - walk * by["turbo"]["zoom"]) < .05 and abs(plain - walk) < .05, (turbo, plain, walk))
    send((0, 0, 0))
    n0 = s.dbg("played")
    said, seen = send((0, 0, 1), 60)
    clean = g.ham(first)["clean"]
    check("one that runs through the Bubble Tube comes out clean", said is True and clean >= 99, (said, clean))
    said, seen = send((1, 0, 1))
    n1 = s.dbg("played")
    check("and its steps play the piano, and make bubbles", n1["notes"] - n0["notes"] >= 4 and n1["fx"] - n0["fx"] >= 4, (n0, n1))
    send((0, 1, 0))
    said, seen = send((-1, 0, 0), 60)
    check("a hamster runs down the Tube of Wonders and gets washed", said is True and g.ham(first)["clean"] >= 99 and abs(seen[-1][2] - FLOOR) < 1.5, (said, g.ham(first)["clean"], seen[-1]))
    treats(g, first)


def treats(g, first):
    """Tubes that feed hamsters and make them happy."""
    s = g.s
    s.dbg("tube 0 0 1 2 snack"), g.room((0, 0, 2), "spa"), s.dbg("tube 0 0 2 1 party"), g.room((1, 0, 2), "school")
    ids = {tuple(r["c"]): r["id"] for r in g.st()["rooms"]}
    got = {}
    for name, c in (("start", (0, 0, 1)), ("snack", (0, 0, 2)), ("party", (1, 0, 2))):
        said = next((True for k in range(4) if s.dbg(f"go {first} {ids[c]} s{k}") is True), "taken")
        s.dbg(f"feel {first} 60 60 100")
        s.until(lambda: g.live()[0]["doing"] != "walk", 30, .1)
        h = g.ham(first)
        got[name] = (said, round(h["food"] - 60, 1), round(h["joy"] - 60, 1))
    check("the Snack Tube feeds a hamster and the Party Tube makes it happy", got["snack"][0] is True and got["snack"][1] >= 10 and got["party"][0] is True and got["party"][1] < 5 and got["party"][2] >= got["snack"][2] + 3, got)


def huge(g):
    s = g.s
    g.home()
    g.money(9000000)
    most = R["MOST_ROOMS"]
    n = s.dbg(f"mass {most + 5}", timeout=150)
    st = g.st()
    check(f"{most} rooms", n == most and len(st["rooms"]) == most, n)
    check(f"on all {R['LEVELS']} floors", max(r["c"][1] for r in st["rooms"]) == R["LEVELS"] - 1)
    c = next(r["c"] for r in st["rooms"] if r["c"][1] == 7)
    x, y, z = c[0] * 16, GROUND + 70, c[2] * 16
    check("a room on the top floor is really there", g.block(x, y + 3, z) not in ("minecraft:air", "?"), (c, g.block(x, y + 3, z)))
    check("every room can be walked to", s.dbg("reach") == most, s.dbg("reach"))
    w = s.dbg("wrong", timeout=60)
    check("nothing has fallen, melted or withered in any of them", w["n"] == 0, w)
    size = len(json.dumps({"rooms": st["rooms"], "tubes": st["tubes"]}, separators=(",", ":")))
    check(f"its map is longer than one saved text may be ({size} letters), so this tests that as well", size > 32767, size)
    have = {r["kind"] for r in st["rooms"]}
    g.money(4 * 10 ** 23)
    st0 = g.st()["money"]
    top = max(rooms.ROOMS, key=lambda r: r["price"])
    got = s.dbg(f"price {top['key']}")
    n = sum(r["kind"] == top["key"] for r in st["rooms"])
    check("the dearest room costs a hundred sextillions, says it in words, and there can be enough money for it", top["price"] == 10 ** 23 and abs(got[0] / (top["price"] * R["SAME_ROOM"] ** n) - 1) < 1e-9 and "sextillion" in got[1] and st0 >= 3.9e23, (got, n, st0))
    check(f"all {len(rooms.ROOMS)} kinds of rooms are there", have == {r["key"] for r in rooms.ROOMS})
    for i in range(R["MOST_HAMSTERS"] - 1):
        s.dbg(f"newham {rules.HAMSTERS[i % len(rules.HAMSTERS)]['key']}")
    s.until(lambda: len(g.live()) == R["MOST_HAMSTERS"], 20, .5)
    s.dbg("buy fill")
    a, t0 = s.worked(), s.tick_now()
    s.wait(30)
    b, t1 = s.worked(), s.tick_now()
    ms = s.work(a, b, t1 - t0)
    check(f"the game keeps up with {R['MOST_HAMSTERS']} hamsters in it ({ms:.1f} ms of 50 a tick, {(t1 - t0) / 30:.1f} ticks a second)", ms < 30, ms)
    st = g.st()
    s.restart()
    s.js("spawn('Tester', 5.5, -60, -6.5)")
    s.until(lambda: len(g.live()) == R["MOST_HAMSTERS"], 40)
    now = g.st()
    check("four hundred sextillion dollars, too", now["money"] >= 3.9e23, now["money"])
    check("all of it is still there after a restart", [(r["id"], r["kind"], r["c"]) for r in now["rooms"]] == [(r["id"], r["kind"], r["c"]) for r in st["rooms"]] and now["tubes"] == st["tubes"], len(now["rooms"]))


def me(g):
    """The player is a hamster and plays like the others."""
    s = g.s
    first = g.home()
    s.dbg("clock off")
    g.money(900000000)
    mine = lambda: s.dump()["me"]
    s.until(lambda: mine()["look"], 10, .5)
    check("a new player is a hamster", mine()["look"] == 1 and not mine()["hide"], mine())
    # one place of every kind there is
    want, need = {}, []
    for r in rooms.ROOMS:
        for k, x in enumerate(r["spots"]):
            kind = (x["do"], x.get("pose") if x["do"] == "loop" else None)
            if kind not in want:
                want[kind] = (r["key"], k, x)
                need.append(r["key"]) if r["key"] not in need and r["key"] != "home" else None
    left = g.grow(need)
    check(f"{len(need)} rooms for {len(want)} kinds of places", not left and len(want) > 20, left)
    st = g.st()
    by = {r["kind"]: r for r in st["rooms"]}
    bad_, names = [], set()
    for r in st["rooms"]:
        signs = s.dbg(f"signs {r['id']}")
        keys = sorted(k for q in signs for k in q["keys"])
        names |= {q["name"] for q in signs}
        if keys != sorted(f"s{i}" for i in range(len(next(x for x in rooms.ROOMS if x["key"] == r["kind"])["spots"]))) or any(not q["name"] for q in signs):
            bad_.append((r["kind"], signs))
    check(f"every place has a sign that says what it is ({len(names)} names)", not bad_ and len(names) > 18, bad_)
    trouble = []
    for (do, pose), (kind, k, x) in want.items():
        r = by[kind]
        o = (r["c"][0] * 16, GROUND + 10 * r["c"][1], r["c"][2] * 16)
        g.at(o[0] + 5.5, o[1] + 1, o[2] + 5.5)
        s.wait(.4)
        why = s.dbg(f"playat {r['id']} s{k} only")
        s.wait(.8)
        a = mine()
        p0 = a["playing"] and a["playing"]["pos"]
        s.wait(1)
        a = mine()
        q = a["playing"]
        if why or not q or not q["sits"] or not a["hide"] or q["doing"] != do or q["pose"] != (x.get("pose") or ("happy" if do == "bounce" else do)):
            trouble.append((kind, do, pose, why, a["hide"], q))
            s.dbg("hopoff")
            continue
        at = s.js("v3(P.Tester.location)")
        near = max(abs(at[0] - q["pos"][0]), abs(at[2] - q["pos"][2])) < 1.5 and abs(at[1] - q["pos"][1]) < 2.5
        moved = max(abs(m - n) for m, n in zip(p0, q["pos"]))
        s.dbg("hopoff")
        s.wait(.5)
        a, out = mine(), s.js("v3(P.Tester.location)")
        free = g.block(*(int(v // 1) for v in out))
        inside = all(0 < out[i] - o[i] < 11 for i in (0, 2)) and -.5 < out[1] - o[1] < 8
        if not near or (do in ("loop", "bounce")) != (moved > .1) or a["playing"] or a["hide"] or not inside:
            trouble.append((kind, do, pose, at, q["pos"], round(moved, 2), a, out, free))
    check("the player can play at every kind of place, moves along, and gets off inside the room", not trouble, trouble)


def me2(g):
    """Paw signs, the wheel, sharing places with hamsters, being a human again, a restart in the middle of a ride."""
    s = g.s
    first = g.home()
    s.dbg("clock off")
    g.money(900000)
    mine = lambda: s.dump()["me"]
    check("a Wheel Room", g.grow(["wheel"]) == [])
    r = next(x for x in g.st()["rooms"] if x["kind"] == "wheel")
    o = (r["c"][0] * 16, GROUND + 10 * r["c"][1], r["c"][2] * 16)
    g.at(o[0] + 5.5, o[1] + 1, o[2] + 5.5)
    s.until(lambda: any(i.startswith(f"{r['id']}/") for i, _ in mine()["signs"]), 10, .3)
    signs = mine()["signs"]
    check("paw signs float in the room the player is in, and only there", signs and all(i.startswith(f"{r['id']}/") for i, _ in signs), signs)
    pay0 = s.dump()["pay"]["wheel"]
    s.js("(()=>{const e=ow.getEntities({type:'hamster:spot'})[0],l=e.location;P.Tester.teleport({x:l.x,y:l.y,z:l.z+1.6});return 1})()")
    s.wait(.6)
    s.js("(()=>{const e=ow.getEntities({type:'hamster:spot',location:P.Tester.location,closest:1})[0];P.Tester.lookAtEntity(e);P.Tester.attackEntity(e);return 1})()")
    s.wait(1.5)
    a = mine()
    # (a pretend player can hit a sign, but not tap it)
    check("a tap on a sign: off you go", a["playing"] and a["playing"]["sits"], a)
    check("the signs are gone while the player plays", not a["signs"], a["signs"])
    s.dbg("hopoff")
    s.dbg(f"playat {r['id']} s0 only")
    s.wait(1.5)
    check("the wheel turns for a player, and it pays", any(e for e in s.js("ow.getEntities({type:'hamster:wheel'}).map((e)=>e.getProperty('hamster:spin'))")) and s.dump()["pay"]["wheel"] > pay0, s.dump()["pay"])
    check("nobody else can have that place", s.dbg(f"go {first} {r['id']} s0") == "taken")
    s.js("(P.Tester.getComponent('minecraft:riding').entityRidingOn.getComponent('minecraft:rideable').ejectRider(P.Tester),1)")
    s.wait(.8)
    a = mine()
    check("getting off the seat ends it", not a["playing"] and not a["hide"] and not s.js("ents('hamster:me')"), a)
    # a hamster has the place: it goes on to something else
    s.dbg(f"feel {first} 100 90 100")
    s.dbg(f"go {first} {r['id']} s0")
    s.until(lambda: g.live()[0]["doing"] == "run", 40, .5)
    s.dbg(f"playat {r['id']} s0 only")
    s.wait(2)
    home = g.st()["rooms"][0]["id"]
    s.dbg("buy fill")
    n = len(g.st()["rooms"][0]["bowls"][0])
    s.dbg("feel %d 100 100 100" % first)
    check("the player can nibble from a bowl", s.dbg(f"nibble {home} 0") and len(g.st()["rooms"][0]["bowls"][0]) < n, n)
    check("a hamster lets you have its place", mine()["playing"] and g.live()[0]["goal"] != f"{r['id']}/s0", g.live())
    s.dbg("be 0")
    s.wait(.5)
    a = mine()
    check("you can be a human again (and that ends a ride)", a["look"] == 0 and not a["playing"] and not a["hide"], a)
    check("a human can't play there", "Only hamsters" in s.dbg(f"playat {r['id']} s0 only"))
    s.wait(1)
    check("and sees no signs", not mine()["signs"], mine()["signs"])
    s.dbg("be 5")
    check("the page Me can be made", (lambda p: not p["bad"] and p["rows"] >= 15)(s.dbg("page me")), s.dbg("page me"))
    check("one can look on from behind always, never, or while playing", [s.dbg("view") for _ in range(3)] == ["always", "never", "rides"])
    # somebody else joins later, and both play
    s.js(f"spawn('Second', {o[0] + 5.5}, {o[1] + 1}, {o[2] + 5.5})")
    s.until(lambda: (s.dump("Second")["me"] or {}).get("look"), 10, .5)
    s.dbg(f"playat {r['id']} s0 only")
    s.wait(1)
    signs = mine()["signs"]
    check("a place where somebody plays has no paw for the others", signs and not any(i == f"{r['id']}/s0" for i, _ in signs), signs)
    check("and it can't be taken from them", "is playing here" in s.dbg(f"playat {r['id']} s0 only", player="Second"))
    s.js("(()=>{const e=ow.getEntities({type:'hamster:spot',location:P.Second.location,closest:1})[0],l=e.location;P.Second.teleport({x:l.x,y:l.y,z:l.z+1.6});return 1})()")
    s.wait(.6)
    s.js("(()=>{const e=ow.getEntities({type:'hamster:spot',location:P.Second.location,closest:1})[0];P.Second.lookAtEntity(e);P.Second.attackEntity(e);return 1})()")
    s.wait(1.5)
    a, b = mine(), s.dump("Second")["me"]
    check("a second player who joins later is a hamster, too, and both play at the same time", b["look"] == 1 and b["hide"] and b["playing"] and b["playing"]["sits"] and a["playing"] and a["playing"]["goal"] != b["playing"]["goal"], (a, b))
    s.dbg("hopoff", player="Second")
    s.wait(.5)
    b = s.dump("Second")["me"]
    check("the second one can hop off while the first goes on", not b["playing"] and not b["hide"] and mine()["playing"], b)
    s.dbg("hopoff")
    s.js("(P.Tester.setProperty('hamster:me',0),P.Tester.setProperty('hamster:hide',true),1)")
    s.dbg("wakeme")
    a = mine()
    check("what you chose is remembered when you come back, and you can be seen", a["look"] == 5 and not a["hide"], a)
    s.dbg(f"playat {r['id']} s0 only")
    s.wait(1)
    s.restart()
    s.js(f"spawn('Tester', 5.5, {GROUND + 1}, -6.5)")
    s.until(lambda: g.live() and mine()["look"], 30)
    s.wait(4)
    a = mine()
    check("the game closed in the middle of a ride: no seat is left behind", a["look"] and not a["hide"] and not s.js("ents('hamster:me')"), a)


def odd(g):
    s = g.s
    first = g.home()
    s.dbg("clock off")
    g.money(50000)
    g.tube((0, 0, 0), 1), g.room((1, 0, 0), "burrow"), g.tube((0, 0, 0), 2), g.room((0, 0, 1), "kitchen")
    s.dbg("newham panda")
    odds = lambda: s.dump()["odds"]
    pets = lambda: len(s.js("ents('hamster:pet')"))
    s.dbg("odd on")
    s.wait(1.5)
    check("none comes to a habitat with two hamsters", s.dbg("odd when") is None and not odds())
    s.dbg("newham cream"), g.tube((0, 0, 0), 4), g.room((0, 1, 0), "bath")
    s.until(lambda: len(g.live()) == 3, 10, .5)
    s.wait(1.5)
    w, O = s.dbg("odd when"), rules.ODD
    check("with three the first one comes after a minute", w and O["FIRST"] - 8 <= w <= O["FIRST"], w)
    before = s.dump()["pay"]
    s.dbg("odd soon")
    a = s.until(odds, 10, .3)
    check("when it is time, one is there, and it is not in the list of hamsters", a and len(a) == 1 and len(g.st()["hams"]) == 3 and pets() == 4, a)
    check("everybody gets a Magnifying Glass the first time", s.js("count(P.Tester, 'hamster:glass')") == 1)
    w = s.dbg("odd when")
    check("the next one comes one and a half to three minutes later", w and O["REST"][0] - 10 <= w <= O["REST"][1], w)
    p = s.dump()["pay"]
    check("while it hides here the habitat earns less", p["odd"] == 1 and p["all"] - p["wheel"] == round((p["rooms"] + p["tubes"]) * p["times"] * (1 - O["COST"])), (before, p))
    s.dbg("odd off")
    check("switching anomalies off sends it away", s.until(lambda: not odds() and pets() == 3, 6, .5), odds())
    # three at a time: each of them gets about
    for k in ("odd_eyes", "backward", "tnt"):
        s.dbg(f"odd {k}")
    s.wait(.5)
    went = {}

    def look():
        for o in odds():
            went.setdefault(o["key"], set()).add(o["goal"])
        return len(went) == 3 and all(len(v - {""}) >= 2 for v in went.values())
    check("they walk about and do one thing after the other, like all hamsters", s.until(look, 90, .5) and all(o["valid"] for o in odds()), (went, odds()))
    s.dbg("odd clear")
    # every kind: one thing is wrong with it, and only one
    ids = {r["key"]: s.dbg(f"odd {r['key']}") for r in rules.ANOMALIES}
    s.wait(1)
    here = {o["key"]: o for o in odds()}
    check(f"all {len(rules.ANOMALIES)} kinds can come", all(ids.values()) and set(here) == set(ids), ids)
    normal = [h["key"] for h in rules.HAMSTERS]
    wrong = []
    for r in rules.ANOMALIES:
        o = here[r["key"]]
        tells = {"color": o["look"] != normal.index(o["kind"]), "name": o["name"] not in rules.NAMES, "item": o["item"] != 0}
        if {k for k, v in tells.items() if v} != {r["tell"]}:
            wrong.append((r["key"], o))
    check("exactly one thing gives each away: its color, its name or its item", not wrong, wrong)
    print("     names:", ", ".join(here[r["key"]]["name"] for r in rules.ANOMALIES if r["tell"] == "name"))
    # the glass
    home = s.js("v3(P.Tester.location)")
    far = s.dbg("hint")
    o = next(x for x in odds() if x["key"] == "odd_green")
    o = s.until(lambda: next((x for x in odds() if x["key"] == "odd_green" and x["doing"] != "walk"), None), 40, .3)
    g.at(o["pos"][0], o["pos"][1], o["pos"][2])
    s.wait(.3)
    near = s.dbg("hint")
    check("the glass says where something is odd, and when you are in its room", "blocks" in far and "Odd!" in far and "THIS room" in near, (home, far, near))
    s.js("(P.Tester.setGameMode('Creative'),1)")
    s.js("give(P.Tester, 'hamster:glass', 1)")
    m, worth = g.st()["money"], max(O["LEAST"], s.dump()["pay"]["all"] * O["DAYS"])
    got = s.dbg(f"tap {ids['odd_green']}")
    st = g.st()
    check("tapping it with the glass catches it", got == "glass" and st["odd"]["found"] == {"odd_green": 1} and st["odd"]["caught"] == 1 and ids["odd_green"] not in [x["id"] for x in odds()], (got, st["odd"]))
    check("a new one pays double", st["money"] - m >= O["LEAST"] * O["NEW"] and abs(st["money"] - m - worth * O["NEW"]) <= max(60, worth * .3), (st["money"] - m, worth))
    s.dbg(f"feel {first} 100 80 100")
    m = g.st()["money"]
    why = s.dbg(f"accuse {first}")
    check("a real hamster is sad when you take it for one, and nothing is paid", "real hamster" in why and g.ham(first)["joy"] <= 80 - O["WRONG"] + 6 and g.st()["money"] == m and len(g.st()["hams"]) == 3, (why, g.ham(first)))
    s.js("give(P.Tester, 'minecraft:stick', 1)")
    check("without the glass it can be stroked like any other", s.dbg(f"tap {ids['odd_panda']}") == "pet" and s.dbg(f"says {first}"))
    check("switched off, a hamster's page has no button for it", not any("anomaly" in x for x in s.dbg("page hamster")["first"]))
    s.dbg("odd on")                                        # (the next one comes in a minute and a half at the earliest)
    check("the page of a hamster has the button, too", any("anomaly" in x for x in s.dbg("page hamster")["first"]))
    rest = [s.dbg(f"accuse {ids[r['key']]}") for r in rules.ANOMALIES if r["key"] != "odd_green"]
    st = g.st()
    check("the whole book can be filled", rest == [""] * len(rest) and len(st["odd"]["found"]) == len(rules.ANOMALIES) and not odds(), (rest, st["odd"]))
    check("they are gone, and the real hamsters are all still here", s.until(lambda: pets() == 3, 8, .5) and len(g.live()) == 3, pets())
    bad_ = [(n, q) for n in ("odd", "odd1", "main", "settings", "help", "hamster") for q in [s.dbg(f"page {n}") or {}] if not q.get("rows") or q.get("bad") or q.get("cut")]
    icons = set(s.dbg("page odd")["icons"])
    lost = [i for i in icons if not (s.addon / f"resource_pack/textures/hamster/items/{i}.png").exists()]
    check(f"the Anomaly Book with {len(icons)} pictures", not bad_ and len(icons) >= 14 and not lost, (bad_, lost))
    s.dbg("odd off")                                       # (none may come by itself from here on; those called by name still do)
    # one that nobody finds
    s.dbg("odd sword"), s.wait(1), s.dbg("odd leave")
    check("one that nobody finds slips away by itself", s.until(lambda: not odds() and pets() == 3, 8, .5), odds())
    # far away, and the game closed while one is here
    s.dbg("odd tnt")
    g.at(400.5, FLOOR, 5.5)
    check("when everybody goes far away it goes, too", s.until(lambda: not odds(), 10, .5), odds())
    g.at(5.5, FLOOR, -6.5)
    s.until(lambda: len(g.live()) == 3 and all(h["valid"] for h in g.live()), 20, .5)
    s.until(lambda: s.dbg("odd cone"), 20, 1), s.dbg("odd scramble")
    s.wait(1)
    check("(two are here)", len(odds()) == 2 and pets() == 5, odds())
    s.restart()
    s.js("spawn('Tester', 5.5, -60, -6.5)")
    s.until(lambda: len(g.live()) == 3, 40)
    check("the game closed while two were here: none is left behind, and the book is kept", s.until(lambda: pets() == 3, 12, .5) and len(g.st()["odd"]["found"]) == len(rules.ANOMALIES) and len(g.st()["hams"]) == 3, s.js("ents('hamster:pet')"))


def main():
    t = time.time()
    with HamsterServer(SERVER, port=PORT, flat=PART != "land", deep=PART == "hall") as s:
        print(f"({time.time() - t:.0f} s to start)", flush=True)
        g = Game(s)
        s.area(-60, -60, 60, 60, "test")
        {"build": build, "care": care, "robbers": robbers, "bonk": bonk, "spiral": spiral, "spiral2": spiral2, "safety": safety, "land": land, "big": big, "huge": huge, "hall": hall, "phones": phones, "rides": rides, "rides2": rides, "rides3": rides, "tubes": tubes, "me": me, "me2": me2, "odd": odd}[PART](g)
        errors = s.park_errors()
        check("no errors in the log", not errors, "\n".join(errors[:12]))
    print(f"{PART}: {'ALL GOOD' if not bad else f'{len(bad)} FAILED'} ({time.time() - t:.0f} s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
