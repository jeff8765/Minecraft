"""Fishing Shack tests: diving - the Harpoon and Diving Gear upgrades, the gear's effects, launching the harpoon,
catching every swimming sea creature with it, what it must never hurt, the sea creatures themselves (swim, can't
be hurt, never attack, swim away when hit, splash back to sea when stranded), their natural spawning, and the
new catch rates.

A throw-away flat world (all of it the Ocean biome) with a test sea (ocean_bds.sea()) and GameTest simulated players.

Usage: python tools/test_ocean_dive.py [server-folder] [port] [parts]
    parts: any of 1-8 (default: all), e.g.  python tools/test_ocean_dive.py server_animals 19470 3 4
      1  the items; the Harpoon and Diving Gear upgrades (prices, refused before buying); the Tool Stand gives them
      2  the gear's effects: under water yes, on land no, helmet against drowning (a diver without one drowns)
      3  launching the harpoon: a bolt flies straight and fast (in the air and under water), the harpoon is not
         used up, the cooldown, the bolt disappears (no litter)
      4  a harpoon hit on every swimming creature and the game's fish = the right catch, counted in the Catch Book
      5  it never hurts a player, a worker or a dolphin; it pokes a drowned a little
      6  the swimming creatures: they stay in the water and swim, can't be hurt, swim away when hit, never attack,
         and a stranded one splashes back to the sea
      7  natural spawning in the test sea (mob spawning on for a while); spawn rules load without errors
      8  the catch rates (rolls) match catches.py's chances (boosts, and the newer creatures only where they live)
      9  sea friends (seal, sea lion, dugong, seagull): feeding one makes a friend (food used up, Catch Book, a bonus
         only the first time), the wrong food or an empty hand doesn't, a seagull flies, they never attack
A full run takes about 9 minutes.

Things a server test cannot see (check these in the real game): what the creatures, friends, the bolt and the gear
look like, the swim / flap animations, the anglerfish's glowing lure, the armour on a player, how the harpoon feels
to aim (real players: right-click / tap), seagulls perching on the shack's fence posts, seals hauling out.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean_bds import OceanServer  # noqa: E402
from ocean import catches as CT  # noqa: E402
from ocean import dive_gen as DG  # noqa: E402
from ocean import friends_gen as FG  # noqa: E402
from ocean.upgrades import UPGRADES  # noqa: E402

args = sys.argv[1:]
SERVER = args[0] if args else "server_animals"
PORT = int(args[1]) if len(args) > 1 else 19470
PARTS = [int(a) for a in args[2:] if a.isdigit() and 1 <= int(a) <= 9] or list(range(1, 10))

UP = {u["key"]: u for u in UPGRADES}
BY_KEY = {r["key"]: r for r in CT.CATCHES}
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


def dive(s, text, name="Tester"):
    return script(s, "ocean:dive", f"{text} {name}")


def put(s, name, x, y, z, yaw=-90, pitch=0):
    s.js(f"(P.{name}.teleport({{x: {x}, y: {y}, z: {z}}}, {{rotation: {{x: {pitch}, y: {yaw}}}}}), 1)")


def effects(s, name="Tester"):
    return {e[0]: e[1] for e in s.js(f"effects(P.{name})")}


def me(s, name="Tester"):
    return s.dump(name)["me"]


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
    if True:
        s.cmd("scriptevent ocean:shack auto off")
        x, y, z = s.sea()                  # shore middle: x = last sand column, y = where you stand
        top = y - 2                        # the water's top block (-50); the sea floor (sand) is 10 below
        floor = top - 9                    # lowest water block: a diver stands here
        print("sea: shore", (x, y, z), "water top", top, "floor", floor, flush=True)
        s.cmd("gamerule domobspawning false")
        s.cmd("difficulty peaceful")
        s.js(f"spawn('Tester', {x + 0.5}, {y}, {z + 0.5})")
        s.wait(3)
        ux, uz = x + 7.5, z + 0.5          # where the diver stands under water
        head = floor + 1.62

        # ------------------------------------------------------------ 1 items, upgrades, the stand
        if 1 in PARTS:
            print("---- 1 items, upgrades, Tool Stand", flush=True)
            for item in ["ocean:harpoon", "ocean:diving_helmet", "ocean:flippers", "ocean:wetsuit"]:
                check(f"item {item} exists", s.js(f"new mc.ItemStack('{item}').typeId") == item)
            HP, DP = UP["harpoon"]["prices"][0], UP["dive"]["prices"][0]      # (prices come from the table: they change)
            check("the Diving Gear upgrade has one level, the Harpoon three (Harpoon, Quick Harpoon, Master Harpoon: one for each row of HARPOON 'better')",
                  len(UP["harpoon"]["prices"]) == len(DG.HARPOON["better"]) == 3 and len(UP["dive"]["prices"]) == 1,
                  (UP["harpoon"]["prices"], UP["dive"]["prices"]))
            say = dbg(s, "take harpoon")
            check("no harpoon before the upgrade", "upgrade" in (say or "") and not s.js("count(P.Tester, 'ocean:harpoon')"), say)
            say = dbg(s, "take dive")
            check("no diving gear before the upgrade", "upgrade" in (say or "") and not s.js("count(P.Tester, 'ocean:flippers')"), say)
            s.cmd(f"scriptevent ocean:money {HP + DP - 30} Tester")
            m0 = s.dump()["state"]["money"]
            say = dbg(s, "buy harpoon")
            m1 = s.dump()["state"]["money"]
            check("buying the Harpoon upgrade costs its price", say is None and m0 - m1 == HP, (say, m0, m1))
            say = dbg(s, "buy dive")
            check("Diving Gear refused with too little money", say and "Not enough" in say and s.dump()["state"]["upgrades"].get("dive", 0) == 0, say)
            s.cmd(f"scriptevent ocean:money {DP} Tester")
            m0 = s.dump()["state"]["money"]
            say = dbg(s, "buy dive")
            m1 = s.dump()["state"]["money"]
            check("buying the Diving Gear upgrade costs its price", say is None and m0 - m1 == DP, (say, m0, m1))
            say = dbg(s, "take harpoon")
            check("the Tool Stand gives a Harpoon", s.js("count(P.Tester, 'ocean:harpoon')") == 1, say)
            say = dbg(s, "take harpoon")
            check("... only one", s.js("count(P.Tester, 'ocean:harpoon')") == 1 and "already" in say, say)
            say = dbg(s, "take dive")
            bag = s.js("inv(P.Tester)")
            check("the Tool Stand gives the helmet, wetsuit and flippers",
                  all(i in bag for i in ["ocean:diving_helmet", "ocean:wetsuit", "ocean:flippers"]), (say, bag))
            ench = s.js("(() => { const c = P.Tester.getComponent('inventory').container; for (let i = 0; i < c.size; i++) { const it = c.getItem(i); "
                        "if (it?.typeId === 'ocean:diving_helmet') return it.getComponent('enchantable').getEnchantments().map((e) => e.type.id) } })()")
            check("the helmet has Aqua Affinity", ench and "aqua_affinity" in ench, ench)
            say = dbg(s, "take dive")
            check("... and not twice", "already" in say and s.js("count(P.Tester, 'ocean:flippers')") == 1, say)
            # wearing one: the stand doesn't give another
            s.js("clearInv(P.Tester)")
            s.js("wear(P.Tester, 'Feet', 'ocean:flippers')")
            say = dbg(s, "take dive")
            check("a piece you wear isn't given again", s.js("count(P.Tester, 'ocean:flippers')") == 0
                  and s.js("count(P.Tester, 'ocean:wetsuit')") == 1, say)
            s.js("clearInv(P.Tester)")
            s.js("wear(P.Tester, 'Feet')")

        # ------------------------------------------------------------ 2 the gear's effects
        if 2 in PARTS:
            print("---- 2 diving gear effects", flush=True)
            put(s, "Tester", x - 3.5, y, z + 0.5)
            w = dive(s, "wear")
            check("ocean:dive wear puts all three on", w == {"helmet": True, "wetsuit": True, "flippers": True}, w)
            s.wait(2.5)
            e = effects(s)
            check("on land: no diving effects", not ({"water_breathing", "night_vision", "speed", "resistance"} & set(e)), e)
            put(s, "Tester", ux, floor, uz)
            s.wait(2.5)
            e = effects(s)
            g = dbg(s, "gear")
            print("    under water:", e, g)
            check("under water: the helmet gives water breathing + night vision", "water_breathing" in e and "night_vision" in e, e)
            check("... night vision lasts long enough not to flicker (> 10 s)", e.get("night_vision", 0) > 200, e.get("night_vision"))
            check("... the flippers give speed", "speed" in e, e)
            check("... the wetsuit gives resistance", "resistance" in e, e)
            check("... all short (refreshed every second)", e.get("water_breathing", 999) <= 60 and e.get("speed", 999) <= 40, e)
            put(s, "Tester", x - 3.5, y, z + 0.5)
            s.wait(2.5)
            e = effects(s)
            check("back on land: night vision is taken away", "night_vision" not in e, e)
            s.wait(2)
            e = effects(s)
            check("... and the others run out", not ({"water_breathing", "speed", "resistance"} & set(e)), e)
            # only flippers, at the surface (head out of the water): flippers work, nothing from a helmet
            dive(s, "off")
            s.js("wear(P.Tester, 'Feet', 'ocean:flippers')")
            put(s, "Tester", ux, floor, uz)
            s.wait(2.5)
            e = effects(s)
            check("only flippers on, in the water: speed, no water breathing", "speed" in e and "water_breathing" not in e, e)
            # walking along the sea floor: with the flippers (Depth Strider III + Speed) much faster than without
            dist = {}
            for label, worn in (("without", False), ("with", True)):
                dive(s, "wear" if worn else "off")         # (the cheat's flippers are the Tool Stand's: enchanted)
                s.js("(wear(P.Tester, 'Head'), wear(P.Tester, 'Chest'))")
                put(s, "Tester", ux - 5, floor, uz - 3, yaw=-90)
                s.wait(2.5)
                a = s.js("v3(P.Tester.location)")
                s.js("(P.Tester.setRotation({x: 0, y: -90}), P.Tester.moveRelative(0, 1, 1), 1)")
                s.wait(3)
                s.js("(P.Tester.stopMoving(), 1)")
                b = s.js("v3(P.Tester.location)")
                dist[label] = round(math.dist(a, b), 2)
            ench = s.js("P.Tester.getComponent('equippable').getEquipment(mc.EquipmentSlot.Feet)?.getComponent('enchantable')?.getEnchantments().map((e) => e.type.id + e.level)")
            print("    walking 3 s on the sea floor:", dist, ench)
            check("the Tool Stand's flippers have Depth Strider III", ench and "depth_strider3" in ench, ench)
            check("on the sea floor the flippers make you much faster (1.5x or more)", dist["with"] >= 1.5 * dist["without"], dist)
            s.js("wear(P.Tester, 'Feet')")
            s.js("clearInv(P.Tester)")
            # the helmet against drowning: two divers for 24 s, one with the helmet
            s.js("wear(P.Tester, 'Feet')")
            s.js("wear(P.Tester, 'Head', 'ocean:diving_helmet')")
            s.js(f"spawn('Diver', {ux}, {floor}, {uz + 2})")
            s.wait(1)
            s.js("P.Tester.getComponent('health').resetToMaxValue()")
            put(s, "Tester", ux, floor, uz)
            put(s, "Diver", ux, floor, uz + 2)
            s.wait(24)
            hp = s.js("[hp(P.Tester), hp(P.Diver)]")
            check("24 s under water: the diver with the helmet is fine, the one without drowns a bit", hp[0] == 20 and hp[1] < 20, hp)
            s.js("(P.Diver.teleport({x: %s, y: %s, z: %s}), 1)" % (x - 6.5, y, z + 6.5))
            s.js("wear(P.Tester, 'Head')")

        # ------------------------------------------------------------ 3 launching the harpoon
        if 3 in PARTS:
            print("---- 3 launching", flush=True)
            dive(s, "off")
            s.js("clearInv(P.Tester)")
            s.js("give(P.Tester, 'ocean:harpoon', 1, 0)")
            put(s, "Tester", x + 0.5, y, z + 0.5)
            s.wait(1.2)
            # aimed down at the sea floor 16 blocks out (a level shot flies right across the test sea)
            r = s.js(f"shoot(P.Tester, {x + 16.5}, {floor}, {z + 0.5}, 30)", timeout=30)
            tracks = list(r["bolts"].values())
            check("using the harpoon launches one bolt at once", len(tracks) == 1 and tracks[0][0][0] <= 3, r)
            if tracks:
                t = tracks[0]
                d = [math.dist(t[i][1:], t[i + 1][1:]) for i in range(min(4, len(t) - 1))]
                print("    bolt in the air:", t[:6], "speed:", d)
                check("it flies fast (over 1.5 blocks a tick)", d and max(d) > 1.5, d)
                check("... and straight (stays near the aiming line)", all(abs(p[3] - (z + 0.5)) < 0.3 for p in t), [p[3] for p in t])
                check("... and lands where it was aimed, on the sea floor (gone within 1.5 s)",
                      t[-1][0] < 30 and abs(t[-1][1] - (x + 16.5)) < 2.5, t[-1])
            check("the harpoon is not used up", r["used"] == "ocean:harpoonx1", r["used"])
            last = s.dump()["dive"]["last"]
            check("... the bolt hit the sea floor", last and last["what"] in ("block", "timeout"), last)
            # cooldown: two uses right after each other = one bolt; a second later another
            s.wait(1)
            P = f"P.Tester.lookAtLocation({{x: {x + 12.5}, y: {floor}, z: {z + 0.5}}})"
            s.js(f"({P}, 1)")
            n0 = s.dump()["dive"]["stats"]["thrown"]
            s.js("(P.Tester.useItemInSlot(0), mc.system.runTimeout(() => P.Tester.useItemInSlot(0), 3), 1)")
            s.wait(0.5)
            st = s.dump()["dive"]["stats"]
            check("the cooldown: two uses 3 ticks apart give one bolt", st["thrown"] - n0 == 1, st)   # (the game or the script refuses the 2nd)
            s.wait(1.2)
            s.js("P.Tester.useItemInSlot(0)")
            s.wait(0.3)
            check("... and after the cooldown another flies", s.dump()["dive"]["stats"]["thrown"] - n0 == 2)
            s.wait(4)
            check("no bolts left lying around (no litter)", s.js("ents('ocean:harpoon_bolt')") == [])
            # under water
            put(s, "Tester", ux, floor, uz)
            s.wait(1.5)
            r = s.js(f"shoot(P.Tester, {ux + 30}, {head}, {uz}, 20)", timeout=30)
            tracks = list(r["bolts"].values())
            ok = len(tracks) == 1
            t = tracks[0] if ok else []
            far = max((p[1] for p in t), default=0) - ux
            print("    bolt under water:", t[:8])
            check("under water the harpoon shoots too, and the bolt goes a long way (>= 12 blocks)", ok and far >= 12, (len(tracks), far))
            s.wait(4)
            check("... no bolts left", s.js("ents('ocean:harpoon_bolt')") == [])

        # ------------------------------------------------------------ 4 catching every creature
        if 4 in PARTS:
            print("---- 4 harpoon catches", flush=True)
            dive(s, "off")
            s.js("clearInv(P.Tester)")
            s.js("give(P.Tester, 'ocean:harpoon', 1, 0)")
            s.cmd("gamemode creative Tester")      # (a pinned pufferfish stings a Survival diver 6 blocks away)
            s.cmd("time set noon")                 # (the rod's anglerfish and giant squid need night: the harpoon doesn't)
            put(s, "Tester", ux, floor, uz)
            s.wait(1.5)
            kinds = [(f"ocean:{k}", k, DG.SWIMMERS[k]["box"][1]) for k in DG.SWIMMERS]
            kinds += [(t, k, 0.4) for t, k in DG.VANILLA_CATCH.items() if t != "minecraft:glow_squid"]
            for etype, key, h in kinds:
                rec0 = me(s)
                money0 = s.dump()["state"]["money"]
                tx, ty, tz = ux + 6, head - h / 2, uz
                eid = s.js(f"spawnAt('{etype}', {tx}, {ty}, {tz})")
                s.js(f"pin('{eid}', {tx}, {ty}, {tz}, 60)")
                s.wait(0.3)
                s.wait(1.0)   # (the cooldown)
                r = s.js(f"shoot(P.Tester, {tx}, {ty + h / 2}, {tz}, 15)", timeout=30)
                s.wait(0.5)
                rec1 = me(s)
                gone = s.js(f"!E('{eid}')")
                item = BY_KEY[key].get("item", f"ocean:{key}")
                inbag = s.js(f"count(P.Tester, '{item}')")
                last = s.dump()["dive"]["last"]
                ok = gone and rec1["kinds"].get(key, 0) == rec0["kinds"].get(key, 0) + 1 and rec1["caught"] == rec0["caught"] + 1
                check(f"harpoon hit on {etype} -> a {key} in the Catch Book, the creature is gone", ok,
                      (gone, last, rec1["kinds"].get(key), rec1["caught"], s.dump()["dive"]["stats"], r["ok"], r["cd"], list(r["bolts"].values())[:1]))
                check(f"... the {key} is in the bag", inbag >= 1, inbag)
                if inbag:      # (120 kinds don't fit in one bag: each goes out again)
                    s.cmd(f"clear Tester {item}")
                if not rec0["kinds"].get(key):
                    bonus = CT.NEW_BONUS[BY_KEY[key]["rarity"]]
                    money1 = s.dump()["state"]["money"]
                    check(f"... first {key}: the new-kind bonus is paid ({bonus})", money1 - money0 >= bonus, (money0, money1))
            board = s.js("mc.world.scoreboard.getObjective('ocean_caught')?.getScore(P.Tester) ?? null")
            check("the Fish Caught scoreboard counts harpoon catches", board == me(s)["caught"], (board, me(s)["caught"]))
            kinds_now = me(s)["kinds"]
            check("a harpoon hit counts wherever: anglerfish and giant squid at noon in shallow water (the rod needs deep + night)",
                  kinds_now.get("anglerfish") and kinds_now.get("giant_squid"), kinds_now)
            # a near miss still catches a little fish (aiming is hard); a clear miss doesn't
            for off, want in ((0.6, True), (2.5, False)):
                tx, ty, tz = ux + 6, head - 0.2, uz
                eid = s.js(f"spawnAt('ocean:anchovy', {tx}, {ty}, {tz})")
                s.js(f"pin('{eid}', {tx}, {ty}, {tz}, 60)")
                s.wait(1.2)
                k0 = me(s)["kinds"].get("anchovy", 0)
                s.js(f"shoot(P.Tester, {tx}, {ty + 0.2}, {tz + off}, 15)", timeout=30)
                s.wait(0.5)
                got = me(s)["kinds"].get("anchovy", 0) == k0 + 1
                check(f"a shot {off} blocks beside an anchovy {'still catches it' if want else 'misses'}", got == want,
                      s.dump()["dive"]["last"])
                s.js(f"(E('{eid}')?.remove(), 1)")
            # from the shore, shooting down into the water
            put(s, "Tester", x + 0.5, y, z + 0.5)
            s.wait(1.2)
            tx, ty, tz = x + 6.5, top - 2, z + 0.5
            eid = s.js(f"spawnAt('ocean:anchovy', {tx}, {ty}, {tz})")
            s.js(f"pin('{eid}', {tx}, {ty}, {tz}, 60)")
            k0 = me(s)["kinds"].get("anchovy", 0)
            s.wait(0.3)
            s.js(f"shoot(P.Tester, {tx}, {ty + 0.2}, {tz}, 15)", timeout=30)
            s.wait(0.5)
            check("from the shore down into the water: anchovy caught", me(s)["kinds"].get("anchovy", 0) == k0 + 1 and s.js(f"!E('{eid}')"),
                  s.dump()["dive"]["last"])
            # a named creature is somebody's pet: not caught
            put(s, "Tester", ux, floor, uz)
            s.wait(1.2)
            tx, ty, tz = ux + 6, head - 0.4, uz
            eid = s.js(f"spawnAt('ocean:reef_shark', {tx}, {ty}, {tz})")
            s.js(f"(E('{eid}').nameTag = 'Finn', 1)")
            s.js(f"pin('{eid}', {tx}, {ty}, {tz}, 40)")
            s.wait(0.3)
            k0 = me(s)["kinds"].get("reef_shark", 0)
            s.js(f"shoot(P.Tester, {tx}, {ty + 0.4}, {tz}, 15)", timeout=30)
            s.wait(0.5)
            last = s.dump()["dive"]["last"]
            check("a named shark (somebody's pet) is not caught", s.js(f"!!E('{eid}')") and me(s)["kinds"].get("reef_shark", 0) == k0
                  and last["what"] == "pet", last)
            s.js(f"(E('{eid}').remove(), 1)")
            s.cmd("gamemode survival Tester")

        # ------------------------------------------------------------ 5 what it must never hurt
        if 5 in PARTS:
            print("---- 5 never hurts", flush=True)
            dive(s, "off")
            s.js("clearInv(P.Tester)")
            s.js("give(P.Tester, 'ocean:harpoon', 1, 0)")
            put(s, "Tester", ux, floor, uz)
            s.js(f"spawn('Friend', {ux + 5}, {floor}, {uz})")
            s.wait(2)
            s.js("P.Friend.getComponent('health').resetToMaxValue()")
            s.js(f"pin(P.Friend.id, {ux + 5}, {floor}, {uz}, 40)")
            s.wait(0.3)
            r = s.js(f"shoot(P.Tester, {ux + 5}, {head - 0.3}, {uz}, 15)", timeout=30)
            s.wait(0.5)
            last = s.dump()["dive"]["last"]
            hp = s.js("hp(P.Friend)")
            check("a harpoon hit on another player: not hurt", last and last.get("target") == "minecraft:player" and hp == 20,
                  (last, hp, s.dump()["dive"]["stats"], r, s.js("inv(P.Tester)"), s.js("P.Tester.selectedSlotIndex")))
            s.wait(2)   # (the pin above holds him in place for 40 ticks: let it run out before moving him away)
            s.js(f"(P.Friend.teleport({{x: {x - 6.5}, y: {y}, z: {z - 6.5}}}), 1)")
            # a worker on the shore
            put(s, "Tester", x - 0.5, y, z + 0.5, yaw=90)
            s.wait(1.2)
            wid = s.js(f"spawnAt('ocean:worker', {x - 5.5}, {y}, {z + 0.5})")
            s.js(f"pin('{wid}', {x - 5.5}, {y}, {z + 0.5}, 40)")
            s.wait(0.5)
            h0 = s.js(f"hp(E('{wid}'))")
            s.js(f"shoot(P.Tester, {x - 5.5}, {y + 1.2}, {z + 0.5}, 15)", timeout=30)
            s.wait(0.5)
            last = s.dump()["dive"]["last"]
            h1 = s.js(f"E('{wid}') ? hp(E('{wid}')) : null")
            check("a harpoon hit on a shack worker: not hurt, still there", last and last.get("target") == "ocean:worker" and h1 == h0, (last, h0, h1))
            s.js(f"(E('{wid}')?.remove(), 1)")
            # a dolphin, and a turtle
            put(s, "Tester", ux, floor, uz)
            s.wait(1.2)
            for etype, h in (("minecraft:dolphin", 0.6), ("minecraft:turtle", 0.4)):
                tx, ty, tz = ux + 6, head - h / 2, uz
                eid = s.js(f"spawnAt('{etype}', {tx}, {ty}, {tz})")
                s.js(f"pin('{eid}', {tx}, {ty}, {tz}, 40)")
                s.wait(0.4)
                h0 = s.js(f"hp(E('{eid}'))")
                s.js(f"shoot(P.Tester, {tx}, {ty + h / 2}, {tz}, 15)", timeout=30)
                s.wait(0.5)
                last = s.dump()["dive"]["last"]
                h1 = s.js(f"E('{eid}') ? hp(E('{eid}')) : null")
                check(f"a harpoon hit on a {etype[10:]}: not hurt, not caught", last and last.get("target") == etype and h1 == h0, (last, h0, h1))
                s.js(f"(E('{eid}')?.remove(), 1)")
                s.wait(0.8)
            # a drowned gets a poke (the Tester in Creative so it doesn't come for him)
            s.cmd("difficulty normal")
            s.cmd("gamemode creative Tester")
            s.script("ocean:drowned", "on", timeout=10)   # (the pack takes drowned away; let this one be)
            tx, ty, tz = ux + 6, floor, uz
            eid = s.js(f"spawnAt('minecraft:drowned', {tx}, {ty}, {tz})")
            s.js(f"pin('{eid}', {tx}, {ty}, {tz}, 40)")
            s.wait(0.5)
            h0 = s.js(f"hp(E('{eid}'))")
            s.js(f"shoot(P.Tester, {tx}, {ty + 1.0}, {tz}, 15)", timeout=30)
            s.wait(0.8)
            last = s.dump()["dive"]["last"]
            h1 = s.js(f"E('{eid}') ? hp(E('{eid}')) : null")
            check(f"a drowned gets a little poke ({DG.HARPOON['poke']} damage)", last and last.get("what") == "poke" and h1 is not None and 0 < h0 - h1 <= DG.HARPOON["poke"],
                  (last, h0, h1))
            s.js(f"(E('{eid}')?.remove(), 1)")
            s.script("ocean:drowned", "off", timeout=10)
            # sea friends: never hurt, never caught - "you can't catch a friend!"
            for key, f in FG.FRIENDS.items():
                h = f["box"][1]
                tx, ty, tz = ux + 6, head - h / 2, uz
                eid = s.js(f"spawnAt('ocean:{key}', {tx}, {ty}, {tz})")
                s.js(f"pin('{eid}', {tx}, {ty}, {tz}, 40)")
                s.wait(1.2)
                h0 = s.js(f"hp(E('{eid}'))")
                n0 = me(s)["caught"]
                s.js(f"shoot(P.Tester, {tx}, {ty + h / 2}, {tz}, 15)", timeout=30)
                s.wait(0.5)
                last = s.dump()["dive"]["last"]
                h1 = s.js(f"E('{eid}') ? hp(E('{eid}')) : null")
                check(f"a harpoon hit on a {key}: a friend - not hurt, not caught", last and last.get("what") == "friend"
                      and last.get("target") == f"ocean:{key}" and h1 == h0 and me(s)["caught"] == n0, (last, h0, h1))
                s.js(f"(E('{eid}')?.remove(), 1)")
            s.cmd("gamemode survival Tester")
            s.cmd("difficulty peaceful")

        # ------------------------------------------------------------ 6 the swimming creatures
        if 6 in PARTS:
            print("---- 6 swimming creatures", flush=True)
            dive(s, "off")
            # (the test sea is a block of water standing on the flat world: at its three open sides the water runs
            #  down a 10-block fall, and a fast fish near the edge - the bluefin tuna - goes over it now and then.
            #  A real sea has no such edge: glass walls.)
            wx0, wz0, wx1, wz1 = x - 11, z - 24, x + 37, z + 24
            for a, b in (((wx0, wz0 - 1), (wx1, wz0 - 1)), ((wx0, wz1), (wx1, wz1)), ((wx1, wz0), (wx1, wz1 - 1))):
                s.cmd(f"fill {a[0]} {floor} {a[1]} {b[0]} {top + 1} {b[1]} glass")
            s.js("clearInv(P.Tester)")
            put(s, "Tester", ux - 4, floor, uz)
            s.wait(1)
            spots = {}
            for i, k in enumerate(DG.SWIMMERS):
                # (115 of them, 11 to a row, 11 rows: all inside the 36 x 48 test sea, and within 48 blocks of the
                #  Tester - further off the game takes them away)
                sx, sz = round(ux - 2 + (i % 11) * 2.8, 1), uz - 20 + (i // 11) * 4
                spots[k] = s.js(f"spawnAt('ocean:{k}', {sx}, {floor + 4}, {sz})"), (sx, floor + 4, sz)
            s.wait(1)
            start = {k: s.js(f"v3(E('{eid}').location)") for k, (eid, _) in spots.items()}
            s.wait(8)
            for k, (eid, _) in spots.items():
                info = s.js(f"(() => {{ const e = E('{eid}'); return e ? [v3(e.location), e.isInWater, hp(e)] : null }})()")
                if not info:
                    check(f"{k}: still there after 8 s", False, "gone")
                    continue
                moved = math.dist(info[0], start[k])
                inside = floor - 0.5 <= info[0][1] <= top + 0.6
                # (jellyfish, shells and starfish are slow: the slower it is, the less it must have moved)
                far = min(0.4, DG.SWIMMERS[k]["speed"] * 6)
                if DG.SWIMMERS[k].get("crawler"):
                    far = -1          # (crawlers stroll and stand still by turns: their walk is watched for longer below)
                check(f"{k}: stays in the water and swims about", info[1] and inside and moved > far, (info, round(moved, 2)))
            # the crawlers sink to the sea floor (slowly: about 0.4 blocks a second) and walk about on it
            crawl = {k: (eid, s.js(f"v3(E('{eid}').location)")) for k, (eid, _) in spots.items() if DG.SWIMMERS[k].get("crawler")}
            track = {k: [] for k in crawl}
            for _ in range(8):
                s.wait(2)
                for k, (eid, a) in crawl.items():
                    b = s.js(f"E('{eid}') ? v3(E('{eid}').location) : null")
                    if b:
                        track[k].append(b)
            flat = lambda k: max((math.dist((crawl[k][1][0], crawl[k][1][2]), (b[0], b[2])) for b in track[k]), default=0)
            walkers = [k for k in crawl if DG.SWIMMERS[k]["speed"] >= 0.03]
            for _ in range(8):       # (a crawler may stand still for a while: the lazy ones get 16 s more)
                lazy = [k for k in walkers if flat(k) <= 0.5]
                if not lazy:
                    break
                s.wait(2)
                for k in lazy:
                    b = s.js(f"E('{crawl[k][0]}') ? v3(E('{crawl[k][0]}').location) : null")
                    if b:
                        track[k].append(b)
            for k, (eid, a) in crawl.items():
                t = track[k]
                moved = flat(k)
                low = min((b[1] for b in t), default=99)
                if DG.SWIMMERS[k]["speed"] < 0.03:      # shells, starfish, sea urchins: they hardly move at all
                    check(f"the {k} has gone down to the sea floor and sits there", low < floor + 0.8, (a, t[-3:]))
                    continue
                check(f"the {k} has gone down to the sea floor and walks along it (up to {moved:.1f} blocks away in {2 * len(t)} s)",
                      moved > 0.5 and low < floor + 0.8, (a, t[-3:]))
            # can't be hurt; swims away when hit
            eid = spots["great_white"][0]
            s.js("give(P.Tester, 'minecraft:diamond_sword', 1, 0)")
            p = s.js(f"v3(E('{eid}').location)")
            put(s, "Tester", p[0] - 1.5, floor, p[2])
            s.wait(0.5)
            r = s.js(f"(() => {{ const e = E('{eid}'); const ok = P.Tester.attackEntity(e); "
                     f"e.applyDamage(30, {{cause: 'entityAttack', damagingEntity: P.Tester}}); return [ok, hp(e)] }})()")
            s.wait(0.5)
            sc = s.js(f"E('{eid}').getProperty('ocean:scared')")
            check("a sword hit or damage doesn't hurt a sea creature", r[1] == 10 and s.js(f"hp(E('{eid}'))") == 10, r)
            check("... it gets scared (swims away from players)", sc is True, sc)
            s.wait(DG.SCARED_SECONDS + 1.5)
            check(f"... and calms down after {DG.SCARED_SECONDS} s", s.js(f"E('{eid}').getProperty('ocean:scared')") is False)
            # sharks never attack: a Survival diver among three sharks for 15 s, on Normal
            s.cmd("difficulty normal")
            s.js("clearInv(P.Tester)")
            s.js("wear(P.Tester, 'Head', 'ocean:diving_helmet')")
            s.js("P.Tester.getComponent('health').resetToMaxValue()")
            put(s, "Tester", ux + 10, floor, uz)
            for k in ("reef_shark", "mako_shark", "great_white"):
                s.js(f"spawnAt('ocean:{k}', {ux + 12}, {floor + 2}, {uz + 1})")
            s.wait(15)
            hp = s.js("hp(P.Tester)")
            near = s.js(f"near('ocean_shark', {ux + 10}, {floor}, {uz}, 12)")
            check("15 s among sharks (difficulty normal): not hurt at all", hp == 20, (hp, len(near)))
            s.cmd("difficulty peaceful")
            s.js("wear(P.Tester, 'Head')")
            # stranded on the sand: splashes back to the sea
            eid = s.js(f"spawnAt('ocean:anchovy', {x - 4.5}, {y}, {z + 0.5})")
            s.wait(1)
            check("a creature on land is there at first", s.js(f"!!E('{eid}')"))
            s.wait(8)
            check("... and splashes back to the sea (removed) within 8 s", s.js(f"!E('{eid}')"))
            # cheat: /scriptevent ocean:dive spawn
            put(s, "Tester", ux, floor, uz)
            s.wait(1)
            ids = dive(s, "spawn bluefin_tuna 3")
            check("ocean:dive spawn bluefin_tuna 3 puts three in front of you", ids and len(ids) == 3 and all(s.js(f"!!E('{i}')") for i in ids), ids)
            s.cmd("kill @e[family=ocean_swimmer]")

        # ------------------------------------------------------------ 7 natural spawning
        if 7 in PARTS:
            print("---- 7 natural spawning", flush=True)
            s.cmd("kill @e[family=ocean_swimmer]")
            put(s, "Tester", x + 24.5, top + 1, z + 0.5)
            s.cmd("gamemode creative Tester")
            s.cmd("time set noon")
            s.cmd("gamerule domobspawning true")
            counts = {}
            vanilla_seen = 0
            ever, tame = set(), 0
            for t in range(9):
                s.wait(10)
                found = s.js(f"near('ocean_swimmer', {x + 24}, {top - 4}, {z}, 80)")
                cod = len(s.js("ents('minecraft:cod')"))
                squid = len(s.js("ents('minecraft:squid')")) + len(s.js("ents('minecraft:glow_squid')"))
                vanilla_seen = max(vanilla_seen, cod + squid)
                friends = {}
                for row in s.js(f"near('ocean_friend', {x + 24}, {top - 4}, {z}, 80)"):
                    friends[row[0][6:]] = friends.get(row[0][6:], 0) + 1
                counts = {}
                for row in found:
                    counts[row[0][6:]] = counts.get(row[0][6:], 0) + 1
                ever |= set(counts)
                tame += s.js("ow.getEntities({families:['ocean_swimmer']}).filter((e) => !e.getProperty('ocean:wild')).length")
                print(f"    after {(t + 1) * 10} s: ours {counts}, cod {cod}, squid {squid}, friends {friends}", flush=True)
            s.cmd("gamerule domobspawning false")
            s.cmd("gamemode survival Tester")
            check("with mob spawning on, our sea creatures turn up by themselves in the (normal-ocean) test sea", sum(counts.values()) > 0, counts)
            check("... no more of a kind than its limit (dive_gen SWIMMERS 'most')",
                  all(n <= DG.SWIMMERS[k]["most"] for k, n in counts.items()), counts)
            ocean_only = [{"test": "has_biome_tag", "operator": "==", "value": "ocean"}]
            rules = {k: json.loads((Path(__file__).resolve().parent.parent / "OceanAddon/behavior_pack/spawn_rules" / f"{k}.json").read_text())["minecraft:spawn_rules"]
                     ["conditions"][0]["minecraft:biome_filter"] for k in DG.SWIMMERS}
            check("... every kind may turn up in every kind of ocean - warm, cold, frozen (no warm-sea or cold-sea creatures any more)",
                  all(f == ocean_only for f in rules.values()) and all(DG.lives_in(sw, sea) for sw in DG.SWIMMERS.values() for sea in DG.SEAS)
                  and not [k for k, sw in DG.SWIMMERS.items() if {"warm", "cold"} & set(sw["lives"].split("+"))],
                  [k for k, f in rules.items() if f != ocean_only])
            check("... every one the game put there is marked wild (the spawn rule's event reached it)", tame == 0, tame)
            check("... and by day none of the night creatures stayed", not [k for k in ever if "night" in DG.SWIMMERS[k]["lives"]],
                  [k for k in ever if "night" in DG.SWIMMERS[k]["lives"]])
            print("    kinds seen in 90 s:", sorted(ever), flush=True)
            # (the game's own cod, salmon and squid seldom spawn in this flat test world: none in 90 s even with ours all
            # taken away every tick, 2026-12-04; another run had 4 squid - so their share is checked from the weights)
            print(f"    the game's cod/squid seen in the test sea: {vanilla_seen} (they seldom spawn in this flat world)")
            # (ours are the same in every sea now; a frozen sea has the cold sea's cod and salmon)
            game = {"normal": 75 + 26, "lukewarm": 75 + 26, "warm": 75 + 25 + 25, "cold": 75 + 26, "frozen": 75 + 26}   # cod + salmon; tropical fish + pufferfish
            # (2026-12-18, 120 creatures: every kind needs a spawn weight of at least 1, so 115 swimmers can't have
            # less than half of the game's PICKS any more. What counts is who stays in the water: most of the
            # super-rare ones the game picks vanish at once (dive_gen KEEP) and give their place straight back. So:
            # of the creatures that stay, ours are at most half; and of the picks, at most 6 in 10.)
            share, picks = {}, {}
            for sea in game:
                for deep in (False, True):
                    mine = [sw for sw in DG.SWIMMERS.values() if DG.lives_in(sw, sea, deep)]
                    ours, raw = sum(DG.kept_weight(sw) for sw in mine), sum(sw["weight"] for sw in mine)
                    share[f"{sea}{' deep' if deep else ''}"] = round(ours / (ours + game[sea]), 3)
                    picks[f"{sea}{' deep' if deep else ''}"] = round(raw / (raw + game[sea]), 3)
            check("of the sea creatures that stay in the water, ours are at most half in any sea (the game's fish keep the rest)",
                  max(share.values()) <= 0.5, share)
            check("...and the game picks ours at most 6 times in 10", max(picks.values()) <= 0.6, picks)
            s.cmd("kill @e[family=ocean_swimmer]")
        bad = [line for line in s.ocean_errors() if any(w in line.lower() for w in ("spawn", "entity", "ocean:", "dive", "harpoon", "scripting", "json"))]
        check("no content-log errors (entities, spawn rules, scripts)", not bad, "\n".join(bad[:12]))

        # ------------------------------------------------------------ 8 catch rates
        if 8 in PARTS:
            print("---- 8 catch rates", flush=True)
            # ("warm" / "cold" change nothing any more - every sea has every creature: those places must give the
            # same shares as the plain ones)
            places = [("rod", "sea"), ("rod", "sea,warm"), ("rod", "sea,deep"), ("rod", "sea,deep,boat"), ("rod", "sea,deep,night"),
                      ("rod", "sea,deep,night,boat"), ("rod", "sea,cold,deep,boat"), ("net", "sea"), ("net", "sea,warm"),
                      ("trap", "sea"), ("trap", "sea,cold"), ("trap", "sea,deep"), ("net", "sea,cold")]
            n = 20000
            seen = {}
            for tool, force in places:
                where = set(force.split(","))
                # every place word set: the ones listed true, the others false (the Tester's real spot doesn't matter)
                dbg(s, "force " + ",".join(w if w in where else f"{w}=false" for w in ("sea", "deep", "warm", "cold", "night", "boat")))
                got = script(s, "ocean:debug", f"roll {tool} {n} Tester")["counts"]
                seen[(tool, force)] = got
                want = CT.chances(tool, where - {"warm", "cold"})
                worst = max(abs(got.get(k, 0) / n - p) - 4 * math.sqrt(p * (1 - p) / n) for k, p in want.items())
                shown = {k: f"{got.get(k, 0) / n * 100:.1f}% (want {want[k] * 100:.1f}%)" for k in want
                         if k in DG.SWIMMERS or k in ("pistol_shrimp", "pearl_clam", "nautilus")}
                print(f"    {tool} {force}: {shown}", flush=True)
                check(f"{tool} in {force}: rolls match catches.py's chances", worst <= 0.002 and set(got) <= set(want), round(worst, 4))
            dbg(s, "force off")
            # the newer creatures turn up where they live, and not elsewhere
            g = lambda tool, force, key: seen[(tool, force)].get(key, 0)
            check("Bumblebee Goby: rod and net in any sea (once warm seas only)",
                  g("rod", "sea,warm", "bumblebee_goby") and g("net", "sea,warm", "bumblebee_goby") and g("rod", "sea", "bumblebee_goby")
                  and g("net", "sea,cold", "bumblebee_goby"))
            check("Pistol Shrimp: net and trap in any sea",
                  g("net", "sea", "pistol_shrimp") and g("trap", "sea", "pistol_shrimp") and g("trap", "sea,cold", "pistol_shrimp"))
            check("Whale Shark: rod from a boat in any deep sea (a cold one too), not from the shore",
                  g("rod", "sea,cold,deep,boat", "whale_shark") and g("rod", "sea,deep,boat", "whale_shark") and not g("rod", "sea,deep", "whale_shark"))
            check("Anglerfish only deep at night; Giant Squid only deep at night from a boat",
                  g("rod", "sea,deep,night", "anglerfish") and not g("rod", "sea,deep", "anglerfish")
                  and g("rod", "sea,deep,night,boat", "giant_squid") and not g("rod", "sea,deep,night", "giant_squid"))
            check("the red Lobster and the Octopus come up in crab traps", g("trap", "sea", "lobster") and g("trap", "sea", "octopus"))
            boosts = {k: BY_KEY[k].get("boost", 1) for k in ("octopus", "anglerfish", "giant_squid", "lobster", "whale_shark",
                                                               "cuttlefish", "whitetip_reef_shark")}
            check("boosts: octopus, anglerfish, giant squid x4; lobster, whale shark x2; cuttlefish, whitetip reef shark x3",
                  boosts == {"octopus": 4, "anglerfish": 4, "giant_squid": 4, "lobster": 2, "whale_shark": 2,
                             "cuttlefish": 3, "whitetip_reef_shark": 3}, boosts)
            # batch 3 (2026-12-06): the new swimmers and a few of the new rows turn up where they live
            check("Whitetip Reef Shark and Clownfish: rod in any sea (and the clownfish in the net)",
                  g("rod", "sea,warm", "whitetip_reef_shark") and g("rod", "sea", "clownfish") and g("net", "sea,cold", "clownfish")
                  and g("rod", "sea", "whitetip_reef_shark"))
            check("Cuttlefish: rod in any sea", g("rod", "sea", "cuttlefish") and g("rod", "sea,deep", "cuttlefish"))
            check("Nautilus: crab traps in deep seas only", g("trap", "sea,deep", "nautilus") and not g("trap", "sea", "nautilus"))
            check("Clam with a Pearl: net and traps", g("net", "sea", "pearl_clam") and g("trap", "sea", "pearl_clam"))
            check("Lion's Mane and Herring: the net in any sea (once cold seas only)", g("net", "sea,cold", "lions_mane") and g("net", "sea,warm", "herring")
                  and g("net", "sea", "lions_mane"))
            # (the rate checks above include the boosts: catches.chances uses them)

        # ------------------------------------------------------------ 9 sea friends
        if 9 in PARTS:
            print("---- 9 sea friends", flush=True)
            # (2026-12-17: seals, sea lions and dugongs live by every kind of sea, like the seagulls always did)
            rules = {k: json.dumps(json.loads((Path(__file__).resolve().parent.parent / "OceanAddon/behavior_pack/spawn_rules" / f"{k}.json")
                                              .read_text(encoding="utf-8"))["minecraft:spawn_rules"]["conditions"][0]["minecraft:biome_filter"])
                     for k in FG.FRIENDS}
            check("no sea friend's spawn rule asks for a warm, cold or frozen sea (or keeps out of one)",
                  not [k for k, r in rules.items() if any(w in r for w in ("warm", "cold", "frozen"))] and all('"ocean"' in r for r in rules.values()), rules)
            check("...and the Catch Book has words for where each one lives", {f["lives"] for f in FG.FRIENDS.values()} == {"shore", "shallow", "coast"},
                  {k: f["lives"] for k, f in FG.FRIENDS.items()})
            s.cmd("gamemode survival Tester")
            s.js("clearInv(P.Tester)")
            put(s, "Tester", x - 3.5, y, z + 0.5, yaw=90)
            s.wait(1)
            fr = lambda: me(s).get("friends") or {}
            money = lambda: s.dump()["state"]["money"]
            last = lambda: s.dump()["friends"]["last"]

            def tap(eid):
                s.js(f"P.Tester.interactWithEntity(E('{eid}'))")
                s.wait(0.6)
                return last()

            def friend_at(key, fx, fy, fz, ticks=200):
                eid = s.js(f"spawnAt('ocean:{key}', {fx}, {fy}, {fz})")
                s.js(f"pin('{eid}', {fx}, {fy}, {fz}, {ticks})")
                s.wait(0.6)
                return eid

            # a seal on the beach
            seal = friend_at("seal", x - 5.5, y, z + 0.5)
            f0, m0 = fr(), money()
            r = tap(seal)
            check("tapping a seal with nothing in your hand: no friend yet", r and r["what"] == "refused" and fr() == f0, r)
            s.js("give(P.Tester, 'ocean:sardine', 3, 0)")
            r = tap(seal)
            m1 = money()
            check("tapping a seal holding sardines: a new friend", r and r["what"] == "new friend" and r["key"] == "seal", r)
            check("... one sardine is eaten", s.js("count(P.Tester, 'ocean:sardine')") == 2, s.js("inv(P.Tester)"))
            check("... it is in the Catch Book (Sea Friends)", fr().get("seal") == (f0.get("seal") or 0) + 1, fr())
            check(f"... the first time pays the new-friend bonus ({FG.FRIEND_BONUS})", m1 - m0 == FG.FRIEND_BONUS, (m0, m1))
            check("... and the seal is now a friend that stays (ocean:friend)", s.js(f"E('{seal}').getProperty('ocean:friend')") is True)
            s.wait(0.6)
            r = tap(seal)
            check("feeding it again: fed, counted, but no second bonus",
                  r and r["what"] == "fed" and fr().get("seal") == (f0.get("seal") or 0) + 2 and money() == m1
                  and s.js("count(P.Tester, 'ocean:sardine')") == 1, (r, fr(), money()))
            s.js("clearInv(P.Tester)")
            # a dugong eats seagrass, not fish
            put(s, "Tester", x + 0.5, y, z + 0.5, yaw=-90)
            s.wait(0.6)
            dugong = friend_at("dugong", x + 2.5, top - 0.6, z + 0.5)
            s.js("give(P.Tester, 'ocean:sardine', 2, 0)")
            r = tap(dugong)
            check("a dugong doesn't take a sardine (it eats seagrass)", r and r["what"] == "refused" and not fr().get("dugong")
                  and s.js("count(P.Tester, 'ocean:sardine')") == 2, r)
            s.js("give(P.Tester, 'minecraft:seagrass', 4, 0)")
            r = tap(dugong)
            check("... but some seagrass makes a new friend", r and r["what"] == "new friend" and fr().get("dugong") == 1
                  and s.js("count(P.Tester, 'minecraft:seagrass')") == 3, (r, fr()))
            s.js("clearInv(P.Tester)")
            # a seagull takes an anchovy (its favourite)
            put(s, "Tester", x - 3.5, y, z + 0.5, yaw=90)
            s.wait(0.6)
            gull = friend_at("seagull", x - 5.5, y, z + 1.5)
            s.js("give(P.Tester, 'ocean:anchovy', 1, 0)")
            r = tap(gull)
            check("a seagull happily takes an anchovy: a new friend", r and r["what"] == "new friend" and r["item"] == "ocean:anchovy"
                  and fr().get("seagull") == 1 and s.js("count(P.Tester, 'ocean:anchovy')") == 0, (r, fr()))
            # a sea lion, with the cheat that feeds the nearest one (the same code as tapping)
            lion = friend_at("sea_lion", x - 5.5, y, z - 1.5)
            s.js("give(P.Tester, 'minecraft:cod', 2, 0)")
            r = script(s, "ocean:friends", "feed sea_lion Tester")
            check("ocean:friends feed sea_lion: a sea lion takes a cod, a new friend", r and r["what"] == "new friend" and fr().get("sea_lion") == 1, r)
            check(f"all four sea friends made: {4 * FG.FRIEND_BONUS} Sand Dollars of bonuses in all",
                  set(fr()) >= set(FG.FRIENDS) and money() - m0 == 4 * FG.FRIEND_BONUS, (fr(), money() - m0))
            listed = script(s, "ocean:friends", "list Tester")
            check("ocean:friends list shows them", listed and set(listed) >= set(FG.FRIENDS), listed)
            for eid in (seal, dugong, gull, lion):
                s.js(f"(E('{eid}')?.remove(), 1)")
            s.js("clearInv(P.Tester)")
            # friends never attack: a Survival player among them for 15 s on Normal; a seal on land stays (not "stranded")
            s.cmd("difficulty normal")
            s.js("P.Tester.getComponent('health').resetToMaxValue()")
            put(s, "Tester", x - 3.5, y, z + 0.5)
            ids = {}
            ids["seal"] = s.js(f"spawnAt('ocean:seal', {x - 5.5}, {y}, {z + 2.5})")
            ids["sea_lion"] = s.js(f"spawnAt('ocean:sea_lion', {x - 6.5}, {y}, {z - 1.5})")
            ids["seal_sea"] = s.js(f"spawnAt('ocean:seal', {ux}, {floor + 3}, {uz + 4})")
            ids["dugong"] = s.js(f"spawnAt('ocean:dugong', {ux + 2}, {floor + 3}, {uz - 4})")
            gull = s.js(f"spawnAt('ocean:seagull', {x - 7.5}, {y}, {z - 5.5})")
            heights = []
            for _ in range(30):
                s.wait(0.5)
                p = s.js(f"E('{gull}') ? v3(E('{gull}').location) : null")
                if p:
                    heights.append(round(p[1] - y, 2))
            hp = s.js("hp(P.Tester)")
            check("15 s among seals, sea lions, a dugong and a seagull (difficulty normal): not hurt at all", hp == 20, hp)
            alive = {k: s.js(f"E('{i}') ? [v3(E('{i}').location), hp(E('{i}'))] : null") for k, i in ids.items()}
            check("a seal and a sea lion on the beach stay there (they live on land too)", alive["seal"] and alive["sea_lion"], alive)
            check("a seal and a dugong in the sea are fine after 15 s (they don't drown)",
                  alive["seal_sea"] and alive["seal_sea"][1] == 10 and alive["dugong"] and alive["dugong"][1] == 10, alive)
            print("    seagull height above the beach:", heights)
            check("a seagull flies (more than 1.5 blocks up at some point)", heights and max(heights) > 1.5, heights)
            ids2 = script(s, "ocean:friends", "spawn seagull 2 Tester")
            check("ocean:friends spawn seagull 2 puts two in front of you", ids2 and len(ids2) == 2, ids2)
            s.cmd("kill @e[family=ocean_friend]")
            s.cmd("difficulty peaceful")
            bad = [line for line in s.ocean_errors() if any(w in line.lower() for w in ("friend", "entity", "ocean:", "scripting", "json", "molang"))]
            check("no content-log errors (sea friends)", not bad, "\n".join(bad[:12]))

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed")
    for name, _, detail in failed:
        print("  FAILED:", name, str(detail)[:300])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
