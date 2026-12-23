"""Fishing Shack tests: the Old Boat Port (recipe, building the dock), the Old Boat (four seats, floats, slow,
steered by the front seat, cannot be broken) and the post's "Call the Old Boat back".

A throw-away flat world with the Beta APIs experiment, GameTest simulated players, and a test sea with a sandy
shore (ocean_bds.sea()); a canal and a tiny pond are dug into the sand for the other directions / too-small water.

Usage: python tools/test_ocean_boat.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 6 7 8 9 (default: all), e.g.  python tools/test_ocean_boat.py server_animals 19470 1 2
      1  the item and its recipes (one per kind of fence gate)
      2  building ports: using the item facing the sea (item used up), tapping the shore, facing north
         into a canal, too-small water and no water (refused, item kept)
      3  riders: four fit, a fifth does not, a cow cannot; oldBoatOf; the boat floats with four in it
      4  speed: driving on water (and on land), steering; the game's own boat can't be driven by a
         simulated player, so it is compared with the wiki number (8 blocks/s)
      5  the post: tapping it opens the menu; Call back brings the boat home, makes a new one if it is gone,
         refuses while someone sits in it; punches don't break the boat
      6  breaking the post gives the item back and takes the boat away; a post that disappears is forgotten;
         a summoned boat is left alone
      7  the Boat Shop and every other boat: buying (not enough money, twice, all of them), "use" puts it at
         the dock (where, facing), it floats, its seats fit (one more doesn't), boatOf / catch.js see it as a
         boat, measured speed on water, the motor's puffs, the fishing nets' catches, the rescue raft pulling
         a swimmer aboard; a big boat doesn't fit the canal; changing is refused while someone sits in it
      8  Boat Upgrades: buying them (money taken, levels saved, refused without money / when maxed), the Faster
         Engine's measured speed at every level (Old Boat, New Canoe) and on boats that come later (Change boat,
         call back, a new port, summoned), the Fish Finder's luck (in a boat, not on the dock) and its pings,
         Bigger Nets (the dump's net seconds, and the time between two catches measured while sailing)
      9  Fix Up the Old Boat (levels 2-6): buying, every Old Boat gets the level (the one at the dock, called back,
         a new port's, a summoned one), measured speed at every level, the level-6 net catches while sailing and
         not when still, the lamp's light block at night (moves with the boat, gone by day, gone with the boat,
         none left behind)
    (parts 3 to 9 use the port built in part 2, which is run for them)
A full run takes about 10 minutes.

Things a server test cannot see (check these in the real game): what the boat, the oars, the lantern and the post
look like, where the riders sit (seat heights), how steering feels with a real controller / touch screen, the menu
(simulated players can't press its buttons: part 5 calls the same code through /scriptevent ocean:boat call).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean import boat_gen as G  # noqa: E402

args = sys.argv[1:]
SERVER = args[0] if args else "server_animals"
PORT = int(args[1]) if len(args) > 1 else 19470
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 9] or [1, 2, 3, 4, 5, 6, 7, 8, 9]
if any(p >= 3 for p in PARTS) and 2 not in PARTS:
    PARTS = sorted(set(PARTS) | {2})

results = []
measured = {}


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def boat(s):
    return s.dump()["boat"]


def stand(s, x, y, z, yaw, pitch=30, name="Tester"):
    s.js(f"(P.{name}.teleport({{x: {x}, y: {y}, z: {z}}}, {{rotation: {{x: {pitch}, y: {yaw}}}}}), 1)")
    s.wait(0.6)


def held(s, item, n=1, name="Tester"):
    s.js(f"give(P.{name}, '{item}', {n}, 0)")


def port_cmd(s, text, name="Tester"):
    for line in s.script("ocean:boat", f"{text} {name}", timeout=15):
        if line.startswith("= "):
            import json
            return json.loads(line[2:])
    return None


def sail(s, bid, at, ticks=70):
    """Drive a boat east from `at` (x, y, z: the boat's place) for `ticks`; -> (blocks/s once up to speed, rows)."""
    BB = f"E('{bid}')"
    s.js(f"{BB}.getComponent('minecraft:rideable').ejectRiders()")
    s.js(f"({BB}.teleport({{x: {at[0]}, y: {at[1]}, z: {at[2]}}}, {{rotation: {{x: 0, y: -90}}}}), {BB}.clearVelocity(), 1)")
    s.wait(1.5)
    stand(s, at[0], at[1] + 0.7, at[2], -90)
    s.js(f"ride({BB}, P.Tester)")
    s.wait(0.5)
    rows = s.js(f"drive(P.Tester, -90, {ticks})", timeout=40)
    s.js(f"{BB}.getComponent('minecraft:rideable').ejectRiders()")
    r1, r2 = rows[3], rows[-1]
    return (r2[1] - r1[1]) / ((r2[0] - r1[0]) / 20), rows


def port_boat(s, port_id):
    d = boat(s)
    return next((b for b in d["boats"] if b["port"] == port_id), None)


def expected_dock(base, f, long, side):
    """The same layout as boat.js buildPort: -> dict of what should be where."""
    ox, oz = [(0, 1), (-1, 0), (0, -1), (1, 0)][f]
    rx, rz = -oz, ox

    def at(a, r, up=0):
        return (base[0] + ox * a + rx * r, base[1] + up, base[2] + oz * a + rz * r)
    return {
        "deck": [at(a, r) for a in range(long) for r in (-1, 0, 1)],
        "post": at(0, side, 1),
        "fences": [at(long - 1, 1, 1), at(long - 1, -1, 1), at(0, -side, 1)],
        "lantern": at(long - 1, -side, 2),
        "stilts": [at(a, r, -1) for a in range(long - 1, -1, -2) for r in (-1, 1)],
        "spot": at(long + 1, 0),
        # ladders down into the water on both sides, one square before the end, each on a stilt
        "ladders": [at(long - 2, 2 * r, up) for r in (-1, 1) for up in (0, -1)] if long >= 3 else [],
        "ladder_stilts": [at(long - 2, r, -1) for r in (-1, 1)] if long >= 3 else [],
        # what the port gets as the Old Boat is fixed up (boat.js PORT_STEPS)
        "lantern2": at(long - 1, side, 2),                                     # level 2
        "lamp_post": [at(0, -side, up) for up in (2, 3, 4)],                   # level 3: fence, lamp, night sensor
        "gate": [at(0, side, 2), at(0, side, 3), at(0, 0, 3)],                 # level 5: fence, beam, beam
        "walkway": [at(a, 0) for a in range(long)],                            # level 6
        "bell": at(0, 0, 4),
    }


def block_id(s, p):
    return s.js(f"block({p[0]}, {p[1]}, {p[2]})")


def dist(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(len(b))))


def main():
    with OceanServer(server=SERVER, port=PORT) as s:
        # the Fishing Shack builds itself at the first sea a new player sees - right where these docks go: not today
        s.cmd("scriptevent ocean:shack auto off")
        x, y, z = s.sea(size=80)            # shore middle (a big sea: the fast boats need room): x = last sand column, y = where you stand
        top = y - 2                         # the water's top block
        print("sea: shore", (x, y, z), "water top", top, flush=True)
        s.cmd("gamerule domobspawning false")
        s.cmd("difficulty peaceful")
        s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
        s.wait(4)
        shack = s.dump().get("shack", {})
        if shack and shack.get("site"):
            print("WARNING: a Fishing Shack was built at", shack["site"], "- it may be in the way", flush=True)
        ports = {}

        # ------------------------------------------------------------ 1 the item and its recipes
        if 1 in PARTS:
            print("---- 1 the item and recipes", flush=True)
            check("the Old Boat Port item exists", s.js("new mc.ItemStack('ocean:old_boat_port').typeId") == "ocean:old_boat_port")
            check("its name", s.js("new mc.ItemStack('ocean:old_boat_port').localizationKey") == "item.ocean:old_boat_port")
            for gate in G.GATES:
                ok_item = s.js(f"(() => {{ try {{ return new mc.ItemStack('minecraft:{gate}').typeId }} catch (e) {{ return 'ERR ' + e }} }})()")
                rid = f"ocean:old_boat_port_from_{gate}"
                ok, text = s.cmd(f"recipe take Tester {rid}")
                if rid not in text:   # the console reply sometimes comes after another line: look in the log
                    s.wait(0.5)
                    text = next((line for line in reversed(s.log) if rid in line and "recipe" in line.lower()), text)
                check(f"recipe with two {gate}", ok_item == f"minecraft:{gate}" and "Removed recipe" in text, f"{ok_item}; {text}")

        # ------------------------------------------------------------ 2 building ports
        if 2 in PARTS:
            print("---- 2 building ports", flush=True)
            # (a) use the item looking out over the sea (east): the dock goes east
            stand(s, x + 0.5, y, z + 0.5, -90)
            held(s, G.ITEM, 2)
            s.js("P.Tester.useItemInSlot(0)")
            s.wait(1.5)
            d = boat(s)
            check("using the item facing the sea builds a port", d["last"] and d["last"].get("ok"), d["last"])
            check("one port remembered", len(d["ports"]) == 1, len(d["ports"]))
            check("the item is used up (2 -> 1)", s.js("count(P.Tester, 'ocean:old_boat_port')") == 1)
            port = d["ports"][0] if d["ports"] else None
            if port:
                ports["east"] = port
                long = d["last"]["long"]
                check("a dock 5 planks long over the open sea", long == G_DOCK_LONG, long)
                exp = expected_dock((x + 1, top + 1, z), 3, long, 1)
                check("the post at the land end, on the right", (port["x"], port["y"], port["z"]) == exp["post"]
                      and block_id(s, exp["post"]) == G.BLOCK, (port["x"], port["y"], port["z"], exp["post"]))
                state = s.js(f"ow.getBlock({{x: {exp['post'][0]}, y: {exp['post'][1]}, z: {exp['post'][2]}}}).permutation.getState('minecraft:cardinal_direction')")
                check("the post's sign faces the land (west)", state == "west", state)
                deck = [block_id(s, p) for p in exp["deck"]]
                check("15 deck planks (3 wide), all wood", all(("planks" in b or "slab" in b) for b in deck), deck)
                check("old-looking: more than one kind of board", len(set(deck)) > 1, sorted(set(deck)))
                check("fence posts at the far end and by the post", all(block_id(s, p) == "minecraft:spruce_fence" for p in exp["fences"]))
                check("a lantern at the far end", block_id(s, exp["lantern"]) == "minecraft:lantern")
                stilts = [block_id(s, p) for p in exp["stilts"]]
                check("stilts under the corners", all(b == "minecraft:spruce_log" for b in stilts), stilts)
                ladders = [block_id(s, p) for p in exp["ladders"]]
                check("ladders down into the water on both sides of the dock", len(ladders) == 4 and all(b == "minecraft:ladder" for b in ladders), ladders)
                held_up = [block_id(s, p) for p in exp["ladder_stilts"]]
                check("... each hanging on a stilt", all(b == "minecraft:spruce_log" for b in held_up), held_up)
                floor = s.js(f"block({exp['stilts'][0][0]}, {top - 9}, {exp['stilts'][0][2]})")
                check("the stilts reach the sea floor", floor == "minecraft:spruce_log", floor)
                print("    dock from above (deck level):", s.js(f"plan({top + 1}, {x - 1}, {x + 9}, {z - 2}, {z + 2})"))
                print("    one level up:               ", s.js(f"plan({top + 2}, {x - 1}, {x + 9}, {z - 2}, {z + 2})"))
                mine = [b for b in d["boats"] if b["port"] == port["id"]]
                check("exactly one Old Boat, belonging to the port", len(d["boats"]) == 1 and len(mine) == 1, d["boats"])
                if mine:
                    b = mine[0]
                    spot = (exp["spot"][0] + 0.5, exp["spot"][2] + 0.5)
                    check("the boat is moored just past the end of the dock", dist((b["at"][0], b["at"][2]), spot) < 0.6, (b["at"], spot))
                    check("the boat faces out to sea (east)", abs((b["yaw"] % 360) - 270) < 3, b["yaw"])
                    check("it is the port's boat", port["boat"] == b["id"])
            # (b) tap the shore block with the item (another spot along the shore)
            stand(s, x + 0.5, y, z + 12.5, -90)
            held(s, G.ITEM, 1)
            s.js(f"tap(P.Tester, {x}, {top + 1}, {z + 12})")
            s.wait(1.5)
            d = boat(s)
            check("tapping the shore with the item builds a port too", len(d["ports"]) == 2 and d["last"].get("ok"), d["last"])
            check("... and uses the last item up", s.js("count(P.Tester, 'ocean:old_boat_port')") == 0)
            if len(d["ports"]) == 2:
                ports["east2"] = d["ports"][1]
            # (c) a canal running north, dug into the sand: the dock points north
            s.cmd(f"fill {x - 7} {top - 2} {z - 22} {x - 3} {top} {z - 12} water")
            s.cmd(f"fill {x - 7} {top + 1} {z - 22} {x - 3} {top + 1} {z - 12} air")
            stand(s, x - 4.5, y, z - 9.5, 180)
            held(s, G.ITEM, 1)
            s.js("P.Tester.useItemInSlot(0)")
            s.wait(1.5)
            d = boat(s)
            ok = d["last"].get("ok") and len(d["ports"]) == 3
            check("facing north into a canal builds a dock pointing north", ok, d["last"])
            if ok:
                p = d["ports"][2]
                ports["north"] = p
                exp = expected_dock((x - 5, top + 1, z - 12), 2, d["last"]["long"], 1)
                check("north dock: the post and the deck where expected",
                      (p["x"], p["y"], p["z"]) == exp["post"] and all("planks" in block_id(s, q) or "slab" in block_id(s, q) for q in exp["deck"]),
                      ((p["x"], p["y"], p["z"]), exp["post"]))
                state = s.js(f"ow.getBlock({{x: {p['x']}, y: {p['y']}, z: {p['z']}}}).permutation.getState('minecraft:cardinal_direction')")
                check("north dock: the sign faces the land (south)", state == "south", state)
                nb = [b for b in d["boats"] if b["port"] == p["id"]]
                check("north dock: its boat faces north", nb and abs((nb[0]["yaw"] % 360) - 180) < 3, nb)
                print("    north dock from above:", s.js(f"plan({top + 1}, {x - 8}, {x - 2}, {z - 20}, {z - 8})"))
            # (d) a tiny pond: too small, refused, the item is kept
            s.cmd(f"fill {x - 9} {top + 1} {z - 6} {x - 7} {top + 1} {z - 4} water")
            stand(s, x - 9.5, y, z - 4.5, -90)
            held(s, G.ITEM, 1)
            s.js("P.Tester.useItemInSlot(0)")
            s.wait(1.5)
            d = boat(s)
            check("a tiny pond is too small (refused)", d["last"] == {**d["last"], "ok": False, "why": "small"} and len(d["ports"]) == 3, d["last"])
            check("... and the item is kept", s.js("count(P.Tester, 'ocean:old_boat_port')") == 1)
            # (e) no water in front: refused, item kept
            stand(s, x - 7.5, y, z + 20.5, -90)
            s.js("P.Tester.useItemInSlot(0)")
            s.wait(1.5)
            d = boat(s)
            check("no water in front: refused ('Put it at the edge of the water')", d["last"].get("why") == "nowater" and len(d["ports"]) == 3, d["last"])
            check("... and the item is kept", s.js("count(P.Tester, 'ocean:old_boat_port')") == 1)
            check("one boat per port", len(d["boats"]) == 3, [(b["id"], b["port"]) for b in d["boats"]])
            # (f) at the end of the first dock, facing on out to sea: the new dock would cover the moored boat
            stand(s, x + 5.5, y, z + 0.5, -90)
            s.js("P.Tester.useItemInSlot(0)")
            s.wait(1.5)
            d = boat(s)
            check("a dock over another port's boat is refused ('taken')", d["last"].get("why") == "taken" and len(d["ports"]) == 3, d["last"])
            check("... and the item is kept", s.js("count(P.Tester, 'ocean:old_boat_port')") == 1)

        east = ports.get("east")
        boat_id = east["boat"] if east else None
        B = f"E('{boat_id}')"
        # ------------------------------------------------------------ 3 riders
        if 3 in PARTS and east:
            print("---- 3 riders", flush=True)
            spot = (east["bx"], east["by"], east["bz"])
            rows = s.js(f"watch({B}, 100)")
            ys = [r[2] for r in rows]
            check("the empty boat floats (stays at the water's top for 5 s)", all(top + 0.3 < v < top + 1.1 for v in ys), ys)
            for i in range(1, 5):
                s.js(f"spawn('R{i}', {x + 0.5}, {y}, {z + 2.5 + i})")
            s.wait(2)
            got = [s.js(f"ride({B}, P.{n})") for n in ("Tester", "R1", "R2", "R3")]
            check("four riders fit", got == [True] * 4 and len(s.js(f"riders({B})")) == 4, (got, s.js(f"riders({B})")))
            check("a fifth does not", s.js(f"ride({B}, P.R4)") is False and len(s.js(f"riders({B})")) == 4, s.js(f"riders({B})"))
            check("the first one in sits in front (the captain's seat)", s.js(f"riders({B})")[0] == "Tester", s.js(f"riders({B})"))
            d = boat(s)
            check("oldBoatOf(Tester) is the boat (the dump's 'riding')", d["riding"] == boat_id, d["riding"])
            check("the dump knows who is in the boat", sorted(next(b for b in d["boats"] if b["id"] == boat_id)["riders"]) == ["R1", "R2", "R3", "Tester"])
            pos = s.js("[P.Tester, P.R1, P.R2, P.R3].map(p => v3(p.location))")
            print("    rider places (boat faces +x):", pos, "boat", s.js(f"v3({B}.location)"))
            check("the riders sit in four different places", len({(round(p[0], 1), round(p[2], 1)) for p in pos}) == 4)
            rows = s.js(f"watch({B}, 200)")
            ys = [r[2] for r in rows]
            measured["float_4"] = (min(ys), max(ys))
            check("with four in it the boat still floats (10 s)", all(top + 0.2 < v < top + 1.1 for v in ys), ys)
            s.js(f"S.cow = ow.spawnEntity('minecraft:cow', {{x: {x + 0.5}, y: {y}, z: {z - 3.5}}})")
            s.js(f"{B}.getComponent('minecraft:rideable').ejectRiders()")
            s.wait(1)
            # getting out of a boat at the dock: you're put on the dock's last square, not in the water
            end = (east["bx"] - 2, east["y"], east["bz"])
            where = s.js("[P.Tester, P.R1].map(p => v3(p.location))")
            check("getting out at the dock puts you on the dock (not in the water)",
                  all(dist((w[0], w[2]), (end[0], end[2])) < 0.3 and abs(w[1] - end[1]) < 0.3 for w in where), (where, end))
            check("... and the dump saw it", len(boat(s)["perks"].get("ashore", [])) >= 2, boat(s)["perks"].get("ashore"))
            check("a cow can't get in", s.js(f"ride({B}, S.cow)") is False)
            s.js("(S.cow.remove(), 1)")
            for i in range(1, 5):
                s.js(f"(P.R{i}.teleport({{x: {x - 4.5}, y: {y}, z: {z + i + 0.5}}}), 1)")

        # ------------------------------------------------------------ 4 speed and steering
        if 4 in PARTS and east:
            print("---- 4 speed", flush=True)
            s.js(f"({B}.teleport({{x: {x + 6.5}, y: {top + 0.8}, z: {z + 0.5}}}), 1)")
            s.wait(1.5)
            stand(s, x + 6.5, top + 1.5, z + 0.5, -90)
            s.js(f"ride({B}, P.Tester)")
            s.wait(1)
            rows = s.js(f"drive(P.Tester, -90, 120)", timeout=40)
            print("    driving east:", rows)
            # blocks per second once up to speed (from 1 s to 6 s)
            r1, r6 = rows[2], rows[-1]
            speed = (r6[1] - r1[1]) / ((r6[0] - r1[0]) / 20)
            measured["water"] = speed
            check("driving east: the boat moves east", rows[-1][1] - rows[0][1] > 5, rows[-1][1] - rows[0][1])
            check(f"slow: {speed:.2f} blocks/s on water (the game's boat: about 8)", 3.0 <= speed <= 5.0, speed)
            check("it stays afloat while moving", all(top + 0.2 < r[2] < top + 1.1 for r in rows), [r[2] for r in rows])
            rows = s.js(f"drive(P.Tester, 0, 60)", timeout=30)
            dx, dz = rows[-1][1] - rows[0][1], rows[-1][3] - rows[0][3]
            check("steering: looking south (yaw 0) the boat turns and goes south", dz > 2 and dz > abs(dx), (round(dx, 2), round(dz, 2)))
            yaw = next(b for b in boat(s)["boats"] if b["id"] == boat_id)["yaw"]
            check("the boat turned to face south", abs(((yaw + 180) % 360) - 180) < 20, yaw)
            # the captain gets out: the next one in becomes the captain, moves to the front seat and steers
            s.js(f"ride({B}, P.R1)")
            s.wait(0.5)
            s.js(f"{B}.getComponent('minecraft:rideable').ejectRider(P.Tester)")
            s.wait(1)
            out_at = s.js("v3(P.Tester.location)")
            check("getting out far from any dock: you stay out there (no jump to the dock)",
                  dist((out_at[0], out_at[2]), (east["bx"] - 2, east["bz"])) > 8, out_at)
            names = s.js(f"riders({B})")
            front = s.js(f"(() => {{ const b = {B}, v = b.getViewDirection(), r = P.R1.location, l = b.location; return r3((r.x - l.x) * v.x + (r.z - l.z) * v.z) }})()")
            check("when the captain gets out, the next rider takes the front seat", names == ["R1"] and abs(front - G.BOATS[0]["seats"][0][2]) < 0.15, (names, front))
            rows = s.js(f"drive(P.R1, 90, 40)", timeout=30)
            dx = rows[-1][1] - rows[0][1]
            check("... and steers (looks west, the boat goes west)", dx < -2, round(dx, 2))
            s.js(f"{B}.getComponent('minecraft:rideable').ejectRiders()")
            s.js(f"(P.R1.teleport({{x: {x - 4.5}, y: {y}, z: {z + 1.5}}}), 1)")
            # on land: out of the water onto the flat ground beside the sea
            s.js(f"{B}.getComponent('minecraft:rideable').ejectRiders()")
            s.wait(0.5)
            s.js(f"({B}.teleport({{x: {x - 6.5}, y: {top + 2}, z: {z + 20.5}}}), 1)")
            s.wait(1.5)
            stand(s, x - 6.5, top + 2, z + 20.5, -90)
            s.js(f"ride({B}, P.Tester)")
            s.wait(1)
            rows = s.js(f"drive(P.Tester, -90, 80)", timeout=30)
            land = (rows[-1][1] - rows[2][1]) / ((rows[-1][0] - rows[2][0]) / 20)
            measured["land"] = land
            check(f"on land it only creeps: {land:.2f} blocks/s", 0 <= land < 1.5, rows)
            s.js(f"{B}.getComponent('minecraft:rideable').ejectRiders()")
            s.wait(0.5)

        # ------------------------------------------------------------ 5 the post: menu and call back
        if 5 in PARTS and east:
            print("---- 5 the post", flush=True)
            post = (east["x"], east["y"], east["z"])
            spot = (east["bx"], east["by"], east["bz"])
            # the boat is somewhere out at sea or on the shore after part 4; put it far out to be sure
            s.js(f"({B}.teleport({{x: {x + 25.5}, y: {top + 0.8}, z: {z + 14.5}}}), 1)")
            s.wait(1)
            stand(s, x + 0.5, y, z + 0.5, -90)
            held(s, "minecraft:stick", 1)
            s.js(f"tap(P.Tester, {post[0]}, {post[1]}, {post[2]})")
            s.wait(1)
            d = boat(s)
            check("tapping the post opens its menu", d["lastMenu"] and d["lastMenu"].get("port") == east["id"], d["lastMenu"])
            check("... and doesn't put the stick anywhere / break anything", block_id(s, post) == G.BLOCK)
            res = port_cmd(s, "call")
            b = s.js(f"v3({B}.location)")
            check("Call back: the boat comes back to the dock", res == "moved" and dist((b[0], b[2]), (spot[0], spot[2])) < 0.6, (res, b, spot))
            check("... the same boat (no new one)", len(s.js("boats()")) == 3 and boat(s)["ports"][0]["boat"] == boat_id)
            s.wait(2)
            b = s.js(f"v3({B}.location)")
            check("... and it stays there", dist((b[0], b[2]), (spot[0], spot[2])) < 0.6, b)
            # someone in it: it can't be called away from under them
            s.js(f"ride({B}, P.Tester)")
            s.js(f"({B}.teleport({{x: {x + 20.5}, y: {top + 0.8}, z: {z + 0.5}}}), 1)")
            s.wait(1)
            res = port_cmd(s, "call")
            b = s.js(f"v3({B}.location)")
            check("Call back while someone sits in it: refused ('busy'), the boat stays", res == "busy" and b[0] > x + 15, (res, b))
            s.js(f"{B}.getComponent('minecraft:rideable').ejectRiders()")
            s.wait(0.5)
            # punches don't break it
            stand(s, x + 19.5, top + 1.2, z + 0.5, -90)
            held(s, "minecraft:diamond_sword", 1)
            hp0 = s.js(f"{B}.getComponent('minecraft:health').currentValue")
            hits = []
            for _ in range(6):
                hits.append(s.js(f"P.Tester.attackEntity({B})"))
                s.wait(0.6)
            hp1 = s.js(f"({B}?.isValid ? {B}.getComponent('minecraft:health').currentValue : 'gone')")
            check("six sword hits from a Survival player don't hurt the boat", hp1 == hp0, (hits, hp0, hp1))
            check("script damage doesn't either", s.js(f"({B}.applyDamage(100), {B}.getComponent('minecraft:health').currentValue)") == hp0)
            # the boat is gone (removed): Call back makes a new one
            s.js(f"({B}.remove(), 1)")
            s.wait(0.5)
            stand(s, x + 0.5, y, z + 0.5, -90)
            res = port_cmd(s, "call")
            d = boat(s)
            p0 = next(p for p in d["ports"] if p["id"] == east["id"])
            mine = [b for b in d["boats"] if b["port"] == east["id"]]
            check("Call back after the boat was removed: a new boat comes", res == "new" and len(mine) == 1 and p0["boat"] != boat_id, (res, mine))
            check("... at the dock", mine and dist((mine[0]["at"][0], mine[0]["at"][2]), (spot[0], spot[2])) < 0.6, mine)
            check("... still one boat per port", len(d["boats"]) == 3, len(d["boats"]))
            # /kill: the same
            s.cmd("kill @e[type=ocean:old_boat]")
            s.wait(1)
            check("/kill takes every boat away", len(s.js("boats()")) == 0, s.js("boats().length"))
            res = port_cmd(s, "call")
            s.wait(0.5)
            d = boat(s)
            check("Call back after /kill: a new boat", res == "new" and len([b for b in d["boats"] if b["port"] == east["id"]]) == 1, res)
            s.wait(6)
            check("the sweep leaves a port's real boat alone", len([b for b in boat(s)["boats"] if b["port"] == east["id"]]) == 1)

        # ------------------------------------------------------------ 7 the Boat Shop and the other boats
        if 7 in PARTS and east:
            print("---- 7 the Boat Shop and every boat", flush=True)
            names = s.js("Object.keys(P)")
            for i in range(1, 7):
                if f"R{i}" not in names:
                    s.js(f"spawn('R{i}', {x - 4.5}, {y}, {z + i + 0.5})")
            s.wait(2)
            shore_r = lambda i: f"(P.R{i}.teleport({{x: {x - 4.5}, y: {y}, z: {z + i + 0.5}}}), 1)"
            stand(s, x + 0.5, y, z + 0.5, -90)
            s.js(f"{B}.getComponent('minecraft:rideable').ejectRiders()") if s.js(f"!!E('{boat_id}')") else None
            port_cmd(s, "call")
            s.wait(1)
            # (a) buying
            r = port_cmd(s, "use motor_raft")
            check("a boat you haven't bought can't be put at the port", r == "notyours", r)
            r = port_cmd(s, "buy new_fishing_boat")
            check("not enough Sand Dollars: the shop says no", r and not r["ok"] and r["why"] == "money", r)
            s.cmd("scriptevent ocean:money 5000")
            s.wait(0.5)
            r0 = port_cmd(s, "buy raft")
            check("buying the Flotation Raft takes 30 Sand Dollars", r0 and r0["ok"], r0)
            r = port_cmd(s, "buy raft")
            check("... and you can't buy it twice", r and r["why"] == "have", r)
            check("an unknown boat can't be bought", port_cmd(s, "buy submarine")["why"] == "unknown")
            last = None
            for row in G.BOATS[2:]:
                last = port_cmd(s, f"buy {row['key']}")
            total = sum(row["price"] for row in G.BOATS)
            check(f"buying every boat costs {total} in all", last and last["ok"] and r0["money"] - last["money"] == total - 30,
                  (r0, last))
            d = boat(s)
            check("the dump knows the boats you own", sorted(d["owned"]) == sorted(r["key"] for r in G.BOATS[1:]), d["owned"])
            spot0 = (east["bx"], east["bz"])
            ox = 1  # the east dock points +x
            for row in G.BOATS[1:]:
                key, n = row["key"], len(row["seats"])
                print(f"  -- {row['name']} ({key})", flush=True)
                stand(s, x + 0.5, y, z + 0.5, -90)
                r = port_cmd(s, f"use {key}")
                s.wait(1)
                d = boat(s)
                p = next(q for q in d["ports"] if q["id"] == east["id"])
                mine = [b for b in d["boats"] if b["port"] == east["id"]]
                check(f"{key}: 'use' puts it at the port (the old boat goes)", r == "changed" and p.get("type") == key
                      and len(mine) == 1 and mine[0]["type"] == key and p["boat"] == mine[0]["id"], (r, p, mine))
                if not mine:
                    continue
                bid = mine[0]["id"]
                BB = f"E('{bid}')"
                want = (spot0[0] + ox * (row["moor"] - 1.5), spot0[1])
                check(f"{key}: it waits {row['moor']} blocks past the dock, facing the sea",
                      dist((mine[0]["at"][0], mine[0]["at"][2]), want) < 0.6 and abs((mine[0]["yaw"] % 360) - 270) < 3, (mine[0], want))
                check(f"{key}: 'use' again: the same boat stays", port_cmd(s, f"use {key}") == "same")
                ys = [q[2] for q in s.js(f"watch({BB}, 60)")]
                measured[f"float_{key}"] = (min(ys), max(ys))
                check(f"{key}: it floats", all(top + 0.0 < v < top + 1.2 for v in ys), ys)
                if row.get("steady"):
                    check(f"{key}: steady (bobs less than 0.15)", max(ys) - min(ys) < 0.15, ys)
                # seats
                who = ["Tester"] + [f"R{i}" for i in range(1, n)]
                got = [s.js(f"ride({BB}, P.{w})") for w in who]
                check(f"{key}: {n} riders fit", got == [True] * n and len(s.js(f"riders({BB})")) == n, (got, s.js(f"riders({BB})")))
                check(f"{key}: one more does not", s.js(f"ride({BB}, P.R{n})") is False)
                pos = s.js("[" + ", ".join(f"P.{w}" for w in who) + f"].map(p => v3(p.location))")
                check(f"{key}: everyone sits in a different place", len({(round(q[0], 1), round(q[2], 1)) for q in pos}) == n, pos)
                bl = s.js(f"v3({BB}.location)")
                print("    seats (forward, side, up) from the boat:", [(round(q[0] - bl[0], 2), round(q[2] - bl[2], 2), round(q[1] - bl[1], 2)) for q in pos])
                d = boat(s)
                check(f"{key}: boatOf(Tester) is this boat and knows its type", d["riding"] == bid and d["ridingType"] == key,
                      (d["riding"], d["ridingType"]))
                ctx = None
                for line in s.script("ocean:debug", "roll net 5 Tester", timeout=15):
                    if line.startswith("= "):
                        import json
                        ctx = json.loads(line[2:])["ctx"]
                check(f"{key}: counts as a boat for fishing (catch.js contextAt)", ctx and ctx.get("boat") is True, ctx)
                if key == "raft":
                    check("changing boat is refused while someone sits in it", port_cmd(s, "use old_canoe") == "busy")
                s.js(f"{BB}.getComponent('minecraft:rideable').ejectRiders()")
                s.wait(0.3)
                for i in range(1, 7):
                    s.js(shore_r(i))
                # speed: from open water, east
                s.js(f"({BB}.teleport({{x: {x + 14.5}, y: {top + 0.8}, z: {z + 0.5}}}, {{rotation: {{x: 0, y: -90}}}}), 1)")
                s.wait(1.5)
                stand(s, x + 14.5, top + 1.5, z + 0.5, -90)
                s.js(f"ride({BB}, P.Tester)")
                s.wait(0.5)
                if row["perk"] == "net":
                    port_cmd(s, "netevery 2")
                before = boat(s)["perks"]
                rows = s.js(f"drive(P.Tester, -90, 100)", timeout=40)
                r1, r6 = rows[2], rows[-1]
                speed = (r6[1] - r1[1]) / ((r6[0] - r1[0]) / 20)
                measured[f"speed_{key}"] = round(speed, 2)
                check(f"{key}: {speed:.2f} blocks/s on water (table: {row['speed']})", 0.8 * row["speed"] <= speed <= 1.2 * row["speed"], rows)
                check(f"{key}: stays afloat while moving", all(top + 0.0 < q[2] < top + 1.2 for q in rows), [q[2] for q in rows])
                after = boat(s)["perks"]
                if row["perk"] == "motor":
                    check("motor raft: putt-putt smoke puffs while moving", after["puffs"] - before["puffs"] >= 6, after["puffs"] - before["puffs"])
                    s.wait(3)  # it glides a little after you let go
                    stopped = boat(s)["perks"]["puffs"]
                    s.wait(2.5)
                    check("... and none once it has stopped", boat(s)["perks"]["puffs"] == stopped, (after["puffs"], stopped))
                elif row["perk"] == "net":
                    new = [q for q in after["nets"] if q["boat"] == bid]
                    check(f"{key}: the net catches something while sailing (every 2 s for the test)", len(new) >= 1, after["nets"])
                    s.wait(3)  # it glides a little after you let go (still sailing: the net may catch)
                    glided = len([q for q in boat(s)["perks"]["nets"] if q["boat"] == bid])
                    s.wait(4)
                    check(f"{key}: ... and nothing while it stands still", len([q for q in boat(s)["perks"]["nets"] if q["boat"] == bid]) == glided, (len(new), glided))
                    port_cmd(s, "netevery 0")
                else:
                    check(f"{key}: no smoke, no net", after["puffs"] == before["puffs"] and after["nets"] == before["nets"])
                s.js(f"{BB}.getComponent('minecraft:rideable').ejectRiders()")
                s.wait(0.5)
                stand(s, x + 0.5, y, z + 0.5, -90)
                check(f"{key}: Call back brings it home", port_cmd(s, "call") == "moved")
                s.wait(1)
                # rescue: R1 splashing in the water next to the boat
                if key in ("raft", "rescue_raft"):
                    s.js(f"(P.R1.teleport({{x: {x + 10.5}, y: {top - 1}, z: {z + 3.5}}}), 1)")
                    s.wait(4)
                    rescued = s.js(f"riders({BB})")
                    if key == "raft":
                        check("the plain raft doesn't pull swimmers in", "R1" not in rescued, rescued)
                    else:
                        d = boat(s)
                        check("rescue raft: a player splashing close by is pulled onto a free seat ('Rescued!')",
                              "R1" in rescued and any(q["player"] == "R1" for q in d["perks"]["rescues"]), (rescued, d["perks"]))
                        s.js(f"{BB}.getComponent('minecraft:rideable').ejectRiders()")
                        s.wait(0.6)
                        s.js(f"(P.R1.teleport({{x: {x + 10.5}, y: {top - 1}, z: {z + 3.5}}}), 1)")
                        s.wait(4)
                        check("... but someone who just got out isn't pulled straight back in", "R1" not in s.js(f"riders({BB})"))
                        s.wait(7)
                        check("... after 10 s they are", "R1" in s.js(f"riders({BB})"))
                        s.js(f"{BB}.getComponent('minecraft:rideable').ejectRiders()")
                    s.wait(0.5)
                    s.js(shore_r(1))
            # (c) a big boat doesn't fit the narrow canal; a canoe does
            north = ports.get("north")
            if north:
                # the canal ends 4 blocks past the Old Boat's spot; make it end 2 blocks sooner
                s.cmd(f"fill {x - 7} {top - 2} {z - 22} {x - 3} {top} {z - 21} sand")
                stand(s, north["x"] + 0.5, y, north["z"] + 1.5, 180)
                r = port_cmd(s, "use new_fishing_boat")
                check("the New Fishing Boat doesn't fit the little canal (refused: 'small')", r == "small", r)
                r = port_cmd(s, "use new_canoe")
                check("... but the New Canoe does", r == "changed", r)
                port_cmd(s, "use old_boat")
                s.cmd(f"fill {x - 7} {top - 2} {z - 22} {x - 3} {top} {z - 21} water")
            stand(s, x + 0.5, y, z + 0.5, -90)
            r = port_cmd(s, "use old_boat")
            d = boat(s)
            mine = [b for b in d["boats"] if b["port"] == east["id"]]
            check("and back to the Old Boat", r == "changed" and len(mine) == 1 and mine[0]["type"] == "old_boat", (r, mine))
            boat_id = mine[0]["id"] if mine else boat_id
            east["boat"] = boat_id

        # ------------------------------------------------------------ 8 Boat Upgrades
        if 8 in PARTS and east:
            print("---- 8 Boat Upgrades", flush=True)
            UP = {u["short"]: u for u in G.BOAT_UPGRADES}
            KIND = {r["key"]: r for r in G.BOATS}
            stand(s, x + 0.5, y, z + 0.5, -90)
            for k in UP:
                port_cmd(s, f"upgrade {k} 0")
            for k in ("new_canoe", "old_fishing_boat", "new_fishing_boat"):
                port_cmd(s, f"own {k}")
            port_cmd(s, "netevery 0")
            # (a) buying
            s.cmd("scriptevent ocean:money -999999")
            s.wait(0.5)
            r = port_cmd(s, "buyup engine")
            check("no money: the Faster Engine is refused ('Not enough Sand Dollars')", r and not r["ok"] and r["why"] == "money"
                  and boat(s)["upgrades"]["engine"] == 0, r)
            s.cmd(f"scriptevent ocean:money {sum(sum(UP[k]['prices']) for k in ('engine', 'finder', 'nets')) + 100}")
            s.wait(0.5)
            m0 = s.dump()["state"]["money"]
            r = port_cmd(s, "buyup engine")
            m1 = s.dump()["state"]["money"]
            check(f"Faster Engine 1 costs {UP['engine']['prices'][0]}", r and r["ok"] and r["level"] == 1 and m0 - m1 == UP["engine"]["prices"][0], (r, m0, m1))
            st = s.dump()["state"]["upgrades"]
            check("... and is saved with the shack's upgrades (upgradeLevel('boat_engine') = 1)", st.get("boat_engine") == 1, st)
            r2 = port_cmd(s, "buyup engine")
            r3 = port_cmd(s, "buyup engine")
            check(f"Faster Engine 2 and 3 cost {UP['engine']['prices'][1]} and {UP['engine']['prices'][2]}",
                  r2["ok"] and r3["ok"] and r3["level"] == 3 and r["money"] - r3["money"] == sum(UP["engine"]["prices"][1:]), (r, r2, r3))
            m = s.dump()["state"]["money"]
            r = port_cmd(s, "buyup engine")
            check("a 4th engine level is refused ('as good as it gets'), nothing paid", r and r["why"] == "max" and s.dump()["state"]["money"] == m, r)
            r = port_cmd(s, "buyup finder")
            check(f"the Fish Finder costs {UP['finder']['prices'][0]}", r["ok"] and m - r["money"] == UP["finder"]["prices"][0], r)
            check("... only once", port_cmd(s, "buyup finder")["why"] == "max")
            ra, rb = port_cmd(s, "buyup nets"), port_cmd(s, "buyup nets")
            check(f"Bigger Nets 1 and 2 cost {UP['nets']['prices'][0]} and {UP['nets']['prices'][1]}",
                  ra["ok"] and rb["ok"] and rb["level"] == 2 and r["money"] - rb["money"] == sum(UP["nets"]["prices"]), (r, ra, rb))
            check("... and no more", port_cmd(s, "buyup nets")["why"] == "max")
            check("an unknown upgrade can't be bought", port_cmd(s, "buyup submarine")["why"] == "unknown")
            st = s.dump()["state"]["upgrades"]
            check("all three saved at their top level", (st.get("boat_engine"), st.get("boat_finder"), st.get("boat_nets")) == (3, 1, 2), st)
            s.cmd("scriptevent ocean:money -999999")
            s.cmd("scriptevent ocean:money 100")
            s.wait(0.5)
            port_cmd(s, "upgrade nets 1")
            m = s.dump()["state"]["money"]
            r = port_cmd(s, "buyup nets")
            check("Bigger Nets 2 refused with too little money (level stays 1)", r["why"] == "money" and boat(s)["upgrades"]["nets"] == 1
                  and s.dump()["state"]["money"] == m, r)
            r = port_cmd(s, "upgrade nets")
            check("the cheat 'upgrade nets' (no level) gives one more level free", r == {"ok": True, "key": "nets", "level": 2}
                  and s.dump()["state"]["money"] == m, r)
            for k in UP:
                port_cmd(s, f"upgrade {k} 0")

            # (b) Faster Engine: measured speeds
            far = (x + 8.5, top + 0.8, z + 24.5)   # open water south of the docks; it drives east
            port_cmd(s, "use old_boat")
            s.wait(0.5)
            ob = port_boat(s, east["id"])
            want_w = KIND["old_boat"]
            for level in range(4):
                if level:
                    port_cmd(s, f"upgrade engine {level}")
                    s.wait(0.3)
                b = next(q for q in boat(s)["boats"] if q["id"] == ob["id"])
                check(f"Old Boat, engine {level}: the boat already there has it (event fired, underwater_movement {G.engine_values(want_w)[level]})",
                      b["engine"] == level and abs(b["water"] - G.engine_values(want_w)[level]) < 1e-4, b)
                speed, rows = sail(s, ob["id"], far)
                want = want_w["speed"] * ([1] + UP["engine"]["faster"])[level]
                measured[f"engine{level}_old_boat"] = round(speed, 2)
                check(f"Old Boat, engine {level}: {speed:.2f} blocks/s (target {want:.2f})", abs(speed - want) <= 0.15 * want, rows)
                check(f"Old Boat, engine {level}: stays afloat", all(top + 0.0 < q[2] < top + 1.2 for q in rows), [q[2] for q in rows])
            # Change boat after buying: the new boat comes with the engine
            stand(s, x + 0.5, y, z + 0.5, -90)
            r = port_cmd(s, "use new_canoe")
            nc = port_boat(s, east["id"])
            check("Change boat after buying: the New Canoe comes with engine 3", r == "changed" and nc and nc["type"] == "new_canoe" and nc["engine"] == 3
                  and abs(nc["water"] - G.engine_values(KIND["new_canoe"])[3]) < 1e-4, (r, nc))
            for level in (3, 0, 1, 2):
                if level != 3:
                    port_cmd(s, f"upgrade engine {level}")
                    s.wait(0.3)
                speed, rows = sail(s, nc["id"], far, ticks=80)
                want = KIND["new_canoe"]["speed"] * ([1] + UP["engine"]["faster"])[level]
                measured[f"engine{level}_new_canoe"] = round(speed, 2)
                check(f"New Canoe, engine {level}: {speed:.2f} blocks/s (target {want:.2f})", abs(speed - want) <= 0.15 * want, rows)
                check(f"New Canoe, engine {level}: stays afloat", all(top + 0.0 < q[2] < top + 1.2 for q in rows), [q[2] for q in rows])
            # (engine 2 now) the boat is lost: Call back makes a new one, with the engine
            s.js(f"(E('{nc['id']}').remove(), 1)")
            s.wait(0.5)
            stand(s, x + 0.5, y, z + 0.5, -90)
            r = port_cmd(s, "call")
            b = port_boat(s, east["id"])
            check("Call back makes a new boat: it has the engine too (level 2)", r == "new" and b and b["engine"] == 2
                  and abs(b["water"] - G.engine_values(KIND["new_canoe"])[2]) < 1e-4, (r, b))
            # a new port's boat, and a summoned boat
            stand(s, x + 0.5, y, z + 30.5, -90)
            r = port_cmd(s, "here")
            d = boat(s)
            newp = d["ports"][-1] if r and r.get("ok") else None
            nb = port_boat(s, newp["id"]) if newp else None
            check("a new Boat Port's Old Boat has the engine (level 2)", nb and nb["engine"] == 2
                  and abs(nb["water"] - G.engine_values(KIND["old_boat"])[2]) < 1e-4, (r, nb))
            s.cmd(f"summon ocean:raft {x + 20} {top + 1} {z + 34}")
            s.wait(1.5)
            sr = next((q for q in boat(s)["boats"] if q["type"] == "raft" and q["port"] is None), None)
            check("a summoned raft gets the engine too", sr and sr["engine"] == 2 and abs(sr["water"] - G.engine_values(KIND["raft"])[2]) < 1e-4, sr)
            if sr:
                s.js(f"(E('{sr['id']}').remove(), 1)")
            if newp:
                s.cmd(f"setblock {newp['x']} {newp['y']} {newp['z']} air")
            port_cmd(s, "upgrade engine 0")
            s.wait(0.5)
            b = port_boat(s, east["id"])
            check("engine back to 0: the boat's speed goes back too", b and b["engine"] == 0
                  and abs(b["water"] - G.engine_values(KIND["new_canoe"])[0]) < 1e-4, b)

            # (c) Fish Finder
            stand(s, x + 0.5, y, z + 0.5, -90)
            port_cmd(s, "use old_boat")
            s.wait(0.5)
            ob = port_boat(s, east["id"])
            OB = f"E('{ob['id']}')"
            spot_f = (x + 14.5, top + 0.8, z + 30.5)

            def roll_ctx():
                for line in s.script("ocean:debug", "roll net 5 Tester", timeout=15):
                    if line.startswith("= "):
                        import json
                        return json.loads(line[2:])["ctx"]
                return None

            def pings():
                return [q for q in boat(s)["perks"]["pings"] if q["boat"] == ob["id"]]

            def park(dx=0):
                s.js(f"{OB}.getComponent('minecraft:rideable').ejectRiders()")
                s.js(f"({OB}.teleport({{x: {spot_f[0] + dx}, y: {spot_f[1]}, z: {spot_f[2]}}}), {OB}.clearVelocity(), 1)")
                s.wait(0.5)
                stand(s, spot_f[0] + dx, spot_f[1] + 0.7, spot_f[2], -90)
                s.js(f"ride({OB}, P.Tester)")

            park()
            s.wait(2.5)
            ctx = roll_ctx()
            check("no Fish Finder: no extra luck in a boat", ctx and ctx["boat"] is True and ctx["luck"] == 0, ctx)
            check("no Fish Finder: no ping", not pings(), pings())
            port_cmd(s, "upgrade finder 1")
            stand(s, x + 3.5, y, z + 0.5, -90)   # on the dock
            ctx = roll_ctx()
            check("Fish Finder, standing on the dock: no extra luck", ctx and ctx["boat"] is False and ctx["luck"] == 0, ctx)
            park()
            ctx = roll_ctx()
            check(f"Fish Finder, in a boat: luck +{UP['finder']['luck']} (rarer catches more likely)", ctx and ctx["boat"] is True and ctx["luck"] == UP["finder"]["luck"], ctx)
            s.wait(2)
            p1 = pings()
            check("stopped over deep water: the Fish Finder pings ('deep water here!')", len(p1) == 1 and p1[0]["what"] == "deep water", p1)
            s.wait(4)
            check("... once (sitting still: no more pings)", len(pings()) == 1, pings())
            # (it used to ping over warm water too, for the warm-sea fish: every sea has every fish now)
            s.script("ocean:debug", "force deep=false,warm", timeout=15)
            park(12)   # 12 blocks on
            s.wait(11)
            check("shallow water - even warm water: no ping (only the depth matters now)", len(pings()) == 1, pings())
            s.script("ocean:debug", "force deep", timeout=15)
            park(24)
            for _ in range(14):
                s.wait(1)
                if len(pings()) > 1:
                    break
            p2 = pings()
            check("over deep water at a new spot it pings again", len(p2) == 2 and p2[-1]["what"] == "deep water", p2)
            check("... but not within 10 s of the last ping", len(p2) == 2 and p2[1]["tick"] - p2[0]["tick"] >= 200, p2)
            s.script("ocean:debug", "force off", timeout=15)
            s.js(f"{OB}.getComponent('minecraft:rideable').ejectRiders()")
            port_cmd(s, "upgrade finder 0")

            # (d) Bigger Nets
            d = boat(s)
            want0 = {r["key"]: r["net"] or r["level_net"] for r in G.BOATS if r["net"] or r["level_net"]}
            nets_ok = [d["netSeconds"] == want0]
            for level in (1, 2):
                port_cmd(s, f"upgrade nets {level}")
                got = boat(s)["netSeconds"]
                nets_ok.append(all(abs(got[k] - v / UP["nets"]["more"][level - 1]) < 0.01 for k, v in want0.items()))
            check(f"Bigger Nets: net seconds {want0} -> / {UP['nets']['more']}", all(nets_ok), (nets_ok, boat(s)["netSeconds"]))
            stand(s, x + 0.5, y, z + 0.5, -90)
            port_cmd(s, "use old_fishing_boat")
            fb = port_boat(s, east["id"])
            port_cmd(s, "netevery 3")
            gaps = {}
            for level in (0, 1, 2):
                port_cmd(s, f"upgrade nets {level}")
                t0 = s.js("mc.system.currentTick")
                sail(s, fb["id"], (x + 8.5, top + 0.8, z + 30.5), ticks=170)
                ticks = [q["tick"] for q in boat(s)["perks"]["nets"] if q["boat"] == fb["id"] and q["tick"] > t0 + 25]
                gaps[level] = [b - a for a, b in zip(ticks, ticks[1:])]
                want = 3 / ([1] + UP["nets"]["more"])[level]
                want_t = math.ceil(want * 2 - 1e-6) * 10    # the net is checked every half second
                measured[f"net_gap{level}"] = gaps[level]
                check(f"Bigger Nets {level}: the net catches every {want_t / 20:.1f} s of sailing (netevery 3)",
                      gaps[level] and all(abs(g - want_t) <= 10 for g in gaps[level]), (ticks, gaps[level]))
            check("Bigger Nets 2 catches twice as often as no upgrade", gaps[0] and gaps[2] and
                  abs(sum(gaps[0]) / len(gaps[0]) / (sum(gaps[2]) / len(gaps[2])) - 2) < 0.4, gaps)
            port_cmd(s, "netevery 0")
            port_cmd(s, "upgrade nets 0")
            stand(s, x + 0.5, y, z + 0.5, -90)
            port_cmd(s, "use old_boat")
            b = port_boat(s, east["id"])
            boat_id = b["id"] if b else boat_id
            east["boat"] = boat_id

        # ------------------------------------------------------------ 9 Fix Up the Old Boat
        if 9 in PARTS and east:
            print("---- 9 Fix Up the Old Boat", flush=True)
            FIX = next(u for u in G.BOAT_UPGRADES if u["short"] == "fixup")
            OLD = G.BOATS[0]
            for k in ("fixup", "engine", "finder", "nets"):
                port_cmd(s, f"upgrade {k} 0")
            port_cmd(s, "netevery 0")
            s.cmd("time set 6000")
            stand(s, x + 0.5, y, z + 0.5, -90)
            port_cmd(s, "use old_boat")
            ob = port_boat(s, east["id"])
            check("the Old Boat starts at level 1", ob and ob["level"] == 1 and boat(s)["oldBoatLevel"] == 1, ob)
            # (a) buying
            s.cmd("scriptevent ocean:money -999999")
            s.wait(0.5)
            r = port_cmd(s, "buyup fixup")
            check("no money: fixing up the Old Boat is refused", r and r["why"] == "money" and boat(s)["oldBoatLevel"] == 1, r)
            s.cmd(f"scriptevent ocean:money {sum(FIX['prices'])}")
            s.wait(0.5)
            far = (x + 8.5, top + 0.8, z + 24.5)
            EXP = expected_dock((x + 1, top + 1, z), 3, G_DOCK_LONG, 1)
            d0 = boat(s)
            check("before any fixing up the port is level 1", d0["portLevel"] == 1
                  and next((q for q in d0["ports"] if q["id"] == east["id"]), {}).get("lv", 1) == 1, d0["portLevel"])
            for i, price in enumerate(FIX["prices"]):
                level = i + 2
                if level == 2:
                    # knock the ladders and their stilts off first: a dock upgrade must hang them again
                    for q in EXP["ladders"]:
                        s.cmd(f"setblock {q[0]} {q[1]} {q[2]} {'water' if q[1] < top + 1 else 'air'}")
                    for q in EXP["ladder_stilts"]:
                        s.cmd(f"setblock {q[0]} {q[1]} {q[2]} water")
                    gone = [block_id(s, q) for q in EXP["ladders"] + EXP["ladder_stilts"]]
                    check("(the ladders and their stilts are knocked off for the next check)", not any("ladder" in b or "log" in b for b in gone), gone)
                m0 = s.dump()["state"]["money"]
                r = port_cmd(s, "buyup fixup")
                m1 = s.dump()["state"]["money"]
                check(f"Old Boat level {level} costs {price}", r and r["ok"] and r["level"] == level and m0 - m1 == price, (r, m0, m1))
                # the Boat Port grows with it: each level builds something new at the dock, at once
                s.wait(0.3)
                d = boat(s)
                mine = next((q for q in d["ports"] if q["id"] == east["id"]), {})
                check(f"Boat Port level {level}: the port is raised with the boat", d["portLevel"] == level and mine.get("lv") == level
                      and d["lastRaise"] and d["lastRaise"]["built"] == [level], (d["portLevel"], mine.get("lv"), d["lastRaise"]))
                deck = [block_id(s, q) for q in EXP["deck"]]
                lamp = [block_id(s, q) for q in EXP["lamp_post"]]
                gate = [block_id(s, q) for q in EXP["gate"]]
                if level == 2:
                    check("port level 2: the half boards are mended (no slabs left), the old boards stay",
                          all("planks" in b for b in deck) and len(set(deck)) > 1, sorted(set(deck)))
                    check("port level 2: a second lantern on the other end post", block_id(s, EXP["lantern2"]) == "minecraft:lantern"
                          and block_id(s, EXP["lantern"]) == "minecraft:lantern")
                    check("port level 2: no lamp post or gate yet", all(b == "minecraft:air" for b in lamp + gate), lamp + gate)
                    back = [block_id(s, q) for q in EXP["ladders"]] + [block_id(s, q) for q in EXP["ladder_stilts"]]
                    check("port level 2: ladders that were missing are hung again, on new stilts",
                          back == ["minecraft:ladder"] * 4 + ["minecraft:spruce_log"] * 2, back)
                if level == 3:
                    check("port level 3: a lamp post opposite the Boat Port Post (fence, lamp, night sensor)",
                          lamp == ["minecraft:spruce_fence", "minecraft:redstone_lamp", "minecraft:daylight_detector_inverted"], lamp)
                if level == 4:
                    stilts = [block_id(s, q) for q in EXP["stilts"] + EXP["ladder_stilts"]]
                    check("port level 4: every board is fresh spruce", set(deck) == {"minecraft:spruce_planks"}, sorted(set(deck)))
                    check("port level 4: the stilts are clean stripped logs, down to the sea floor",
                          all(b == "minecraft:stripped_spruce_log" for b in stilts)
                          and s.js(f"block({EXP['stilts'][0][0]}, {top - 9}, {EXP['stilts'][0][2]})") == "minecraft:stripped_spruce_log", stilts)
                    ladders = [block_id(s, q) for q in EXP["ladders"]]
                    check("port level 4: the ladders still hang on them", all(b == "minecraft:ladder" for b in ladders), ladders)
                    check("port level 4: no gate yet", all(b == "minecraft:air" for b in gate), gate)
                if level == 5:
                    check("port level 5: a gate over the way onto the dock (post, beam, beam)",
                          gate == ["minecraft:spruce_fence", "minecraft:stripped_spruce_log", "minecraft:stripped_spruce_log"], gate)
                    axis = s.js(f"ow.getBlock({{x: {EXP['gate'][2][0]}, y: {EXP['gate'][2][1]}, z: {EXP['gate'][2][2]}}}).permutation.getState('pillar_axis')")
                    check("port level 5: the beam lies across the dock (z, for a dock going east)", axis == "z", axis)
                    head = [block_id(s, (EXP["gate"][2][0], EXP["gate"][2][1] - up, EXP["gate"][2][2])) for up in (1, 2)]
                    check("port level 5: room to walk under it", all(b == "minecraft:air" for b in head), head)
                    check("port level 5: the middle boards are still wood", all("planks" in block_id(s, q) for q in EXP["walkway"]))
                if level == 6:
                    walk = [block_id(s, q) for q in EXP["walkway"]]
                    check("port level 6: a steel walkway down the middle", all(b == "minecraft:iron_block" for b in walk), walk)
                    sides = [b for q, b in zip(EXP["deck"], deck) if q not in EXP["walkway"]]
                    check("port level 6: the side boards stay wood", all(b == "minecraft:spruce_planks" for b in sides), sides)
                    check("port level 6: a harbour bell on top of the gate", block_id(s, EXP["bell"]) == "minecraft:bell", block_id(s, EXP["bell"]))
                    check("port level 6: the post, the lamp post and the ladders are all still there",
                          block_id(s, EXP["post"]) == G.BLOCK and lamp[1] in ("minecraft:redstone_lamp", "minecraft:lit_redstone_lamp")
                          and all(block_id(s, q) == "minecraft:ladder" for q in EXP["ladders"]), lamp)
                    print("    level 6 port, deck:  ", s.js(f"plan({top + 1}, {x - 1}, {x + 9}, {z - 2}, {z + 2})"))
                    print("    level 6 port, gate:  ", s.js(f"plan({top + 4}, {x - 1}, {x + 9}, {z - 2}, {z + 2})"))
            # every other port was raised too, and the Old Boat still waits at its dock
            d = boat(s)
            check("every port in the world is level 6 now", d["ports"] and all(q.get("lv") == 6 for q in d["ports"]), [(q["id"], q.get("lv")) for q in d["ports"]])
            if "north" in ports and any(q["id"] == ports["north"]["id"] for q in d["ports"]):
                pn = ports["north"]
                # the north dock's lamp post, worked out from its post: the post is on the right (east), so the lamp is 2 west
                got = [block_id(s, (pn["x"] - 2, pn["y"] + up, pn["z"])) for up in (1, 2, 3)]
                check("the north dock got its lamp post too (on the other side from its post)",
                      got == ["minecraft:spruce_fence", "minecraft:redstone_lamp", "minecraft:daylight_detector_inverted"], got)
                beam = s.js(f"ow.getBlock({{x: {pn['x'] - 1}, y: {pn['y'] + 2}, z: {pn['z']}}}).permutation.getState('pillar_axis')")
                check("... and its gate's beam lies across it (x, for a dock going north)", beam == "x", beam)
            ob2 = port_boat(s, east["id"])
            check("the Old Boat is still moored past the end of the dock", ob2 and dist((ob2["at"][0], ob2["at"][2]), (EXP["spot"][0] + 0.5, EXP["spot"][2] + 0.5)) < 0.8, ob2)
            # the lamp turns itself on at night
            s.cmd("time set 18000")
            lit = None
            for _ in range(10):
                s.wait(1)
                lit = block_id(s, EXP["lamp_post"][1])
                if lit == "minecraft:lit_redstone_lamp":
                    break
            check("at night the port's lamp turns itself on", lit == "minecraft:lit_redstone_lamp", lit)
            s.cmd("time set 6000")
            for _ in range(10):
                s.wait(1)
                lit = block_id(s, EXP["lamp_post"][1])
                if lit == "minecraft:redstone_lamp":
                    break
            check("... and off again by day", lit == "minecraft:redstone_lamp", lit)
            # a port built now starts at level 6; a player's own blocks on a dock are left alone
            stand(s, x + 0.5, y, z - 31.5, -90)
            r = port_cmd(s, "here")
            d = boat(s)
            newp = d["ports"][-1] if r and r.get("ok") else None
            check("a port built after the Old Boat is fixed up starts at level 6", newp and newp.get("lv") == 6, (r, newp))
            if newp:
                e2 = expected_dock((x + 1, top + 1, z - 32), 3, r["long"], 1)
                walk = [block_id(s, q) for q in e2["walkway"]]
                check("... with the steel walkway, the lamp post, the gate and the bell",
                      all(b == "minecraft:iron_block" for b in walk) and block_id(s, e2["lamp_post"][1]).endswith("redstone_lamp")
                      and block_id(s, e2["gate"][2]) == "minecraft:stripped_spruce_log" and block_id(s, e2["bell"]) == "minecraft:bell",
                      (walk, block_id(s, e2["lamp_post"][1]), block_id(s, e2["bell"])))
                nb = port_boat(s, newp["id"])
                check("... and its Old Boat (level 6) at the end", nb and nb["level"] == 6 and dist((nb["at"][0], nb["at"][2]), (e2["spot"][0] + 0.5, e2["spot"][2] + 0.5)) < 0.8, nb)
                s.cmd(f"setblock {newp['x']} {newp['y']} {newp['z']} air")
                s.wait(6)
                check("(that port is taken away again)", all(q["id"] != newp["id"] for q in boat(s)["ports"]))
            stand(s, x + 0.5, y, z + 0.5, -90)
            st = s.dump()["state"]["upgrades"]
            check("saved with the shack's upgrades (boat_fixup = 5 steps = level 6), the money all spent",
                  st.get("boat_fixup") == 5 and s.dump()["state"]["money"] == 0, (st, s.dump()["state"]["money"]))
            s.cmd("scriptevent ocean:money 5000")
            s.wait(0.5)
            check("a 7th level is refused", port_cmd(s, "buyup fixup")["why"] == "max")
            # (b) every level: the Old Boat at the dock changes at once; its measured speed
            for level in range(1, 7):
                r = port_cmd(s, f"upgrade fixup {level}")
                s.wait(0.3)
                b = next((q for q in boat(s)["boats"] if q["id"] == ob["id"]), None)
                water = G.engine_values(OLD, level)[0]
                check(f"Old Boat level {level}: the boat at the dock has it (ocean:level {level}, underwater_movement {water})",
                      r["level"] == level and b and b["level"] == level and abs(b["water"] - water) < 1e-4, (r, b))
                speed, rows = sail(s, ob["id"], far)
                want = OLD["levels"][level - 1]
                measured[f"oldboat_l{level}"] = round(speed, 2)
                check(f"Old Boat level {level}: {speed:.2f} blocks/s (target {want})", abs(speed - want) <= 0.15 * want, rows)
                check(f"Old Boat level {level}: stays afloat", all(top + 0.0 < q[2] < top + 1.2 for q in rows), [q[2] for q in rows])
            # Faster Engine on top: it multiplies the level's speed
            port_cmd(s, "upgrade engine 3")
            s.wait(0.3)
            speed, rows = sail(s, ob["id"], far, ticks=80)
            want = OLD["levels"][5] * 1.6
            measured["oldboat_l6_engine3"] = round(speed, 2)
            check(f"Old Boat level 6 + Faster Engine 3: {speed:.2f} blocks/s (target {want:.1f})", abs(speed - want) <= 0.15 * want, rows)
            port_cmd(s, "upgrade engine 0")
            # other boats have no levels
            check("the dump: only Old Boats have a level", all((q["level"] is None) == (q["type"] != "old_boat") for q in boat(s)["boats"]),
                  [(q["type"], q["level"]) for q in boat(s)["boats"]])
            # (c) new Old Boats come at the level: Call back after it was lost, a new port, a summoned one
            s.js(f"(E('{ob['id']}').remove(), 1)")
            s.wait(0.5)
            stand(s, x + 0.5, y, z + 0.5, -90)
            r = port_cmd(s, "call")
            ob = port_boat(s, east["id"])
            check("Call back after the Old Boat was lost: the new one is level 6", r == "new" and ob and ob["level"] == 6
                  and abs(ob["water"] - G.engine_values(OLD, 6)[0]) < 1e-4, (r, ob))
            stand(s, x + 0.5, y, z + 36.5, -90)
            r = port_cmd(s, "here")
            newp = boat(s)["ports"][-1] if r and r.get("ok") else None
            nb = port_boat(s, newp["id"]) if newp else None
            check("a new Boat Port's Old Boat is level 6", nb and nb["level"] == 6, (r, nb))
            if newp:
                s.cmd(f"setblock {newp['x']} {newp['y']} {newp['z']} air")
            s.cmd(f"summon ocean:old_boat {x + 20} {top + 1} {z + 34}")
            s.wait(1.5)
            sb = next((q for q in boat(s)["boats"] if q["type"] == "old_boat" and q["port"] is None), None)
            check("a summoned Old Boat is level 6", sb and sb["level"] == 6, sb)
            if sb:
                s.js(f"(E('{sb['id']}').remove(), 1)")
            # (d) the level-6 net
            check(f"its net: {OLD['level_net']} s of sailing (Bigger Nets divide it too)", boat(s)["netSeconds"].get("old_boat") == OLD["level_net"],
                  boat(s)["netSeconds"])
            port_cmd(s, "upgrade nets 2")
            check("... with Bigger Nets 2: half that", boat(s)["netSeconds"].get("old_boat") == OLD["level_net"] / 2, boat(s)["netSeconds"])
            port_cmd(s, "upgrade nets 0")
            port_cmd(s, "netevery 2")
            for level in (5, 6):
                port_cmd(s, f"upgrade fixup {level}")
                t0 = s.js("mc.system.currentTick")
                sail(s, ob["id"], far, ticks=110)
                got = [q for q in boat(s)["perks"]["nets"] if q["boat"] == ob["id"] and q["tick"] > t0]
                if level == 5:
                    check("level 5: no net yet (no catches while sailing)", not got, got)
                else:
                    check("level 6: the net catches while sailing (every 2 s for the test)", len(got) >= 2, got)
                    s.wait(3)   # it glides a little after you let go
                    n = len([q for q in boat(s)["perks"]["nets"] if q["boat"] == ob["id"]])
                    s.wait(4)
                    check("... and nothing while it stands still", len([q for q in boat(s)["perks"]["nets"] if q["boat"] == ob["id"]]) == n, n)
            port_cmd(s, "netevery 0")
            # (e) the lamp: a light block at night where the lamp is; it moves with the boat, goes by day / with the boat
            OB = f"E('{ob['id']}')"
            s.js(f"{OB}.getComponent('minecraft:rideable').ejectRiders()")
            lamp_at = (x + 14.5, top + 0.8, z + 30.5)   # open sea (the other ports' Old Boats get their own lights)
            area = (x + 4, top, z + 24, x + 40, top + 4, z + 37)

            def my_lights():
                return [q for q in boat(s)["lights"] if q["boat"] == ob["id"]]

            def put_boat(at):
                s.js(f"({OB}.teleport({{x: {at[0]}, y: {at[1]}, z: {at[2]}}}, {{rotation: {{x: 0, y: -90}}}}), {OB}.clearVelocity(), 1)")

            def light_count(lid):
                return s.js(f"countBlocks('{lid}', {area[0]}, {area[1]}, {area[2]}, {area[3]}, {area[4]}, {area[5]})")

            put_boat(lamp_at)
            s.wait(1.5)
            d = boat(s)
            b = next(q for q in d["boats"] if q["id"] == ob["id"])
            check("by day: the lamp is off and there are no light blocks", b["lamp"] is False and not d["lights"], (b, d["lights"]))
            s.cmd("time set 18000")
            s.wait(1.5)
            d = boat(s)
            b = next(q for q in d["boats"] if q["id"] == ob["id"])
            mine = [q for q in d["lights"] if q["boat"] == ob["id"]]
            lid = block_id(s, (mine[0]["x"], mine[0]["y"], mine[0]["z"])) if mine else None
            check("at night: the lamp is lit (ocean:lamp) and a light block is put in the air at the lamp",
                  b["lamp"] is True and len(mine) == 1 and lid and lid.startswith("minecraft:light_block")
                  and dist((mine[0]["x"] + 0.5, mine[0]["z"] + 0.5), (b["at"][0], b["at"][2])) < 2
                  and 0 < mine[0]["y"] - b["at"][1] < 3, (b, mine, lid))
            if lid:
                check("... just one", light_count(lid) == 1, light_count(lid))
                first = mine[0]
                put_boat((lamp_at[0] + 10, lamp_at[1], lamp_at[2]))
                s.wait(1.2)
                mine = my_lights()
                check("the boat moves on: the light goes with it (the old one is taken away)",
                      len(mine) == 1 and mine[0]["x"] != first["x"] and block_id(s, (first["x"], first["y"], first["z"])) == "minecraft:air"
                      and block_id(s, (mine[0]["x"], mine[0]["y"], mine[0]["z"])) == lid and light_count(lid) == 1, (first, mine))
                s.cmd("time set 1000")
                s.wait(1.2)
                d = boat(s)
                b = next(q for q in d["boats"] if q["id"] == ob["id"])
                check("day comes: the lamp goes off and the light block is taken away", b["lamp"] is False and not d["lights"]
                      and light_count(lid) == 0, (b, d["lights"]))
                s.cmd("time set 18000")
                s.wait(1.2)
                check("night again: lit again", len(my_lights()) == 1 and light_count(lid) == 1, my_lights())
                port_cmd(s, "upgrade fixup 2")
                s.wait(1.2)
                check("fixed down to level 2 (no lamp): every light is taken away", not boat(s)["lights"] and light_count(lid) == 0, boat(s)["lights"])
                port_cmd(s, "upgrade fixup 3")
                s.wait(1.2)
                check("level 3 at night: lit", len(my_lights()) == 1 and light_count(lid) == 1, my_lights())
                s.js(f"({OB}.remove(), 1)")
                s.wait(1.2)
                check("the boat is gone: its light block is taken away, none left behind", not my_lights() and light_count(lid) == 0,
                      boat(s)["lights"])
                # a block in the way: only air is ever replaced
                stand(s, x + 0.5, y, z + 0.5, -90)
                port_cmd(s, "call")
                ob = port_boat(s, east["id"])
                OB = f"E('{ob['id']}')"
                s.wait(1.5)           # (let the called boat settle: the spot is worked out from where it points)
                spot = s.js(f"(() => {{ const v = {OB}.getViewDirection(), l = {OB}.location; return [Math.floor(l.x + v.x), Math.floor(l.y + 1.5), Math.floor(l.z + v.z)] }})()")
                where = lambda: s.js(f"(() => {{ const v = {OB}.getViewDirection(), l = {OB}.location; return [l.x, l.y, l.z, v.x, v.z].map((n) => Math.round(n * 100) / 100) }})()")
                print("   lamp spot", spot, "boat", where(), flush=True)
                s.cmd(f"fill {spot[0]} {spot[1]} {spot[2]} {spot[0]} {spot[1] + 1} {spot[2]} glass")
                s.wait(1.5)
                print("   ... after the glass: boat", where(), "lights", my_lights(), flush=True)
                check("glass where the lamp's light would go: the glass stays, no light", block_id(s, spot) == "minecraft:glass"
                      and block_id(s, (spot[0], spot[1] + 1, spot[2])) == "minecraft:glass" and not my_lights(),
                      (block_id(s, spot), my_lights()))
                s.cmd(f"fill {spot[0]} {spot[1]} {spot[2]} {spot[0]} {spot[1] + 1} {spot[2]} air")
                s.wait(1.2)
                check("... and once it's gone, the light comes", len(my_lights()) == 1, my_lights())
                s.cmd("time set 6000")
                s.wait(1.2)
                check("by day again nothing is left", not boat(s)["lights"] and light_count(lid) == 0)
            port_cmd(s, "upgrade fixup 1")
            s.wait(0.5)
            ob = port_boat(s, east["id"])
            check("back to level 1: the Old Boat is plain again", ob and ob["level"] == 1, ob)
            boat_id = ob["id"] if ob else boat_id
            east["boat"] = boat_id

        # ------------------------------------------------------------ 6 breaking the post, lost posts, free boats
        if 6 in PARTS and "east2" in ports:
            print("---- 6 the post broken", flush=True)
            p2 = ports["east2"]
            post = (p2["x"], p2["y"], p2["z"])
            # parts 4/5 may have taken the other boats away (/kill): call them home first
            for p in (p2, ports.get("north")):
                if p:
                    stand(s, p["x"] + 0.5, p["y"], p["z"] + 0.5, p["yaw"])
                    port_cmd(s, "call")
            s.wait(1)
            s.js("(S.drops = [], 1)")
            stand(s, post[0] - 1.5, post[1], post[2] + 0.5, -90, pitch=20)
            s.js("clearInv(P.Tester)")
            n_before = len(s.js("boats()"))
            started = s.js(f"P.Tester.breakBlock({{x: {post[0]}, y: {post[1]}, z: {post[2]}}})")
            for _ in range(8):
                s.wait(1)
                if block_id(s, post) != G.BLOCK:
                    break
            s.wait(1)
            print("    breakBlock started:", started)
            gone = block_id(s, post)
            d = boat(s)
            dropped = [r for r in s.js("S.drops") if r[1] == G.ITEM]
            got = s.js("count(P.Tester, 'ocean:old_boat_port')")
            check("a Survival player can break the post", gone != G.BLOCK, gone)
            check("breaking it gives the Old Boat Port back", dropped or got == 1, (dropped, got))
            check("the port is forgotten", all(p["id"] != p2["id"] for p in d["ports"]), [p["id"] for p in d["ports"]])
            check("its (empty) boat is taken away", not [b for b in d["boats"] if b["port"] == p2["id"]] and len(d["boats"]) == n_before - 1,
                  d["boats"])
            if "north" in ports:
                pn = ports["north"]
                s.cmd(f"setblock {pn['x']} {pn['y']} {pn['z']} air")
                s.wait(6)
                d = boat(s)
                check("a post that disappeared (setblock air) is forgotten within 5 s, and its boat goes too",
                      all(p["id"] != pn["id"] for p in d["ports"]) and not [b for b in d["boats"] if b["port"] == pn["id"]], d)
            s.cmd(f"summon ocean:old_boat {x + 12} {top + 1} {z - 6}")
            s.wait(7)
            free = [b for b in boat(s)["boats"] if b["port"] is None]
            check("a summoned boat (no port) is left alone", len(free) == 1, free)

        # ------------------------------------------------------------ errors
        bad = [line for line in s.ocean_errors() if "boat" in line.lower() or "scripting" in line.lower()]
        others = [line for line in s.ocean_errors() if line not in bad]
        check("no content-log errors about the boat / scripts", not bad, "\n".join(bad[:10]))
        if others:
            print(f"    ({len(others)} other content-log lines from the pack, not about the boat; first: {others[0][:200]})")

    print("\nmeasured:", measured)
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed")
    for name, _, detail in failed:
        print("  FAILED:", name, str(detail)[:300])
    return 1 if failed else 0


G_DOCK_LONG = 5   # boat.js DOCK_LONG

if __name__ == "__main__":
    sys.exit(main())
