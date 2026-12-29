"""Hamster Habitat tests on a real server with a pretend player. Each part stands alone, so two can run at the same time:

    python tools/server_slot.py tools/test_hamster.py server_water 19450 --part build
    python tools/server_slot.py tools/test_hamster.py server_animals 19470 --part robbers

    build    the kit in a player's hand, hatches, tubes and rooms in every direction, every kind of room, protection, mending, saving
    care     money every five seconds, food by hand and in bowls, favorites, healthy meals, baths, wheels, food that grows, beds
    robbers  a robber steals a hamster and gets away; the Hamster Rescue; nobody steals the only hamster
    bonk     he is bonked with a hamster on his head, with the Squeaky Hammer and with the Seed Blaster
    land     a brand-new hilly world: a flat field is made first, then the kit is given out and works there
    safety   toy hamsters, honey, alarm, camera, locks, guards, cannons; the game closed in the middle of a raid
    big      a full habitat with 24 hamsters: do they get everywhere, how smooth, how much work for the game
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hamster import foods, rooms, rules  # noqa: E402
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


class Game:
    def __init__(self, s):
        self.s = s

    def home(self):
        """The habitat at 0, 0 with its door to the north (front yard: -z)."""
        self.s.js("spawn('Tester', 5.5, -60, -6.5)")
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
    # every kind of room
    k = 0
    cells = [(1, 0, 1), (1, 0, 2), (0, 0, 2), (-1, 0, 2), (-1, 0, 1), (-1, 0, 0), (-2, 0, 0), (-2, 0, 1), (-2, 0, 2), (2, 0, 2), (2, 0, 1), (2, 0, 0)]
    kinds = [r["key"] for r in rooms.ROOMS if r["key"] not in ("home", "kitchen", "bath", "burrow", "wheel")]
    froms = [((1, 0, 0), 2), ((1, 0, 1), 2), ((1, 0, 2), 3), ((0, 0, 2), 3), ((-1, 0, 2), 0), ((-1, 0, 1), 0), ((-1, 0, 0), 3), ((-2, 0, 0), 2), ((-2, 0, 1), 2), ((1, 0, 2), 1), ((2, 0, 2), 0), ((2, 0, 1), 0)]
    why = []
    for kind, c, (a, d) in zip(kinds, cells, froms):
        why += [g.tube(a, d, rooms.TUBES[k % 5]["key"]), g.room(c, kind)]
        k += 1
    check(f"all {len(rooms.ROOMS)} kinds of rooms and 5 kinds of tubes can be built", not any(why) and {r["kind"] for r in g.st()["rooms"]} == {r["key"] for r in rooms.ROOMS}, why)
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
    s.js("give(P.Tester, 'minecraft:stick', 1)")
    j = g.ham(first)["joy"]
    check("stroking", tap() == "pet" and g.ham(first)["joy"] > j)
    # bowls
    rid = g.st()["rooms"][0]["id"]
    s.js("give(P.Tester, 'hamster:peas', 8)")
    got = s.dbg(f"fillbowl {rid} 0")
    check("food goes into a bowl", got == [4, 7], got)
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
    check("bags of food, the mix and the sponge", [s.dbg("buy food swiss"), s.dbg("buy mix"), s.dbg("buy sponge")] == [""] * 3 and s.js("count(P.Tester, 'hamster:swiss')") >= 8)
    # every page of the menu
    g.s.dbg("tube 0 0 0 3 candy")
    broken, icons = [], set()
    for name in ("main", "hamsters", "hamster", "shop", "food", "veg", "fruit", "nut", "cheese", "rooms", "safety", "lost", "settings", "help", "tube", "room"):
        q = s.dbg(f"page {name}") or {}
        icons |= set(q.get("icons", []))
        if not q.get("rows") or q.get("bad") or not q.get("body"):
            broken.append((name, q))
    check("every page of the menu can be made", not broken, broken)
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
    # one is bonked with a hamster on his head
    s.dbg("raid robber")
    s.until(lambda: [r for r in g.robbers() if r["loot"] == "ham"], 90, .3)
    m = g.st()["money"]
    a = s.dbg("bonk 2")
    b = s.dbg("bonk 1")
    st = g.st()
    check("three bonks and he gives up, for a reward", a and b and st["raids"]["caught"] == 1 and st["money"] == m + 25, (a, b, st["raids"]))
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

    def put(key, x, y, z):
        g.at(x + .5, y, z - 2 + .5, 0, 45)
        s.js(f"give(P.Tester, 'hamster:{key}', 2)")
        s.wait(.7)
        s.js(f"(tap(P.Tester, {x}, {y - 1}, {z}), 1)")
        s.wait(.5)
        return any(b == {"key": key, "x": x, "y": y, "z": z} for b in g.st()["blocks"])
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
    seen, todo, k = {(0, 0, 0)}, [(0, 0, 0)], 0
    while todo and len(seen) < 30:
        c = todo.pop(0)
        for d, (dx, dy, dz) in ((1, (1, 0, 0)), (2, (0, 0, 1)), (3, (-1, 0, 0)), (4, (0, 1, 0)), (0, (0, 0, -1))):
            n = (c[0] + dx, c[1] + dy, c[2] + dz)
            if n in seen or len(seen) >= 30 or max(abs(n[0]), n[2]) > 2 or n[1] > 2:
                continue
            if g.tube(c, d, rooms.TUBES[k % 5]["key"]) == "" and g.room(n, kinds[k % len(kinds)]) == "":
                seen.add(n), todo.append(n)
                k += 1
    check("thirty rooms on three floors", len(g.st()["rooms"]) == 30 and max(c[1] for c in seen) >= 1, len(seen))
    for i in range(23):
        s.dbg(f"newham {rules.HAMSTERS[i % len(rules.HAMSTERS)]['key']}")
    check("24 hamsters", s.until(lambda: len(g.live()) == 24, 15, .5))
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
    check("they go all over the place (half of the rooms or so in 45 seconds)", len(every) >= 12 and sum(len(v) > 1 for v in been.values()) >= 18, (len(every), sorted(len(v) for v in been.values())))
    check(f"the game has little work with it ({ms:.1f} ms of 50 a tick, {(t1 - t0) / 45:.1f} ticks a second)", ms < 25, ms)
    h = g.live()
    check("nobody is stuck in the ground or in the sky", all(GROUND <= x["pos"][1] <= GROUND + 28 and x["valid"] for x in h), h)
    p = s.dump()["pay"]
    check(f"it earns a lot (${p['all']} every five seconds)", p["all"] > 1000, p)


def main():
    t = time.time()
    with HamsterServer(SERVER, port=PORT, flat=PART != "land") as s:
        print(f"({time.time() - t:.0f} s to start)", flush=True)
        g = Game(s)
        s.area(-60, -60, 60, 60, "test")
        {"build": build, "care": care, "robbers": robbers, "bonk": bonk, "safety": safety, "land": land, "big": big}[PART](g)
        errors = s.park_errors()
        check("no errors in the log", not errors, "\n".join(errors[:12]))
    print(f"{PART}: {'ALL GOOD' if not bad else f'{len(bad)} FAILED'} ({time.time() - t:.0f} s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
