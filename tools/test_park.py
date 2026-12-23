"""Water Park tests: the core (ParkAddon/behavior_pack/scripts: kits.js, build.js, grid.js, guests.js, rides.js,
desk.js) and the starter things (tools/park/things/starter.py). A flat world, one simulated player.
Numbers come from the tables (tools/park/core_gen.py, the things' own entries).

Usage: python tools/test_park.py [server-folder] [port] [--keep]

    1  the welcome: a new player gets the Newbie Check-In Station kit, the Baby Pool kit and the Park Guide
    2  the Baby Pool can't be built before the Check-In Station
    3  tap the ground with the Check-In kit: the station is built facing you, the park gets its first dollars,
       a helper stands behind the desk; nobody comes while there is nothing to do
    4  the Baby Pool: built where you tap, full of water; one star; too close to another thing is refused
    5  guests: they walk up (small smooth steps), pay to get in, splash in the pool (and pay), go home
    6  the shop: no money, no kit; with money a kit; the Sprinkler, Beach Chairs and the Lemonade Stand are built;
       two stars; guests buy lemonade; tapping the stand gives the player one
    7  a thing guests can't walk to is told about; open a path and they come
    8  Pack It Up: the blocks go, the ground comes back, the kit is in your bag
    9  a better Check-In Station: costs what the table says, built round the same entrance, guests pay more
   10  Mend puts a broken block back
   11  a server restart: everything is remembered, the helpers are not doubled, guests come again; no errors
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bds import ParkServer, GROUND, FLOOR  # noqa: E402
from park import core_gen as C  # noqa: E402
from park.things import starter as ST  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER = args[0] if args else "server_water"
PORT = int(args[1]) if len(args) > 1 else 19450
THING = {t["key"]: t for t in ST.THINGS}
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def things(s):
    return {t["id"]: t for t in s.dump()["state"]["things"]}


def by_key(s, key):
    return [t for t in s.dump()["state"]["things"] if t["key"] == key]


def built(s, key, seconds=30):
    return s.until(lambda: [t for t in by_key(s, key) if t["built"]], seconds)


def tap_kit(s, key, x, z, yaw, stand=None):
    """The Tester holds a kit, looks along yaw and taps the ground block (x, GROUND, z)."""
    sx, sz = stand or (x + 0.5, z - 2.5)
    s.js(f"(P.Tester.teleport({{x:{sx},y:{FLOOR},z:{sz}}}), 1)")
    s.wait(0.5)
    held = s.js(f"hold(P.Tester, 'park:kit_{key}')")
    s.js(f"look(P.Tester, {yaw})")
    s.wait(0.3)
    s.js(f"(tap(P.Tester, {x}, {GROUND}, {z}), 1)")
    s.wait(0.6)
    return held


def main():
    with ParkServer(SERVER, port=PORT) as s:
        s.area(-64, -64, 63, 63, "park")
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(5)

        # ---- 1 (a new world's land is looked over first: scripts/land.js; this one is flat already)
        s.until(lambda: s.js("count(P.Tester, 'park:kit_checkin1')"), 45)
        inv = s.js("inv(P.Tester)")
        check("1 a new player gets the Check-In Station kit", "park:kit_checkin1" in inv, inv)
        check("1 ...the Baby Pool kit", "park:kit_baby_pool" in inv)
        check("1 ...and the Park Guide", "park:guide" in inv)
        d = s.dump()
        check("1 the park has no dollars and nothing built yet", d["state"]["money"] == 0 and not d["state"]["things"], d["state"])

        # ---- 2
        tap_kit(s, "baby_pool", 0, 4, 0)
        check("2 no Baby Pool before the Check-In Station", not things(s) and s.js("count(P.Tester, 'park:kit_baby_pool')") == 1)

        # ---- 3: the Check-In Station, entrance on (0, GROUND, 4), back toward +z
        tap_kit(s, "checkin1", 0, 4, 0)
        got = built(s, "checkin1")
        check("3 the Check-In Station is built", got, by_key(s, "checkin1"))
        site = by_key(s, "checkin1")[0]
        check("3 ...with its own square (0,0,0) two to the left of the tapped block, one behind",
              (site["x"], site["y"], site["z"], site["f"]) == (-2, GROUND, 5, 0), site)
        check("3 the kit is used up", s.js("count(P.Tester, 'park:kit_checkin1')") == 0)
        check("3 the Check-In Desk faces the entrance", s.js(f"block(0, {FLOOR}, 6)") == C.DESK_ID
              and s.js(f"ow.getBlock({{x:0,y:{FLOOR},z:6}}).permutation.getState('minecraft:cardinal_direction')") == "north")
        check("3 a stripy roof over it", s.js(f"countBlocks('minecraft:white_wool', -2, {FLOOR + 2}, 5, 2, {FLOOR + 2}, 7)") == 9
              and s.js(f"countBlocks('minecraft:light_blue_wool', -2, {FLOOR + 2}, 5, 2, {FLOOR + 2}, 7)") == 6)
        d = s.dump()
        check("3 the park starts with its first dollars", d["state"]["money"] == C.PARK["START_MONEY"], d["state"]["money"])
        staff = s.until(lambda: s.js(f"ents('{C.people.STAFF_ID}')"), 10)
        check("3 a helper stands behind the desk", staff and len(staff) == 1 and abs(staff[0][1] - 0.5) < 0.1 and abs(staff[0][3] - 7.5) < 0.1, staff)
        s.wait(4)
        d = s.dump()
        check("3 nobody comes while there is nothing to do", d["guests"]["n"] == 0 and "Baby Pool" in d["guests"]["why"], d["guests"])
        check("3 no stars yet", d["park"]["stars"] == 0, d["park"])

        # ---- 4: the Baby Pool, entrance on (-8, GROUND, 4): its squares x -11..-5, z 5..11
        ans = s.dbg(f"can baby_pool -1 {GROUND} 4 0")
        check("4 too close to the Check-In Station is refused", ans and not ans["ok"] and "Too close" in ans["why"], ans)
        ans = s.dbg(f"can baby_pool {C.PARK['RADIUS'] + 6} {GROUND} 4 0")
        check("4 too far from the Check-In Station is refused", ans and not ans["ok"] and "Too far" in ans["why"], ans)
        s.cmd(f"setblock -8 {FLOOR + 1} 8 oak_planks")
        ans = s.dbg(f"can baby_pool -8 {GROUND} 4 0")
        check("4 something in the way is refused", ans and not ans["ok"] and "in the way" in ans["why"], ans)
        s.cmd(f"setblock -8 {FLOOR + 1} 8 air")
        s.cmd(f"setblock -9 {FLOOR} 9 short_grass")
        s.cmd(f"setblock -7 {GROUND} 7 air")
        tap_kit(s, "baby_pool", -8, 4, 0)
        check("4 the Baby Pool is built (over grass and a hole)", built(s, "baby_pool"), by_key(s, "baby_pool"))
        pool = by_key(s, "baby_pool")[0]
        check("4 ...where it was tapped", (pool["x"], pool["z"], pool["f"]) == (-11, 5, 0), pool)
        check("4 full of water", s.js(f"countBlocks('minecraft:water', -10, {GROUND}, 6, -6, {GROUND}, 10)") == 24)
        check("4 a rim all round, a floor under it", s.js(f"countBlocks('minecraft:smooth_quartz', -11, {GROUND}, 5, -5, {GROUND}, 11)") == 25
              and s.js(f"countBlocks('minecraft:light_blue_concrete', -11, {GROUND - 1}, 5, -5, {GROUND - 1}, 11)") == 49)
        check("4 its fountain and its sign", s.js(f"block(-8, {FLOOR}, 8)") == C.SPRINKLER_ID and s.js(f"block(-11, {FLOOR}, 5)") == C.SIGN_ID)
        d = s.dump()
        check("4 one star", d["park"]["stars"] == 1 and d["park"]["points"]["total"] == THING["baby_pool"]["fun"], d["park"])

        # ---- 5: guests
        s.dbg("fast 4")
        money0 = s.dump()["state"]["money"]
        n = s.until(lambda: s.dump()["guests"]["n"], 40)
        check("5 a guest comes", n, s.dump()["guests"])
        step = s.js(f"biggestStep('{C.people.GUEST_ID}', 4)", timeout=40)
        check("5 guests walk in small steps", step and step[1] > 20 and 0.05 < step[0] < 0.3, step)
        fee = C.CHECKIN[0]["fee"]
        d = s.until(lambda: (lambda d: d if d["state"]["money"] >= money0 + fee else None)(s.dump()), 40)
        check("5 a guest pays to get in", d, s.dump()["state"]["money"])
        d = s.until(lambda: (lambda d: d if [t for t in d["state"]["things"] if t["key"] == "baby_pool" and t.get("n")] else None)(s.dump()), 60)
        check("5 a guest goes in the Baby Pool and pays", d and [t for t in d["state"]["things"] if t["key"] == "baby_pool"][0]["cash"] >= THING["baby_pool"]["ticket"],
              s.dump()["state"]["things"])

        def in_pool():
            rows = s.dbg("where") or []
            return [r for r in rows if r[0] == "use" and -10 <= r[1] <= -5 and 6 <= r[3] <= 11 and abs(r[2] - GROUND) < 0.05
                    and r[4] in ("splash", "look")]
        got = s.until(in_pool, 40, every=0.5)
        check("5 a guest stands in the water, splashing or looking", got, got or s.dbg("where"))
        d = s.until(lambda: (lambda d: d if d["state"]["served"] else None)(s.dump()), 120, every=2)
        check("5 a guest goes home again", d, s.dump()["guests"])
        check("5 ...and how happy they were is remembered", d and d["park"]["happy"] is not None, d and d["park"])
        d = s.dump()
        check("5 never more guests than there is room for", d["guests"]["n"] <= d["park"]["most"], (d["guests"]["n"], d["park"]["most"]))
        check("5 what a guest thinks", (s.dbg("thought") or [""])[0] != "", s.dbg("thought"))

        # ---- 6: the shop
        s.cmd("scriptevent park:money -100000 Tester")
        ans = s.dbg("buy sprinkler")
        check("6 no dollars, no kit", ans and "Not enough" in ans and s.js("count(P.Tester, 'park:kit_sprinkler')") == 0, ans)
        s.cmd("scriptevent park:money 1000 Tester")
        s.wait(0.5)
        m0 = s.dump()["state"]["money"]
        ans = s.dbg("buy sprinkler")
        m1 = s.dump()["state"]["money"]
        check("6 the Sprinkler kit costs its price", ans is None and m0 - m1 in range(THING["sprinkler"]["price"] - 8, THING["sprinkler"]["price"] + 1)
              and s.js("count(P.Tester, 'park:kit_sprinkler')") == 1, (ans, m0, m1))
        check("6 the Check-In Station kit is not for sale", "does not sell" in (s.dbg("buy checkin2") or ""))
        # the Sprinkler east of the station: entrance (8, GROUND, 4) -> its squares x 7..9, z 5..7
        tap_kit(s, "sprinkler", 8, 4, 0)
        check("6 the Sprinkler is built", built(s, "sprinkler") and s.js(f"block(8, {FLOOR}, 6)") == C.SPRINKLER_ID, by_key(s, "sprinkler"))
        for key, x in (("beach_chairs", 14), ("lemonade", 20)):
            if key == "lemonade":                                            # (not sold any more, but older parks have one)
                check("6 the shop does not sell the old Lemonade Stand", "does not sell" in (s.dbg("buy lemonade") or ""))
                s.cmd("scriptevent park:kit lemonade Tester")
                s.wait(0.5)
            else:
                s.dbg(f"buy {key}")
            tap_kit(s, key, x, 4, 0)
            check(f"6 the {THING[key]['name']} is built", built(s, key), by_key(s, key))
        check("6 chairs: two stairs facing the front", s.js(f"countBlocks('minecraft:birch_stairs', 13, {FLOOR}, 5, 15, {FLOOR}, 7)") == 2)
        check("6 the lemonade stand's counter and its helper", s.js(f"block(20, {FLOOR}, 5)") == ST.LEMONADE_STAND_ID
              and len(s.until(lambda: (lambda e: e if len(e) == 2 else None)(s.js(f"ents('{C.people.STAFF_ID}')")), 10) or []) == 2)
        d = s.dump()
        want = sum(THING[k]["fun"] + THING[k]["beauty"] for k in ("baby_pool", "sprinkler", "beach_chairs", "lemonade"))
        check("6 the park's points add up; two stars", d["park"]["points"]["total"] == want and d["park"]["stars"] == 2, d["park"])
        s.dbg("fast 6")

        def sold():
            return [t for t in s.dump()["state"]["things"] if t["key"] == "lemonade" and t.get("n")]
        check("6 a guest buys lemonade", s.until(sold, 150, every=2), by_key(s, "lemonade"))

        def used(key):
            return lambda: [t for t in s.dump()["state"]["things"] if t["key"] == key and t.get("n")]
        check("6 a guest plays in the Sprinkler", s.until(used("sprinkler"), 120, every=2), by_key(s, "sprinkler"))
        check("6 a guest sits on a beach chair", s.until(used("beach_chairs"), 150, every=2), by_key(s, "beach_chairs"))
        s.js(f"(P.Tester.teleport({{x:20.5,y:{FLOOR},z:2.5}}), clearInv(P.Tester), give(P.Tester, 'minecraft:stick'))")
        s.wait(0.5)
        s.js(f"(tap(P.Tester, 20, {FLOOR}, 5, 'North'), 1)")       # (a test player's empty hand taps nothing)
        s.wait(1)
        check("6 tapping the Lemonade Stand gives you a lemonade", s.js(f"count(P.Tester, '{ST.LEMONADE_ID}')") == 1, s.js("inv(P.Tester)"))

        # ---- 7: a thing guests can't walk to
        s.dbg("fast 1")
        # a walled yard to the south-east, a Sprinkler inside it
        s.cmd(f"fill 28 {FLOOR} 28 36 {FLOOR + 1} 36 cobblestone_wall hollow")
        s.cmd(f"fill 29 {FLOOR} 29 35 {FLOOR + 1} 35 air")
        ans = s.dbg(f"place sprinkler 32 {GROUND} 31 0")
        check("7 a Sprinkler inside a walled yard", isinstance(ans, int) and built(s, "sprinkler") and len(by_key(s, "sprinkler")) == 2, ans)
        s.dbg("fast 6")
        lost = s.until(lambda: s.dump()["guests"]["lost"], 90, every=2)
        check("7 guests can't walk to it, and the desk says so", lost == [ans] and "can't walk" in (s.dbg("tip") or ""), (lost, s.dbg("tip")))
        s.cmd(f"fill 31 {FLOOR} 28 33 {FLOOR + 1} 28 air")
        got = s.until(lambda: not s.dump()["guests"]["lost"], 90, every=2)
        check("7 open the wall and they find the way", got, s.dump()["guests"])

        # ---- 8: pack it up
        yard = [t for t in by_key(s, "sprinkler") if t["id"] == ans][0]
        say = s.dbg(f"packup {yard['id']}")
        gone = s.until(lambda: not [t for t in by_key(s, "sprinkler") if t["id"] == yard["id"]], 20)
        check("8 the Sprinkler is packed up", say is None and gone, say)
        check("8 its blocks are gone and the ground is back", s.js(f"notAir(31, {FLOOR}, 32, 33, {FLOOR + 2}, 34)") == 0
              and s.js(f"countBlocks('minecraft:grass_block', 31, {GROUND}, 32, 33, {GROUND}, 34)") == 9, s.js(f"plan({GROUND}, 30, 34, 31, 35)"))
        check("8 its kit is in your bag", s.js("count(P.Tester, 'park:kit_sprinkler')") == 1, s.js("inv(P.Tester)"))

        # a Palm Tree's leaves stick out past its one square; packing it up takes them all away
        s.dbg("buy palm")
        tap_kit(s, "palm", 0, -12, 180, stand=(0.5, -9.5))
        palm = built(s, "palm")
        check("8 a Palm Tree: a trunk and leaves that stick out", palm and s.js(f"countBlocks('minecraft:jungle_log', 0, {FLOOR}, -13, 0, {FLOOR + 4}, -13)") == 5
              and s.js(f"countBlocks('minecraft:jungle_leaves', -2, {FLOOR + 4}, -15, 2, {FLOOR + 6}, -11)") == 18,
              (palm, s.js(f"countBlocks('minecraft:jungle_leaves', -2, {FLOOR + 4}, -15, 2, {FLOOR + 6}, -11)")))
        if palm:
            s.dbg(f"packup {palm[0]['id']}")
            s.until(lambda: not by_key(s, "palm"), 20)
        check("8 ...all gone when it is packed up", s.js(f"notAir(-2, {FLOOR}, -15, 2, {FLOOR + 7}, -11)") == 0)

        # ---- 9: a better Check-In Station
        s.cmd("scriptevent park:money -100000 Tester")
        check("9 no dollars, no Ticket Booth", "Not enough" in (s.dbg("upgrade") or ""))
        s.cmd(f"scriptevent park:money {C.CHECKIN[1]['price'] + 5} Tester")
        s.wait(0.5)
        m0 = s.dump()["state"]["money"]
        say = s.dbg("upgrade")
        got = s.until(lambda: [t for t in by_key(s, "checkin2") if t["built"]], 40)
        m1 = s.dump()["state"]["money"]
        check("9 the Ticket Booth costs its price", say is None and got and m0 - m1 in range(C.CHECKIN[1]["price"] - 60 * C.PAY, C.CHECKIN[1]["price"] + 1), (say, m0, m1))
        check("9 built round the same entrance: the desk two squares behind it", s.js(f"block(0, {FLOOR}, 6)") == C.DESK_ID and got and got[0]["x"] == -3, got)
        check("9 the old roof is gone, the new one is up", s.js(f"countBlocks('minecraft:light_blue_wool', -2, {FLOOR + 2}, 5, 2, {FLOOR + 2}, 7)") == 0
              and s.js(f"countBlocks('minecraft:cyan_wool', -3, {FLOOR + 3}, 5, 3, {FLOOR + 3}, 8)") == 16)
        check("9 still one Check-In Station, one helper there", len(by_key(s, "checkin2")) == 1 and not by_key(s, "checkin1")
              and len([e for e in s.js(f"ents('{C.people.STAFF_ID}')") if abs(e[1] - 0.5) < 0.1]) == 1, s.js(f"ents('{C.people.STAFF_ID}')"))
        d = s.dump()
        check("9 more guests may come at once", d["park"]["checkin"] == 1 and d["park"]["most"] == min(C.PARK["MOST"][d["park"]["stars"] - 1], C.CHECKIN[1]["most"]), d["park"])
        site = by_key(s, "checkin2")[0]
        cash0 = site.get("cash", 0)
        got = s.until(lambda: (lambda t: t if t.get("cash", 0) >= cash0 + C.CHECKIN[1]["fee"] else None)(by_key(s, "checkin2")[0]), 60)
        check("9 guests pay the new price to get in", got, by_key(s, "checkin2"))

        # ---- 10: mend
        s.cmd(f"setblock 0 {FLOOR} 6 air")
        say = s.dbg(f"mend {site['id']}")
        got = s.until(lambda: s.js(f"block(0, {FLOOR}, 6)") == C.DESK_ID, 20)
        check("10 Mend puts the desk back", say is None and got, say)

        # ---- 11: a restart
        before = s.dump()
        s.restart()
        s.cmd("gamerule domobspawning false")
        s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
        s.wait(6)
        after = s.dump()
        check("11 after a restart the dollars and the things are remembered",
              after["state"]["money"] == before["state"]["money"] and [t["key"] for t in after["state"]["things"]] == [t["key"] for t in before["state"]["things"]],
              (after["state"]["money"], before["state"]["money"]))
        s.wait(5)
        staff = s.js(f"ents('{C.people.STAFF_ID}')")
        check("11 the helpers are not doubled", len(staff) == 2, staff)
        check("11 no second set of starter kits", s.js("count(P.Tester, 'park:kit_checkin1')") == 0 and s.js("count(P.Tester, 'park:kit_baby_pool')") == 0,
              s.js("inv(P.Tester)"))
        s.dbg("fast 6")
        check("11 guests come again", s.until(lambda: s.dump()["guests"]["n"], 40), s.dump()["guests"])
        errors = s.park_errors()
        check("11 no content-log errors", not errors, errors[:6])
        if "--keep" in sys.argv:
            input("server kept running; press Enter to stop")

    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
