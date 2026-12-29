"""Trampoline Park tests with a player (tools/bounce/scripts/bounce.js, games.js). Each part builds only what it needs.

    python tools/server_slot.py tools/test_bounce.py [server-folder] [port] [--part start|play|wild|new|new2|room]

    start  the welcome kits, the Check-In Station and the Mini Trampoline from their kits, guests bounce, pay and go home, a restart
    play   a player: every bounce goes higher (how high, measured), falling never hurts, flips are counted and pay, foam, the Sticky
           Wall, a slam dunk, the bell, the Moon, the rocket, Bouncy Socks
    new    rides of 2026-12-28 with a player: lava foam, notes, popcorn, the cake's candle, the ceiling, climbing; and guests on them
    new2   the others: pinball, the cannon, the frog, the UFO's beam; and guests on them
    room   a cafeteria (its next levels, its add-ons) that has other things in the way: they are packed up first, their kits come back
    wild   dodgeballs hit guests; Big Bob launches a guest and a player into the foam; kangaroos carry guests and a player round
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bounce_bds import FLOOR, GROUND, BounceServer  # noqa: E402
from bounce_layout import C, THING, Checks, layout, spot  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PART = sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else ""
args = [a for a in sys.argv[1:] if not a.startswith("--") and a != PART]
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
check = Checks()


class Park:
    def __init__(self, s):
        self.s, self.ids, self.sites = s, {}, {}

    def put(self, key, x, z, f=0):
        got = self.s.dbg(f"place {key} {x} {GROUND} {z} {f}")
        check(f"the {THING[key]['name']} can be placed", isinstance(got, int), got)
        self.ids[key], self.sites[key] = got, (x, z, f)

    def built(self, seconds=90):
        return self.s.until(lambda: all(t["built"] for t in self.s.dump()["state"]["things"]), seconds)

    def stats(self, key):
        return self.s.dbg(f"stats {self.ids[key]}") or {}

    def go(self, key, x, y, z):
        """The Tester stands at the thing's own point; the air is still."""
        a, b = spot(THING[key], self.sites[key], x, z)
        self.s.js(f"(P.Tester.teleport({{x:{a:.2f},y:{GROUND + y},z:{b:.2f}}}), 1)")

    def poke(self, x, y, z):
        """Tap a block's front (a test player's empty hand taps nothing: it holds a stick)."""
        self.s.js("(give(P.Tester, 'minecraft:stick', 1, 8), 1)")
        self.s.js(f"(tap(P.Tester, {x}, {y}, {z}, 'North'), 1)")

    def top(self, seconds, mash="false"):
        """How high the Tester comes (blocks over the ground) in so many seconds, tick by tick."""
        return self.s.js(f"tops(P.Tester, {seconds}, {FLOOR}, {mash})", timeout=seconds * 4 + 60)


def start(s, p):
    s.until(lambda: s.js("count(P.Tester, 'bounce:kit_checkin1')"), 45)
    inv = s.js("inv(P.Tester)")
    check("start: a new player gets the Check-In Station, the Mini Trampoline and the Park Guide", {"bounce:kit_checkin1", "bounce:kit_mini_tramp", "bounce:guide"} <= set(inv), inv)

    def tap(key, x, z):
        s.js(f"(P.Tester.teleport({{x:{x + .5},y:{FLOOR},z:{z - 2.5}}}), 1)")
        s.wait(.5)
        s.js(f"hold(P.Tester, 'bounce:kit_{key}')")
        s.js("look(P.Tester, 0)")
        s.wait(.3)
        s.js(f"(tap(P.Tester, {x}, {GROUND}, {z}), 1)")
        s.wait(.6)
        return s.until(lambda: [t for t in s.dump()["state"]["things"] if t["key"] == key and t["built"]], 40)
    check("start: the Check-In Station is built where you tap", tap("checkin1", 0, 4))
    s.wait(3)
    check("start: nobody comes yet, and the park says to build a Mini Trampoline", "Mini Trampoline" in s.dump()["guests"]["why"], s.dump()["guests"]["why"])
    check("start: the Mini Trampoline is built where you tap", tap("mini_tramp", -8, 4))
    p.ids["mini_tramp"] = next(t["id"] for t in s.dump()["state"]["things"] if t["key"] == "mini_tramp")
    check("start: one star", s.dump()["park"]["stars"] == 1, s.dump()["park"])
    s.js("(P.Tester.teleport({x:8.5,y:-60,z:-6.5}), 1)")
    s.dbg("fast 5")
    done = s.until(lambda: p.stats("mini_tramp").get("done", 0) >= 3, 120)
    st = p.stats("mini_tramp")
    check("start: guests bounce on it and go on", done, st)
    check("start: they go up to about 1.7 blocks over the mat", 1.8 <= st.get("high", 0) <= 2.6, st.get("high"))
    step = s.js("biggestStep('bounce:guest', 4)", timeout=60)
    check("start: guests move smoothly", step[1] > 20 and step[0] < .75, step)
    d = s.dump()
    check("start: they pay to get in and to bounce", d["state"]["money"] > C.PARK["START_MONEY"], d["state"]["money"])
    home = s.until(lambda: s.dump()["state"]["served"] >= 1, 90)
    check("start: guests go home again", home, s.dump()["guests"])
    before = s.dump()["state"]
    errors = s.park_errors()
    s.restart()
    after = s.until(lambda: s.dbg("dump"), 60)["state"]
    check("start: a restart keeps the park", [t["key"] for t in after["things"]] == [t["key"] for t in before["things"]] and after["money"] >= before["money"] * .9, (before["money"], after["money"]))
    s.js(f"spawn('Tester', 8.5, {FLOOR}, -6.5)")                # (a park rests while no player is there)
    s.dbg("fast 5")
    check("start: ...and guests come again", s.until(lambda: s.dump()["guests"]["n"], 60))
    return errors


def play(s, p):
    p.put("checkin1", 0, 0)
    for key, x, z in (("mini_tramp", 14, 0), ("big_tramp", 24, 0), ("foam_pit", 36, 0), ("tumble_track", 47, 0), ("slam_dunk", -14, 0), ("sticky_wall", -28, 0), ("wall_run", -42, 0), ("moon_bounce", 0, -34),
                      ("rocket_bounce", 16, -34), ("sock_shop", 28, -34), ("bounce_tower", 40, -34)):
        p.put(key, x, z)
    check("play: all is built", p.built(200), [t["key"] for t in s.dump()["state"]["things"] if not t["built"]])
    s.dbg("open off")
    health = lambda: s.js("P.Tester.getComponent('minecraft:health').currentValue")
    full = health()

    # every bounce higher
    p.go("mini_tramp", 2.5, 2.2, 2.5)
    peaks = p.top(9)
    ups = [round(h - .5, 2) for h in peaks]
    # (the first top may be the drop onto the mat; then 1.2, 1.7, 2.2, 2.7, 3, 3...)
    check("play: the Mini Trampoline throws you up, higher every time", len(ups) >= 5 and min(ups[:3]) < 1.4 and ups[-1] > 2.8 and all(b >= a - .05 for a, b in zip(ups[1:], ups[2:])), ups)
    check("play: ...but never over its most", max(ups) < 3.3, ups)
    p.go("mini_tramp", 2.5, 2.2, 2.5)
    s.wait(.5)
    peaks = p.top(9, "true")
    check("play: ...also for somebody who keeps the jump button down", max(peaks) > 3.2 and peaks[-1] > 3.2, peaks)
    p.go("big_tramp", 3.5, 1.6, 3.5)
    peaks = p.top(12)
    check("play: the Big Trampoline goes up to about five blocks", 4.5 < max(peaks) < 5.5, peaks)
    check("play: falling back does not hurt", health() == full, health())

    # flips
    money = s.dump()["state"]["money"]
    p.go("big_tramp", 3.5, 1.6, 3.5)
    s.wait(6)
    b0 = p.stats("big_tramp").get("tricks", 0)
    s.js("flipIn(P.Tester, 2)", timeout=60)
    s.wait(4)
    st = p.stats("big_tramp")
    check("play: two flips in one jump both count when you land", st.get("tricks", 0) - b0 == 2, st)
    check("play: ...and are the park record", (s.dump()["bounce"]["flips"] or {}).get("n") == 2, s.dump()["bounce"])
    check("play: nobody watches, nobody pays", s.dump()["state"]["money"] == money, (money, s.dump()["state"]["money"]))
    s.js("(P.Tester.isSneaking = true, 1)")
    s.wait(4)
    y = s.js("P.Tester.location.y")
    check("play: sneak and you stop bouncing", abs(y - FLOOR) < .1, y)
    s.js("(P.Tester.isSneaking = false, 1)")

    # foam, from high up
    p.go("foam_pit", 3.5, 14, 9)
    s.wait(3)
    check("play: a fall into the foam is soft", health() == full and p.stats("foam_pit").get("poofs", 0) >= 1, (health(), p.stats("foam_pit")))
    # a hoop: bounce under it
    p.go("slam_dunk", 2.5, 1.6, 5.7)
    s.wait(10)
    check("play: you can slam dunk", p.stats("slam_dunk").get("mydunks", 0) >= 1, p.stats("slam_dunk"))
    # the wall that holds you
    p.go("sticky_wall", 4.5, 4.4, 6.65)
    s.wait(1.5)
    y0 = s.js("P.Tester.location.y")
    check("play: you stick to the Sticky Wall", p.stats("sticky_wall").get("stuck", 0) == 1 and y0 > FLOOR + 1.5, (y0 - FLOOR, p.stats("sticky_wall")))
    s.wait(12)
    check("play: ...and come off again, unhurt; no seat is left", not s.dump()["bounce"]["me"]["stuck"] and health() == full and not s.js("ents('bounce:seat')"), (s.js("P.Tester.location.y") - FLOOR, health()))
    # the bells
    p.go("wall_run", 4.5, 6.2, 7.6)
    s.wait(1)
    check("play: the bell on the Wall Runner rings", p.stats("wall_run").get("bells", 0) >= 1, p.stats("wall_run"))
    p.go("bounce_tower", 3, 1.6, 3)
    peaks = p.top(9)
    check("play: the Bounce Tower throws you high enough for the next floor", min(peaks[2:]) > 4.8, peaks)
    p.go("bounce_tower", 8, 21.2, 3)
    s.wait(5)
    check("play: ...and its bell rings at the top", p.stats("bounce_tower").get("bells", 0) >= 1, p.stats("bounce_tower"))
    # the Moon: slow
    p.go("moon_bounce", 6.5, 1.6, 6.5)
    s.wait(5)
    slow = s.js("fallSpeed(P.Tester, 5)", timeout=60)
    check("play: on the Moon you come down slowly", 0 < slow < .35, slow)
    # the rocket
    p.go("rocket_bounce", 4.5, 1.2, 4.5)
    peaks = p.top(10)
    check("play: the Rocket Bounce throws you 26 blocks up", 23 < max(peaks) < 29, peaks)
    s.wait(2)
    check("play: ...and you land unhurt", health() == full, health())
    # the socks
    x, z = spot(THING["sock_shop"], p.sites["sock_shop"], 3.5, -1.5)
    s.js(f"(P.Tester.teleport({{x:{x},y:{FLOOR},z:{z}}}), 1)")
    s.wait(.5)
    bx, bz = (int(v // 1) for v in spot(THING["sock_shop"], p.sites["sock_shop"], 3.5, 1.5))
    p.poke(bx, FLOOR, bz)
    s.wait(1)
    got = s.js("count(P.Tester, 'bounce:bouncy_socks')")
    check("play: the Sock Shop gives you Bouncy Socks", got == 1, got)
    s.js("wear(P.Tester, 'bounce:bouncy_socks')")
    s.wait(2)
    check("play: they make you jump higher", s.js("P.Tester.getEffect('jump_boost')?.amplifier") == 1 and s.dump()["bounce"]["me"]["socks"])
    s.js(f"(P.Tester.teleport({{x:{x},y:{FLOOR + 14},z:{z - 6}}}), 1)")
    s.wait(4)
    check("play: ...and no fall hurts you", health() == full, health())
    s.js("wear(P.Tester)")
    s.wait(12)
    s.js(f"(P.Tester.teleport({{x:{x},y:{FLOOR + 14},z:{z - 8}}}), 1)")
    s.wait(4)
    check("play: without them, far from a trampoline, falling hurts as always", health() < full, health())
    return s.park_errors()


def wild(s, p):
    p.put("checkin1", 0, 0)
    p.put("mini_tramp", 12, 0), p.put("dodgeball", -14, 0), p.put("big_blob", 28, 0), p.put("roo_ride", -34, 0)
    s.cmd("scriptevent bounce:money 500")
    check("wild: all is built", p.built(150))
    s.js(f"(P.Tester.teleport({{x:0.5,y:{FLOOR},z:-8.5}}), 1)")
    s.dbg("fast 8")
    # dodgeball
    ok = s.until(lambda: p.stats("dodgeball").get("hits", 0) >= 2, 120)
    check("wild: guests throw balls and hit each other", ok, p.stats("dodgeball"))
    ok = s.until(lambda: p.stats("dodgeball").get("done", 0) >= 1, 90)
    check("wild: ...and stop after a while", ok, p.stats("dodgeball"))
    x, z = spot(THING["dodgeball"], p.sites["dodgeball"], 2.5, .5)
    s.js(f"(P.Tester.teleport({{x:{x},y:{FLOOR},z:{z - 2}}}), 1)")
    s.wait(.5)
    p.poke(int(x // 1), FLOOR, int(z // 1))
    s.wait(1)
    n = s.js("count(P.Tester, 'bounce:dodgeball')")
    check("wild: the ball rack gives you eight dodgeballs", n == 8, n)
    hit = s.until(lambda: s.js("aim(P.Tester, 'bounce:guest')") and s.dbg("throw") and s.wait(.8) is None and s.dbg("bonks"), 25, every=.2)
    check("wild: a ball you throw bonks a guest", hit, (hit, s.js("count(P.Tester, 'bounce:dodgeball')")))
    # Big Bob
    ok = s.until(lambda: p.stats("big_blob").get("done", 0) >= 1, 120)
    st = p.stats("big_blob")
    check("wild: Big Bob launches guests into the foam and they walk home", ok, st)
    check("wild: they fly high", st.get("high", 0) > 7, st.get("high"))
    s.dbg("open off")
    s.until(lambda: p.stats("big_blob").get("riders") == 0, 60)
    p.go("big_blob", 4.5, 3.2, 11.5)
    peaks = p.top(9)
    q = s.js("v3(P.Tester.location)")
    fx, fz = spot(THING["big_blob"], p.sites["big_blob"], 4.5, 18.5)
    check("wild: he launches a player too", p.stats("big_blob").get("myflights", 0) >= 1 and max(peaks) > 7, (peaks, p.stats("big_blob")))
    check("wild: ...right into the foam", abs(q[0] - fx) < 3.6 and abs(q[2] - fz) < 4.6 and p.stats("big_blob").get("poofs", 0) >= 1, (q, (fx, fz)))
    bob = s.js("ents('bounce:staff').filter(e => e[2] > -54).length")
    check("wild: there is one Bob, and he is back on his tower", bob == 1, s.js("ents('bounce:staff')"))
    # kangaroos
    s.dbg("open on")
    roos = s.js("ents('bounce:kangaroo')")
    check("wild: four kangaroos", len(roos) == 4, roos)
    ok = s.until(lambda: p.stats("roo_ride").get("done", 0) >= 1, 150)
    check("wild: they carry guests round and round, and let them off", ok, p.stats("roo_ride"))
    s.dbg("open off")
    s.until(lambda: s.dump()["guests"]["n"] == 0, 120)
    r0 = p.stats("roo_ride").get("rounds", 0)
    e = s.js("ents('bounce:kangaroo')[0]")
    where = lambda: next(k for k in s.js("ents('bounce:kangaroo')") if k[0] == e[0])
    s.js(f"(P.Tester.teleport({{x:{e[1]},y:{e[2]},z:{e[3]}}}), 1)")
    s.js(f"E('{e[0]}').getComponent('minecraft:rideable').addRider(P.Tester)")
    s.wait(8)
    e2 = where()
    check("wild: a player rides a kangaroo", abs(e2[1] - e[1]) + abs(e2[3] - e[3]) > 1, (e, e2))
    ok = s.until(lambda: p.stats("roo_ride").get("rounds", 0) > r0, 60)
    s.wait(1)
    e3 = where()
    check("wild: ...and it stops where it started", ok and abs(e3[1] - e[1]) + abs(e3[3] - e[3]) < 1.2, (e, e3))
    check("wild: no balls are left behind", s.until(lambda: not s.js("ents('bounce:ball')"), 20), s.js("ents('bounce:ball')"))
    return s.park_errors()


NEW = ["lava_pit", "rainbow_piano", "popcorn_popper", "birthday_cake", "boing_box", "boing_rock"]
NEW2 = ["human_pinball", "circus_cannon", "hungry_frog", "ufo_beam"]


def set_up(s, p, keys):
    for key, site in layout(keys).items():
        p.put(key, *site)
    check("new: all is built", p.built(200), [t["key"] for t in s.dump()["state"]["things"] if not t["built"]])
    s.dbg("open off")

    def near(key, x, z, far):
        q, (a, b) = s.js("v3(P.Tester.location)"), spot(THING[key], p.sites[key], x, z)
        return abs(q[0] - a) < far and abs(q[2] - b) < far, (q, (a, b))
    health = lambda: s.js("P.Tester.getComponent('minecraft:health').currentValue")
    return near, health, health()


def guests_on(s, p, keys):
    s.dbg("open on"), s.dbg("fast 8")
    idle = lambda: [k for k in keys if not p.stats(k).get("done")]
    s.until(lambda: not idle(), 240, every=3)
    check("new: guests finish a turn on every new ride", not idle(), idle())


def new(s, p):
    near, health, full = set_up(s, p, NEW)
    p.go("lava_pit", 5.5, 1.3, 2.6)
    ok = s.until(lambda: p.stats("lava_pit").get("poofs", 0) >= 1, 25)
    check("new: the trampoline throws you into the lava foam", ok and near("lava_pit", 5.5, 9.5, 4.2)[0], (p.stats("lava_pit"), near("lava_pit", 5.5, 9.5, 4.2)))
    p.go("rainbow_piano", 6, 1.3, 4)
    s.wait(5)
    check("new: the piano plays when you bounce", p.stats("rainbow_piano").get("mynotes", 0) >= 3, p.stats("rainbow_piano"))
    p.go("popcorn_popper", 4.5, 1.3, 4.5)
    peaks = p.top(9)
    check("new: the Popcorn Popper throws you up about five blocks", 4.5 < max(peaks) < 5.8, peaks)
    p.go("birthday_cake", 7.5, 1.3, 1.6)
    peaks = p.top(7)
    check("new: the cake throws you high enough for its first layer", min(peaks[1:]) > 2.4, peaks)
    p.go("birthday_cake", 7.5, 3.3, 3.8)
    peaks = p.top(7)
    check("new: ...and for the second", min(peaks[1:]) > 5.4, peaks)
    p.go("birthday_cake", 7.5, 6.3, 5.4)
    peaks = p.top(7)
    check("new: ...and for the third", min(peaks[1:]) > 8.4, peaks)
    p.go("birthday_cake", 7.5, 9.3, 6.5)
    s.wait(2)
    check("new: at the top you blow out the candle", p.stats("birthday_cake").get("bells", 0) >= 1, p.stats("birthday_cake"))
    p.go("boing_box", 4.5, 1.3, 4.5)
    peaks = p.top(12)
    st = p.stats("boing_box")
    check("new: in the Boing Box the ceiling throws you down again", st.get("roofs", 0) >= 4 and max(peaks) < 3.5 and st.get("bounces", 0) >= 5, (st, peaks))
    check("new: nothing hurt so far", health() == full, health())
    # the climbing wall
    p.go("boing_rock", 7.5, 1.3, 3)
    peaks = p.top(10)
    check("new: under Boing Rock you bounce high enough for the springy ledge", max(peaks) > 6.2, peaks)
    p.go("boing_rock", 7.5, 9, 7.6)
    s.js("(P.Tester.clearVelocity(), 1)")
    slow = s.js("fallSpeed(P.Tester, 1.5)", timeout=60)
    check("new: standing still on the wall you slide down slowly", 0 < slow < .3, slow)
    p.go("boing_rock", 7.5, 3, 7.6)
    s.dbg("climb 7")
    peak = s.js("each(130, () => (P.Tester.location.y > %s ? P.Tester.location.y : undefined))" % (FLOOR + 11.9), timeout=60)
    check("new: walking against the wall you climb to the top", peak and p.stats("boing_rock").get("grips", 0) >= 4, (peak, s.js("P.Tester.location.y") - FLOOR, p.stats("boing_rock")))
    s.dbg("climb 0")
    p.go("boing_rock", 8.6, 13.1, 9.6)
    s.wait(1.5)
    check("new: the bell on top rings", p.stats("boing_rock").get("bells", 0) >= 1, p.stats("boing_rock"))
    p.go("boing_rock", 6.5, 13.2, 3.5)
    peaks = p.top(8)
    check("new: jump off, and the trampoline throws you nearly all the way back", 8 < max(peaks[1:]) < 13, peaks)
    check("new: ...unhurt", health() == full, health())
    guests_on(s, p, NEW)
    check("new: they play tunes", p.stats("rainbow_piano").get("notes", 0) >= 10, p.stats("rainbow_piano"))
    return s.park_errors()


def new2(s, p):
    near, health, full = set_up(s, p, NEW2)
    p.go("human_pinball", 3.5, 1.2, 5.7)
    s.wait(1.2)
    st, me = p.stats("human_pinball"), s.dump()["bounce"]["me"]
    check("new: a bumper throws you away and you score", st.get("bumps", 0) >= 1 and me["score"] >= 100, (st, me))
    for x, z in ((9.5, 5.7), (6.5, 14.6), (3.5, 5.7)):
        p.go("human_pinball", x, 1.2, z)
        s.wait(1.2)
    p.go("human_pinball", 6.5, 1, -4)
    ok = s.until(lambda: s.dump()["bounce"]["pinball"], 25)
    check("new: the score counts when the game is over", ok and ok["n"] >= 300, ok)
    # shot through the air
    p.go("circus_cannon", 5.5, 5.1, 8.5)
    peaks = p.top(8)
    st = p.stats("circus_cannon")
    check("new: the cannon shoots you high through the ring", st.get("shots", 0) == 1 and max(peaks) > 8.5, (st, peaks))
    check("new: ...onto the bullseye, and you bounce there", st.get("landed", 0) == 1 and near("circus_cannon", 5.5, 24.5, 5)[0], near("circus_cannon", 5.5, 24.5, 5))
    p.go("hungry_frog", 5.5, 1.3, 11.8)
    ok = s.until(lambda: p.stats("hungry_frog").get("shots", 0) >= 1, 30)
    check("new: the frog's tongue throws you into his mouth", ok, (p.stats("hungry_frog"), near("hungry_frog", 5.5, 16, 3)))
    if not ok:
        p.go("hungry_frog", 5.5, 4.2, 16.5)
    s.wait(5)
    check("new: ...and he burps you out onto the lily pad", p.stats("hungry_frog").get("landed", 0) >= 1 and near("hungry_frog", 5.5, 4.5, 5)[0], (p.stats("hungry_frog"), near("hungry_frog", 5.5, 4.5, 5)))
    # the beam
    p.go("ufo_beam", 7.5, 1.3, 4.5)
    ok = s.until(lambda: s.js("P.Tester.location.y") > FLOOR + 11.6, 15, every=.3)
    check("new: the UFO's beam lifts you up into it", ok, (s.js("P.Tester.location.y") - FLOOR, p.stats("ufo_beam")))
    p.go("ufo_beam", 7.5, 13, 10.5)
    peaks = p.top(7)
    check("new: the hatch drops you onto the trampoline", max(peaks[1:]) > 7, peaks)
    check("new: nothing of all this hurts", health() == full, health())
    check("new: no seats are left behind", not s.js("ents('bounce:seat')"), s.js("ents('bounce:seat')"))
    guests_on(s, p, NEW2)
    return s.park_errors()


def room(s, p):
    p.put("checkin1", 32, 0)
    p.put("cafeteria1", 0, -21)                                         # 7 x 7; the next levels are 11 x 9 and 15 x 13
    p.put("mini_tramp", 8, -21), p.put("lamp", -6, -17), p.put("flowers", 0, -13), p.put("bench", 24, -21)
    check("room: all is built", p.built())
    s.dbg("open off")
    ids, cafe = p.ids, p.ids["cafeteria1"]
    things = lambda: {t["id"]: t for t in s.dump()["state"]["things"]}
    kit = lambda key: s.js(f"count(P.Tester, 'bounce:kit_{key}')")
    money = lambda: s.dump()["state"]["money"]
    done = lambda key: s.until(lambda: things()[cafe]["key"] == key and things()[cafe]["built"], 60)
    want = {ids["mini_tramp"], ids["lamp"], ids["flowers"]}
    got = s.dbg(f"room {cafe}")
    check("room: the page knows what is in the way", got["ok"] and set(got["clear"]) == want, got)
    text = " ".join(got["facts"])
    check("room: ...and says so", all(THING[k]["name"] in text for k in ("mini_tramp", "lamp", "flowers")) and "Bench" not in text and got["button"] == "Pack up and build!", got)
    s.cmd("scriptevent bounce:money 5000")
    say, m = s.dbg(f"upgrade {cafe}"), money()
    s.wait(2)
    check("room: nothing is packed up without a yes", isinstance(say, str) and "Too close" in say and len(things()) == 6 and money() == m, say)
    s.cmd("scriptevent bounce:money -100000")
    say = s.dbg(f"upgrade {cafe} clear")
    s.wait(2)
    check("room: nor without enough dollars", isinstance(say, str) and "Not enough" in say and len(things()) == 6, say)
    s.cmd("scriptevent bounce:money 9000")
    say = s.dbg(f"upgrade {cafe} clear")
    check("room: with a yes the Big Cafeteria is built", say is None and done("cafeteria2"), (say, things()))
    check("room: what was in the way is gone, the rest is still there", set(things()) == {ids["checkin1"], cafe, ids["bench"]}, things())
    kits = {k: kit(k) for k in ("mini_tramp", "lamp", "flowers", "bench")}
    check("room: ...and its kits are in your bag", kits == {"mini_tramp": 1, "lamp": 1, "flowers": 1, "bench": 0}, kits)
    check("room: the price is paid once", money() == 9000 - THING["cafeteria1"]["up"]["price"], money())
    # a pit (it digs), a castle (its sign sticks out), and somebody's own block
    p.put("foam_pit", 0, -11), p.put("bouncy_castle", 11, -21)
    check("room: a pit and a castle are built next to it", p.built(60))
    s.cmd(f"setblock -7 {FLOOR + 1} -15 minecraft:diamond_block")
    say = s.dbg(f"upgrade {cafe} clear")
    s.wait(2)
    check("room: a block you put there yourself is never taken away, and then nothing is packed up", isinstance(say, str) and "diamond" in say and len(things()) == 5 and not kit("foam_pit"), (say, len(things())))
    s.cmd(f"setblock -7 {FLOOR + 1} -15 air")
    say = s.dbg(f"upgrade {cafe} clear")
    check("room: the Food Court goes where the pit and the castle were", say is None and done("cafeteria3") and kit("foam_pit") == 1 and kit("bouncy_castle") == 1, (say, s.dbg(f"room {cafe}") if not say else ""))
    c3 = THING["cafeteria3"]
    ox, oz = -(c3["size"][0] // 2), -20
    bad = []
    for spec, x0, y0, z0, x1, y1, z1 in [b for b in c3["_blocks"] if b[2] == 0 and isinstance(b[0], str)][:12]:
        n = s.js(f"countBlocks('{spec}',{ox + x0},{GROUND},{oz + z0},{ox + x1},{GROUND},{oz + z1})")
        if not n:
            bad.append((spec, x0, z0))
    foam = s.js(f"[0,1,2,3].reduce((n,i)=>n+countBlocks('bounce:foam_'+i,-8,{GROUND - 2},-21,8,{FLOOR + 2},8),0)")
    check("room: its floor is whole and no foam is left", not bad and foam == 0, (bad, foam))
    # an add-on: one thing on one side, two on the other
    p.put("lamp", -9, -17), p.put("bouncy_castle", 13, -21), p.put("flowers", 10, -9)
    check("room: more things beside it", p.built(60))
    s.cmd("scriptevent bounce:money 9000")
    keep, m = {p.ids["bouncy_castle"], p.ids["flowers"]}, money()
    say = s.dbg(f"addon {cafe} hot_dogs any")
    s.wait(1)
    check("room: an add-on without room is refused", isinstance(say, str) and "Lamp Post" in say and money() == m, say)
    say = s.dbg(f"addon {cafe} hot_dogs any clear")
    ok = s.until(lambda: things()[cafe].get("adds") and things()[cafe]["built"], 60)
    check("room: with a yes it goes where the least is in the way", say is None and ok and things()[cafe]["adds"] == [["hot_dogs", "l"]] and p.ids["lamp"] not in things() and keep <= set(things()), (say, things()[cafe]))
    n = s.js(f"countBlocks('bounce:snack_counter',-14,{FLOOR},-21,14,{FLOOR},-6)")
    check("room: ...with its counter", n == 1, n)
    treats = s.js("['hot_dog','lemonade','ice_cream','popcorn','cotton_candy','smoothie','donut'].map(i => new mc.ItemStack('bounce:' + i, 1).typeId).length")
    check("room: every add-on's treat exists", treats == 7, treats)
    p.put("cafeteria1", 0, 14, 2)
    p.built(60)
    got = s.dbg(f"room {p.ids['cafeteria1']}")
    check("room: a free place needs no packing up", got["ok"] and not got["clear"] and got["button"] == "Buy it!" and not got["facts"], got)
    s.dbg("open on"), s.dbg("fast 5")
    check("room: guests still find everything", s.until(lambda: s.dump()["guests"]["n"] >= 2, 60) and not s.dump()["guests"]["lost"], s.dump()["guests"])
    return s.park_errors()


def main():
    for name, fn in (("start", start), ("play", play), ("wild", wild), ("new", new), ("new2", new2), ("room", room)):
        if PART and name != PART:
            continue
        with BounceServer(SERVER, port=PORT, deep=False) as s:
            s.area(*((-80, -80, 79, 79) if name in ("new", "new2") else (-64, -48, 63, 47)), "park")
            s.js(f"spawn('Tester', 0.5, {FLOOR}, -4.5)")
            s.wait(4)
            if name != "start":                                 # (tapping with a kit in the hand builds, nothing else)
                s.until(lambda: s.js("count(P.Tester, 'bounce:kit_checkin1')"), 45)
                s.js("clearInv(P.Tester)")
            errors = fn(s, Park(s))
            check(f"{name}: no content-log errors", not errors, errors[:6])
    return check.report()


if __name__ == "__main__":
    sys.exit(main())
