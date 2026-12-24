"""Trampoline Park tests with a player (tools/bounce/scripts/bounce.js, games.js). Each part builds only what it needs.

    python tools/server_slot.py tools/test_bounce.py [server-folder] [port] [--part start|play|wild]

    start  the welcome kits, the Check-In Station and the Mini Trampoline from their kits, guests bounce, pay and go home, a restart
    play   a player: every bounce goes higher (how high, measured), falling never hurts, flips are counted and pay, foam, the Sticky
           Wall, a slam dunk, the bell, the Moon, the rocket, Bouncy Socks
    wild   dodgeballs hit guests; Big Bob launches a guest and a player into the foam; kangaroos carry guests and a player round
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bounce_bds import FLOOR, GROUND, BounceServer  # noqa: E402
from bounce_layout import C, THING, Checks, spot  # noqa: E402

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


def main():
    for name, fn in (("start", start), ("play", play), ("wild", wild)):
        if PART and name != PART:
            continue
        with BounceServer(SERVER, port=PORT, deep=False) as s:
            s.area(-64, -48, 63, 47, "park")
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
