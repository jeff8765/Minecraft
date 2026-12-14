"""Tests the Fishing Shack's boss battles on a real (throw-away) Bedrock server: Big Pinch the giant crab, Old
Gnasher the giant shark and the Kraken with its arms (scripts/boss.js, tools/ocean/boss_gen.py).

A test sea is built on the flat world: a sandy shore, a shallow shelf (4 deep) and deep water (16 deep).

Usage: python tools/test_ocean_boss.py [server-folder] [port] [parts...]      (default server_villages 19490)
    parts: any of 1-7 (default: all)   1 items + desk   2 calling   3 the crab   4 leaving + restart
                                       5 the shark      6 the Kraken   7 no errors
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean import boss_gen as BG  # noqa: E402
from ocean.upgrades import UPGRADES  # noqa: E402

args = sys.argv[1:]
SERVER = args[0] if args and not args[0].isdigit() else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19490
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 7] or list(range(1, 8))

F, B, ARM = BG.FIGHT, BG.BOSSES, BG.ARM
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail != "" else ""), flush=True)
    return ok


def script(s, ev, text, timeout=15):
    for line in s.script(ev, text, timeout=timeout):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def dbg(s, text, name="Tester"):
    return script(s, "ocean:debug", f"{text} {name}")


def bd(s, text):
    return dbg(s, "boss " + text)


def boss(s):
    return s.dump()["boss"]


def log(s, what=""):
    return bd(s, f"log {what}") or []


def put(s, x, y, z, yaw=-90, pitch=0, name="Tester"):
    s.js(f"(P.{name}.teleport({{x: {x}, y: {y}, z: {z}}}, {{rotation: {{x: {pitch}, y: {yaw}}}}}), 1)")


def hp(s, name="Tester"):
    return s.js(f"hp(P.{name})")


def heal(s, to=20, name="Tester"):
    s.js(f"(P.{name}.getComponent('minecraft:health').setCurrentValue({to}), 1)")


def where(s, name="Tester"):
    return s.js(f"v3(P.{name}.location)")


def wait_for(s, test, seconds, every=0.5):
    """Waits until test(boss dump) is true; returns the dump (or None after `seconds`)."""
    t = 0.0
    while t <= seconds:
        d = boss(s)
        if test(d):
            return d
        s.wait(every)
        t += every
    return None


def yaw_to(a, b):
    return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))


def turn(a, b):
    return abs((a - b + 540) % 360 - 180)


def main():
    with OceanServer(server=SERVER, port=PORT) as s:
        try:
            return run(s)
        except Exception:
            print("---- the server's last lines:")
            print("\n".join(line for line in s.log[-60:] if line.strip()))
            print("---- errors from our packs:")
            print("\n".join(s.ocean_errors()[:20]))
            raise


def run(s):
    s.cmd("scriptevent ocean:shack auto off")
    X0, Z0, TOP, DEPTH = 40, 40, -40, 16
    x, y, z = s.sea(x0=X0, z0=Z0, size=64, depth=DEPTH, top=TOP, shore=12)   # shore middle (51, -38, 72)
    SHELF = 4                                        # the shelf: x 52..67, water 4 deep
    s.cmd(f"fill {X0 + 12} {TOP - DEPTH + 1} {Z0} {X0 + 27} {TOP - SHELF} {Z0 + 63} sand")
    shelf_y = TOP - SHELF + 1                        # where a crab (or a diver) stands on the shelf
    deep_y = TOP - DEPTH + 1                         # ...and on the deep floor
    sea = TOP + 0.9
    zc = z + 0.5
    print("sea: shore", (x, y, z), "shelf floor", shelf_y, "deep floor", deep_y, flush=True)
    s.cmd("gamerule domobspawning false")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("difficulty easy")                         # (peaceful heals too fast to see a boss's hits)
    s.js(f"spawn('Tester', {x + 0.5}, {y}, {zc})")
    s.wait(3)
    bd(s, "anywater on")
    s.js("give(P.Tester, 'ocean:harpoon')")

    def stop():
        if boss(s)["on"]:
            bd(s, "stop")
            s.wait(0.5)

    def bag(item):
        return s.js(f"count(P.Tester, '{item}')")

    def use(item):
        """The Tester uses an item from slot 1 (the harpoon stays in slot 0)."""
        s.js(f"(give(P.Tester, '{item}', 1, 1), 1)")
        s.wait(0.3)
        s.js("(P.Tester.useItemInSlot(1), 1)")
        s.wait(0.6)

    def says():
        return [line for line in s.log[-30:] if "Tester" not in line or True][-30:]

    # ------------------------------------------------------------ 1 items and the desk
    if 1 in PARTS:
        print("---- 1 items and the Shack Desk", flush=True)
        for key in BG.ORDER:
            for part in ("call", "trophy"):
                item = B[key][part]["item"]
                check(f"item {item} exists", s.js(f"new mc.ItemStack('{item}').typeId") == item)
        check("six bosses, each after the one before", [B[k]["needs"] for k in BG.ORDER] == [None] + BG.ORDER[:-1] and len(BG.ORDER) == 6)
        say = bd(s, "buy crab")
        check("no Crab Rattle before the Harpoon upgrade", say and "Harpoon" in say and bag(B["crab"]["call"]["item"]) == 0, say)
        dbg(s, "uplevel harpoon 1")
        s.cmd("scriptevent ocean:money 100 Tester")
        say = bd(s, "buy crab")
        check("refused with too little money", say and "Not enough" in say, say)
        s.cmd("scriptevent ocean:money 1000 Tester")
        m0 = s.dump()["state"]["money"]
        say = bd(s, "buy crab")
        m1 = s.dump()["state"]["money"]
        check("buying the Crab Rattle costs its price and gives one", say is None and m0 - m1 == B["crab"]["call"]["price"]
              and bag(B["crab"]["call"]["item"]) == 1, (say, m0, m1))
        say = bd(s, "buy shark")
        check("the shark's lure is locked until Big Pinch is beaten", say and "Big Pinch" in say and s.dump()["state"]["money"] == m1, say)
        bd(s, "wins crab")
        say = bd(s, "buy shark")
        check("... and can be bought after", say is None and bag(B["shark"]["call"]["item"]) == 1, say)
        say = bd(s, "buy kraken")
        check("the Kraken's horn is locked until Old Gnasher is beaten", say and "Old Gnasher" in say, say)
        bd(s, "wins")
        s.js("clearInv(P.Tester)")
        s.js("give(P.Tester, 'ocean:harpoon')")

    # ------------------------------------------------------------ 2 calling
    if 2 in PARTS:
        print("---- 2 calling a boss", flush=True)
        rattle = B["crab"]["call"]["item"]
        # far from any water
        put(s, x - 40.5, y - 21, zc, yaw=90)         # on the flat ground, 40 blocks from the sea
        s.wait(1)
        say = bd(s, "call crab")
        check("no water: the boss doesn't come, and you are told where it lives", say and "sea" in say and not boss(s)["on"], say)
        use(rattle)
        check("... and the Crab Rattle is not used up", bag(rattle) == 1 and not boss(s)["on"], bag(rattle))
        s.js("clearInv(P.Tester)")
        s.js("give(P.Tester, 'ocean:harpoon')")
        # back on the shore, looking out to sea: only the shallow shelf is in reach
        put(s, x - 10.5, y, zc, yaw=-90)
        s.wait(1)
        say = bd(s, "call shark")
        check("the shark won't come in the shallows", say and "shallow" in say and not boss(s)["on"], say)
        # at the water's edge
        put(s, x + 0.5, y, zc, yaw=-90)
        s.wait(1)
        use(rattle)
        d = boss(s)
        check("using the Crab Rattle at the shore calls Big Pinch", d["on"] and d["key"] == "crab" and d["valid"], {k: d.get(k) for k in ("on", "key", "state", "pos")})
        check("... the rattle is used up", bag(rattle) == 0, bag(rattle))
        check("... it comes up on the shelf's floor, in front of the caller", d["on"] and d["pos"]["y"] == shelf_y
              and 4 <= d["pos"]["x"] - (x + 0.5) <= 23 and abs(d["pos"]["z"] - zc) < 16, d.get("pos"))
        check("... with full health and a health bar's worth of it", d["on"] and d["hp"] == [B["crab"]["health"]] * 2, d.get("hp"))
        ids = s.js("ents('ocean:boss_crab')")
        check("... one crab is in the world", len(ids) == 1, ids)
        say = bd(s, "call crab")
        check("one boss at a time", say and "already" in say and len(s.js("ents('ocean:boss_crab')")) == 1, say)
        stop()
        check("stopped: the crab is gone", not boss(s)["on"] and s.js("ents('ocean:boss_crab')") == [], boss(s).get("last"))

    # ------------------------------------------------------------ 3 the crab
    if 3 in PARTS:
        print("---- 3 Big Pinch, the giant crab", flush=True)
        C = B["crab"]
        put(s, x + 0.5, y, zc, yaw=-90)
        s.wait(1)
        bd(s, "freeze")
        check("called", bd(s, "call crab") is None, boss(s).get("on"))
        cx, cz = x + 12.5, zc
        bd(s, f"put {cx} {shelf_y} {cz} 90")
        bid = boss(s)["id"]
        act = lambda: s.js(f"E('{bid}').getProperty('ocean:act')")
        # walking
        put(s, cx - 9, shelf_y, cz)                 # the Tester stands on the shelf, 9 blocks west of the crab
        s.wait(1)
        bd(s, "state chase")
        bd(s, "rest 200")                           # (no attacks for now)
        bd(s, "freeze off")
        s.wait(2)
        d = boss(s)
        check("the crab walks toward the player along the sea floor", cx - d["pos"]["x"] > 2.5 and abs(d["pos"]["y"] - shelf_y) < 0.4, d["pos"])
        check("... facing them", turn(d["yaw"], yaw_to((d["pos"]["x"], d["pos"]["z"]), (cx - 9, cz))) < 20, d["yaw"])
        loc = s.js(f"v3(E('{bid}').location)")
        check("... and the creature in the world is where the script says", abs(loc[0] - d["pos"]["x"]) < 1.2 and abs(loc[1] - d["pos"]["y"]) < 0.6, (loc, d["pos"]))
        check("... showing its walk", act() == C["acts"].index("walk"), act())
        s.wait(2.5)
        d = boss(s)
        gap = math.hypot(d["pos"]["x"] - (cx - 9), d["pos"]["z"] - cz)
        check("it stops a few blocks from the player", 2.5 <= gap <= 4.0, gap)
        # pinch
        heal(s)
        h0 = hp(s)
        bd(s, "state pinch_windup")
        s.wait(0.4)
        check("pinch: a warning first (its claws open) - no hit yet", act() == C["acts"].index("pinch_windup") and hp(s) == h0, (act(), hp(s)))
        s.wait(1.2)
        hurts = [e for e in log(s, "hurt") if e["by"] == "pinch"]
        check("... then the pinch lands", len(hurts) == 1 and hurts[0]["damage"] == C["pinch"]["damage"] and h0 - hp(s) >= 1, (hurts, h0, hp(s)))
        # slam
        bd(s, "rest 200")
        heal(s)
        h0 = hp(s)
        bd(s, "state slam_windup")
        s.wait(1.0)
        check("slam: a long warning (it rears up)", act() == C["acts"].index("slam_windup") and hp(s) == h0, (act(), hp(s)))
        s.wait(1.6)
        d = boss(s)
        hurts = [e for e in log(s, "hurt") if e["by"] == "slam"]
        check("... the slam hits a player on the floor near it", len(hurts) == 1 and hurts[0]["damage"] == C["slam"]["damage"], hurts)
        check("... and then the crab is tired", d["state"] == "tired" and d["tired"] and act() == C["acts"].index("tired"), (d["state"], d["tired"]))
        b0 = d["hp"][0]
        r = bd(s, "hit")
        s.wait(0.4)
        b1 = boss(s)["hp"][0]
        check("a harpoon hit on a tired boss counts double", r == "boss" and b0 - b1 == F["harpoon"] * F["tired_times"], (r, b0, b1))
        d = wait_for(s, lambda d: d["state"] != "tired", C["slam"]["tired"] + 2)
        check("it gets up again after a few seconds", d is not None and not d["tired"], d and d["state"])
        bd(s, "rest 200")
        b0 = boss(s)["hp"][0]
        r = bd(s, "hit")
        s.wait(0.4)
        b1 = boss(s)["hp"][0]
        check("a harpoon hit takes the normal amount when it is not tired", r == "boss" and b0 - b1 == F["harpoon"], (b0, b1))
        # dodging the slam: high up on a post
        px, pz = cx - 9, cz + 3
        s.cmd(f"fill {int(px // 1)} {shelf_y} {int(pz // 1)} {int(px // 1)} {shelf_y + 2} {int(pz // 1)} glass")
        put(s, px, shelf_y + 3.1, pz)
        s.wait(0.8)
        heal(s)
        h0 = hp(s)
        bd(s, "state slam_windup")
        s.wait(2.6)
        dodged = [e for e in log(s, "dodged") if e["by"] == "slam"]
        hurts = [e for e in log(s, "hurt") if e["by"] == "slam"]
        check("up high (3 blocks) the slam misses", len(dodged) == 1 and len(hurts) == 1 and hp(s) == h0, (dodged, hurts, h0, hp(s), where(s)))
        s.cmd(f"fill {int(px // 1)} {shelf_y} {int(pz // 1)} {int(px // 1)} {shelf_y + 2} {int(pz // 1)} water")
        # the real harpoon
        bd(s, "freeze")
        bd(s, "state chase")                        # (not tired any more)
        bd(s, f"put {cx} {shelf_y} {cz} 90")
        put(s, cx - 8, shelf_y, cz)
        s.wait(1)
        b0 = boss(s)["hp"][0]
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {cx}, {shelf_y + 1.2}, {cz}, 25))", timeout=30)
        s.wait(0.5)
        d = s.dump()
        check("a real harpoon bolt hits the crab and takes its health", d["dive"]["last"]["what"] == "boss" and b0 - d["boss"]["hp"][0] == F["harpoon"],
              (d["dive"]["last"], b0, d["boss"]["hp"]))
        check("... the crab is not caught like a fish", d["boss"]["on"] and len(s.js("ents('ocean:boss_crab')")) == 1)
        # bubbles
        bd(s, "freeze off")
        put(s, cx - 12, shelf_y, cz)
        s.wait(0.8)
        heal(s)
        bd(s, "rest 0")
        bd(s, "state chase")
        d = wait_for(s, lambda d: d["state"] == "spit", 4, 0.3)
        check("far away, the crab spits bubbles instead", d is not None, d and d["state"])
        s.wait(3.2)
        hurts = [e for e in log(s, "hurt") if e["by"] == "bubble"]
        check("... and a bubble that reaches a player stings", 1 <= len(hurts) <= C["spit"]["bubbles"] and hurts[0]["damage"] == C["spit"]["damage"], hurts)
        # angry: the spin
        bd(s, "rest 400")
        bd(s, f"hp {C['health'] // 2 - 5}")
        s.wait(0.5)
        d = boss(s)
        check("at half health it gets angry", d["phase"] == 2 and any(e["what"] == "angry" for e in log(s, "angry")), d["phase"])
        heal(s)
        tossed0 = len(log(s, "toss"))
        bd(s, "state spin_windup")
        s.wait(0.5)
        d = boss(s)
        b0 = d["hp"][0]
        r = bd(s, "hit")
        s.wait(0.3)
        check("spinning: the harpoon bounces off", d["shield"] and r == "shield" and boss(s)["hp"][0] == b0, (d["shield"], r, b0, boss(s)["hp"]))
        check("... and nothing else hurts it either", s.js(f"hurt('{bid}', P.Tester)")[:2] == [b0, b0], s.js(f"hurt('{bid}', P.Tester)"))
        d = wait_for(s, lambda d: d["state"] == "tired", C["spin"]["windup"] + C["spin"]["time"] + 2, 0.4)
        hurts = [e for e in log(s, "hurt") if e["by"] == "spin"]
        check("the spinning crab chases the player and bumps them", len(hurts) >= 1 and hurts[0]["damage"] == C["spin"]["damage"], hurts)
        check("... then it is dizzy: tired, and the shield is down", d is not None and d["tired"] and not d["shield"], d and (d["state"], d["shield"]))
        # tossed, never killed
        bd(s, "freeze")
        bd(s, f"put {cx} {shelf_y} {cz} 90")
        put(s, cx - 3, shelf_y, cz)
        s.wait(0.8)
        b0 = boss(s)["hp"][0]
        s.js(f"(P.Tester.lookAtEntity(E('{bid}')), P.Tester.attackEntity(E('{bid}')), 1)")
        s.wait(0.5)
        b1 = boss(s)["hp"][0]
        check("a punch hurts it too (only players can hurt a boss)", 0 < b0 - b1 <= 3, (b0, b1))
        r = s.js(f"['fall', 'fire', 'drowning', 'lava', 'magic', 'suffocation', 'contact'].map((c) => E('{bid}').applyDamage(50, {{ cause: c }}))")
        s.wait(0.3)
        check("... but the world doesn't (falls, fire, drowning, walls...)", boss(s)["hp"][0] == b1, (r, b1, boss(s)["hp"]))
        heal(s, 3)
        b0 = boss(s)["hp"][0]
        tossed0 = len(log(s, "toss"))
        bd(s, "freeze off")
        bd(s, "state pinch_windup")
        s.wait(1.6)
        t = log(s, "toss")[tossed0:]
        at = where(s)
        d = boss(s)
        check("a hit that would kill tosses the player out of the fight instead", len(t) == 1 and hp(s) >= F["toss_health"]
              and math.hypot(at[0] - cx, at[2] - cz) >= 9, (t, hp(s), at))
        check("... the player is alive, on something or at the surface", s.js("P.Tester.isValid") and at[1] >= sea - 0.5, at)
        check("... and the boss gets some health back", abs(d["hp"][0] - b0 - C["health"] * F["toss_heals"]) < 0.5, (b0, d["hp"]))
        # beaten
        put(s, cx - 8, shelf_y, cz)
        s.wait(0.8)
        bd(s, "freeze")
        bd(s, "hp 5")
        m0 = s.dump()["state"]["money"]
        bd(s, "hit")
        s.wait(2.5)
        d = s.dump()
        check("beaten: the fight is over", not d["boss"]["on"] and d["boss"]["last"]["ended"]["how"] == "won", d["boss"]["last"])
        check("... the win is remembered (for the next boss)", d["boss"]["wins"].get("crab") == 1, d["boss"]["wins"])
        check("... the shack gets the prize, double the first time", d["state"]["money"] - m0 == C["prize"] * 2, (m0, d["state"]["money"]))
        check("... the player gets the trophy and a record", bag(C["trophy"]["item"]) == 1 and d["me"].get("bosses", {}).get("crab", {}).get("wins") == 1,
              (bag(C["trophy"]["item"]), d["me"].get("bosses")))
        s.wait(2)
        check("... and the crab is gone", s.js("ents('ocean:boss_crab')") == [] and not boss(s)["on"], s.js("ents('ocean:boss_crab')"))
        bd(s, "freeze off")

    # ------------------------------------------------------------ 4 going home, and a restart
    if 4 in PARTS:
        print("---- 4 a boss left alone goes home; a restart", flush=True)
        rattle = B["crab"]["call"]["item"]
        s.js("clearInv(P.Tester)")
        s.js("give(P.Tester, 'ocean:harpoon')")
        heal(s)
        put(s, x + 0.5, y, zc, yaw=-90)
        s.wait(1)
        use(rattle)
        d = boss(s)
        check("called with the rattle", d["on"] and bag(rattle) == 0, d.get("on"))
        bid = d.get("id")
        # after a script reload the fight goes on with the same crab
        s.cmd("reload")
        s.wait(5)
        s.js("refind()")
        bd(s, "anywater on")
        d = wait_for(s, lambda d: d["on"], 6)
        check("after a reload the fight goes on with the same crab", d is not None and d["id"] == bid and len(s.js("ents('ocean:boss_crab')")) == 1, d and d["id"])
        # nobody near
        put(s, x - 150.5, y - 21, zc)                # far away (on the flat ground)
        s.cmd(f"tickingarea add {x - 152} 0 {int(zc) - 2} {x - 148} 0 {int(zc) + 2} away")
        s.wait(2)
        d = boss(s)
        check("nobody near: the boss waits", d["on"] and d["players"] == [] and d["alone"] > 0, (d.get("players"), d.get("alone")))
        bd(s, f"alone {F['leave_after'] * 20 - 20}")
        s.wait(2.5)
        d = boss(s)
        check("... and after a while it goes home", not d["on"] and d["last"]["ended"]["how"] == "alone" and s.js("ents('ocean:boss_crab')") == [], d["last"])
        check("... and the caller gets the rattle back", bag(rattle) == 1, bag(rattle))
        s.cmd("tickingarea remove away")
        put(s, x + 0.5, y, zc, yaw=-90)
        s.wait(1)

    # ------------------------------------------------------------ 5 the shark
    if 5 in PARTS:
        print("---- 5 Old Gnasher, the giant shark", flush=True)
        C = B["shark"]
        s.js("clearInv(P.Tester)")
        s.js("give(P.Tester, 'ocean:harpoon')")
        heal(s)
        tx, tz = X0 + 46.5, zc                     # the Tester stands on the deep floor, in the middle of the deep water
        put(s, tx, deep_y, tz)
        s.wait(1.5)
        bd(s, "freeze")
        say = bd(s, "call shark")
        d = boss(s)
        check("the shark comes in deep water", say is None and d["on"] and d["key"] == "shark", (say, d.get("key")))
        check("... under the surface, with its health", d["on"] and d["pos"]["y"] <= sea - 2.3 and d["hp"] == [C["health"]] * 2, (d.get("pos"), d.get("hp")))
        bid = d["id"]
        act = lambda: s.js(f"E('{bid}').getProperty('ocean:act')")
        # circling
        bd(s, "rest 2000")
        bd(s, "freeze off")
        s.wait(3)
        trail = []
        for _ in range(8):
            d = boss(s)
            trail.append((d["pos"]["x"], d["pos"]["y"], d["pos"]["z"]))
            s.wait(0.5)
        far = [math.hypot(p[0] - tx, p[2] - tz) for p in trail]
        swum = sum(math.dist(a, b) for a, b in zip(trail, trail[1:]))
        check("it swims circles round the player", swum > 8 and all(C["circle"]["far"] - 4 <= f_ <= C["circle"]["far"] + 4 for f_ in far[2:]),
              (round(swum, 1), [round(f_, 1) for f_ in far]))
        check("... in the water: under the surface, off the floor", all(deep_y - 0.1 <= p[1] <= sea - 2.3 for p in trail), [p[1] for p in trail])
        loc = s.js(f"v3(E('{bid}').location)")
        d = boss(s)
        check("... and the creature in the world follows", math.dist(loc, (d["pos"]["x"], d["pos"]["y"], d["pos"]["z"])) < 2.5, (loc, d["pos"]))
        # a charge that hits
        heal(s)
        h0 = hp(s)
        bd(s, "state windup")
        s.wait(0.6)
        check("charge: a warning first (it shakes, jaws open)", act() == C["acts"].index("windup") and hp(s) == h0, (act(), hp(s)))
        s.wait(2.4)
        hurts = [e for e in log(s, "hurt") if e["by"] == "charge"]
        check("... then it charges straight at where the player is, and hits", len(hurts) == 1 and hurts[0]["damage"] == C["charge"]["damage"], hurts)
        # a charge that misses: step aside after it has taken aim
        bd(s, "freeze")
        put(s, tx, deep_y, tz)
        bd(s, f"put {tx} {deep_y + 0.3} {tz - 22} 0")
        s.wait(0.8)
        heal(s)
        h0 = hp(s)
        bd(s, "freeze off")
        bd(s, "state windup")
        s.wait(C["charge"]["windup"] + 0.3)
        put(s, tx + 9, deep_y, tz)                 # (it has taken aim; it needs a good second to arrive)
        s.wait(2.5)
        hurts = [e for e in log(s, "hurt") if e["by"] == "charge"]
        dodged = [e for e in log(s, "dodged") if e["by"] == "charge"]
        check("step aside after it takes aim and the charge misses", len(hurts) == 1 and len(dodged) >= 1 and hp(s) == h0, (hurts, dodged, h0, hp(s)))
        # after its charges it is tired
        bd(s, "rest 0")
        d = wait_for(s, lambda d: d["state"] == "tired", 30, 0.5)
        check("after three charges it is tired", d is not None and d["tired"], d and (d["state"], d["charges"]))
        b0 = boss(s)["hp"][0]
        bd(s, "hit")
        s.wait(0.4)
        check("... and a hit counts double", b0 - boss(s)["hp"][0] == F["harpoon"] * F["tired_times"], (b0, boss(s)["hp"]))
        # the harpoon along its long body
        bd(s, "freeze")
        bd(s, "state circle")
        sx, sy, sz = tx, deep_y + 0.3, tz - 10
        bd(s, f"put {sx} {sy} {sz} 90")            # nose to the west (-x), tail to the east
        put(s, tx, deep_y, tz)
        heal(s)
        s.wait(1)
        b0 = boss(s)["hp"][0]
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {sx + 3.2}, {sy + 1.1}, {sz}, 25))", timeout=30)
        s.wait(0.5)
        d = s.dump()
        check("a bolt at its tail (3 blocks behind its middle) still hits", d["dive"]["last"]["what"] == "boss" and b0 - d["boss"]["hp"][0] == F["harpoon"],
              (d["dive"]["last"], b0, d["boss"]["hp"]))
        s.wait(0.8)
        b0 = boss(s)["hp"][0]
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {sx + 7.5}, {sy + 1.1}, {sz}, 25))", timeout=30)
        s.wait(0.5)
        check("... one well behind its tail misses", boss(s)["hp"][0] == b0, (b0, boss(s)["hp"]))
        # tail swipe
        bd(s, f"put {tx + 2.5} {deep_y + 0.3} {tz} 0")
        heal(s)
        bd(s, "freeze off")
        bd(s, "state swipe")
        s.wait(1.2)
        hurts = [e for e in log(s, "hurt") if e["by"] == "swipe"]
        check("too close: a swipe of its tail", len(hurts) == 1 and hurts[0]["damage"] == C["swipe"]["damage"], hurts)
        # angry: the whirlpool
        bd(s, "freeze")
        bd(s, "rest 2000")
        bd(s, f"hp {C['health'] // 2 - 5}")
        put(s, tx, deep_y, tz)
        bd(s, f"put {tx + 7} {deep_y + 0.3} {tz} 0")
        heal(s)
        s.wait(0.8)
        bd(s, "state whirl")                         # (the whirlpool's middle: where the shark is now, 7 blocks east)
        bd(s, "freeze off")
        s.wait(2.0)
        pulls = log(s, "pull")
        at = where(s)
        check("at half health it gets angry", boss(s)["phase"] == 2, boss(s)["phase"])
        check("its whirlpool pulls the player toward the middle", len(pulls) >= 3 and 0.3 < at[0] - tx < 6, (len(pulls), at))
        print("    pulled", round(at[0] - tx, 2), "blocks in", len(pulls), "pulls", flush=True)
        # beaten
        bd(s, "freeze")
        bd(s, "hp 5")
        bd(s, "hit")
        s.wait(2.5)
        d = s.dump()
        check("beaten: Old Gnasher's tooth, and the win is remembered", not d["boss"]["on"] and d["boss"]["wins"].get("shark") == 1
              and bag(C["trophy"]["item"]) == 1, (d["boss"]["last"], d["boss"]["wins"]))
        bd(s, "freeze off")
        s.wait(2)

    # ------------------------------------------------------------ 6 the Kraken
    if 6 in PARTS:
        print("---- 6 the Kraken and its arms", flush=True)
        C = B["kraken"]
        s.js("clearInv(P.Tester)")
        s.js("give(P.Tester, 'ocean:harpoon')")
        heal(s)
        # the Tester stands on a little glass raft at the surface, over the deep water
        tx, tz = X0 + 44.5, zc
        s.cmd(f"fill {int(tx) - 1} {TOP} {int(tz) - 1} {int(tx) + 1} {TOP} {int(tz) + 1} glass")
        put(s, tx, TOP + 1, tz)
        s.wait(1.5)
        say = bd(s, "call kraken")
        d = boss(s)
        check("the Kraken rises over deep water", say is None and d["on"] and d["key"] == "kraken" and d["state"] == "rise", (say, d.get("state")))
        check("... its top just at the surface, shielded", d["on"] and abs(d["pos"]["y"] - (sea - C["under"])) < 0.3 and d["shield"], (d.get("pos"), d.get("shield")))
        bid = d["id"]
        kx, kz = d["pos"]["x"], d["pos"]["z"]
        d = wait_for(s, lambda d: d["state"] == "arms" and len(d["arms"]) > 0, 8, 0.4)
        check("then its arms come up", d is not None and len(d["arms"]) == C["arms"], d and len(d["arms"]))
        arms = d["arms"] if d else []
        near = [math.hypot(a["pos"]["x"] - tx, a["pos"]["z"] - tz) for a in arms]
        check("... near the player, standing in the water", all(ARM["near"][0] - 0.1 <= n <= ARM["near"][1] + 0.1 for n in near)
              and all(abs(a["pos"]["y"] - (sea - ARM["under"])) < 0.3 for a in arms), ([round(n, 1) for n in near], [a["pos"]["y"] for a in arms]))
        check("... and they are creatures in the world", len(s.js("ents('ocean:kraken_arm')")) == C["arms"], s.js("ents('ocean:kraken_arm')"))
        b0 = d["hp"][0]
        r = bd(s, "hit")
        s.wait(0.3)
        check("while its arms are up the Kraken shrugs off the harpoon", r == "shield" and boss(s)["hp"][0] == b0, (r, b0, boss(s)["hp"]))
        # an arm slams
        heal(s)
        d = wait_for(s, lambda d: any(e["what"] == "hurt" and e.get("by") == "arm" for e in d["log"]), 12, 0.4)
        hurts = [e for e in log(s, "hurt") if e["by"] == "arm"]
        print("    arms:", boss(s)["arms"], "rest", boss(s)["rest"], "tester", where(s), flush=True)
        check("an arm leans back, then slams down on the player", len(hurts) >= 1 and hurts[0]["damage"] == ARM["damage"], (hurts, log(s, "dodged")))
        # beating arms
        bd(s, "rest 4000")                          # (no more slams while we count)
        heal(s)
        wait_for(s, lambda d: all(a["state"] == "sway" for a in d["arms"]), 6, 0.4)
        put(s, tx, TOP + 1, tz)                     # (a slam may have knocked the Tester off the raft)
        s.wait(0.8)
        d = boss(s)
        a0 = d["arms"][0]
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {a0['pos']['x']}, {sea + 1.5}, {a0['pos']['z']}, 25))", timeout=30)
        s.wait(0.5)
        d = s.dump()
        hit = next((a for a in d["boss"]["arms"] if a["id"] == a0["id"]), None)
        check("a real harpoon bolt hits an arm", d["dive"]["last"]["what"] == "arm" and hit and hit["hits"] == 1, (d["dive"]["last"], hit))
        b0 = d["boss"]["hp"][0]
        idx = [a["id"] for a in d["boss"]["arms"]].index(a0["id"])
        r = bd(s, f"armhit {idx}")
        s.wait(0.3)
        d = boss(s)
        check("the second hit beats it: it sinks, and the Kraken feels it", r and r["state"] == "sink" and b0 - d["hp"][0] == C["arm_hurts"], (r, b0, d["hp"]))
        s.wait(1.5)
        d = boss(s)
        check("... the beaten arm is gone", len(d["arms"]) == C["arms"] - 1 and len(s.js("ents('ocean:kraken_arm')")) == C["arms"] - 1, len(d["arms"]))
        for _ in range(C["arms"] - 1):
            bd(s, "armhit 0")
            bd(s, "armhit 0")
            s.wait(1.4)
        d = wait_for(s, lambda d: d["state"] == "dizzy", 4, 0.3)
        check("all arms beaten: the Kraken is dizzy, its shield down", d is not None and d["tired"] and not d["shield"] and d["arms"] == [], d and (d["state"], d["shield"]))
        b0 = boss(s)["hp"][0]
        r = bd(s, "hit")
        s.wait(0.4)
        check("... and now the harpoon hurts it, double", r == "boss" and b0 - boss(s)["hp"][0] == F["harpoon"] * F["tired_times"], (r, b0, boss(s)["hp"]))
        d = wait_for(s, lambda d: d["state"] == "arms" and len(d["arms"]) > 0, C["dizzy"] + 6, 0.5)
        check("after a while it shakes it off and calls new arms", d is not None and d["shield"] and len(d["arms"]) == C["arms"] and d["wave"] == 2,
              d and (d["state"], len(d["arms"]), d["wave"]))
        # arms follow a player who goes away
        put(s, tx, deep_y, tz + 22)
        s.wait(ARM["bored"] + ARM["sink"] + ARM["rise"] + 3)
        d = boss(s)
        near = [math.hypot(a["pos"]["x"] - tx, a["pos"]["z"] - (tz + 22)) for a in d["arms"]]
        check("arms left alone go under and come up near the player again", len(near) >= C["arms"] - 1 and all(n <= ARM["near"][1] + 0.5 for n in near),
              [round(n, 1) for n in near])
        fx = [e[0] for e in s.js("effects(P.Tester)")]
        check("nobody drowns in a boss fight: under water all this time, the player can breathe", "water_breathing" in fx and hp(s) > 0, (fx, hp(s)))
        put(s, tx, TOP + 1, tz)
        # angry: ink, more arms
        bd(s, f"hp {C['health'] // 2 - 10}")
        s.wait(0.5)
        check("at half health it gets angry", boss(s)["phase"] == 2, boss(s)["phase"])
        bd(s, "state dizzy 1")
        inked, blind = [], []
        for _ in range(12):
            s.wait(0.25)
            blind = s.js("effects(P.Tester)")
            if any(e[0] == "blindness" for e in blind):
                break
        inked = log(s, "ink")
        check("angry: after being dizzy it squirts ink (you can't see for a moment)", len(inked) >= 1 and any(e[0] == "blindness" for e in blind),
              (inked, blind))
        d = wait_for(s, lambda d: d["state"] == "arms" and len(d["arms"]) > 0, 8, 0.3)
        check("... and calls more arms", d is not None and len(d["arms"]) == C["more_arms"], d and len(d["arms"]))
        # beaten
        bd(s, "state dizzy 20")
        bd(s, "hp 5")
        bd(s, "hit")
        s.wait(2.5)
        d = s.dump()
        check("beaten: the Kraken's eye pearl, and the win is remembered", not d["boss"]["on"] and d["boss"]["wins"].get("kraken") == 1
              and bag(C["trophy"]["item"]) == 1, (d["boss"]["last"], d["boss"]["wins"]))
        s.wait(2)
        check("... no arms and no Kraken left behind", s.js("ents('ocean:kraken_arm')") == [] and s.js("ents('ocean:boss_kraken')") == [],
              (s.js("ents('ocean:kraken_arm')"), s.js("ents('ocean:boss_kraken')")))

    # ------------------------------------------------------------ 7 no errors
    if 7 in PARTS:
        print("---- 7 no errors", flush=True)
        d = boss(s)
        check("the boss script threw no errors", d.get("errors") == 0, d.get("errors"))
        bad = [e for e in s.ocean_errors() if "boss" in e.lower() or "kraken" in e.lower()]
        check("no errors or warnings about the bosses in the log", not bad, bad[:6])

    n = sum(ok for _, ok, _ in results)
    print(f"\n{n} passed, {len(results) - n} failed")
    for name, ok, detail in results:
        if not ok:
            print("FAILED:", name, detail)
    return 0 if n == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
