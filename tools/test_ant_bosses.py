"""Ant Colony tests: the two raid bosses, the antlion and the anteater (design/ant_raids.md 7.4, 7.5;
questions R 7 and R 8 of section 10). Only the mobs themselves are checked here, not the raid.

Same set-up as tools/test_ant_jobs.py: a throw-away flat world, Beta APIs and one simulated player
(who only stands at 0, 0 so the world keeps running; everything happens 20+ blocks away from them,
because both bosses bite players that come close).

Usage: python tools/test_ant_bosses.py [server-folder] [port]
A run takes about 3 minutes. Run tools/make_ants.py first.

What a server can NOT check: the boss bar, how the mobs look and move their bodies, sounds.

Things learned the hard way:
  - a boss's health after "ants:size_n" is right only one tick later (events land late)
  - an untamed colony ant walks up to a boss and bites it by itself (bosses are "monster"), so a
    test never has to push the ant; but it may be dead a few seconds later, so read the hit list
    (S.hits in the test pack) instead of the ant's health
  - "thrown by the swipe" is measured as: how much farther from the anteater did the ant get. An ant
    never walks away from the thing it is biting, so more than 2 blocks can only be the swipe.
  - the swipe's damage arrives with cause "entityExplosion" (a bite is "entityAttack"); the test tells
    them apart by the amount: swipe 3, anteater bite 5, antlion bite 4
  - the test server plays on Easy, where a PLAYER takes less from a mob (4 -> 3, 5 -> 3.5); ants take the full amount
  - the antlion reaches a player standing 2.0 blocks from its middle but not one at 2.5. Its bite knocks
    the player back out of reach, so a player who stands still is bitten only once
  - "cooldown_time" does nothing on delayed_attack: the time from bite to bite is "attack_duration"
"""
import sys
import time

from ant_bds import AntServer, FLOOR

args = sys.argv[1:]
SERVER = args[0] if args else "server_stone"
PORT = int(args[1]) if len(args) > 1 else 19410
results = []

ANTLION_HEALTH = {0: 60, 1: 60, 2: 90, 3: 130}       # size 0 = summoned with no size event
ANTEATER_HEALTH = {0: 160, 1: 160, 2: 240, 3: 320}
Y = FLOOR


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}  {detail}", flush=True)


def until(s, seconds, fn, every=1.0):
    end = time.time() + seconds
    while True:
        v = fn()
        if v:
            return v
        if time.time() >= end:
            return None
        s.wait(every)


def hits(s, hurt=None, by=None):
    """Hits from the test pack's list: [tick, who was hurt, damage, who did it, cause]."""
    return [h for h in s.js("S.hits") if (hurt is None or h[1] == hurt) and (by is None or h[3] == by)]


def clear(s):
    for kind in ("ants:antlion", "ants:anteater", "ants:ant"):
        s.js(f"gone('{kind}')")
    s.js("(S.hits.length = 0, S.bev.length = 0, 1)")
    s.wait(0.3)


def summon_all(s):
    made = {}
    for row, (kind, table) in enumerate((("antlion", ANTLION_HEALTH), ("anteater", ANTEATER_HEALTH))):
        for size in table:
            made[(kind, size)] = s.js(f"boss('{kind}', {20.5 + size * 8}, {Y}, {20.5 + row * 12}, {size})")
    s.wait(1.5)
    errors = s.ant_errors()
    check("both bosses summon in every size with no content-log errors", not errors,
          "\n   " + "\n   ".join(e[:260] for e in errors[:12]) if errors else f"{len(made)} mobs")
    seen, families = {}, {}
    for (kind, size), ident in made.items():
        st = s.js(f"bst('{ident}')")
        seen[f"{kind} {size}"] = (st["hp"], st["max"])
        families[kind] = st["fam"]
    want = {f"{kind} {size}": (hp, hp) for kind, table in (("antlion", ANTLION_HEALTH), ("anteater", ANTEATER_HEALTH))
            for size, hp in table.items()}
    check("health for no event / size_1 / size_2 / size_3: antlion 60 60 90 130, anteater 160 160 240 320", seen == want, seen)
    check("antlion families: antlion, ant_raider, monster, mob", families["antlion"] == ["antlion", "ant_raider", "monster", "mob"],
          families["antlion"])
    check("anteater families: anteater, ant_raider, monster, mob", families["anteater"] == ["anteater", "ant_raider", "monster", "mob"],
          families["anteater"])
    # the same events fired later (not as the spawn event) change the health too
    late = {}
    for kind, size in (("antlion", 3), ("anteater", 2)):
        ident = made[(kind, 0)]
        s.js(f"E('{ident}').triggerEvent('ants:size_{size}')")
        s.wait(0.5)
        st = s.js(f"bst('{ident}')")
        late[kind] = (st["hp"], st["max"])
    check("a size event fired later sets the health too (antlion size_3 = 130, anteater size_2 = 240)",
          late == {"antlion": (130, 130), "anteater": (240, 240)}, late)
    clear(s)


def antlion_bites(s):
    """R 7: does delayed_attack hit from a mob that cannot move?"""
    lion = s.js(f"boss('antlion', 20.5, {Y}, -20.5, 1)")
    s.wait(1)
    start = s.js(f"bst('{lion}')")
    ant = s.js(f"mk('bullet', 22, {Y}, -20.5, 'colony')")     # 1.5 blocks from the antlion
    moved = s.js(f"drift('{lion}', 200)", timeout=40)          # watch for 10 seconds
    end = s.js(f"bst('{lion}')")
    got, gave = hits(s, hurt="ants:antlion", by="ants:ant"), hits(s, hurt="ants:ant", by="ants:antlion")
    check("a colony ant bites the antlion (it loses health)", got and end["hp"] < start["hp"],
          f"{len(got)} bites, health {start['hp']} -> {end['hp']}")
    check("the antlion does not move at all in 10 s while it is being bitten", moved < 0.05 and start["pos"] == end["pos"],
          f"moved {moved} blocks, {start['pos']} -> {end['pos']}")
    left = s.js(f"st('{ant}')")
    check("R 7: the antlion's delayed_attack hurts a colony ant 1.5 blocks away (4 damage a bite)",
          gave and all(h[2] == 4 for h in gave),
          f"{len(gave)} bites of {sorted(set(h[2] for h in gave))} damage in 10 s; the ant (12 health) "
          f"{'has ' + str(left['hp']) + ' left' if left else 'is dead'}")
    gaps = [b[0] - a[0] for a, b in zip(gave, gave[1:])]
    print(f"    ticks between the antlion's bites: {gaps} (bosses_gen.ANTLION_BITE_TAKES = 1.5 s = 30 ticks)")
    print("    the antlion now faces", s.js(f"E('{lion}').getRotation().y"), "(it was summoned facing 0; the ant came from -90)")
    s.js("gone('ants:ant')")
    player_and_boss(s, lion, "antlion", (22.0, -20.5))
    return lion


def player_and_boss(s, boss, name, where):
    """The second test player walks into reach: it is bitten, and it can hit back."""
    s.js("(S.hits.length = 0, 1)")
    s.js(f"P.Bait.teleport({{x: {where[0]}, y: {Y}, z: {where[1]}}})")
    bitten = until(s, 10, lambda: hits(s, hurt="minecraft:player", by=f"ants:{name}"), 0.5)
    check(f"the {name} bites a player who comes close", bitten, bitten or hits(s))
    s.js(f"P.Bait.teleport(E('{boss}').location)")       # (the bite knocked the player away: step back in)
    s.wait(0.3)
    lost = s.js(f"hit(P.Bait, E('{boss}'))")
    check(f"a player can hurt the {name}", lost > 0, f"one punch took {lost}")
    s.js(f"P.Bait.teleport({{x: 0.5, y: {Y}, z: 4.5}})")
    s.js("P.Bait.getComponent('minecraft:health').resetToMaxValue()")
    s.wait(0.5)


def no_friendly_fire(s, lion):
    """An anteater right next to the antlion, with a swipe thrown in: nobody is hurt."""
    s.js("gone('ants:ant')")
    s.js("(S.hits.length = 0, 1)")
    eater = s.js(f"boss('anteater', 20.5, {Y}, -18.0, 1)")
    s.wait(1)
    before = (s.js(f"bst('{lion}')"), s.js(f"bst('{eater}')"))
    far = s.js(f"d3(E('{lion}').location, E('{eater}').location)")     # (well inside the swipe's 4 blocks)
    s.js(f"E('{eater}').triggerEvent('ants:swipe')")
    moved = s.js(f"drift('{lion}', 60)", timeout=20)
    s.wait(5)
    after = (s.js(f"bst('{lion}')"), s.js(f"bst('{eater}')"))
    check("antlion and anteater side by side do not hurt each other (also not with the swipe)",
          not hits(s) and before[0]["hp"] == after[0]["hp"] and before[1]["hp"] == after[1]["hp"] and moved < 0.05,
          f"hits {hits(s)}, antlion {before[0]['hp']} -> {after[0]['hp']} (moved {moved}), "
          f"anteater {before[1]['hp']} -> {after[1]['hp']}, {far:.1f} blocks apart when it swiped")
    clear(s)


def anteater_walks(s):
    """It goes to the nest door: the nearest trail mark."""
    mark = (-8, Y, 20)
    s.cmd(f"setblock {mark[0]} {mark[1]} {mark[2]} ants:trail_mark")
    eater = s.js(f"boss('anteater', -20.5, {Y}, 20.5, 1)")       # 12 blocks from the mark
    t0 = time.time()

    def near():
        p = s.js(f"bst('{eater}')")["pos"]
        d = ((p[0] - mark[0] - 0.5) ** 2 + (p[2] - mark[2] - 0.5) ** 2) ** 0.5
        return d if d < 4 else None
    d = until(s, 40, near, 1.0)
    check("the anteater walks to within 4 blocks of a trail mark 12 blocks away in 40 s", d,
          f"{time.time() - t0:.0f} s, {d:.1f} blocks from the mark" if d else f"still at {s.js(f'bst({eater!r})')['pos']}")
    s.cmd(f"setblock {mark[0]} {mark[1]} {mark[2]} air")
    return eater


def anteater_swipes(s, eater):
    """R 8: does knockback_roar start when its component group is added?"""
    out = []
    for n in (1, 2):
        s.js("gone('ants:ant')")
        s.js("(S.hits.length = 0, S.bev.length = 0, 1)")
        p = s.js(f"bst('{eater}')")["pos"]
        ant = s.js(f"mk('honeypot', {p[0] + 2}, {Y}, {p[2]}, 'colony')")     # the toughest ant: 15 health
        s.wait(0.3)
        r = s.js(f"swipe('{eater}', '{ant}', 50)", timeout=20)
        events = [(e[0], e[2]) for e in s.js("S.bev")]
        roar = [h for h in hits(s, hurt="ants:ant", by="ants:anteater") if h[2] == 3]
        done = [t for t, e in events if e == "ants:swipe_done"]
        began = [t for t, e in events if e == "ants:swipe"]
        ticks = done[0] - began[0] if done and began else None
        out.append((r, len(roar), ticks))
        thrown = r["away"] > 2 or r["up"] > 0.5
        check(f"R 8, swipe {n}: ants:swipe throws a colony ant 2 blocks away (and hurts it 3)", thrown and roar,
              f"{r['away']} blocks farther from the anteater, {r['up']} up, {len(roar)} hit of 3; health {r['hp0']} -> {r['hp1']}")
        check(f"R 8, swipe {n}: ants:swipe_done comes when the swipe is over (so the group is taken off again)",
              ticks is not None and 15 <= ticks <= 40, f"{ticks} ticks after ants:swipe; events {events}")
    # with the group gone nothing swipes by itself: 6 quiet seconds
    s.js("gone('ants:ant')")
    s.js("(S.bev.length = 0, 1)")
    s.wait(6)
    quiet = s.js("S.bev")
    check("no swipe happens by itself afterwards (6 s with no ants:swipe_done)", not quiet, quiet)
    # the bite: a colony ant near the anteater loses 5 a bite
    s.js("(S.hits.length = 0, 1)")
    p = s.js(f"bst('{eater}')")["pos"]
    s.js(f"mk('honeypot', {p[0] + 2}, {Y}, {p[2]}, 'colony')")
    bites = until(s, 12, lambda: [h for h in hits(s, hurt="ants:ant", by="ants:anteater") if h[2] == 5], 1.0)
    check("the anteater's own bite (delayed_attack) hurts a colony ant 5", bites, bites or hits(s))
    for i in range(3):      # three more ants, so at least one gets a bite in before it is eaten
        s.js(f"mk('bulldog', {p[0] - 2}, {Y}, {p[2] + i - 1}, 'colony')")
    took = until(s, 15, lambda: hits(s, hurt="ants:anteater", by="ants:ant"), 1.0)
    check("colony ants bite the anteater", took, f"{len(took or [])} bites, anteater health {s.js(f'bst({eater!r})')['hp']}")
    gave = [h for h in hits(s, hurt="ants:ant", by="ants:anteater") if h[2] == 5]
    print(f"    ticks between the anteater's bites: {[b[0] - a[0] for a, b in zip(gave, gave[1:])]} "
          "(bosses_gen.ANTEATER_BITE_TAKES = 0.8 s = 16 ticks)")
    s.js("gone('ants:ant')")
    s.wait(4)               # (let it calm down: no target left)
    p = s.js(f"bst('{eater}')")["pos"]
    player_and_boss(s, eater, "anteater", (p[0] + 3, p[2]))


def last_things(s):
    """Peaceful does not delete them, and they leave nothing behind when they die."""
    clear(s)
    s.js(f"boss('antlion', 20.5, {Y}, 20.5, 2)")
    s.js(f"boss('anteater', 28.5, {Y}, 20.5, 2)")
    s.cmd("difficulty peaceful")
    s.wait(6)
    left = [s.js(f"ow.getEntities({{type: 'ants:{k}'}}).length") for k in ("antlion", "anteater")]
    check("both bosses are still there after 6 s in Peaceful", left == [1, 1], left)
    s.cmd("difficulty easy")
    s.js("(S.deaths.length = 0, 1)")
    s.cmd("kill @e[family=ant_raider]")
    s.wait(3)
    items = s.js(f"drops(24.5, {Y}, 20.5, 16)")
    orbs = s.js("ow.getEntities({type: 'minecraft:xp_orb'}).length")
    died = sorted(d["type"] for d in s.js("S.deaths"))
    check("a dead boss drops nothing (no items, no experience)", died == ["ants:anteater", "ants:antlion"] and not items and not orbs,
          f"died {died}, items {items}, orbs {orbs}")


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("time set noon")
            s.js(f"spawn('Tester', 0.5, {Y}, 0.5)")
            s.wait(2)
            s.cmd("scriptevent ants:wild off Tester")      # no surprise wild ants while testing
            s.cmd(f"tickingarea add circle 0 {Y} 0 4 bosses")
            s.js(f"spawn('Bait', 0.5, {Y}, 4.5)")           # a second player, to be bitten
            s.wait(3)
            for fn in (summon_all, lambda s: no_friendly_fire(s, antlion_bites(s)), lambda s: anteater_swipes(s, anteater_walks(s)),
                       last_things):
                try:
                    fn(s)
                except Exception as e:   # keep going: one broken part should not hide the others
                    check("a test part ran to the end", False, repr(e)[:400])
                    clear(s)
            print("tps:", s.js("tps(5)", timeout=30))
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_bosses_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
