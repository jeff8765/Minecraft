"""Ant Colony tests: the nest TRAPS on the Ant Shop's Defenses page (scripts/traps.js): Sticky Traps, Acid
Sprayers, Pebble Traps and Barbed Wire.

Same set-up as tools/test_ant_defenses.py (and it borrows that file's helpers): a throw-away flat world, the
Beta APIs experiment and a simulated player "Tester" in Creative (so raiders leave it alone) with a colony
dug into a dirt hill. The colony's clock is stopped and surprise raids are off.

Usage: python tools/test_ant_traps.py [server-folder] [port] [parts]
    parts: any of 1 2 3 4 5 (default: all)
      1 the shop page, buying, where every trap block goes, taking traps away, putting them back
      2 sticky goo and pebble pockets in the tunnel (slowed, held, bonked, no door chewing while dizzy)
      3 acid sprayers: range, who they squirt at (and who not), walls, poison, splash, nothing underground
      4 barbed wire: scratches, slows, razor, electric zaps throw back; your own ants walk through
      5 everything at once: a real Trap-Jaw Scouts raid is won and the queen is never bitten
A full run takes about 8 minutes.
"""
import sys
import time

import test_ant_defenses as td
from ant_bds import AntServer
from test_ant_defenses import check, dbg, raid_cmd, pts, level, defs, door, raid, until, Nest, blk, put, freeze, hatch, one_raider, quiet, lone_wolf, defs_normal

args = sys.argv[1:]
SERVER = args[0] if args else "server_mountain"
PORT = int(args[1]) if len(args) > 1 else 19380
PARTS = [int(a) for a in args[2:]] or [1, 2, 3, 4, 5]
results = td.results

MUD = "minecraft:packed_mud"
STICKY = [("sap", "Sticky Sap", 90), ("honey", "Honey Glue", 220), ("silk", "Spider Silk", 450)]
ACID = [("squirter", "Acid Squirter", 150), ("sprayer", "Acid Sprayer", 350), ("cannon", "Acid Cannon", 700)]
PEBBLES = [("pebble_pocket", "Pebble Drop", 100), ("rock_pocket", "Rock Drop", 250), ("boulder_pocket", "Boulder Drop", 500)]
WIRE = [("barbed", "Barbed Wire", 80), ("razor", "Razor Wire", 200), ("electric", "Electric Wire", 400)]
ALL = ("sticky", "acid", "pebbles", "wire")


def traps(s, name="Tester"):
    return s.dump(name)["traps"]


def none_but(s, **want):
    """Set all four trap levels (missing ones = 0)."""
    for key in ALL:
        level(s, key, want.get(key, 0), wait=0.5)
    s.wait(0.6)


def near(a, b):
    return a is not None and b is not None and abs(a - b) < 0.05


def hp(s, eid):
    return s.js(f"(() => {{ const e = E('{eid}'); return e && e.isValid ? hp(e) : -1 }})()")


def slow_amp(s, eid):
    return s.js(f"(() => {{ const e = E('{eid}'); return e && e.isValid ? (e.getEffect('slowness')?.amplifier ?? -1) : -9 }})()")


def mob(s, kind, pos, frozen=True):
    eid = s.js(f"summon('{kind}', {pos[0]}, {pos[1]}, {pos[2]})")
    if frozen:
        freeze(s, eid)
    return eid


def gone(s, *ids):
    for eid in ids:
        s.js(f"(() => {{ const e = E('{eid}'); if (e && e.isValid) e.remove(); return 1 }})()")


def colony_ant(s):
    return s.js("(() => { const a = ow.getEntities({ type: 'ants:ant', tags: ['ants_colony'] }); return a.length ? a[0].id : null })()")


# ---------------------------------------------------------------- part 1
def part1(s, n):
    d = defs(s)
    page = d["page"]
    check("the Defenses page has the door, the walls and the four traps, in that order",
          page["rows"] == ["door", "walls", "sticky", "acid", "pebbles", "wire"], page["rows"])
    q = page["quotes"]
    check("the traps' first prices: Sticky Sap 90, Acid Squirter 150, Pebble Drop 100, Barbed Wire 80",
          [q[k]["cost"] for k in ALL] == [90, 150, 100, 80] and all(q[k]["top"] == 3 for k in ALL), {k: q[k]["cost"] for k in ALL})
    check("the page says 'Traps: none yet.'", "none yet" in page["body"].split("Traps:")[-1], page["body"])
    t = traps(s)
    check("a new nest has no trap blocks", all(b != "ants:goo_sap" for b in t["goo"]["blocks"]) and t["pockets"]["blocks"] == [MUD] * 2
          and t["wire"]["laid"] == 0, t)
    check(f"the goo goes on all {n.depth} steps of the stair", len(t["goo"]["at"]) == n.depth
          and [n.rel((p["x"] + 0.5, p["y"], p["z"] + 0.5)) for p in t["goo"]["at"]][0] == (4.0, 0.0, 1.0), t["goo"]["at"])

    pts(s, "set 5000")
    have = 5000
    for key, rows in (("sticky", STICKY), ("acid", ACID), ("pebbles", PEBBLES), ("wire", WIRE)):
        for i, (bk, name, cost) in enumerate(rows, start=1):
            r = pts(s, f"buy {key}")
            s.wait(1.0)
            t = traps(s)
            paid = r["ok"] and have - r["points"] == cost
            have = r["points"]
            if key == "sticky":
                ok = t["goo"]["blocks"] == [f"ants:goo_{bk}"] * n.depth
                what = t["goo"]["blocks"]
            elif key == "acid":
                want = [f"ants:acid_{bk}"] * (1 if i == 1 else 2)
                ok = t["tanks"]["blocks"][:len(want)] == want and (i > 1 or t["tanks"]["blocks"][1] == "minecraft:air")
                what = t["tanks"]["blocks"]
            elif key == "pebbles":
                ok = t["pockets"]["blocks"] == [f"ants:{bk}"] + [MUD if i == 1 else f"ants:{bk}"]
                what = t["pockets"]["blocks"]
            else:
                up = n.depth + 1
                seen = [blk(s, n.at(f, r, up))[0] for f, r in ((13, 0), (5, 3), (8, -3), (13, -3))]
                ok = t["wire"]["laid"] == t["wire"]["cols"] == 28 and seen == [f"ants:wire_{bk}"] * 4
                what = (t["wire"]["laid"], seen)
            check(f"buying {key} level {i}: the {name} for {cost} points", paid and t["levels"][key] == i and ok, (r, what))
    r = pts(s, "buy wire")
    check("...and a fourth level of wire can't be bought", r["ok"] is False and r["reason"] == "maxed", r)
    body = defs(s)["page"]["body"]
    check("the page lists them: 'Traps: Spider Silk, Acid Cannon, Boulder Drop, Electric Wire'",
          "Spider Silk, Acid Cannon, Boulder Drop, Electric Wire" in body, body)
    t = traps(s)
    check("the wire lies on the grass round the hole (every column at grass level on the flat hill)",
          all(y == t["wire"]["y"] for y in t["wire"]["spots"]), t["wire"]["spots"])
    check("...and leaves the way out of the hole and the guard post free", all(not blk(s, n.at(f, 0, n.depth + 1))[0].startswith("ants:wire") for f in (10, 11, 12)),
          [blk(s, n.at(f, 0, n.depth + 1)) for f in (10, 11, 12)])

    none_but(s)
    t = traps(s)
    check("taking the traps away: the stair is clear again", t["goo"]["blocks"] == ["minecraft:air"] * n.depth, t["goo"]["blocks"])
    check("...the tanks are gone", t["tanks"]["blocks"] == ["minecraft:air"] * 2, t["tanks"]["blocks"])
    check("...the ceiling is plain nest wall again", t["pockets"]["blocks"] == [MUD] * 2, t["pockets"]["blocks"])
    check("...and the wire is rolled up", t["wire"]["laid"] == 0, t["wire"]["laid"])

    level(s, "sticky", 1)
    p = n.at(6, 0, 3)
    s.cmd(f"setblock {p[0]} {p[1]} {p[2]} air")
    s.wait(0.5)
    gap = blk(s, p)[0]
    s.cmd("scriptevent ants:traps Tester")
    s.wait(0.8)
    check("a missing puddle of goo is put back", gap == "minecraft:air" and blk(s, p)[0] == "ants:goo_sap", (gap, blk(s, p)))

    tr = traps(s)["tanks"]["at"][1]
    s.cmd(f"setblock {tr['x']} {tr['y']} {tr['z']} cobblestone")
    s.wait(0.4)
    level(s, "acid", 2)
    t = traps(s)
    check("a block of yours where a tank goes stays (only the other tank is put down)",
          t["tanks"]["blocks"] == ["ants:acid_sprayer", "minecraft:cobblestone"], t["tanks"]["blocks"])
    s.cmd(f"setblock {tr['x']} {tr['y']} {tr['z']} air")
    none_but(s)


# ---------------------------------------------------------------- part 2
def part2(s, n):
    quiet(s)
    lone_wolf(s)
    defs_normal(s)
    s.js("clearAnts()")
    level(s, "door", 1)
    s.cmd("scriptevent ants:defenses mend Tester")
    none_but(s, sticky=2)
    td.put(s, "Tester", n.mid(0, -6))

    rid = one_raider(s)[0]
    put(s, rid, n.mid(6, 0, 3))
    amp = until(s, 3, lambda: (lambda a: a if a == 3 else None)(slow_amp(s, rid)), 0.25)
    check("Honey Glue: a raider on the stair is slowed (Slowness IV)", amp == 3, slow_amp(s, rid))
    check("...and counted as slowed", traps(s)["slowed"] >= 1, traps(s)["slowed"])
    gone(s, rid)
    quiet(s)

    # Spider Silk holds a raider still, and a held raider does not chew the door
    level(s, "sticky", 3)
    s.cmd("scriptevent ants:defenses mend Tester")
    rid = one_raider(s)[0]
    h0 = traps(s)["held"]
    put(s, rid, n.mid(5, 0, 2))
    s.wait(0.8)
    t = traps(s)
    check("Spider Silk: a raider stepping in is held fast", t["held"] == h0 + 1 and rid in t["stunned"] and slow_amp(s, rid) == 255, (t["held"], t["stunned"], slow_amp(s, rid)))
    s.wait(0.9)
    check("...and while held it does not chew the door", door(s)["hp"] == 40, door(s)["hp"])
    chewed = until(s, 6, lambda: door(s)["hp"] < 40, 0.5)
    check("...but it chews again once the silk lets go", chewed, door(s)["hp"])
    gone(s, rid)
    quiet(s)

    # pebbles
    none_but(s, pebbles=1)
    s.cmd("scriptevent ants:defenses mend Tester")
    rid = one_raider(s)[0]
    freeze(s, rid)
    d0 = traps(s)["drops"]
    h0 = hp(s, rid)
    put(s, rid, n.mid(4, 0, 1))
    dropped = until(s, 2, lambda: traps(s)["drops"] > d0, 0.25)
    t = traps(s)
    check("Pebble Drop: a raider right at the door gets stones on its head", dropped and rid in t["stunned"], (t["drops"], t["stunned"]))
    check(f"...1 damage (it had {h0})", near(hp(s, rid), h0 - 1), hp(s, rid))
    again = until(s, 6, lambda: traps(s)["drops"] >= d0 + 2, 0.5)
    check("...and the pocket fills up and drops again a few seconds later", again, traps(s)["drops"] - d0)
    gone(s, rid)

    rid = one_raider(s)[0]
    freeze(s, rid)
    put(s, rid, n.mid(5, 0, 2))
    d0 = traps(s)["drops"]
    s.wait(2.5)
    check("Pebble Drop has only one pocket: the second step gets nothing", traps(s)["drops"] == d0, traps(s)["drops"] - d0)
    h0 = hp(s, rid)
    level(s, "pebbles", 2)
    hit = until(s, 3, lambda: traps(s)["drops"] > d0, 0.25)
    check(f"Rock Drop fills the second pocket too: 2 damage there (it had {h0})", hit and near(hp(s, rid), h0 - 2), hp(s, rid))
    gone(s, rid)

    level(s, "pebbles", 3)
    rid = one_raider(s)[0]
    freeze(s, rid)
    s.wait(3.2)                                     # (the pockets fill up)
    d0 = traps(s)["drops"]
    h0 = hp(s, rid)
    put(s, rid, n.mid(5, 0, 2))
    hit = until(s, 2, lambda: traps(s)["drops"] > d0, 0.25)
    check(f"Boulder Drop: 4 damage (it had {h0})", hit and (near(hp(s, rid), h0 - 4) or (h0 <= 4 and hp(s, rid) == -1)), hp(s, rid))
    gone(s, rid)
    quiet(s)
    none_but(s)


# ---------------------------------------------------------------- part 3
def part3(s, n):
    quiet(s)
    s.js("clearAnts()")
    none_but(s, acid=1)
    td.put(s, "Tester", n.mid(0, -6))
    up = n.depth + 1
    husk = mob(s, "minecraft:husk", n.mid(8, -5, up))
    h0 = hp(s, husk)
    t0 = traps(s)
    shot = until(s, 5, lambda: traps(s)["hits"] > t0["hits"], 0.25)
    check("Acid Squirter: it squirts a husk 4 blocks away", shot, traps(s))
    check(f"...2 damage ({h0} -> {hp(s, husk)})", hp(s, husk) == h0 - 2, hp(s, husk))

    put(s, husk, n.mid(8, -8, up))
    s.wait(3.5)
    t0 = traps(s)
    s.wait(4)
    check("...a husk 7 blocks away is out of its reach (6)", traps(s)["shots"] == t0["shots"], traps(s)["shots"] - t0["shots"])
    level(s, "acid", 2)
    shot = until(s, 4, lambda: traps(s)["hits"] > t0["hits"], 0.25)
    check("Acid Sprayer reaches it (8)", shot, traps(s))
    gone(s, husk)

    # wall in the way
    a, b = n.at(6, -3, up), n.at(10, -3, up + 3)
    s.cmd(f"fill {a[0]} {a[1]} {a[2]} {b[0]} {b[1]} {b[2]} stone")
    husk = mob(s, "minecraft:husk", n.mid(8, -5, up))
    s.wait(3)
    t0 = traps(s)
    s.wait(4)
    check("a wall between the tanks and the husk: no squirts", traps(s)["shots"] == t0["shots"], traps(s)["shots"] - t0["shots"])
    s.cmd(f"fill {a[0]} {a[1]} {a[2]} {b[0]} {b[1]} {b[2]} air")
    shot = until(s, 4, lambda: traps(s)["shots"] > t0["shots"], 0.25)
    check("...take the wall away and they squirt", shot, traps(s))
    gone(s, husk)

    # who is NOT squirted
    level(s, "acid", 3)
    hatch(s, 2)
    ant = colony_ant(s)
    cow = mob(s, "minecraft:cow", n.mid(8, -4, up))
    vil = mob(s, "minecraft:villager_v2", n.mid(8, 4, up))
    if ant:
        put(s, ant, n.mid(12, 0, up))
    s.wait(3)
    t0 = traps(s)
    s.wait(5)
    check("a cow, a villager, one of your ants and you are never squirted", traps(s)["shots"] == t0["shots"] and ant,
          (traps(s)["shots"] - t0["shots"], ant))
    gone(s, cow, vil)
    s.js("clearAnts()")

    # poison on a raider, splash on two husks
    level(s, "acid", 2)
    lone_wolf(s)
    rid = one_raider(s)[0]
    freeze(s, rid)
    put(s, rid, n.mid(8, -5, up))
    stung = until(s, 5, lambda: s.js(f"!!E('{rid}')?.getEffect('poison')"), 0.25)
    check("the Acid Sprayer's acid stings a raider (Poison)", stung, stung)
    gone(s, rid)
    quiet(s)
    level(s, "acid", 3)
    h1 = mob(s, "minecraft:husk", n.mid(8, -5, up))
    h2 = mob(s, "minecraft:husk", n.mid(9, -5, up))
    sp0 = traps(s)["splashed"]
    splashed = until(s, 5, lambda: traps(s)["splashed"] > sp0, 0.25)
    check("the Acid Cannon splashes the husk standing next to the one it hit", splashed and hp(s, h1) < 20 and hp(s, h2) < 20, (hp(s, h1), hp(s, h2)))
    gone(s, h1, h2)

    # nothing underground
    lone_wolf(s)
    rid = one_raider(s)[0]
    freeze(s, rid)
    put(s, rid, n.mid(5, 0, 2))
    s.wait(2.5)
    t0 = traps(s)
    s.wait(4)
    check("a raider down in the tunnel is not squirted (the tanks can't see it)", traps(s)["shots"] == t0["shots"], traps(s)["shots"] - t0["shots"])
    gone(s, rid)
    quiet(s)
    none_but(s)


# ---------------------------------------------------------------- part 4
def part4(s, n):
    quiet(s)
    s.js("clearAnts()")
    none_but(s, wire=1)
    td.put(s, "Tester", n.mid(0, -6))
    up = n.depth + 1
    spot = n.mid(13, 0, up)                         # the wire in front of the hole (4 blocks out, where you walk out)
    check("there is wire on the way out of the hole", blk(s, n.at(13, 0, up))[0] == "ants:wire_barbed", blk(s, n.at(13, 0, up)))

    husk = mob(s, "minecraft:husk", spot, frozen=False)
    amp = until(s, 2, lambda: slow_amp(s, husk) == 0, 0.2)
    check("Barbed Wire slows a husk standing in it (Slowness I)", amp, slow_amp(s, husk))
    gone(s, husk)
    husk = mob(s, "minecraft:husk", spot)
    t0 = traps(s)
    s.wait(3.3)
    lost = 20 - hp(s, husk)
    check(f"...and scratches it for 1 every second (lost {lost} in 3.3 s)", 3 <= lost <= 4 and traps(s)["scratches"] - t0["scratches"] in (lost - 1, lost), lost)
    gone(s, husk)

    level(s, "wire", 2)
    husk = mob(s, "minecraft:husk", spot)
    s.wait(2.2)
    lost = 20 - hp(s, husk)
    check(f"Razor Wire scratches for 2 (lost {lost} in 2.2 s)", lost in (4, 6), lost)
    gone(s, husk)

    level(s, "wire", 3)
    husk = mob(s, "minecraft:husk", spot, frozen=False)
    z0 = traps(s)["zaps"]
    zapped = until(s, 2, lambda: traps(s)["zaps"] > z0, 0.1)
    s.wait(1.2)
    w = td.where(s, n, husk)
    check("Electric Wire zaps a husk and throws it back, away from the hole", zapped and w and w[0] >= 14.3, w)
    check(f"...the zap hurts too (lost {20 - hp(s, husk)})", 20 - hp(s, husk) >= 5, hp(s, husk))
    gone(s, husk)

    hatch(s, 1)
    ant = colony_ant(s)
    if ant:
        put(s, ant, spot)
        h0 = hp(s, ant)
        sc0 = traps(s)["scratches"]
        s.wait(2.5)
        check("one of your ants in the wire: no scratch, no slowness", ant and hp(s, ant) == h0 and traps(s)["scratches"] == sc0 and slow_amp(s, ant) == -1,
              (hp(s, ant), h0, slow_amp(s, ant)))
    else:
        check("one of your ants in the wire: no scratch, no slowness", False, "no ant hatched")
    s.js("clearAnts()")
    none_but(s)


# ---------------------------------------------------------------- part 5
def part5(s, n):
    quiet(s)
    td.raids_normal(s)
    defs_normal(s)
    s.js("clearAnts()")
    level(s, "door", 1)
    s.cmd("scriptevent ants:defenses mend Tester")
    none_but(s, sticky=3, acid=3, pebbles=3, wire=3)
    hatch(s, 5)
    td.put(s, "Tester", n.mid(0, -6))
    t0 = traps(s)
    raid_cmd(s, "start scouts")
    raid_cmd(s, "wave", 1)
    done = until(s, 150, lambda: (lambda r: r if r["state"] == "idle" else None)(raid(s)), 2)
    t = traps(s)
    check("a Trap-Jaw Scouts raid with every trap: won", done and done["last"] == "won", done and (done["state"], done["last"]))
    check("...the queen was never bitten", done and done["queen"] == done["queen_max"], done and done["queen"])
    used = {k: t[k] - t0[k] for k in ("shots", "scratches", "drops", "held")}
    check("...and the traps did their bit (acid squirts and wire scratches at least)", used["shots"] > 0 and used["scratches"] > 0, used)
    quiet(s)
    none_but(s)


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("gamerule dodaylightcycle false")
            s.cmd("time set noon")
            hill = s.hill(size=48)
            d = s.colony("Tester", "weaver", hill=hill)
            s.cmd("scriptevent ants:wild off Tester")
            s.js("P.Tester.setGameMode('Creative')")
            dbg(s, "fast 0")
            raid_cmd(s, "off")
            n = Nest(d["colony"]["nest"])
            for number, fn in ((1, part1), (2, part2), (3, part3), (4, part4), (5, part5)):
                if number in PARTS:
                    print(f"--- part {number}", flush=True)
                    try:
                        fn(s, n)
                    except Exception as e:      # one broken part should not hide the others
                        check(f"part {number} ran to the end", False, repr(e)[:300])
            errors = [e for e in s.ant_errors() if "[ants] points " not in e]
            check("no content-log errors during the tests", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
        finally:
            passed = sum(ok for _, ok in results)
            print(f"\ntraps: {passed}/{len(results)} passed")
            for name, ok in results:
                if not ok:
                    print("   FAILED:", name)


if __name__ == "__main__":
    main()
