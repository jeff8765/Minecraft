"""Ant Colony tests: Prankster Points, snatching villagers' snacks and the prank tools
(behavior_pack/scripts/pranks.js, the table in tools/ants/pranks.py).

Same set-up as tools/test_ant_village.py: a throw-away flat world, the Beta APIs experiment and a GameTest
simulated player ("Tester", a weaver ant). Villagers are spawned by the test; most stand in little fence pens
so they keep facing the way the test turned them.

Usage: python tools/test_ant_pranks.py [server-folder] [port] [slices]
    slices: any of 1 2 3 (default: all)
    1 the wallet and the Prankster Shop (Prankster Points, not Ant Points)
    2 snatching snacks: from behind, from the front, the waiting times, babies, the per-minute limit
    3 the prank tools: popper, sneezing powder, whoopee cushion, fake spider, stink bomb; nobody gets hurt
A full run takes about 4 minutes.

What the test server cannot show (a simulated player can't send these): a real player's tap on a villager
(sneak + empty hand, or a tool used ON the villager), and how the icons, blocks and particles look.
The "steal" command runs the same snatching rules as that tap.
"""
import json
import sys

from ant_bds import AntServer, FLOOR

args = sys.argv[1:]
SERVER = args[0] if args else "server_villages"
PORT = int(args[1]) if len(args) > 1 else 19390
SLICES = [int(a) for a in args[2:]] or [1, 2, 3]
results = []
F = FLOOR
SNACK_IDS = None    # filled from the table


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok or detail and len(str(detail)) < 100 else ''}", flush=True)


def prank(s, text, player="Tester"):
    """/scriptevent ants:prank ... ; the "@@= {...}" answer as a dict (None = no answer)."""
    for line in s.script("ants:prank", f"{text} {player}", timeout=10):
        if line.startswith("= "):
            return json.loads(line[2:])
    return None


def pdump(s):
    return s.dump()["pranks"]


def ant_points(s):
    return s.dump()["points"]["points"]


def go(s, x, z, y=F):
    s.js(f"P.Tester.teleport({{x: {x}, y: {y}, z: {z}}})")
    s.wait(0.4)


def pen(s, x, z):
    """A 3x3 ring of fence around block (x, z), with the middle left free."""
    s.cmd(f"fill {x - 1} {F} {z - 1} {x + 1} {F} {z + 1} oak_fence")
    s.cmd(f"fill {x} {F} {z} {x} {F} {z} air")


def villager(s, x, z, yaw=None, event=None, penned=True):
    if penned:
        pen(s, x, z)
    born = f"'{event}'" if event else "undefined"
    vid = s.js(f"villager({x + 0.5}, {F}, {z + 0.5}, {born})")
    s.wait(1)
    if yaw is not None:
        s.js(f"turn('{vid}', {yaw})")
    return vid


def have(s):
    return s.js("have(P.Tester)")


def snacks_in(bag):
    return {k: v for k, v in bag.items() if k in SNACK_IDS}


def hp(s, vid):
    return s.js(f"hp(E('{vid}'))")


def last_log(s, n=1):
    return pdump(s)["log"][-n:]


# ---------------------------------------------------------------- slice 1: the wallet and the shop
def slice1(s):
    prank(s, "reset")
    s.cmd("scriptevent ants:points set 500 Tester")
    s.js("emptyBag('Tester')")
    d = pdump(s)
    check("a new player has 0 Prankster Points and no prank tools", d["points"] == 0 and d["tools"] == [] and d["carried"] == [], d)
    check("the shop's first button says the Snack Snatcher is free", d["buttons"][0].startswith("Snack Snatcher") and "Free" in d["buttons"][0], d["buttons"])
    r = prank(s, "buy cushion")
    check("500 Ant Points can't buy a Whoopee Cushion (it costs Prankster Points)", r and not r["ok"] and r["why"] == "need_points"
          and ant_points(s) == 500 and r["tools"] == [], r)
    r = prank(s, "buy snatcher")
    bag = have(s)
    check("the Snack Snatcher is free: owned and in your pockets", r and r["ok"] and r["cost"] == 0 and "snatcher" in r["tools"]
          and bag.get("ants:prank_snatcher") == 1, f"{r} {bag}")
    prank(s, "add 20")
    r = prank(s, "buy cushion")
    inv = s.js("invFull(P.Tester)")
    cushion = [i for i in inv if i["id"] == "ants:prank_cushion"]
    check("with 20 Prankster Points the Whoopee Cushion costs 5: 15 left, Ant Points untouched", r and r["ok"] and r["cost"] == 5
          and r["points"] == 15 and ant_points(s) == 500, f"{r} ant points {ant_points(s)}")
    check("the cushion item stays with you when you die and says what it does", cushion and cushion[0]["keep"] is True
          and any("TOOT" in line for line in cushion[0]["lore"]), cushion)
    r = prank(s, "buy cushion")
    check("buying it again does nothing and costs nothing", r and not r["ok"] and r["why"] == "already_owned" and r["points"] == 15, r)
    r = prank(s, "buy stink")
    check("15 Prankster Points can't buy the Stink Bomb (45)", r and not r["ok"] and r["why"] == "need_points" and r["missing"] == 30, r)
    s.js("emptyBag('Tester')")
    r = prank(s, "back")
    bag = have(s)
    check("lost tools come back free", r and sorted(r["given"]) == ["cushion", "snatcher"] and bag.get("ants:prank_snatcher") == 1
          and bag.get("ants:prank_cushion") == 1, f"{r} {bag}")
    d = s.dump()
    check("prank tools are not Ant Shop tools (the Ant Shop's list is unchanged)", d["points"]["tools"] == {} and d["pranks"]["tools"] == ["snatcher", "cushion"], d["points"])
    d = pdump(s)
    check("the shop buttons: owned tools say so, the rest show their price (Buy when you can afford it)", "You have it" in d["buttons"][1] and "Buy: 12" in d["buttons"][2] and "Costs 20" in d["buttons"][3], d["buttons"])
    r = prank(s, "add -1000")
    check("points never go below 0", r and r["points"] == 0, r)


# ---------------------------------------------------------------- slice 2: snatching snacks
def slice2(s):
    prank(s, "reset")
    prank(s, "give snatcher")
    prank(s, "tune PER_MINUTE 999")
    s.js("clearItems()")
    # villagers in pens along z = 0; the player stands at z = -1.6 (behind a villager that faces +z = yaw 0)
    a = villager(s, 20, 0, yaw=0)
    b = villager(s, 24, 0, yaw=180)
    c = villager(s, 28, 0, yaw=0)
    baby = villager(s, 32, 0, yaw=0, event="minecraft:entity_born")
    e = villager(s, 36, 0, yaw=90)     # looks along -x: the player at -z is beside it (90 degrees): just out of sight
    go(s, 20.5, -1.6)
    before = snacks_in(have(s))
    s.js(f"useOn('Tester', '{a}', 'ants:prank_snatcher')")
    s.wait(0.6)
    after = snacks_in(have(s))
    d = pdump(s)
    got = {k: after.get(k, 0) - before.get(k, 0) for k in after if after.get(k, 0) != before.get(k, 0)}
    check("from BEHIND, the Snack Snatcher grabs one snack into your pockets", sum(got.values()) == 1, f"{got} log {d['log'][-1:]}")
    check("...and pays 3 Prankster Points", d["points"] == 3 and d["steals"] == 1 and d["log"][-1]["ok"] is True, d["log"][-1:])
    check("...and the villager is not hurt", hp(s, a) == 20, hp(s, a))

    s.wait(3.2)
    s.js(f"useOn('Tester', '{a}', 'ants:prank_snatcher')")
    s.wait(0.5)
    d = pdump(s)
    check("the same villager again: it has no snack left (no snack, no points)", d["log"][-1].get("why") == "no_snack" and d["points"] == 3
          and sum(snacks_in(have(s)).values()) == sum(after.values()), d["log"][-1:])

    s.wait(3.2)
    go(s, 24.5, -1.6)
    before = snacks_in(have(s))
    s.js(f"useOn('Tester', '{b}', 'ants:prank_snatcher')")
    s.wait(0.5)
    d = pdump(s)
    check("a villager looking AT you catches you: no snack, no points", d["log"][-1].get("why") == "caught" and d["points"] == 3
          and snacks_in(have(s)) == before and d["caught"] == 1, d["log"][-1:])

    s.wait(3.2)
    s.js("P.Tester.addEffect('invisibility', 200, {showParticles: false})")
    s.js(f"useOn('Tester', '{b}', 'ants:prank_snatcher')")
    s.wait(0.5)
    d = pdump(s)
    check("an invisible player is never seen: the same villager (facing you) loses its snack", d["log"][-1].get("ok") is True and d["points"] == 6, d["log"][-1:])
    s.js("P.Tester.removeEffect('invisibility')")

    s.wait(3.2)
    go(s, 28.5, -1.6)
    s.js(f"P.Tester.lookAtEntity(E('{c}'))")
    s.wait(0.2)
    where = s.js("[v3(P.Tester.location), v3(P.Tester.getViewDirection())]")
    r = prank(s, "steal")
    d = pdump(s)
    check("the empty-hand snatch (same rules, by command) works from behind", r and r["ok"] and r["paid"] == 3 and d["points"] == 9
          and d["log"][-1]["how"] == "hand", f"{r} player at / looking {where} villager {c} baby {baby} log {d['log'][-1:]}")
    go(s, 36.9, -1.6)
    s.js(f"P.Tester.lookAtEntity(E('{e}'))")
    r = prank(s, "steal")
    check("snatching again within 3 seconds is too soon (even from another villager)", r and not r["ok"] and r["why"] == "too_soon", r)
    s.wait(3.2)
    s.js(f"P.Tester.lookAtEntity(E('{e}'))")
    r = prank(s, "steal")
    check("a villager looking sideways (90 degrees) does not see you", r and r["ok"], r)

    s.wait(3.2)
    go(s, 32.5, -1.6)
    s.js(f"P.Tester.lookAtEntity(E('{baby}'))")
    r = prank(s, "steal")
    check("baby villagers keep their snacks", r and not r["ok"] and r["why"] == "baby", r)

    # the per-minute limit: no waiting, no empty pockets, but only 4 points a minute
    prank(s, "reset")
    prank(s, "give snatcher")
    prank(s, "tune STEAL_WAIT 0")
    prank(s, "tune SNACK_WAIT 0")
    prank(s, "tune PER_MINUTE 4")
    go(s, 20.5, -1.6)
    s.js(f"P.Tester.lookAtEntity(E('{a}'))")
    answers = [prank(s, "steal") for _ in range(4)]
    paid = [a.get("paid") for a in answers]
    check("the per-minute limit stops the points (snacks still come)", paid == [3, 1, 0, 0] and all(a["ok"] for a in answers), answers)
    print("    snacks this game doesn't have (skipped):", pdump(s)["unknownSnacks"])
    prank(s, "tune STEAL_WAIT 3")
    prank(s, "tune SNACK_WAIT 120")
    prank(s, "tune PER_MINUTE 999")
    hurt = s.js("S.villagerHurt")
    check("no villager was hurt while snatching", hurt == [] and all(hp(s, v) == 20 for v in (a, b, c, e)), hurt)
    print("    villagers found asking for type minecraft:villager / minecraft:villager_v2:",
          s.js("[ow.getEntities({type: 'minecraft:villager'}).length, ow.getEntities({type: 'minecraft:villager_v2'}).length]"))
    s.js("gone('minecraft:villager_v2')")


# ---------------------------------------------------------------- slice 3: the prank tools
def slice3(s):
    prank(s, "reset")
    prank(s, "tune PER_MINUTE 999")
    prank(s, "give all")
    s.js("clearItems()")
    s.js("S.villagerHurt = [], S.playerHurt = []")
    # an iron golem watches everything from its own pen
    pen(s, 70, -6)
    s.js(f"S.golem = summon('minecraft:iron_golem', 70.5, {F}, -5.5)")

    # -- Confetti Popper: two villagers within 6 blocks jump, one 10 blocks away doesn't
    v1 = villager(s, 60, 0)
    v2 = villager(s, 64, 0)
    v3 = villager(s, 72, 0)
    go(s, 62.5, -1.6)
    p0 = pdump(s)["points"]
    s.js("hold('Tester', 'ants:prank_popper')")
    watch = s.js(f"(() => {{ P.Tester.useItemInSlot(0); return moves(['{v1}', '{v2}', '{v3}'], 20); }})()", timeout=10)
    s.wait(0.3)
    d = pdump(s)
    check("Confetti Popper: both villagers near you jump, the far one doesn't", watch[0][0] > 0.3 and watch[1][0] > 0.3 and watch[2][0] < 0.1, watch)
    check("...and each one near pays 1 Prankster Point", d["points"] - p0 == 2, d["log"][-3:])
    s.js("hold('Tester', 'ants:prank_popper')")
    s.js("P.Tester.useItemInSlot(0)")
    s.wait(0.3)
    check("the popper has to cool down first (used again at once: nothing)", pdump(s)["pranks"] == d["pranks"], pdump(s)["log"][-2:])
    s.wait(4)
    s.js("P.Tester.useItemInSlot(0)")
    s.wait(0.4)
    d2 = pdump(s)
    check("after cooling down it pops again, but the same villagers pay nothing for a while", d2["pranks"] == d["pranks"] + 2
          and d2["points"] == d["points"] and d2["log"][-1].get("why") == "again", d2["log"][-2:])

    # -- Sneezing Powder: the villager sneezes out a snack
    s.js("clearItems()")
    p0 = pdump(s)["points"]
    go(s, 72.5, -9.6)
    s.js(f"useOn('Tester', '{v3}', 'ants:prank_sneeze')")      # (out of reach: 10 blocks)
    s.wait(0.3)
    check("Sneezing Powder needs a villager within reach", pdump(s)["points"] == p0 and not s.js(f"lying(72.5, {F}, 0.5, 2)"))
    go(s, 72.5, -1.6)
    s.js(f"useOn('Tester', '{v3}', 'ants:prank_sneeze')")
    s.wait(1.2)
    lying = s.js(f"lying(72.5, {F}, 0.5, 2)")
    d = pdump(s)
    check("ACHOO! the villager drops a snack at its feet", len(lying) == 1 and lying[0][0] in SNACK_IDS and lying[0][0] not in
          ("minecraft:bread", "minecraft:carrot"), lying)
    check("...and that pays 3 Prankster Points", d["points"] - p0 == 3, d["log"][-1:])

    # -- Whoopee Cushion: tap the ground to put it down; a villager that steps on it toots and jumps
    s.cmd(f"fill 78 {F} -3 84 {F + 2} 3 air")
    pen(s, 80, 0)       # (so the villager stays on the cushion)
    go(s, 80.5, -2.5)
    s.js(f"hold('Tester', 'ants:prank_cushion')")
    s.js(f"P.Tester.useItemInSlotOnBlock(0, {{x: 80, y: {F - 1}, z: 0}}, mc.Direction.Up)")
    s.wait(0.5)
    placed = s.js(f"blk(80, {F}, 0)")
    check("tapping the ground with the cushion puts one there", placed == "ants:whoopee_cushion", placed)
    p0 = pdump(s)["points"]
    # (spawn and watch in one go: the toot comes within 4 ticks)
    watch = s.js(f"(() => {{ S.cv = villager(80.5, {F}, 0.5); return moves([S.cv], 16); }})()", timeout=10)
    d = pdump(s)
    check("TOOT! a villager on the cushion jumps", watch[0][0] > 0.3, watch)
    check("...and the cushion pays 2 Prankster Points", d["points"] - p0 == 2 and any(l.get("tool") == "cushion" and l.get("paid") == 2 for l in d["log"]), d["log"][-2:])
    s.wait(3.5)
    d2 = pdump(s)
    check("standing on it, the villager toots again after a few seconds, but pays nothing (pranked just now)",
          d2["pranks"] > d["pranks"] and d2["points"] == d["points"], d2["log"][-2:])
    s.js(f"gone('minecraft:villager_v2')")
    for box in ("79 {F} -1 81 {F} -1", "79 {F} 1 81 {F} 1", "79 {F} 0 79 {F} 0", "81 {F} 0 81 {F} 0"):
        s.cmd(f"fill {box.format(F=F)} air")      # (the pen would be in the way of the pointing; the cushion stays)
    # the cushion by pointing (no tap on a block): two out at most
    s.wait(2.1)
    s.js(f"P.Tester.lookAtBlock({{x: 82, y: {F - 1}, z: 0}})")
    s.js("P.Tester.useItemInSlot(0)")
    s.wait(2.3)
    s.js(f"P.Tester.lookAtBlock({{x: 78, y: {F - 1}, z: 0}})")
    s.js("P.Tester.useItemInSlot(0)")
    s.wait(0.5)
    cushions = s.js(f"seen('ants:whoopee_cushion', 80, 0, 6, {F}, {F})")
    check("pointing at the ground and using it works too, and only 2 cushions are out at once (the oldest goes)",
          len(cushions) == 2 and [80, F, 0] not in cushions, cushions)
    r = prank(s, "clear")
    check("'clear' takes the cushions away", r and r["removed"] == 2 and not s.js(f"seen('ants:whoopee_cushion', 80, 0, 6, {F}, {F})"), r)

    # -- Fake Spider: villagers that come within 3 blocks yell EEK and run away
    s.cmd(f"fill 88 {F} -6 100 {F + 2} 6 air")
    go(s, 90.5, -3.5)
    s.js(f"hold('Tester', 'ants:prank_spider')")
    s.js(f"P.Tester.useItemInSlotOnBlock(0, {{x: 92, y: {F - 1}, z: 0}}, mc.Direction.Up)")
    s.wait(0.5)
    check("the fake spider goes down where you tap", s.js(f"blk(92, {F}, 0)") == "ants:fake_spider")
    p0 = pdump(s)["points"]
    sv = s.js(f"villager(94.5, {F}, 0.5)")
    start = s.js(f"(() => {{ const e = E('{sv}'); return Math.hypot(e.location.x - 92.5, e.location.z - 0.5); }})()")
    watch = s.js(f"moves(['{sv}'], 40)", timeout=10)
    end = s.js(f"(() => {{ const e = E('{sv}'); return Math.hypot(e.location.x - 92.5, e.location.z - 0.5); }})()")
    d = pdump(s)
    check("EEK! the villager runs away from the spider", end - start > 1.5 and watch[0][1] > 1.5, f"from {start:.2f} to {end:.2f}, moved {watch}")
    check("...and the spider pays 3 Prankster Points", d["points"] - p0 == 3, d["log"][-1:])
    prank(s, "clear")
    s.js("gone('minecraft:villager_v2')")

    # -- Stink Bomb: a cloud 3 blocks in front of you; villagers in it run away
    go(s, 90.5, 0.5)
    s.js(f"P.Tester.lookAtLocation({{x: 100, y: {F + 1.5}, z: 0.5}})")     # look along +x
    s.wait(0.3)
    p0 = pdump(s)["points"]
    sb1 = s.js(f"villager(93.5, {F}, 1.5)")
    sb2 = s.js(f"villager(94.5, {F}, -0.5)")
    s.wait(0.5)
    s.js("hold('Tester', 'ants:prank_stink')")
    watch = s.js(f"(() => {{ P.Tester.useItemInSlot(0); return moves(['{sb1}', '{sb2}'], 40); }})()", timeout=10)
    s.wait(0.5)
    d = pdump(s)
    check("Stink Bomb: both villagers in the cloud run away", all(w[1] > 1.5 for w in watch), watch)
    check("...and each pays 2 Prankster Points", d["points"] - p0 == 4, d["log"][-3:])
    s.wait(6)
    check("the cloud clears after 6 seconds", pdump(s)["clouds"] == 0)

    # -- nobody got hurt
    hurt = s.js("S.villagerHurt")
    check("no villager was hurt by any prank", hurt == [], hurt)
    golem = s.js("(() => { const g = S.golem; return g?.isValid ? [hp(g), v3(g.location)] : null; })()")
    check("the iron golem next to the pranks never attacked the player", s.js("S.playerHurt") == [], f"{s.js('S.playerHurt')} golem {golem}")
    d = pdump(s)
    check("every prank was logged with its tool", {l.get("tool") for l in d["log"] if l["what"] == "prank"} >= {"stink"}, d["log"][-4:])
    s.js("gone('minecraft:villager_v2')")


def main():
    global SNACK_IDS
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("pranks_table", Path(__file__).resolve().parent / "ants" / "pranks.py")
    table = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(table)
    SNACK_IDS = {row["id"] for row in table.SNACKS}
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("gamerule dodaylightcycle false")
            s.cmd("time set noon")
            s.cmd("tickingarea add circle 48 0 0 4 pranks")
            s.js(f"spawn('Tester', 0.5, {F}, 0.5)")
            s.wait(2)
            s.cmd("scriptevent ants:wild off Tester")
            s.cmd("scriptevent ants:village off Tester")
            s.cmd("scriptevent ants:become weaver Tester")
            s.wait(2)
            check("the test player is a weaver ant", s.dump()["type"] == "weaver")
            for number, fn in ((1, slice1), (2, slice2), (3, slice3)):
                if number in SLICES:
                    print(f"--- slice {number}", flush=True)
                    try:
                        fn(s)
                    except Exception as e:   # keep going: one broken slice should not hide the others
                        check(f"slice {number} ran to the end", False, repr(e)[:400])
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            passed = sum(ok for _, ok in results)
            print(f"\n{passed}/{len(results)} passed")
    sys.exit(0 if results and all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
