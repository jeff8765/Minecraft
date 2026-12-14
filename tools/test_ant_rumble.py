"""Ant Colony tests: the Beetle Bash raid (raid 5 of 7) and the Ultimate Bug Rumble (the bonus raid).

Same set-up as tools/test_ant_raids.py (it borrows that file's helpers): a throw-away flat world, the Beta
APIs experiment, a GameTest simulated player ("Tester", in Creative unless a check needs Survival) with a
colony dug into a dirt hill.

Usage: python tools/test_ant_rumble.py [server-folder] [port] [slices]
    slices: any of 1 2 3 (default: all)
      1  Beetle Bash: where it sits in the list, old saves move up, raid beetles, the Beetle King, the trophy
      2  the Bug Rumble: the arena, rounds and their bugs, points, being knocked out, leaving, the arena goes away
      3  winning the Rumble: champion, sent home, the tool prize (Reinforced Crystal, shop.js)
A full run takes about 5 minutes.

Things a server test cannot see (check in the real game): the Raids page buttons, how the arena looks, the
Beetle King's golden skin, how hard the ten rounds really are for a kid.
"""
import sys

import test_ant_raids as T
from test_ant_raids import check, dbg, raid_cmd, raid, jobs, points, until, state_is, hatch, calm, Nest, results
from ant_bds import AntServer

args = sys.argv[1:]
SERVER = args[0] if args else "server_plains"
PORT = int(args[1]) if len(args) > 1 else 19380
SLICES = [int(a) for a in args[2:]] or [1, 2, 3]


def rumble(s):
    return s.dump()["rumble"]


def rum(s, text, wait=0.8):
    s.cmd(f"scriptevent ants:rumble {text} Tester")
    s.wait(wait)


def where(s):
    return s.js("v3(P.Tester.location)")


def blk(s, x, y, z):
    return s.js(f"blk({x}, {y}, {z})")


# ---------------------------------------------------------------- slice 1: Beetle Bash
def slice1(s, n):
    calm(s)
    hatch(s, 6)
    dbg(s, "set food 30")
    # old saves: raid level 5 (antlion) and 6 (anteater) from before Beetle Bash move up one; 4 stays
    got = {}
    for old in (4, 5, 6):
        raid_cmd(s, f"oldsave {old}", 0.4)
        got[old] = raid(s)["level"]
    check("an old save keeps what it had: level 4 stays 4, antlion (5) becomes 6, anteater (6) becomes 7",
          got == {4: 4, 5: 6, 6: 7}, got)
    raid_cmd(s, "level 4", 0.4)
    raid_cmd(s, "start beetles", 0.6)
    check("(a colony that has not won the army march can still be raided by beetles with the cheat command)", raid(s)["type"] == "beetles", raid(s)["type"])
    r = raid(s)
    check("Beetle Bash: 3 waves, called Beetle Bash", r["name"] == "Beetle Bash" and r["waves"] == 3, (r["name"], r["waves"]))
    raid_cmd(s, "wave", 1.5)          # (skip the warning)
    r = state_is(s, "wave", 10, alive=2)
    rs = [x for x in s.js("raiders()") if x[1] == "beetle"]
    check("wave 1: two or more beetles come", r and len(rs) >= 2, rs)
    if rs:
        info = s.js(f"(() => {{ const e = E('{rs[0][0]}'); return [e.matches({{families: ['ant_raider']}}), e.matches({{families: ['beetle']}}), "
                    f"e.getComponent('minecraft:variant')?.value ?? 0, hp(e)] }})()")
        check("...raid beetles are raiders (family ant_raider) and still beetles, normal looks, 24 health", info == [True, True, 0, 24], info)

        def fought():
            now = {x[0]: x[5] for x in s.js("raiders()")}
            return any(h < 24 for h in now.values()) or len(now) < len(rs)
        check("your ants run out and fight them (a beetle gets hurt within 40 s)", until(s, 40, fought, 1), s.js("raiders()"))
    raid_cmd(s, "wave", 1)            # wave 1 over
    raid_cmd(s, "wave", 1)            # skip the lull
    raid_cmd(s, "wave", 1)            # wave 2 over
    raid_cmd(s, "wave", 1)            # skip the lull
    r = state_is(s, "wave", 15, alive=1)
    king = until(s, 20, lambda: [x for x in s.js("raiders()") if x[8] == "Beetle King"], 1)
    check("the last wave brings the Beetle King", r and r["wave"] == 3 and king, s.js("raiders()"))
    if king:
        k = king[0]
        info = s.js(f"(() => {{ const e = E('{k[0]}'); return [hp(e), e.getComponent('minecraft:variant')?.value ?? 0, "
                    f"r3(e.getComponent('minecraft:scale')?.value ?? 1)] }})()")
        check("...90 health, the golden look (variant 1), 1.6 times as big", info == [90, 1, 1.6], info)
        check("...and the raid line shows his health", until(s, 4, lambda: "Beetle King" in raid(s)["status"], 0.5), raid(s)["status"])
    p0 = points(s)
    raid_cmd(s, "wave", 2)            # last wave over: won
    r = until(s, 6, lambda: (lambda r: r if r["state"] == "idle" else None)(raid(s)), 0.5)
    check("beating the last wave wins Beetle Bash", r and r["last"] == "won", r and r["last"])
    check("...the Golden Horn trophy, 100 Ant Points", "ants:trophy_beetles" in s.js("inv(P.Tester)") and points(s) - p0 >= 100,
          (s.js("inv(P.Tester)"), points(s) - p0))
    check("...and the Antlion Trap is unlocked next (level 6)", raid(s)["level"] == 6, raid(s)["level"])
    raid_cmd(s, "start scouts", 0.6)
    check("with the antlion unlocked the scouts are the Bullet Ant Strike Team", raid(s)["name"] == "Bullet Ant Strike Team", raid(s)["name"])
    raid_cmd(s, "stop", 1)
    raid_cmd(s, "level 4", 0.4)
    raid_cmd(s, "start scouts", 0.6)
    check("...and before it, still the Trap-Jaw Scouts", raid(s)["name"] == "Trap-Jaw Scouts", raid(s)["name"])
    calm(s)


# ---------------------------------------------------------------- slice 2: the Rumble
def slice2(s, n):
    calm(s)
    s.js("P.Tester.setGameMode('Creative')")
    stand = {"x": n.exit["x"] + 0.5, "y": n.exit["y"], "z": n.exit["z"] - 3.5}
    T.stand(s, stand["x"], stand["y"], stand["z"])
    home = where(s)
    rum(s, "close", 0.3)
    check("(locked until the anteater is beaten)", rumble(s)["open"] is False, rumble(s)["open"])
    raid_cmd(s, "trophy anteater", 0.4)
    check("beating The Anteater unlocks the Bug Rumble", rumble(s)["open"] is True)
    s.cmd("difficulty peaceful")
    rum(s, "start")
    check("no Rumble on Peaceful", not rumble(s)["running"])
    s.cmd("difficulty normal")
    dbg(s, "rumbleset INTRO 2")
    dbg(s, "rumbleset REST 2")
    rum(s, "start", 1.5)
    d = rumble(s)
    a = d["arena"]
    check("the Rumble starts: an arena in the sky right above you", d["running"] and a and a["y"] == 250 and abs(a["x"] - home[0]) < 1.5 and abs(a["z"] - home[2]) < 1.5, d)
    if not d["running"]:
        return
    x, y, z = a["x"], a["y"], a["z"]
    me = where(s)
    check("...and you are teleported into it", d["inArena"] and abs(me[1] - (y + 1)) < 1.5, me)
    check("...it remembers where to send you home", d["back"] and abs(d["back"]["x"] - home[0]) < 0.6, d["back"])
    look = [blk(s, x, y, z), blk(s, x + 11, y + 1, z), blk(s, x - 11, y + 2, z - 4), blk(s, x, y + 9, z), blk(s, x + 11, y + 6, z), blk(s, x + 8, y, z + 8), blk(s, x, y + 3, z)]
    check("...floor with a yellow middle, mud-brick walls with lamps, an invisible roof and wall tops, red gates, room to move",
          look == ["minecraft:yellow_glazed_terracotta", "minecraft:mud_bricks", "minecraft:ochre_froglight", "minecraft:barrier",
                   "minecraft:barrier", "minecraft:red_nether_brick", "minecraft:air"], look)
    rum(s, "start", 0.3)
    check("(only one Rumble at a time)", rumble(s)["round"] <= 1)
    r = until(s, 12, lambda: (lambda d: d if d["state"] == "fight" and len(d["foes"]) >= 3 else None)(rumble(s)), 0.5)
    check("round 1: Bedbug Brawl, three bedbugs come in through the gates", r and r["round"] == 1 and r["foes"] == ["bedbug"] * 3, r)
    p0 = points(s)
    rum(s, "next", 1)
    r = until(s, 6, lambda: (lambda d: d if d["state"] in ("rest", "fight") and d["cleared"] == 1 else None)(rumble(s)), 0.5)
    check("beating them clears round 1 (10 Ant Points) and round 2 comes after a rest", r and points(s) - p0 >= 10, (r, points(s) - p0))
    r = until(s, 10, lambda: (lambda d: d if d["state"] == "fight" and d["round"] == 2 and d["foes"] else None)(rumble(s)), 0.5)
    check("round 2: trap-jaw ants", r and set(r["foes"]) == {"ant:trapjaw"}, r)
    rum(s, "round 8", 1)
    king = until(s, 10, lambda: (lambda d: d if "king" in d["foes"] else None)(rumble(s)), 0.5)
    check("round 8, Royal Beetles: two beetles and then the Beetle King", king and king["foes"].count("beetle") == 2, king)
    rum(s, "round 10", 1)
    boss = until(s, 12, lambda: (lambda d: d if "anteater" in d["foes"] else None)(rumble(s)), 0.5)
    check("round 10: THE ANTEATER (with beetles and bedbugs first)", boss, rumble(s))
    hp = s.js("(() => { const e = mc.world.getDimension('overworld').getEntities({type: 'ants:anteater', tags: ['ants_rumble']})[0]; return e ? hp(e) : -1 })()")
    check("...not at full health (tough 0.6 of 160)", hp == 96, hp)
    # bugs never leave the arena
    s.js(f"(() => {{ for (const e of ow.getEntities({{tags: ['ants_rumble']}})) e.teleport({{x: {x + 30}, y: {y + 1}, z: {z}}}); return 1 }})()")
    s.wait(1.5)
    out = s.js(f"ow.getEntities({{tags: ['ants_rumble']}}).filter(e => Math.abs(e.location.x - {x + 0.5}) > 12).length")
    check("a bug that gets out of the arena is put back in", out == 0, out)

    # knocked out: two hearts left = sent home, healed; the only player out = the Rumble is lost
    # (removing every bug would WIN the round, and round 10 is the last: go back to round 1 instead)
    rum(s, "round 1", 1)
    s.js("P.Tester.setGameMode('Survival')")
    s.js("P.Tester.getComponent('minecraft:health').setCurrentValue(7)")
    s.js("P.Tester.applyDamage(4)")
    s.wait(1.5)
    d = rumble(s)
    me = where(s)
    hp = s.js("hp(P.Tester)")
    check("knocked out at two hearts: you are sent home and healed", abs(me[0] - home[0]) < 1 and abs(me[2] - home[2]) < 1 and abs(me[1] - home[1]) < 2 and hp >= 10, (me, hp))
    check("...the Rumble is over (lost), the arena is gone and no bug is left", not d["running"] and d["results"][-1]["result"] == "lost" and
          blk(s, x, y, z) == "minecraft:air" and blk(s, x + 11, y + 1, z) == "minecraft:air" and blk(s, x, y + 9, z) == "minecraft:air" and
          s.js("ow.getEntities({tags: ['ants_rumble']}).length") == 0, d)
    check("...and the saved spot is forgotten", d["back"] is None, d["back"])
    s.js("P.Tester.setGameMode('Creative')")

    # leaving by yourself (a Home Trail, a pearl): you are out, and the things lying there come down with you
    rum(s, "start", 1.5)
    d = rumble(s)
    if d["running"]:
        a = d["arena"]
        s.js(f"ow.spawnItem(new mc.ItemStack('minecraft:apple', 3), {{x: {a['x'] + 2.5}, y: {a['y'] + 1.2}, z: {a['z'] + 0.5}}})")
        s.wait(0.5)
        T.stand(s, home[0], home[1], home[2])
        r = until(s, 5, lambda: (lambda d: d if not d["running"] else None)(rumble(s)), 0.5)
        check("walking out of the arena (here: a teleport home) ends your Rumble", r and r["results"][-1]["result"] == "lost", r)
        apples = s.js(f"ow.getEntities({{type: 'minecraft:item', location: {{x: {home[0]}, y: {home[1]}, z: {home[2]}}}, maxDistance: 4}}).length + inv(P.Tester).filter(i => i.startsWith('minecraft:apple')).length")
        check("...and what was lying in the arena comes down to where the Rumble started", apples >= 1, apples)
    s.js("P.Tester.runCommand('clear @s minecraft:apple')")
    # something in the sky: the arena goes lower
    s.cmd(f"setblock {int(home[0] // 1)} 255 {int(home[2] // 1)} stone")
    rum(s, "start", 1.5)
    d = rumble(s)
    check("with something in the sky at 250 the arena is built lower (230)", d["running"] and d["arena"]["y"] == 230, d["arena"])
    rum(s, "stop", 1.5)
    s.cmd(f"setblock {int(home[0] // 1)} 255 {int(home[2] // 1)} air")
    me = where(s)
    check("'rumble stop' sends you home too", abs(me[0] - home[0]) < 1 and abs(me[2] - home[2]) < 1, me)


# ---------------------------------------------------------------- slice 3: winning
def slice3(s, n):
    calm(s)
    s.js("P.Tester.setGameMode('Creative')")
    T.stand(s, n.exit["x"] + 0.5, n.exit["y"], n.exit["z"] - 3.5)
    home = where(s)
    raid_cmd(s, "trophy anteater", 0.4)
    reinforced0 = rumble(s)["reinforced"]
    # a tool to see the prize work on (bought with points)
    s.cmd("scriptevent ants:points add 2000 Tester")
    s.cmd("scriptevent ants:points buy mop Tester")
    s.wait(0.5)
    rum(s, "start", 1.5)
    p0 = points(s)
    rum(s, "win", 2)
    d = rumble(s)
    me = where(s)
    check("winning: the Rumble ends, you are sent home and the arena is gone", not d["running"] and d["results"][-1]["result"] == "won" and
          abs(me[0] - home[0]) < 1 and abs(me[2] - home[2]) < 1, (d["results"][-1:], me))
    check("...300 Ant Points and a win counted", points(s) - p0 >= 300 and d["wins"] >= 1, (points(s) - p0, d["wins"]))
    if d["reinforced"] is None:
        print("[INFO] shop.js has no unlockReinforced yet: the tool prize was not checked", flush=True)
    else:
        inv = s.js("inv(P.Tester)")
        check("...Reinforced Crystal is unlocked and your tools became level 4", reinforced0 is False and d["reinforced"] is True and any(i.endswith("_4") for i in inv), inv)


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("time set noon")
            d = s.colony("Tester", "weaver")
            s.cmd("scriptevent ants:wild off Tester")
            s.js("P.Tester.setGameMode('Creative')")
            dbg(s, "fast 0")
            raid_cmd(s, "off", 0.3)
            n = Nest(d["colony"]["nest"])
            s.wait(1)
            for number, fn in ((1, slice1), (2, slice2), (3, slice3)):
                if number in SLICES:
                    print(f"--- slice {number}", flush=True)
                    try:
                        fn(s, n)
                    except Exception as e:      # one broken slice should not hide the others
                        check(f"slice {number} ran to the end", False, repr(e)[:300])
            errors = s.ant_errors()
            check("no content-log errors during the tests", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
        finally:
            passed = sum(ok for _, ok in results)
            print(f"\nrumble: {passed}/{len(results)} passed")
            for name, ok in results:
                if not ok:
                    print("   FAILED:", name)


if __name__ == "__main__":
    main()
