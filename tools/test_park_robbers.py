"""Water Park tests: robbers, sneaks and the defenses' RULES (scripts/security.js), and guests walking in through
the Main Gate (guests.js). The defenses' own blocks and mobs are tested in tools/test_park_security.py.
Numbers come from tools/park/core_gen.py SAFE and the things' own entries.

    python tools/test_park_robbers.py [server-folder] [port] [part ...]
(builds its own copy first: python tools/make_park.py --things starter,security --addon _work/park_robbers)

    1  a one-star park is left in peace; with two stars and dollars in the desk a raid is on its way
    2  a robber walks in from far off, takes HALF the dollars at the desk and runs; caught by a player: all back
       plus the reward
    3  robbers who are not caught get away with half (three robbers in one raid: still half)
    4  the Guard Dog, the Security Guard and the Watch Tower each catch a robber who comes near, and go back
       to their post
    5  sneaks: caught by a tap before they do anything; the stink bomb; the axe breaks a ride until it is mended;
       the sword takes half and can be caught
    6  the X-ray Machine catches a sneak at the Check-In Station; a park has only one
    7  the Main Gate: guests walk in and out through it; only one; a better gate brings more guests
    9  the special kinds: Fast Legs is quicker than a guest, the Stealer takes three quarters (and comes on top of a
       plain robber's half), the Sneaky Robber is unseen five seconds of every seven, the gang is eight, two of each
    0  the Taser and Thunder Legs: what it needs and costs, he comes a few seconds after it is bought, exactly twice as fast
       as Fast Legs, zapped from afar with the item; a miss catches nobody; ten in the gang; kept after a restart
    m  the Muscle Robber takes everything, and is slow; the Robber King takes everything as fast as Thunder Legs, with his crown on; what is caught comes back
    8  a restart: robbers gone, guards at their posts, the counts kept; no content-log errors
"""
import math
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import park_bds  # noqa: E402
from park_bds import ParkServer  # noqa: E402
from park import core_gen as C  # noqa: E402
from park import people  # noqa: E402
from park.plan import check as plan_check  # noqa: E402
from park.things import starter, security  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SERVER = args[0] if args else "server_water"
ADDON = ROOT / "_work" / f"park_robbers_{SERVER}"         # (a copy for each server: two halves can run at the same time)
PORT = int(args[1]) if len(args) > 1 else 19450
PARTS = set(args[2:]) or set("0123456789m")
GROUND = park_bds.GROUND
FLOOR = GROUND + 1
THING = {t["key"]: plan_check(t) for mod in (starter, security) for t in mod.THINGS}
S = C.SAFE
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def turn(dx, dz, f):
    return [(dx, dz), (-dz, dx), (-dx, -dz), (dz, -dx)][f & 3]


def main():
    subprocess.run([sys.executable, str(ROOT / "tools" / "make_park.py"), "--things", "starter,security", "--addon", str(ADDON)], check=True)
    with ParkServer(SERVER, port=PORT, addon=ADDON, robbers=True) as s:
        s.area(-64, -64, 63, 63, "park")
        s.js(f"spawn('Tester', 3.5, {FLOOR}, -1.5)")
        s.wait(5)

        def dump():
            return s.dump()

        def safe():
            return dump()["safe"]

        def money():
            return dump()["state"]["money"]

        def set_money(n):
            s.cmd(f"scriptevent park:money {n - money()}")
            s.wait(0.3)

        def place(key, x, z, f=0):
            got = s.dbg(f"place {key} {x} {GROUND} {z} {f}")
            if not isinstance(got, int):
                check(f"the {THING[key]['name']} can be placed", False, got)
                return None
            s.until(lambda: all(t["built"] for t in dump()["state"]["things"]), 90, every=1)
            return got

        def packup(i):
            s.dbg(f"packup {i}")
            s.until(lambda: not [t for t in dump()["state"]["things"] if t["id"] == i], 60, every=1)
            s.wait(1)

        def robbers():
            return safe()["robbers"]

        def no_robbers(seconds=90):
            return s.until(lambda: not robbers(), seconds, every=1)

        place("checkin1", 0, 0)
        pool = place("baby_pool", 12, 0)                           # x 9..15, z 1..7
        s.wait(3)

        # ------------------------------------------------------------ 1 peace, then a raid on its way
        if "1" in PARTS:
            set_money(1000)
            s.wait(4)
            d = dump()
            check("1 a one-star park is left in peace", d["park"]["stars"] == 1 and d["safe"]["nextRaid"] == -1 and not d["safe"]["robbers"], d["safe"])
        sprinkler = place("sprinkler", 20, 0)
        chairs = place("beach_chairs", 26, 0)
        if "1" in PARTS:
            set_money(1000)
            got = s.until(lambda: (lambda d: d if d["safe"]["nextRaid"] > 0 else None)(dump()), 20)
            check("1 with two stars and dollars in the desk a raid is on its way", got and got["park"]["stars"] >= 2
                  and got["safe"]["nextRaid"] <= S["ROB_FIRST"] * 20, got and (got["park"]["stars"], got["safe"]["nextRaid"]))
        s.dbg("raid off")
        s.dbg("open off")                                          # no guests in the way of the money sums
        s.until(lambda: dump()["guests"]["n"] == 0, 120, every=2)

        # ------------------------------------------------------------ 2 a robber takes half; caught: all back
        if "2" in PARTS:
            set_money(1000)
            n = s.dbg("raid 1")
            rows = robbers()
            check("2 a robber turns up", n == 1 and len(rows) == 1 and rows[0][0] == "in", (n, rows))
            ents = s.js(f"ents('{people.ROBBER_ID}')")
            look = s.js(f"ow.getEntities({{type:'{people.ROBBER_ID}'}})[0].getProperty('park:look')")
            check("2 ...one mob, dressed as a robber", len(ents) == 1 and look in people.ROBBERS, (ents, look))
            far0 = math.hypot(rows[0][1] - 0.5, rows[0][3] - 0.5)
            check("2 ...far from the Check-In Desk", far0 >= 10, far0)
            s.wait(4)
            rows = robbers()
            far1 = math.hypot(rows[0][1] - 0.5, rows[0][3] - 0.5) if rows else -1
            speed = (far0 - far1) / 4
            check("2 ...and sneaks toward it, slower than a guest walks", rows and 0.5 < speed < C.PARK["WALK"], (far0, far1, speed))
            got = s.until(lambda: (lambda r: r if r and r[0][0] == "run" and r[0][4] else None)(robbers()), 90, every=0.5)
            check("2 at the desk he takes half the dollars and runs", got and got[0][4] == 500 and money() == 500, (got, money()))
            ok = s.dbg("catch 0")
            s.wait(0.5)
            d = dump()
            check("2 caught by a player: the dollars come back, with a reward", ok and d["state"]["money"] == 1000 + S["REWARD"]
                  and d["safe"]["caught"] == 1, (ok, d["state"]["money"], d["safe"]))
            check("2 ...and the robber is taken away", no_robbers(20) and not s.js(f"ents('{people.ROBBER_ID}')"))

        # ------------------------------------------------------------ 3 he gets away
        if "3" in PARTS:
            set_money(800)
            before = safe()
            n = s.dbg("raid 3")
            gone = no_robbers(150)
            d = dump()
            check("3 three robbers nobody catches get away with half the dollars between them (not more)", n == 3 and gone
                  and d["state"]["money"] == 400 and d["safe"]["robbed"] == before["robbed"] + 1
                  and d["safe"]["lost"] == before["lost"] + 400, (n, d["state"]["money"], d["safe"]))

        # ------------------------------------------------------------ 4 the defenses
        if "4" in PARTS:
            for key in ("guard_dog", "guard_post", "watch_tower"):
                t = THING[key]
                name = t["name"]
                i = place(key, -6, -2)                             # its guard is within reach of the desk's square
                if i is None:
                    continue
                s.wait(4)
                mob = t["mobs"][t["GUARD"]["mob"]]
                home = None
                th = [x for x in dump()["state"]["things"] if x["id"] == i][0]
                dx, dz = turn(mob["at"][0] - 0.5, mob["at"][2] - 0.5, th["f"])
                home = (th["x"] + 0.5 + dx, th["y"] + mob["at"][1], th["z"] + 0.5 + dz)
                away = lambda e: math.hypot(e[1] - home[0], e[3] - home[2])
                eid = min(s.js(f"ents('{mob['id']}')"), key=away)[0]       # (the Check-In Station has a helper of its own)

                def guard():
                    return next((e for e in s.js(f"ents('{mob['id']}')") if e[0] == eid), None)
                set_money(1000)
                before = safe()
                s.dbg("raid 1")
                seen = set()
                moved = 0.0
                end = time.time() + 120
                while time.time() < end:
                    d = safe()
                    for g in d["guards"]:
                        if g[0] == i:
                            seen.add(g[1])
                    e = guard()
                    if e:
                        moved = max(moved, away(e))
                    if not d["robbers"] and "chase" in seen and seen & {"rest", "back"}:
                        break
                    time.sleep(0.4)
                d = dump()
                check(f"4 the {name} catches the robber before any dollar is lost", (d["safe"]["caught"] + d["safe"].get("chased", 0)   # (chased off with empty hands is as good)
                      == before["caught"] + before.get("chased", 0) + 1)
                      and d["state"]["money"] == 1000 and d["safe"]["robbed"] == before["robbed"], (d["state"]["money"], d["safe"], seen))
                high = mob["at"][1] >= 4
                check(f"4 ...{'from up on its tower' if high else 'by running after him'}", "chase" in seen and ((moved < 0.5) if high else (moved > 1.5)), (seen, moved))
                back = s.until(lambda: (lambda e: e if e and away(e) < 0.3 else None)(guard()), 30)
                near = [e for e in s.js(f"ents('{mob['id']}')") if away(e) < 1]
                check("4 ...and is back at its post, once", back and len(near) == 1 and abs(back[2] - home[1]) < 0.3, (back, near, home))
                check("4 ...then rests a little before it can catch again", "rest" in seen or s.until(lambda: [g for g in safe()["guards"] if g[0] == i and g[1] == "rest"], 5), seen)
                reach = s.dbg(f"reach {i}")
                check(f"4 ...and the {name} is close enough to guard the Check-In Desk", reach and reach["ok"] and reach["far"] < t["GUARD"]["radius"], reach)
                packup(i)
            far = place("guard_dog", 30, -30)
            reach = s.dbg(f"reach {far}")
            check("4 a Guard Dog built far away does not guard the desk, and says so", reach and not reach["ok"] and reach["far"] > 30, reach)
            packup(far)

        # ------------------------------------------------------------ 5 sneaks
        def sneak(item):
            """A sneak with `item` walks in and pays. -> the dump's row for him once he is inside"""
            s.dbg("open on")
            s.dbg(f"sneak {item}")
            s.dbg("guest")
            got = s.until(lambda: [x for x in safe()["sneaking"] if x[0] == "act"], 90, every=1)
            s.dbg("open off")
            return got

        if "5" in PARTS:
            set_money(1000)
            before = safe()
            got = sneak("stink")
            look = s.js(f"ow.getEntities({{type:'{people.GUEST_ID}'}}).map((e) => e.getProperty('park:look'))")
            check("5 a sneak comes in with the guests, in a long coat", got and got[0][1] == "stink" and any(k in people.SNEAKS for k in look), (got, look))
            m0 = money()
            ok = s.dbg("catchsneak")
            s.wait(0.5)
            d = dump()
            # (another guest may pay a few dollars at the same moment)
            check("5 tapped before he does anything: caught, a reward, nothing happens", ok and 0 <= d["state"]["money"] - m0 - S["REWARD"] <= 12 * C.PAY
                  and not d["safe"]["sneaking"] and d["safe"]["stink"] == 0 and d["safe"]["snuck"] == before["snuck"],
                  (ok, m0, d["state"]["money"], d["safe"]))
            # the stink bomb
            got = sneak("stink")
            s.dbg("sneakgo")
            got = s.until(lambda: (lambda d: d if d["safe"]["stink"] > 0 else None)(dump()), 90, every=1)
            check("5 a stink bomb goes off", got and got["safe"]["snuck"] == before["snuck"] + 1, got and got["safe"])
            s.dbg("open on")
            s.wait(4)
            d = dump()
            check("5 ...and no new guest comes while the park stinks", "stinks" in d["guests"]["why"], d["guests"]["why"])
            s.dbg("open off")
            s.until(lambda: dump()["guests"]["n"] == 0, 120, every=2)
            # the axe
            got = sneak("axe")
            target = got[0][3] if got else -1
            s.dbg("sneakgo")
            got = s.until(lambda: safe()["broken"], 90, every=1)
            check("5 the axe breaks the ride the sneak was hanging about at", got and got == [target] and target in (pool, sprinkler), (got, target))
            if got:
                th0 = [x for x in dump()["state"]["things"] if x["id"] == target][0].get("n", 0)
                s.dbg("open on")
                s.dbg("fast 6")
                s.wait(30)
                th1 = [x for x in dump()["state"]["things"] if x["id"] == target][0].get("n", 0)
                check("5 ...guests stay away from a broken ride", th1 == th0, (th0, th1))
                check("5 ...the desk says what to do", "broken" in (s.dbg("tip") or ""), s.dbg("tip"))
                s.dbg(f"mend {target}")
                s.until(lambda: not safe()["broken"], 30)
                got = s.until(lambda: [x for x in dump()["state"]["things"] if x["id"] == target][0].get("n", 0) > th1, 120, every=2)
                check("5 ...mended, it is open again", not safe()["broken"] and got)
                s.dbg("fast 1")
                s.dbg("open off")
                s.until(lambda: dump()["guests"]["n"] == 0, 150, every=2)
            # the sword
            set_money(1000)
            got = sneak("sword")
            m0 = money()                                           # (he paid to get in like everybody)
            s.dbg("sneakgo")
            got = s.until(lambda: (lambda r: r if r and r[0][4] else None)(robbers()), 120, every=0.5)
            half = m0 // 2
            m1 = money()
            check("5 the sword: back at the desk he takes half the dollars and runs", got and got[0][0] == "run" and 0 <= got[0][4] - half <= 6 * C.PAY
                  and 0 <= m1 + got[0][4] - m0 <= 12 * C.PAY, (got, m0, m1))
            ok = s.dbg("catch 0")
            s.wait(0.5)
            check("5 ...caught: the dollars come back", ok and 0 <= money() - m0 - S["REWARD"] <= 12 * C.PAY, (m0, money()))
            no_robbers(20)

        # ------------------------------------------------------------ 6 the X-ray Machine
        xray = None
        if "6" in PARTS:
            xray = place("xray", -8, -8)
            again = s.dbg(f"place xray 30 {GROUND} -20 0")
            check("6 a park has only one X-ray Machine", isinstance(again, str) and "already" in again, again)
            set_money(1000)
            before = safe()
            s.dbg("open on")
            s.dbg("sneak sword")
            s.dbg("guest")
            fee = C.CHECKIN[0]["fee"]
            s.until(lambda: safe()["sneaks"] > before["sneaks"], 90, every=1)       # (other guests pay meanwhile: watch the sneak)
            got = (lambda m: m if m >= 1000 + S["XRAY_REWARD"] else None)(money())
            s.dbg("open off")
            d = dump()
            check("6 the X-ray Machine catches a sneak at the Check-In Station: a reward, and nothing is taken", got and got <= 1000 + S["XRAY_REWARD"] + 3 * fee + 20 * C.PAY
                  and d["safe"]["snuck"] == before["snuck"] and d["safe"]["sneaks"] == before["sneaks"] + 1 and not d["safe"]["robbers"]
                  and not d["safe"]["sneaking"], (got, d["safe"]))
            s.until(lambda: dump()["guests"]["n"] == 0, 120, every=2)

        # ------------------------------------------------------------ 7 the Main Gate
        if "7" in PARTS:
            g1 = THING["gate1"]
            gate = place("gate1", 0, -14)                          # in front of the park: its squares z -13...
            again = s.dbg(f"place gate1 30 {GROUND} -30 0")
            check("7 a park has only one Main Gate", isinstance(again, str) and "already" in again, again)
            s.wait(32)                                             # a fresh walk map with the gate on it
            front, back = (0, -14), (0, -14 + g1["size"][1] + 1)
            s.dbg("open on")
            s.dbg("fast 6")
            ways = s.until(lambda: [w for w in (s.dbg("ways") or []) if w[0] == "come" and len(w[1]) == 2], 60, every=0.5)
            check("7 guests come in through the gate: first the square in front of it, then the one behind",
                  ways and ways[0][1] == [list(front), list(back)], ways)
            inside = lambda p: abs(p[1] - 0.5) < 0.9 and front[1] < p[3] - 0.5 < back[1]

            def through():
                rows = s.dbg("where") or []
                return [p for p in rows if p[0] in ("come", "leave") and inside(p)]
            got = s.until(through, 90, every=0.3)
            check("7 ...a guest is seen walking through the gate's opening", got, got)
            served0 = dump()["state"]["served"]
            got = s.until(lambda: dump()["state"]["served"] > served0 + 1, 240, every=3)
            check("7 ...and guests who came through it check in, play and go home", got, dump()["guests"])
            s.dbg("fast 1")
            s.dbg("open off")
            more1 = dump()["guests"]["more"]
            set_money(5000)
            ans = s.dbg(f"upgrade {gate}")
            s.until(lambda: all(t["built"] for t in dump()["state"]["things"]) and [t for t in dump()["state"]["things"] if t["key"] == "gate2"], 120, every=1)
            d = dump()
            check("7 a better gate brings more guests", ans is None and more1 == g1["GATE"]["more"] and d["guests"]["more"] == THING["gate2"]["GATE"]["more"] > more1
                  # (guests still inside may pay a ticket or two meanwhile)
                  and 0 <= d["state"]["money"] - (5000 - g1["up"]["price"]) < 40 * C.PAY, (ans, more1, d["guests"]["more"], d["state"]["money"]))
            s.until(lambda: dump()["guests"]["n"] == 0, 150, every=2)

        # ------------------------------------------------------------ 9 the special kinds
        if "9" in PARTS:
            K = S["ROB_KINDS"]
            clear = lambda: (s.until(lambda: not [x for x in robbers() if x[0] != "caught" and s.dbg("catch 0") is None], 30, every=0.3), no_robbers(20))

            def looks():
                return sorted(s.js(f"ow.getEntities({{type:'{people.ROBBER_ID}'}}).map((e) => e.getProperty('park:look'))"))
            set_money(1000)
            n = s.until(lambda: s.dbg("raid fast"), 40, every=2)     # (0 while the walk map is being made)
            rows = robbers()
            check("9 Fast Legs turns up, in his own clothes", n == 1 and rows[0][6] == "fast" and looks() == [people.KIND_LOOK["fast"]], (n, rows, looks()))
            t0, a = time.time(), rows[0]
            s.wait(3)
            b, dt = robbers()[0], time.time() - t0
            speed = math.hypot(b[1] - a[1], b[3] - a[3]) / dt
            check("9 ...and sneaks in quicker than a guest walks", b[0] != "in" or K["robber"].get("walk", S["ROB_WALK"]) < speed <= K["fast"]["walk"] + 0.4, (a, b, speed))
            got = s.until(lambda: (lambda r: r if r and r[0][0] == "run" and r[0][4] else None)(robbers()), 60, every=0.3)
            t0, a = time.time(), got and got[0]
            s.wait(2)
            b, dt = (robbers() or [None])[0], time.time() - t0
            check("9 ...takes half and runs off faster than other robbers, but slower than you sprint", a and b and a[4] == 500
                  and S["ROB_RUN"] * 0.9 < math.hypot(b[1] - a[1], b[3] - a[3]) / dt < 5.6, (a, b))
            s.dbg("catch 0")
            no_robbers(20)

            set_money(1000)
            s.dbg("raid stealer")
            check("9 a Stealer, in his own clothes", looks() == [people.KIND_LOOK["stealer"]], looks())
            got = s.until(lambda: (lambda r: r if r and r[0][4] else None)(robbers()), 90, every=0.5)
            check("9 the Stealer takes three quarters", got and got[0][4] == 750 and money() == 250, (got, money()))
            before = safe()
            gone = no_robbers(90)
            d = dump()
            check("9 ...and keeps them if he gets away", gone and d["state"]["money"] == 250 and d["safe"]["lost"] == before["lost"] + 750, d["safe"])

            s.wait(S["ROB_ONCE"] + 2)
            set_money(1000)
            s.dbg("raid fast stealer")                             # Fast Legs is there first: half; then the Stealer: the rest of 3/4
            got = s.until(lambda: (lambda r: r if len([x for x in r if x[4]]) == 2 else None)(robbers()) or money() == 250, 120, every=0.3)
            check("9 a Stealer after another robber: three quarters gone in all, not more", got and money() == 250, (got, money()))
            clear()
            check("9 ...what is caught comes back", money() > 250, money())

            s.wait(S["ROB_ONCE"] + 2)
            set_money(1000)
            s.dbg("raid sneaky")
            seen = []
            end = time.time() + 15
            while time.time() < end and robbers():
                r = robbers()[0]
                lk = looks()
                seen.append((time.time(), r[7], lk[0] if lk else None))
                time.sleep(0.15)
            own, unseen = people.KIND_LOOK["sneaky"], people.UNSEEN_LOOK
            share = sum(1 for x in seen if x[1]) / max(1, len(seen))
            flips = [t for (t, u, _), (_, v, _) in zip(seen, seen[1:]) if u != v]
            check("9 a Sneaky Robber comes and goes: first you see him, then not", seen and seen[0][2] == own and {x[2] for x in seen} == {own, unseen}, {x[2] for x in seen})
            check("9 ...unseen about five seconds out of seven", len(flips) >= 3 and 0.55 < share < 0.85
                  and abs((flips[2] - flips[0]) - 7) < 1, (share, [round(b - a, 1) for a, b in zip(flips, flips[1:])]))
            s.until(lambda: not robbers() or robbers()[0][7], 10, every=0.2)
            ok = s.dbg("catch 0")
            check("9 ...caught, you see him again", ok and looks() == [own], (ok, looks()))
            no_robbers(20)

            dog = place("guard_dog", -6, -2)
            before = safe()
            s.dbg("raid sneaky")
            got = s.until(lambda: not robbers(), 120, every=1)
            d = safe()
            check("9 a Guard Dog still gets a Sneaky Robber (when he shows himself), or he gets away", got and (d["caught"] + d.get("chased", 0) + d["robbed"]
                  == before["caught"] + before.get("chased", 0) + before["robbed"] + 1), (before, d))
            packup(dog)

            s.wait(S["ROB_ONCE"] + 2)
            set_money(1000)
            n = s.dbg("raid gang")
            rows = robbers()
            kinds = sorted(r[6] for r in rows)
            check("9 the Robber Gang: eight robbers, two of each kind (no Taser, no Thunder Legs)", n == 8 and kinds == sorted([k for k in K if "needs" not in K[k] and K[k]["stars"] <= S["GANG_STARS"]] * 2), (n, kinds))
            gone = no_robbers(150)
            check("9 ...left alone they take three quarters between them, and all of them go", gone and money() == 250 and not s.js(f"ents('{people.ROBBER_ID}')"), money())

        # ------------------------------------------------------------ 0 the Taser and Thunder Legs
        if "0" in PARTS:
            TZ, K = S["TASER"], S["ROB_KINDS"]
            has = lambda: s.js("count(P.Tester,'park:taser')")
            set_money(5000)
            got = s.dbg("taser")
            check("0 the Taser needs three stars", isinstance(got, str) and "3 stars" in got and money() == 5000 and has() == 0, got)
            row = [("lemonade", 0), ("palm", 5), ("palm", 8), ("flowers", 12), ("flowers", 17), ("lamp", 21), ("gate1", 28)]
            for key, x in row:
                place(key, x, 14)
            st = dump()["park"]["stars"]
            check("0 (the park has three stars now)", st >= TZ["stars"], st)
            set_money(TZ["price"] - 1)
            got = s.dbg("taser")
            check("0 ...and enough dollars", isinstance(got, str) and "Not enough" in got and money() == TZ["price"] - 1 and has() == 0, got)

            # how fast do they go? every tick's place, read in the game itself
            s.js("(globalThis.TR=[],mc.system.runInterval(()=>{const e=ow.getEntities({type:'%s'})[0];if(e)TR.push([mc.system.currentTick,e.location.x,e.location.z])},1),1)" % people.ROBBER_ID)

            def speeds():
                """-> (blocks a second walking in, blocks a second running away) of the robber who was just here"""
                tr, n = [], s.js("TR.length")
                for i in range(0, n, 40):                                            # (long console lines are dropped)
                    tr += s.js(f"TR.slice({i},{i + 40}).map((q)=>q.map((v)=>Math.round(v*1000)/1000))")
                step = [(b[0] - a[0], math.hypot(b[1] - a[1], b[2] - a[2])) for a, b in zip(tr, tr[1:])]
                still = [i for i, (_, d) in enumerate(step) if d < 0.001]            # (at the desk he stands still)
                runs, last = [], -1
                for i in still + [len(step)]:
                    if i - last > 25:
                        runs.append(step[last + 1:i])
                    last = i
                return [round(sum(d for _, d in r) / sum(n for n, _ in r) * 20, 2) for r in runs], len(tr)

            def one(kind):
                s.js("(TR.length=0,1)")
                n = s.until(lambda: s.dbg(f"raid {kind}"), 40, every=2)
                no_robbers(90)
                return n, *speeds()
            _, fast, _ = one("fast")
            s.wait(S["ROB_ONCE"] + 2)
            set_money(5000)
            s.dbg("raid on")
            s.js("(TR.length=0,1)")
            t0 = time.time()
            got = s.dbg("taser")
            check("0 bought: the park pays, the player has it", got is None and money() == 5000 - TZ["price"] and has() == 1, (got, money(), has()))
            check("0 a second one while you hold yours: no", isinstance(s.dbg("taser"), str) and has() == 1 and money() == 5000 - TZ["price"])
            rows = s.until(robbers, TZ["thunder"] + 30, every=0.4)
            check("0 Thunder Legs comes by himself a few seconds later, alone, in his own clothes", rows and [r[6] for r in rows] == ["thunder"]
                  and s.js(f"ow.getEntities({{type:'{people.ROBBER_ID}'}}).map((e) => e.getProperty('park:look'))") == [people.KIND_LOOK["thunder"]], (rows, round(time.time() - t0, 1)))
            s.dbg("raid off")
            no_robbers(90)
            thunder, n = speeds()
            check("0 ...he goes TWICE as fast as Fast Legs, coming and going", len(fast) == len(thunder) == 2
                  and all(1.8 < b / a < 2.2 for a, b in zip(fast, thunder)), (fast, thunder, n))
            check("0 ...and takes half", money() == (5000 - TZ["price"]) // 2, money())
            check("0 ...he does not come a second time for the same Taser", s.dbg("raid on") == "on" and not s.wait(TZ["thunder"] + 4) and not [r for r in robbers() if r[6] == "thunder"], robbers())
            s.dbg("raid off")

            # zapped, with the item, the way a player uses it
            s.wait(S["ROB_ONCE"])
            set_money(1000)
            s.js(f"(P.Tester.teleport({{x:3.5,y:{FLOOR},z:-3.5}}),hold(P.Tester,'park:taser'),1)")
            before = safe()
            s.dbg("raid thunder")
            got = s.until(lambda: (lambda r: r if r and r[0][0] == "grab" else None)(robbers()), 40, every=0.2)
            r = got and got[0]
            use = "P.Tester.useItemInSlot(P.Tester.selectedSlotIndex)"
            if r:
                s.js(f"(P.Tester.lookAtLocation({{x:{r[1]},y:{r[2] + 40},z:{r[3]}}}),1)")                  # up into the sky
                up = s.until(lambda: s.js("P.Tester.getViewDirection().y") > 0.9, 5, every=0.1)            # (the head turns a moment later)
                s.js(f"({use},1)")
                s.wait(0.2)
                now = robbers()
                check("0 a zap into the air catches nobody", up and now and now[0][0] != "caught" and safe()["caught"] == before["caught"], (up, now))
            s.dbg("raid off")
            clear = lambda: s.until(lambda: not [s.dbg("catch 0") for x in robbers() if x[0] != "caught"], 20, every=0.3)
            clear()
            no_robbers(20)
            s.wait(TZ["rest"] + 0.5)
            set_money(1000)
            before = safe()
            s.dbg("raid thunder")
            got = s.until(lambda: (lambda r: r if r and r[0][0] == "grab" else None)(robbers()), 40, every=0.2)
            r = got and got[0]
            far = r and math.hypot(r[1] - 3.5, r[3] + 3.5)
            if r:
                s.js(f"(P.Tester.lookAtLocation({{x:{r[1]},y:{r[2] + 1},z:{r[3]}}}),1)")
                s.wait(0.2)
                s.js(f"({use},1)")
                s.wait(0.4)
            d = dump()
            check("0 ZAPPED with the Taser from some blocks away: caught, no dollars lost, twice the reward", r and far > 2 and d["safe"]["caught"] == before["caught"] + 1
                  and d["state"]["money"] == 1000 + K["thunder"]["reward"] == 1000 + 2 * S["REWARD"], (far, d["state"]["money"], d["safe"]))
            no_robbers(20)

            # lost it: another one for nothing;  the gang is ten now
            s.js("(P.Tester.getComponent('minecraft:inventory').container.clearAll(),1)")
            m = money()
            check("0 a lost Taser is replaced for free", s.dbg("taser") is None and has() == 1 and money() == m, (has(), money(), m))
            n = s.dbg("raid gang")
            kinds = sorted(r[6] for r in robbers())
            check("0 the Robber Gang has two Thunder Legs too now", n == 10 and kinds == sorted([k for k in K if K[k]["stars"] <= S["GANG_STARS"]] * 2), (n, kinds))
            no_robbers(150)
            s.restart()
            s.js(f"spawn('Tester', 3.5, {FLOOR}, -1.5)")
            s.wait(12)
            m = money()
            check("0 after a restart the park still has its Taser", dump()["safe"].get("taser") is True and s.dbg("taser") is None and money() == m, dump()["safe"])
            errors = s.park_errors()
            check("0 no content-log errors", not errors, errors[:6])

        # ------------------------------------------------------------ m everything!
        if "m" in PARTS:
            K = S["ROB_KINDS"]
            s.dbg("raid off")
            s.js("(globalThis.TR=[],mc.system.runInterval(()=>{const e=ow.getEntities({type:'%s'})[0];if(e)TR.push([e.location.x,e.location.z])},1),1)" % people.ROBBER_ID)

            def rate():
                """blocks a second, the middle of the last ticks' steps while he was moving"""
                tr = s.js("TR.slice(-40).map((q)=>q.map((v)=>Math.round(v*1000)/1000))")
                st = sorted(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(tr, tr[1:]))
                st = [d for d in st if d > .01]                    # (not while he stands at the desk)
                return round(st[len(st) // 2] * 20, 2) if st else 0

            def steals(kind, get_away):
                """-> (speed coming, speed running, what he took, what was left, how he looks)"""
                s.until(lambda: not robbers(), 60)
                set_money(1000)
                s.js("(TR.length=0,1)")
                s.until(lambda: s.dbg(f"raid {kind}") == 1, 40, every=2)
                look = s.js(f"ow.getEntities({{type:'{people.ROBBER_ID}'}}).map((e) => [e.getProperty('park:look'), e.getProperty('park:hat')])")
                s.wait(1.3)
                a = rate()
                got = s.until(lambda: (lambda r: r if r and r[0][0] == "run" and r[0][4] else None)(robbers()), 90, every=0.2)
                left = money()
                s.js("(TR.length=0,1)")
                s.wait(1.3)
                b = rate()
                if not get_away:
                    s.dbg("catch 0")
                no_robbers(90)
                return a, b, got and got[0][4], left, look
            s.wait(S["ROB_ONCE"] + 2)                              # (the part before may just have robbed the desk)
            fast = steals("thunder", False)
            m = steals("muscle", False)
            check("m the Muscle Robber takes ALL the dollars", m[2] == 1000 and m[3] == 0 and m[4] == [[people.KIND_LOOK["muscle"], 0]], m)
            check("m ...he is slower than other robbers", 1 < m[0] < S["ROB_WALK"] and 2 < m[1] < S["ROB_RUN"], m)
            check("m ...caught: everything comes back, with a reward", money() == 1000 + K["muscle"]["reward"], money())
            m = steals("king", False)
            check("m the Robber King takes ALL the dollars, with a crown on his head", m[2] == 1000 and m[3] == 0 and m[4] == [[people.KIND_LOOK["king"], people.HATS["crown"]]], m)
            check("m ...he is as fast as Thunder Legs", all(.85 * y < x < 1.15 * y for x, y in zip(m[:2], fast[:2])) and m[1] > 7, (m, fast))
            check("m ...caught: everything comes back, with a big reward", money() == 1000 + K["king"]["reward"], money())
            s.wait(2)
            m = steals("king", True)
            check("m ...and if nobody catches him it is gone", m[2] == 1000 and money() == 0, (m, money()))
            errors = s.park_errors()
            check("m no content-log errors", not errors, errors[:6])

        # ------------------------------------------------------------ 8 a restart
        if "8" in PARTS:
            dog = place("guard_dog", -6, -2)
            set_money(1000)
            s.dbg("raid 1")
            s.wait(2)
            before = safe()
            s.restart()
            s.js(f"spawn('Tester', 3.5, {FLOOR}, -1.5)")
            s.wait(12)
            d = dump()
            check("8 after a restart the robbers are gone and the counts are kept", not d["safe"]["robbers"] and not s.js(f"ents('{people.ROBBER_ID}')")
                  and d["safe"]["raids"] == before["raids"] and d["safe"]["caught"] >= before["caught"] - 0, (d["safe"], before))
            dogs = s.js("ents('park:guard_dog')")
            check("8 ...one Guard Dog, at its kennel", len(dogs) == 1, dogs)
            errors = s.park_errors()
            check("8 no content-log errors", not errors, errors[:6])

    bad = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    for name in bad:
        print("  FAILED:", name)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
