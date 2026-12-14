"""Tests the Fishing Shack's three HARD bosses on a real (throw-away) Bedrock server: Prickles the giant pufferfish,
the Foggy Dutchman (a ghost ship) and Stormcoil the sea serpent (scripts/boss_more.js, tools/ocean/boss_gen.py).
The first three bosses and everything the fights share: tools/test_ocean_boss.py.

A test sea is built on the flat world: 68 x 80 blocks of water 16 deep, with a glass raft at the surface and two
little glass steps in mid-water for the Tester to stand on.

Usage: python tools/test_ocean_boss_more.py [server-folder] [port] [parts...]      (default server_villages 19490)
    parts: any of 1-5 (default: all)   1 items + desk   2 Prickles   3 the Foggy Dutchman   4 Stormcoil   5 no errors
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean import boss_gen as BG  # noqa: E402
import test_ocean_boss as TB  # noqa: E402
from test_ocean_boss import check, dbg, bd, boss, log, put, hp, heal, where, wait_for, yaw_to, turn  # noqa: E402

args = sys.argv[1:]
SERVER = args[0] if args and not args[0].isdigit() else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19490
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 5] or list(range(1, 6))

F, B, P = BG.FIGHT, BG.BOSSES, BG.PARTS
SHOT, WISP, BODY, TAIL = (P[k]["id"] for k in ("shot", "wisp", "serpent_body", "serpent_tail"))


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
    x, y, z = s.sea(x0=X0, z0=Z0, size=80, depth=DEPTH, top=TOP, shore=12)    # deep water: x 52..119, z 40..119
    sea = TOP + 0.9
    deep_y = TOP - DEPTH + 1                          # where a diver stands on the sea floor
    tx, tz = 86.5, 80.5                               # the Tester's place: the middle of the water
    ix, iz = int(tx), int(tz)
    raft_y = TOP + 1                                  # standing on the glass raft at the surface
    s.cmd(f"fill {ix - 1} {TOP} {iz - 1} {ix + 1} {TOP} {iz + 1} glass")
    low_y, high_y = TOP - 9, TOP - 5                  # standing on the two glass steps in mid-water (same column)
    s.cmd(f"setblock {ix} {low_y - 1} {iz} glass")
    s.cmd(f"setblock {ix} {high_y - 1} {iz} glass")
    print("sea: surface", sea, "floor", deep_y, "tester", (tx, tz), flush=True)
    s.cmd("gamerule domobspawning false")
    s.cmd("gamerule dodaylightcycle false")
    s.cmd("difficulty easy")                          # (peaceful heals too fast to see a boss's hits)
    s.js(f"spawn('Tester', {tx}, {raft_y}, {tz})")
    s.wait(3)
    bd(s, "anywater on")
    s.js("give(P.Tester, 'ocean:harpoon')")

    def stop():
        if boss(s)["on"]:
            bd(s, "stop")
            s.wait(0.5)

    def bag(item):
        return s.js(f"count(P.Tester, '{item}')")

    def ents(kind):
        return s.js(f"ents('{kind}')")

    def hurts(by):
        return [e for e in log(s, "hurt") if e.get("by") == by]

    def notes(what):
        return log(s, what)

    def mode(m):
        s.cmd(f"gamemode {m} Tester")
        s.wait(0.3)

    def act_of(bid):
        return s.js(f"E('{bid}').getProperty('ocean:act')")

    def call(key, at_y):
        """The Tester (looking east) calls a boss, frozen; returns its dump."""
        stop()
        mode("survival")
        heal(s)
        put(s, tx, at_y, tz, yaw=-90)
        s.wait(1.2)
        bd(s, "freeze")
        bd(s, "calm")
        say = bd(s, f"call {key}")
        return say, boss(s)

    def win(key):
        """Beats the boss that is out; returns the dump after."""
        mode("survival")
        heal(s)
        bd(s, "freeze")
        m0 = s.dump()["state"]["money"]
        bd(s, "state " + ("sail" if key == "ship" else "swim" if key == "puffer" else "weave"))
        bd(s, "hp 5")
        bd(s, "hit")
        s.wait(2.5)
        d = s.dump()
        bd(s, "freeze off")
        return d, m0

    # ------------------------------------------------------------ 1 items and the desk
    if 1 in PARTS:
        print("---- 1 items and the Shack Desk", flush=True)
        for key in BG.ORDER[3:]:
            for part in ("call", "trophy"):
                item = B[key][part]["item"]
                check(f"item {item} exists", s.js(f"new mc.ItemStack('{item}').typeId") == item)
        check("the hard ones come after the Kraken, in order", [B[k]["needs"] for k in BG.ORDER[3:]] == ["kraken", "puffer", "ship"])
        check("each is harder than the one before: more health, a dearer call, a bigger prize",
              all(B[a]["health"] < B[b]["health"] and B[a]["call"]["price"] < B[b]["call"]["price"] and B[a]["prize"] < B[b]["prize"]
                  for a, b in zip(BG.ORDER, BG.ORDER[1:])))
        dbg(s, "uplevel harpoon 1")
        s.cmd("scriptevent ocean:money 30000 Tester")
        bd(s, "wins crab shark")
        say = bd(s, "buy puffer")
        check("the Bubble Whistle is locked until the Kraken is beaten", say and "Kraken" in say and bag(B["puffer"]["call"]["item"]) == 0, say)
        bd(s, "wins crab shark kraken")
        m0 = s.dump()["state"]["money"]
        say = bd(s, "buy puffer")
        m1 = s.dump()["state"]["money"]
        check("... and can be bought after, for its price", say is None and m0 - m1 == B["puffer"]["call"]["price"]
              and bag(B["puffer"]["call"]["item"]) == 1, (say, m0, m1))
        say = bd(s, "buy ship")
        check("the Ghost Lantern is locked until Prickles is beaten", say and "Prickles" in say, say)
        say = bd(s, "buy serpent")
        check("the Storm Conch is locked until the ghost ship is beaten", say and "Dutchman" in say, say)
        bd(s, "wins crab shark kraken puffer ship")
        say = bd(s, "buy serpent")
        check("... and can be bought after", say is None and bag(B["serpent"]["call"]["item"]) == 1, say)
        # using the real call item
        put(s, tx, raft_y, tz, yaw=-90)
        s.wait(1)
        whistle = B["puffer"]["call"]["item"]
        s.js("clearInv(P.Tester)")
        s.js(f"(give(P.Tester, '{whistle}', 2, 1), 1)")
        s.wait(0.3)
        bd(s, "freeze")
        s.js("(P.Tester.useItemInSlot(1), 1)")
        s.wait(0.6)
        d = boss(s)
        check("using the Bubble Whistle over deep water calls Prickles (and uses one up)", d["on"] and d["key"] == "puffer" and bag(whistle) == 1,
              (d.get("key"), bag(whistle)))
        stop()
        bd(s, "freeze off")
        bd(s, "wins")
        s.js("clearInv(P.Tester)")
        s.js("give(P.Tester, 'ocean:harpoon')")

    # ------------------------------------------------------------ 2 Prickles, the giant pufferfish
    if 2 in PARTS:
        print("---- 2 Prickles, the giant pufferfish", flush=True)
        C = B["puffer"]
        say, d = call("puffer", low_y)
        check("Prickles comes in deep water", say is None and d["on"] and d["key"] == "puffer", (say, d.get("key")))
        check("... under the surface, with its health", d["on"] and d["pos"]["y"] <= sea - 3 and d["hp"] == [C["health"]] * 2, (d.get("pos"), d.get("hp")))
        bid = d["id"]
        bd(s, "freeze off")
        s.wait(5)
        d = boss(s)
        gap = math.hypot(d["pos"]["x"] - tx, d["pos"]["z"] - tz)
        check("it keeps its distance from the player, level with them", abs(gap - C["keep"]) < 2.5 and abs(d["pos"]["y"] - (low_y - 0.6)) < 1.0, (round(gap, 1), d["pos"]))
        check("... facing them", turn(d["yaw"], yaw_to((d["pos"]["x"], d["pos"]["z"]), (tx, tz))) < 25, d["yaw"])
        loc = s.js(f"v3(E('{bid}').location)")
        check("... and the creature in the world is where the script says", math.dist(loc, (d["pos"]["x"], d["pos"]["y"], d["pos"]["z"])) < 1.5, (loc, d["pos"]))
        # a fan of spikes
        heal(s)
        h0 = hp(s)
        bd(s, "state aim")
        s.wait(0.4)
        check("spikes: a warning first (it shivers) - nothing flies yet", act_of(bid) == C["acts"].index("aim") and not notes("fan") and ents(SHOT) == [], (act_of(bid), notes("fan")))
        s.wait(0.9)
        fans = notes("fan")
        n = len(ents(SHOT))
        check("... then a fan of spikes flies out", len(fans) == 1 and fans[0]["n"] == C["shoot"]["spikes"] and 1 <= n <= C["shoot"]["spikes"], (fans, n))
        s.wait(1.2)
        hs = hurts("spike")
        check("... and the one aimed at the player stings", len(hs) >= 1 and hs[0]["damage"] == C["shoot"]["damage"] and hp(s) < h0, (hs, h0, hp(s)))
        s.wait(C["shoot"]["life"] + 0.5)
        check("spikes that hit nothing are gone after a moment", ents(SHOT) == [] and boss(s)["shots"] == 0, (ents(SHOT), boss(s)["shots"]))
        # puffed up: the shield, and the flat ring of spikes (dodged from above)
        heal(s)
        h0 = hp(s)
        n0 = len(hurts("burst"))
        bd(s, "state puff")
        s.wait(0.4)
        d = boss(s)
        b0 = d["hp"][0]
        r = bd(s, "hit")
        s.wait(0.3)
        check("puffing up: nothing hurts it", d["shield"] and act_of(bid) == C["acts"].index("puff") and r == "shield" and boss(s)["hp"][0] == b0, (d["shield"], r, b0))
        put(s, tx, high_y, tz)                       # the Tester swims up: 4 blocks above it
        s.wait(C["puff"]["windup"] + C["burst"]["at"] - 0.7 + 0.35)
        bursts = notes("burst")
        n = len(ents(SHOT))
        check("then it bursts: a ring of spikes all round", len(bursts) == 1 and bursts[0]["n"] == 0 and n == C["burst"]["spikes"], (bursts, n))
        s.wait(1.5)
        check("... flat, at its own height: 4 blocks above it you are safe", len(hurts("burst")) == n0, hurts("burst"))
        # then it rolls after the player
        d = wait_for(s, lambda d: any(e["what"] == "hurt" and e.get("by") == "bounce" for e in d["log"]), C["bounce"]["time"] + 1, 0.3)
        mode("creative")                             # (one bump is enough)
        hs = hurts("bounce")
        fx = [e[0] for e in s.js("effects(P.Tester)")]
        check("then it rolls after the player like a spiky ball: a bump hurts", len(hs) >= 1 and hs[0]["damage"] == C["bounce"]["damage"], hs)
        check("... and slows them down", "slowness" in fx, fx)
        d = wait_for(s, lambda d: d["state"] == "tired", C["bounce"]["time"] + 2, 0.4)
        check("after that it lets its air out: tired, the shield down", d is not None and d["tired"] and not d["shield"], d and (d["state"], d["shield"]))
        b0 = boss(s)["hp"][0]
        r = bd(s, "hit")
        s.wait(0.4)
        check("... and a hit counts double", r == "boss" and b0 - boss(s)["hp"][0] == F["harpoon"] * F["tired_times"], (r, b0, boss(s)["hp"]))
        d = wait_for(s, lambda d: d["state"] == "swim", C["tired"] + 2, 0.4)
        check("then it swims again", d is not None and not d["tired"], d and d["state"])
        # close by and level, the ring always hits
        mode("survival")
        bd(s, "freeze")
        put(s, tx, low_y, tz)
        bd(s, f"put {tx + 3} {low_y - 0.6} {tz} 90")
        s.wait(0.8)
        heal(s)
        n0 = len(hurts("burst"))
        bd(s, "state puff")
        bd(s, "freeze off")
        s.wait(C["puff"]["windup"] + C["burst"]["at"] + 0.4)
        hs = hurts("burst")[n0:]
        bd(s, "state swim")                          # (no rolling this time)
        check("close by and level with it, the ring of spikes hits", len(hs) >= 1 and hs[0]["damage"] == C["burst"]["damage"], hs)
        # angry: a second burst, tilted up and down
        s.wait(C["burst"]["life"] + 0.3)
        bd(s, "freeze")
        put(s, tx, low_y, tz)
        bd(s, f"put {tx + 6} {low_y - 0.6} {tz} 90")
        bd(s, f"hp {C['health'] // 2 - 5}")
        heal(s)
        s.wait(0.6)
        bd(s, "freeze off")
        s.wait(0.3)
        check("at half health it gets angry", boss(s)["phase"] == 2, boss(s)["phase"])
        h0 = hp(s)
        n0, k0 = len(hurts("burst")), len(notes("burst"))
        bd(s, "state puff2")
        s.wait(C["puff"]["windup"] + C["burst"]["at"] + 0.35)
        bursts = notes("burst")[k0:]
        n = len(ents(SHOT))
        check("angry: it puffs up a second time and bursts up and down (two tilted rings)", len(bursts) == 1 and bursts[0]["n"] == 1
              and n == 2 * C["burst"]["spikes"], (bursts, n))
        s.wait(1.5)
        check("... level with it you are safe this time", len(hurts("burst")) == n0, hurts("burst")[n0:])
        bd(s, "state swim")
        # by itself: fans, then puff, burst, bounce, tired
        mode("creative")
        k0 = len(notes("fan"))
        bd(s, "calm off")
        bd(s, "rest 0")
        d = wait_for(s, lambda d: d["state"] == "puff", 16, 0.4)
        fans = notes("fan")[k0:]
        check("left to itself it shoots a few rounds of fans (angry: more spikes), then puffs up",
              d is not None and len(fans) >= C["shoot"]["before_puff"] and all(e["n"] == C["shoot"]["more"] for e in fans), (d and d["state"], fans))
        d = wait_for(s, lambda d: d["state"] == "tired", 2 * (C["puff"]["windup"] + C["burst"]["time"]) + C["bounce"]["time"] + 3, 0.4)
        check("... and ends up tired", d is not None and d["bursts"] == 2, d and (d["state"], d["bursts"]))
        bd(s, "calm")
        # beaten
        d, m0 = win("puffer")
        check("beaten: Prickles' spike, the prize (double the first time), and the win is remembered",
              not d["boss"]["on"] and d["boss"]["wins"].get("puffer") == 1 and bag(C["trophy"]["item"]) == 1
              and d["state"]["money"] - m0 == C["prize"] * 2, (d["boss"]["last"], d["boss"]["wins"], d["state"]["money"] - m0))
        s.wait(1.5)
        check("... no pufferfish and no spikes left behind", ents(C["id"]) == [] and ents(SHOT) == [], (ents(C["id"]), ents(SHOT)))

    # ------------------------------------------------------------ 3 the Foggy Dutchman
    if 3 in PARTS:
        print("---- 3 the Foggy Dutchman, a ghost ship", flush=True)
        C = B["ship"]
        s.js("clearInv(P.Tester)")
        s.js("give(P.Tester, 'ocean:harpoon')")
        say, d = call("ship", raft_y)
        check("the ghost ship comes over deep water", say is None and d["on"] and d["key"] == "ship", (say, d.get("key")))
        check("... floating: its keel a little under the surface, with its health", d["on"] and abs(d["pos"]["y"] - (sea - C["draft"])) < 0.05
              and d["hp"] == [C["health"]] * 2, (d.get("pos"), d.get("hp")))
        bid = d["id"]
        bd(s, "next 100000")
        bd(s, "freeze off")
        s.wait(4)
        trail = []
        for _ in range(8):
            d = boss(s)
            trail.append((d["pos"]["x"], d["pos"]["y"], d["pos"]["z"], d["yaw"]))
            s.wait(0.5)
        far = [math.hypot(p[0] - tx, p[2] - tz) for p in trail]
        sailed = sum(math.dist(a[:3], b[:3]) for a, b in zip(trail, trail[1:]))
        check("it sails circles round the player", sailed > 5 and all(abs(f_ - C["circle"]["far"]) <= 4 for f_ in far[2:]), (round(sailed, 1), [round(f_, 1) for f_ in far]))
        check("... on the surface", all(abs(p[1] - (sea - C["draft"])) < 0.05 for p in trail), [p[1] for p in trail])
        side = [turn(p[3], yaw_to((p[0], p[2]), (tx, tz))) for p in trail[3:]]
        check("... side on to them (its cannons point at you)", all(50 <= a <= 130 for a in side), [round(a) for a in side])
        # a broadside
        heal(s)
        h0 = hp(s)
        bd(s, "state aim")
        s.wait(0.5)
        check("cannons: a warning first (its ports open) - nothing flies yet", act_of(bid) == C["acts"].index("aim") and not notes("broadside") and ents(SHOT) == [],
              (act_of(bid), notes("broadside")))
        s.wait(C["broadside"]["windup"] - 0.5 + 0.35)
        d = boss(s)
        balls = d["balls"]
        on_me = [b for b in balls if math.hypot(b["to"]["x"] - tx, b["to"]["z"] - tz) < 0.8]
        check("... then it fires: cannonballs on their way to rings on the water", len(notes("broadside")) == 1 and len(balls) == C["broadside"]["balls"]
              and len(ents(SHOT)) == C["broadside"]["balls"], (balls, len(ents(SHOT))))
        check("... one ring is on the player (just one), the others within reach of them", len(on_me) == 1
              and all(math.hypot(b["to"]["x"] - tx, b["to"]["z"] - tz) <= C["broadside"]["spread"] + 0.1 for b in balls), balls)
        check("... and nobody is hurt while they fly", hp(s) == h0, (h0, hp(s)))
        s.wait(C["broadside"]["fly"] + 0.4)
        hs = hurts("cannon")
        check("where a ball comes down it hurts", len(hs) >= 1 and hs[0]["damage"] == C["broadside"]["damage"] and len(notes("splash")) == C["broadside"]["balls"],
              (hs, notes("splash")))
        check("... and the cannonballs are gone", ents(SHOT) == [] and boss(s)["balls"] == [], ents(SHOT))
        # deep under the water the cannonballs can't reach
        put(s, tx, deep_y, tz)
        s.wait(1.0)
        heal(s)
        n0 = len(hurts("cannon"))
        bd(s, "state aim")
        s.wait(C["broadside"]["windup"] + C["broadside"]["fly"] + 0.8)
        dodged = [e for e in notes("dodged") if e["by"] == "cannon"]
        check("deep under the water (16 blocks) the cannonballs can't reach you", len(dodged) >= 1 and len(hurts("cannon")) == n0, (dodged, hurts("cannon")[n0:]))
        # it sinks, follows the player, and bursts up under them
        put(s, tx, raft_y, tz)
        s.wait(1.0)
        heal(s)
        bd(s, "state sink")
        s.wait(0.5)
        d = boss(s)
        b0 = d["hp"][0]
        r = bd(s, "hit")
        s.wait(0.2)
        check("it sinks under the waves: nothing hurts it now", d["shield"] and act_of(bid) == C["acts"].index("sink") and r == "shield" and boss(s)["hp"][0] == b0,
              (d["shield"], r))
        d = wait_for(s, lambda d: d["state"] == "under", C["dive"]["sink"] + 1, 0.2)
        check("... all the way under", d is not None and d["hidden"] and d["shield"], d and (d["state"], d["hidden"]))
        s.wait(C["dive"]["follow"] - 0.3)
        d = boss(s)
        gap = math.hypot(d["pos"]["x"] - tx, d["pos"]["z"] - tz)
        check("under the water it slides beneath the player", d["state"] == "under" and gap < 1.5, (d["state"], round(gap, 1)))
        d = wait_for(s, lambda d: d["state"] == "tired", C["dive"]["lock"] + C["dive"]["rise"] + 2, 0.3)
        hs = hurts("burst")
        check("then it bursts up under them", len(hs) == 1 and hs[0]["damage"] == C["dive"]["damage"] and len(notes("rose")) == 1, (hs, notes("rose")))
        check("... and is stuck: tired, the shield down", d is not None and d["tired"] and not d["shield"] and not d["hidden"], d and (d["state"], d["shield"]))
        b0 = boss(s)["hp"][0]
        r = bd(s, "hit")
        s.wait(0.4)
        check("... a hit counts double", r == "boss" and b0 - boss(s)["hp"][0] == F["harpoon"] * F["tired_times"], (r, b0, boss(s)["hp"]))
        d = wait_for(s, lambda d: d["state"] == "sail", C["dive"]["tired"] + 2, 0.4)
        check("then it sails on", d is not None and not d["tired"], d and d["state"])
        bd(s, "next 100000")
        # get away from the bubbles and it misses
        put(s, tx, raft_y, tz)
        s.wait(1.0)
        heal(s)
        h0 = hp(s)
        bd(s, "state under")
        s.wait(C["dive"]["follow"] + 0.3)              # (it has stopped under the raft)
        put(s, tx + 9, raft_y, tz)
        d = wait_for(s, lambda d: d["state"] == "tired", C["dive"]["lock"] + C["dive"]["rise"] + 2, 0.3)
        check("get away from the bubbles in time and it misses", d is not None and len(hurts("burst")) == 1 and hp(s) == h0, (hurts("burst"), h0, hp(s)))
        # the harpoon along its hull
        bd(s, "freeze")
        bd(s, "state sail")
        hx, hy, hz = tx + 8, sea - C["draft"], tz
        bd(s, f"put {hx} {hy} {hz} 0")                # bow to the south (+z), 8 blocks east of the raft
        put(s, tx, raft_y, tz)
        heal(s)
        s.wait(1.0)
        b0 = boss(s)["hp"][0]
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {hx}, {hy + 2.5}, {hz + 5}, 25))", timeout=30)
        s.wait(0.5)
        d = s.dump()
        check("a bolt at its bow (5 blocks from its middle) hits", d["dive"]["last"]["what"] == "boss" and b0 - d["boss"]["hp"][0] == F["harpoon"],
              (d["dive"]["last"], b0, d["boss"]["hp"]))
        s.wait(0.8)
        b0 = boss(s)["hp"][0]
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {hx}, {hy + 2.5}, {hz + 12}, 25))", timeout=30)
        s.wait(0.5)
        check("... one well past its bow misses", boss(s)["hp"][0] == b0, (b0, boss(s)["hp"], s.dump()["dive"]["last"]))
        # angry: ghost wisps
        bd(s, f"hp {C['health'] // 2 - 5}")
        bd(s, "freeze off")
        s.wait(0.5)
        check("at half health it gets angry", boss(s)["phase"] == 2, boss(s)["phase"])
        heal(s)
        n = bd(s, "wisps")
        d = boss(s)
        check("angry: it sends ghost wisps", n == C["wisps"]["count"] and len(d["wisps"]) == n and len(ents(WISP)) == n, (n, d["wisps"]))

        def wisp_far(d):
            return sorted(math.dist((w["pos"]["x"], w["pos"]["y"], w["pos"]["z"]), (tx, raft_y + 0.9, tz)) for w in d["wisps"] if not w["popped"])
        f0 = wisp_far(d)
        d = wait_for(s, lambda d: d["wisps"] and wisp_far(d)[0] < 6.5, 8, 0.25)
        check("... that swim slowly after the player", d is not None and wisp_far(d)[0] < f0[0] - 2, (f0, d and wisp_far(d)))
        bd(s, "freeze")
        d = boss(s)
        w = min((w for w in d["wisps"] if not w["popped"]), key=lambda w: math.dist((w["pos"]["x"], w["pos"]["y"], w["pos"]["z"]), (tx, raft_y + 0.9, tz)))
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {w['pos']['x']}, {w['pos']['y'] + 0.5}, {w['pos']['z']}, 20))", timeout=30)
        s.wait(0.3)
        last = s.dump()["dive"]["last"]
        bd(s, "freeze off")
        s.wait(0.8)
        d = boss(s)
        check("a harpoon bolt pops a wisp", last["what"] == "wisp" and len(d["wisps"]) == n - 1 and len(notes("wisp_popped")) == 1, (last, d["wisps"]))
        d = wait_for(s, lambda d: any(e["what"] == "hurt" and e.get("by") == "wisp" for e in d["log"]), 8, 0.3)
        hs = hurts("wisp")
        check("a wisp that reaches the player stings (and is gone)", len(hs) >= 1 and hs[0]["damage"] == C["wisps"]["damage"], hs)
        s.wait(C["wisps"]["life"] - 4)
        check("... and after a while they are all gone", boss(s)["wisps"] == [] and ents(WISP) == [], (boss(s)["wisps"], ents(WISP)))
        # angry: it goes down twice
        mode("creative")
        put(s, tx, raft_y, tz)
        k0 = len(notes("rose"))
        bd(s, "state sink")
        d = wait_for(s, lambda d: d["state"] == "tired", 2 * (C["dive"]["sink"] + C["dive"]["follow"] + C["dive"]["lock"] + C["dive"]["rise"]) + 3, 0.4)
        check("angry: it goes down and bursts up twice before it is stuck", d is not None and d["dives"] == 2 and len(notes("rose")) - k0 == 2,
              (d and (d["state"], d["dives"]), len(notes("rose")) - k0))
        # by itself: broadsides (five balls now), then down it goes
        d = wait_for(s, lambda d: d["state"] == "sail", C["dive"]["tired"] + 2, 0.4)
        k0 = len(notes("broadside"))
        bd(s, "calm off")
        bd(s, "rest 0")
        bd(s, "next 0")
        d = wait_for(s, lambda d: d["state"] == "sink", C["broadside"]["before_dive"] * (C["broadside"]["fast_every"][1] + 2) + 4, 0.4)
        check("left to itself it fires a few broadsides, then sinks", d is not None and len(notes("broadside")) - k0 == C["broadside"]["before_dive"],
              (d and d["state"], len(notes("broadside")) - k0))
        bd(s, "calm")
        wait_for(s, lambda d: d["state"] == "tired", 16, 0.5)
        # beaten
        d, m0 = win("ship")
        check("beaten: the ghost captain's wheel, the prize, and the win is remembered",
              not d["boss"]["on"] and d["boss"]["wins"].get("ship") == 1 and bag(C["trophy"]["item"]) == 1
              and d["state"]["money"] - m0 == C["prize"] * 2, (d["boss"]["last"], d["boss"]["wins"], d["state"]["money"] - m0))
        s.wait(1.5)
        check("... no ship, cannonballs or wisps left behind", ents(C["id"]) == [] and ents(SHOT) == [] and ents(WISP) == [], (ents(C["id"]), ents(SHOT), ents(WISP)))

    # ------------------------------------------------------------ 4 Stormcoil, the sea serpent
    if 4 in PARTS:
        print("---- 4 Stormcoil, the sea serpent", flush=True)
        C = B["serpent"]
        s.js("clearInv(P.Tester)")
        s.js("give(P.Tester, 'ocean:harpoon')")
        say, d = call("serpent", low_y)
        check("the sea serpent comes over the deep sea", say is None and d["on"] and d["key"] == "serpent", (say, d.get("key")))
        bid = d["id"]
        parts = d.get("parts", [])
        kinds = [p["kind"] for p in parts]
        check("its body: ten pieces and a tail, creatures of their own", kinds == ["body"] * C["pieces"] + ["tail"] and all(p["valid"] for p in parts)
              and len(ents(BODY)) == C["pieces"] and len(ents(TAIL)) == 1, (kinds, len(ents(BODY)), len(ents(TAIL))))

        def chain(d):
            pts = [(d["pos"]["x"], d["pos"]["y"], d["pos"]["z"])] + [(p["pos"]["x"], p["pos"]["y"], p["pos"]["z"]) for p in d["parts"]]
            return [math.dist(a, b) for a, b in zip(pts, pts[1:])]
        gaps = chain(d)
        check("... laid out behind its head", abs(gaps[0] - C["neck"]) < 0.2 and all(abs(g - C["gap"]) < 0.2 for g in gaps[1:-1])
              and abs(gaps[-1] - C["tail_gap"]) < 0.2, [round(g, 2) for g in gaps])
        bd(s, "state weave 600")
        bd(s, "freeze off")
        s.wait(7)
        trail = []
        for _ in range(8):
            d = boss(s)
            trail.append((d["pos"]["x"], d["pos"]["y"], d["pos"]["z"]))
            s.wait(0.5)
        far = [math.hypot(p[0] - tx, p[2] - tz) for p in trail]
        swum = sum(math.dist(a, b) for a, b in zip(trail, trail[1:]))
        check("it swims a wavy circle round the player", swum > 10 and all(abs(f_ - C["weave"]["far"]) <= 4 for f_ in far[2:])
              and max(p[1] for p in trail) - min(p[1] for p in trail) > 0.8, (round(swum, 1), [round(f_, 1) for f_ in far], [p[1] for p in trail]))
        check("... in the water: under the surface, off the floor", all(deep_y - 0.1 <= p[1] <= sea - 2.5 for p in trail), [p[1] for p in trail])
        d = boss(s)
        gaps = chain(d)
        check("its body follows the way its head swam, piece after piece", abs(gaps[0] - C["neck"]) < 0.6 and all(0.8 <= g <= C["gap"] + 0.4 for g in gaps[1:-1])
              and abs(gaps[-1] - C["tail_gap"]) < 0.7, [round(g, 2) for g in gaps])
        p5 = d["parts"][5]
        loc = s.js(f"v3(E('{p5['id']}').location)")
        check("... and the pieces in the world are where the script says", math.dist(loc, (p5["pos"]["x"], p5["pos"]["y"], p5["pos"]["z"])) < 1.5, (loc, p5["pos"]))
        rot = s.js(f"(() => {{ const r = E('{p5['id']}').getRotation(); return [r.x, r.y]; }})()")
        print("    piece 5 rotation (pitch, yaw):", rot, " head pitch:", d.get("pitch"), flush=True)
        # the harpoon: its body takes little, its head the full hit
        bd(s, "freeze")
        d = boss(s)
        near = min(d["parts"][2:10], key=lambda p: math.dist((p["pos"]["x"], p["pos"]["y"], p["pos"]["z"]), (tx, low_y, tz)))
        b0 = d["hp"][0]
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {near['pos']['x']}, {near['pos']['y'] + 1.1}, {near['pos']['z']}, 25))", timeout=30)
        s.wait(0.5)
        d = s.dump()
        check("a real harpoon bolt on its body takes only a little", d["dive"]["last"]["what"] == "body" and b0 - d["boss"]["hp"][0] == C["body_hit"],
              (d["dive"]["last"], b0, d["boss"]["hp"]))
        b0 = d["boss"]["hp"][0]
        r = bd(s, "hit")
        s.wait(0.4)
        check("... a hit on its head the full amount", r == "boss" and b0 - boss(s)["hp"][0] == F["harpoon"], (r, b0, boss(s)["hp"]))
        s.wait(0.5)
        b0 = boss(s)["hp"][0]
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {boss(s)['pos']['x']}, {boss(s)['pos']['y'] + 1.5}, {boss(s)['pos']['z']}, 25))", timeout=30)
        s.wait(0.5)
        d = s.dump()
        check("... and so does a real bolt on its head", d["dive"]["last"]["what"] == "boss" and b0 - d["boss"]["hp"][0] == F["harpoon"],
              (d["dive"]["last"], b0, d["boss"]["hp"]))
        s.wait(0.5)
        d = boss(s)
        b0 = d["hp"][0]
        snout = C["head_hit"]["snout"] - 0.1          # (the model's snout pokes out of the head's box)
        sx, sz = d["pos"]["x"] - math.sin(math.radians(d["yaw"])) * snout, d["pos"]["z"] + math.cos(math.radians(d["yaw"])) * snout
        s.js(f"(P.Tester.selectedSlotIndex = 0, shoot(P.Tester, {sx}, {d['pos']['y'] + 1.2}, {sz}, 25))", timeout=30)
        s.wait(0.5)
        d = s.dump()
        check("... and a real bolt on its snout", d["dive"]["last"]["what"] == "boss" and b0 - d["boss"]["hp"][0] == F["harpoon"],
              (d["dive"]["last"], b0, d["boss"]["hp"]))
        # a lunge that hits
        bd(s, "freeze off")
        heal(s)
        h0 = hp(s)
        bd(s, "state windup")
        s.wait(0.5)
        check("lunge: a warning first (it rears back, jaws open) - no hit yet", act_of(bid) == C["acts"].index("windup") and hp(s) == h0, (act_of(bid), hp(s)))
        d = wait_for(s, lambda d: any(e["what"] == "hurt" and e.get("by") == "lunge" for e in d["log"]), 3, 0.2)
        bd(s, "state weave 600")                      # (one lunge is enough)
        hs = hurts("lunge")
        check("... then it shoots straight at the player, and hits", len(hs) == 1 and hs[0]["damage"] == C["lunge"]["damage"], hs)
        # a lunge that misses: step aside after it has taken aim
        s.cmd(f"setblock {ix + 8} {low_y - 1} {iz} glass")
        bd(s, "freeze")
        put(s, tx, low_y, tz)
        bd(s, f"put {tx} {low_y - 0.3} {tz - 16} 0")
        s.wait(0.8)
        heal(s)
        h0 = hp(s)
        bd(s, "freeze off")
        bd(s, "state windup")
        s.wait(C["lunge"]["windup"] + 0.25)
        put(s, tx + 8, low_y, tz)                    # (it has taken aim)
        s.wait(1.2)
        bd(s, "state weave 600")
        dodged = [e for e in notes("dodged") if e["by"] == "lunge"]
        check("step aside after it takes aim and the lunge misses", len(hurts("lunge")) == 1 and len(dodged) >= 1 and hp(s) == h0, (hurts("lunge"), dodged, h0, hp(s)))
        s.cmd(f"setblock {ix + 8} {low_y - 1} {iz} water")
        # three lunges, then it is tired
        mode("creative")
        put(s, tx, low_y, tz)
        s.wait(0.5)
        bd(s, "state windup")
        d = wait_for(s, lambda d: d["state"] == "tired", 3 * (C["lunge"]["windup"] + 1.5 + C["lunge"]["between"][1]) + 3, 0.4)
        check("after three lunges it is tired", d is not None and d["tired"] and d["lunges"] == C["lunge"]["count"], d and (d["state"], d["lunges"]))
        acts = s.js("ents('%s').map((e) => E(e[0]).getProperty('ocean:act'))" % BODY)
        check("... its whole body hangs limp", acts == [P["serpent_body"]["acts"].index("tired")] * C["pieces"], acts)
        b0 = boss(s)["hp"][0]
        bd(s, "hit")
        s.wait(0.4)
        check("... and a hit on its head counts double", b0 - boss(s)["hp"][0] == F["harpoon"] * F["tired_times"], (b0, boss(s)["hp"]))
        d = wait_for(s, lambda d: d["state"] == "weave", C["lunge"]["tired"] + 2, 0.4)
        check("then it swims again", d is not None and not d["tired"], d and d["state"])
        bd(s, "state weave 600")
        # the coil: caught
        mode("survival")
        put(s, tx, low_y, tz)
        s.wait(0.8)
        heal(s)
        k0 = len(notes("squeeze"))
        bd(s, "state coil")
        s.wait(1.6)
        d = boss(s)
        ring_gap = math.hypot(d["pos"]["x"] - tx, d["pos"]["z"] - tz)
        check("coil: it swims a tight ring round the player", d["state"] == "coil" and abs(ring_gap - C["coil"]["far"]) < 1.6 and act_of(bid) == C["acts"].index("coil"),
              (d["state"], round(ring_gap, 1)))
        d = wait_for(s, lambda d: d["state"] == "tired", C["coil"]["time"] + 1, 0.2)
        sq = notes("squeeze")[k0:]
        hs = hurts("coil")
        check("... then it squeezes: a player still inside is hurt", len(sq) == 1 and sq[0]["caught"] == 1 and len(hs) == 1 and hs[0]["damage"] == C["coil"]["damage"], (sq, hs))
        d = wait_for(s, lambda d: d["state"] == "weave", C["coil"]["caught_tired"] + 1.5, 0.3)
        check("... and it is only tired for a moment", d is not None, d and d["state"])
        bd(s, "state weave 600")
        # the coil: out of the ring
        put(s, tx, low_y, tz)
        s.wait(0.8)
        heal(s)
        h0 = hp(s)
        k0 = len(notes("squeeze"))
        bd(s, "state coil")
        s.wait(0.6)
        put(s, tx, high_y, tz)                        # the Tester swims up, 4 blocks, out of the ring
        d = wait_for(s, lambda d: d["state"] == "tired", C["coil"]["time"] + 1, 0.2)
        sq = notes("squeeze")[k0:]
        dodged = [e for e in notes("dodged") if e["by"] == "coil"]
        check("swim up out of its ring and the squeeze misses", len(sq) == 1 and sq[0]["caught"] == 0 and len(dodged) == 1 and hp(s) == h0, (sq, dodged, h0, hp(s)))
        s.wait(C["coil"]["knot_tired"] - 2)
        d = boss(s)
        check("... it has tied itself in a knot: tired for a long time", d["state"] == "tired" and d["tired"], (d["state"], d["since"]))
        d = wait_for(s, lambda d: d["state"] == "weave", 4, 0.4)
        bd(s, "state weave 600")
        # angry: the lightning storm
        bd(s, f"hp {C['health'] // 2 - 5}")
        put(s, tx, raft_y, tz)
        s.wait(0.8)
        check("at half health it gets angry", boss(s)["phase"] == 2, boss(s)["phase"])
        heal(s)
        bd(s, "state storm_rise")
        d = wait_for(s, lambda d: d["state"] == "storm", 4, 0.2)
        check("storm: its head comes up out of the water and it roars", d is not None and d["pos"]["y"] >= sea - 1.5 and act_of(bid) == C["acts"].index("roar"),
              d and (d["state"], d["pos"]))
        d = wait_for(s, lambda d: any(e["what"] == "hurt" and e.get("by") == "lightning" for e in d["log"]), C["storm"]["delay"] + 1.5, 0.2)
        hs = hurts("lightning")
        check("... lightning strikes where the player is, a moment after its ring shows", len(hs) >= 1 and hs[0]["damage"] == C["storm"]["damage"]
              and len(notes("strike")) >= 1, (hs, notes("strike")))
        put(s, tx, deep_y, tz)                        # dive deep
        s.wait(0.4)
        n0 = len(hurts("lightning"))
        heal(s)
        s.wait(2.2)
        dodged = [e for e in notes("dodged") if e["by"] == "lightning"]
        check("... deep under the water it can't reach you", len(dodged) >= 1 and len(hurts("lightning")) == n0, (dodged, hurts("lightning")[n0:]))
        d = wait_for(s, lambda d: d["state"] == "weave", C["storm"]["time"] + 1, 0.4)
        check("then the storm is over and it swims on", d is not None and d["marks"] <= 3, d and (d["state"], d["marks"]))
        bd(s, "state weave 600")
        # by itself: lunges, a coil, lunges, a storm
        mode("creative")
        put(s, tx, low_y, tz)
        bd(s, "turn 0")
        bd(s, "calm off")
        bd(s, "rest 0")
        bd(s, "until 0")
        seen = []
        for _ in range(220):
            st = boss(s)["state"]
            if not seen or seen[-1] != st:
                seen.append(st)
            if "storm" in seen:
                break
            s.wait(0.4)
        order = [st for st in seen if st in ("windup", "coil", "storm")]
        firsts = [st for i, st in enumerate(order) if i == 0 or order[i - 1] != st]
        check("left to itself (angry) it takes turns: lunges, a coil, lunges, a storm", firsts[:4] == ["windup", "coil", "windup", "storm"], seen)
        bd(s, "calm")
        wait_for(s, lambda d: d["state"] == "weave", C["storm"]["time"] + 3, 0.5)
        # a script reload in mid-fight: the body is put back
        s.cmd("reload")
        s.wait(5)
        s.js("refind()")
        bd(s, "anywater on")
        bd(s, "calm")
        d = wait_for(s, lambda d: d["on"], 6)
        check("after a reload the fight goes on with the same serpent", d is not None and d["id"] == bid, d and d["id"])
        s.wait(1.0)
        d = boss(s)
        check("... with a whole body again, and no pieces left over", len(d["parts"]) == C["pieces"] + 1 and len(ents(BODY)) == C["pieces"] and len(ents(TAIL)) == 1,
              (len(d["parts"]), len(ents(BODY)), len(ents(TAIL))))
        # sent home: nothing left behind
        bd(s, "stop")
        s.wait(1.0)
        check("sent home: no head, no body, no tail left behind", ents(C["id"]) == [] and ents(BODY) == [] and ents(TAIL) == [], (ents(C["id"]), ents(BODY), ents(TAIL)))
        # beaten
        say, d = call("serpent", low_y)
        d, m0 = win("serpent")
        check("beaten: Stormcoil's scale, the prize, and the win is remembered",
              not d["boss"]["on"] and d["boss"]["wins"].get("serpent") == 1 and bag(C["trophy"]["item"]) == 1
              and d["state"]["money"] - m0 == C["prize"] * 2, (d["boss"]["last"], d["boss"]["wins"], d["state"]["money"] - m0))
        s.wait(1.5)
        check("... and its body goes with it", ents(C["id"]) == [] and ents(BODY) == [] and ents(TAIL) == [], (ents(C["id"]), ents(BODY), ents(TAIL)))

    # ------------------------------------------------------------ 5 no errors
    if 5 in PARTS:
        print("---- 5 no errors", flush=True)
        d = boss(s)
        check("the boss script threw no errors", d.get("errors") == 0, d.get("errors"))
        bad = [e for e in s.ocean_errors() if any(w in e.lower() for w in ("boss", "puffer", "ship", "serpent", "wisp", "shot"))]
        check("no errors or warnings about the bosses in the log", not bad, bad[:6])

    results = TB.results
    n = sum(ok for _, ok, _ in results)
    print(f"\n{n} passed, {len(results) - n} failed")
    for name, ok, detail in results:
        if not ok:
            print("FAILED:", name, detail)
    return 0 if n == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
