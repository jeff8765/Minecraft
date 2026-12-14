"""Ant Colony tests, part 1: being an ant and starting a colony.

A dedicated server has no player, so this uses a throw-away flat world with the Beta APIs
experiment and a GameTest simulated player (tools/ant_bds.py, tools/test_pack_ants).
Never use that experiment or test pack in a real world.

Usage: python tools/test_ants.py [server-folder] [port]      (default server_cow 19350; about 4 minutes)
"""
import sys

from ant_bds import AntServer, FLOOR

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from ants.species import SPECIES  # noqa: E402

SERVER = sys.argv[1] if len(sys.argv) > 1 else "server_cow"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 19350
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


STATE = """(() => { const p = P.Tester; const h = p.getComponent('minecraft:health');
  return {pos: v3(p.location), type: p.getProperty('ants:type'), hp: h.currentValue, max: h.effectiveMax,
    scale: r3(p.getComponent('minecraft:scale')?.value ?? 1), ant: p.matches({families: ['ant']}),
    speed: r3(p.getComponent('minecraft:movement')?.currentValue ?? 0), climb: p.getProperty('ants:climb'),
    fx: p.getEffects().map(e => e.typeId.replace('minecraft:', '') + ':' + e.amplifier)} })()"""


def become(s, kind):
    s.cmd(f"scriptevent ants:become {kind} Tester")
    s.wait(1.5)
    return s.js(STATE)


def test_every_ant(s):
    for sp in SPECIES:
        st = become(s, sp["key"])
        items = s.js("inv(P.Tester)")
        ok = (st["type"] == sp["id"] and st["max"] == sp["health"] and st["hp"] == sp["health"]
              and abs(st["scale"] - sp["scale"]) < 0.01 and abs(st["speed"] - sp["speed"]) < 0.005 and st["ant"]
              and f"ants:power_{sp['key']}" in items and sum(i.startswith("ants:power_") for i in items) == 1)
        check(f"{sp['name']}: right size, health, speed and its own power item", ok, f"{st} {items}" if not ok else "")
        if sp["armor"]:
            check(f"{sp['name']}: shell gives Resistance {sp['armor']}", f"resistance:{sp['armor'] - 1}" in st["fx"], st["fx"])
    st = become(s, "human")
    check("back to human: normal size and health, no power item",
          st["type"] == 0 and st["max"] == 20 and st["scale"] == 1 and not st["ant"]
          and not any(i.startswith("ants:power_") for i in s.js("inv(P.Tester)")), st)


def test_small_and_safe(s):
    become(s, "ghost")
    s.js(f"P.Tester.teleport({{x: 0.5, y: {FLOOR}, z: 0.5}})")
    s.cmd(f"fill -1 {FLOOR + 1} -1 1 {FLOOR + 1} 1 stone")
    s.wait(5)
    st = s.js(STATE)
    check("an ant under a one-block-high roof does not suffocate", st["hp"] == st["max"], st)
    s.cmd(f"fill -1 {FLOOR + 1} -1 1 {FLOOR + 1} 1 air")
    # a wall with a one-block hole at the bottom
    s.cmd(f"fill 3 {FLOOR} -3 3 {FLOOR + 3} 3 stone")
    s.cmd(f"setblock 3 {FLOOR} 0 air")
    s.js(f"(() => {{ const p = P.Tester; p.lookAtLocation({{x: 10, y: {FLOOR}.3, z: 0.5}}); p.moveToLocation({{x: 6.5, y: {FLOOR}, z: 0.5}}); return 1 }})()")
    s.wait(5)
    st = s.js(STATE)
    check("an ant walks through a one-block hole in a wall", st["pos"][0] > 4, st["pos"])
    s.js("P.Tester.stopMoving()")
    s.js(f"P.Tester.teleport({{x: -8.5, y: {FLOOR + 22}, z: -8.5}})")
    s.wait(4)
    st = s.js(STATE)
    check("a 22-block fall does not hurt an ant", st["hp"] == st["max"] and st["pos"][1] < FLOOR + 1, st)


def test_climbing(s):
    become(s, "carpenter")
    s.cmd(f"fill -3 {FLOOR} 22 3 {FLOOR + 6} 22 stone")
    s.js(f"(() => {{ const p = P.Tester; p.teleport({{x: 0.5, y: {FLOOR}, z: 21.7}}, {{facingLocation: {{x: 0.5, y: {FLOOR}, z: 25}}}}); p.addTag('ants_test_forward'); p.moveRelative(0, 1, 1); return 1 }})()")
    top, climbed = FLOOR, False
    for _ in range(8):
        s.wait(0.5)
        st = s.js(STATE)
        top = max(top, st["pos"][1])
        climbed = climbed or st["climb"]
    s.js("(() => { const p = P.Tester; p.removeTag('ants_test_forward'); p.stopMoving(); return 1 })()")
    s.wait(3)
    st = s.js(STATE)
    check("walking into a wall climbs it (7 blocks up and over)", climbed and top > FLOOR + 6 and st["pos"][2] > 22.5, f"top={top} end={st['pos']}")
    check("climbing stops again on the ground", not st["climb"] and "levitation:2" not in st["fx"], st)


def test_wild(s):
    HX, HZ = 40.5, -40.5
    # (mobs near a test player freeze after it teleports unless the place is kept awake)
    s.cmd("tickingarea add circle 40 0 -40 4 wildtest")
    s.wait(2)
    s.cmd("kill @e[type=ants:ant]")
    s.js(f"P.Tester.teleport({{x: {HX}, y: {FLOOR}, z: {HZ}}})")
    become(s, "ghost")
    s.wait(1)
    s.cmd("scriptevent ants:wild now Tester")
    s.wait(2)
    print("   ", [l.split("@@")[1] for l in s.log if "@@WILD" in l][-1:])
    wild = [a for a in s.js("ants()") if a["side"] == "ant_wild"]
    kinds = {a["fam"] for a in wild}
    check("a wild ant group appears on open ground: 2-4 ants, all one kind", 2 <= len(wild) <= 4 and len(kinds) == 1, wild)
    far = [((a["pos"][0] - HX) ** 2 + (a["pos"][2] - HZ) ** 2) ** 0.5 for a in wild]
    check("the group appears 12-32 blocks away, not on top of the player", wild and all(12 <= d <= 32 for d in far), [round(d) for d in far])
    if not wild:
        return
    # ants of your own kind are friends; another kind bites you when you walk up to them
    kind = next(iter(kinds))
    other = "bullet" if kind != "bullet" else "bulldog"
    become(s, kind)
    x, y, z = s.js("ants()")[0]["pos"]
    s.js(f"P.Tester.teleport({{x: {x + 1.5}, y: {y}, z: {z}}})")
    s.wait(8)
    calm = s.js(STATE)
    check(f"wild {kind} ants leave a {kind} ant player alone", calm["hp"] == calm["max"], calm)
    become(s, other)
    for _ in range(4):   # wild ants wander: walk up to them a few times if need be
        x, y, z = s.js("ants()")[0]["pos"]
        s.js(f"P.Tester.teleport({{x: {x + 1.5}, y: {y}, z: {z}}})")
        s.wait(6)
        hurt = s.js(STATE)
        if hurt["hp"] < hurt["max"]:
            break
    check(f"wild {kind} ants attack a {other} ant player who walks up to them", hurt["hp"] < hurt["max"], hurt)
    s.cmd("kill @e[type=ants:ant]")


def test_colony(s):
    d = s.colony("Tester", "weaver")
    col = d.get("colony", {})
    check("the Queen Egg command starts a colony", col.get("loaded") and col.get("kind") == "weaver", col)
    nest = col.get("nest") or {}
    c = nest.get("c", {"x": 0, "y": 0, "z": 0})
    queens = s.js("ants('ants:queen')")
    check("one weaver queen sits in the royal chamber",
          len(queens) == 1 and queens[0]["fam"] == "weaver" and abs(queens[0]["pos"][1] - c["y"]) < 1, queens)
    workers = s.js("ants()")
    check("three starter workers: her kind, on her side, tamed to the player",
          len(workers) == 3 and all(w["fam"] == "weaver" and w["side"] == "ant_colony" and w["tame"] for w in workers), workers)
    # the test player faced +z, so the stairs come in from -z and the rubbish room is at +z
    plan = s.js(f"plan({c['y']}, {c['x'] - 9}, {c['x'] + 7}, {c['z'] - 4}, {c['z'] + 7})")
    # ("a" = one of the jobs feature's marker blocks standing in a floor cell: food pile, rubbish pile, guard post, babies)
    open_cells = sum(row.count(".") + row.count("a") for row in plan)
    # royal 25 + nursery 25 + food 9 + rubbish 9 + 4 doorways
    check("the nest has all four rooms and their doorways at floor level", open_cells == 72, f"{open_cells} open cells")
    for row in plan:
        print("   ", row)
    lined = True
    for z, row in enumerate(plan):
        for x, ch in enumerate(row):
            if ch not in ".a":
                continue
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if not (0 <= z + dz < len(plan) and 0 <= x + dx < len(row)) or plan[z + dz][x + dx] not in ".Ma":
                    lined = False
    check("every room is walled with packed mud", lined)
    # feed the queen (the working ants are called off first, so nothing else changes the food store meanwhile)
    s.cmd("scriptevent ants:debug set J.EGG_COST 999 Tester")
    s.cmd("scriptevent ants:jobs follow Tester")
    s.js("(() => { const p = P.Tester; p.setItem(new mc.ItemStack('minecraft:bread', 3), 0, true); const q = ow.getEntities({type: 'ants:queen'})[0]; p.teleport({x: q.location.x + 1.2, y: q.location.y, z: q.location.z}); return 1 })()")
    s.wait(1)
    before = s.dump()["colony"]["food"]
    s.js("P.Tester.interactWithEntity(ow.getEntities({type: 'ants:queen'})[0])")
    s.wait(1)
    after = s.dump()["colony"]["food"]
    check("tapping the queen with bread: she takes one, food goes up by 5", after == before + 5 and "minecraft:breadx2" in s.js("inv(P.Tester)"), f"{before} -> {after}")
    # change kind: the whole colony changes too
    become(s, "bullet")
    s.wait(1)
    kinds = {a["fam"] for a in s.js("ants()") + s.js("ants('ants:queen')")}
    check("change your kind and the whole colony changes with you", kinds == {"bullet"}, kinds)


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            check("Beta APIs experiment on in the test world", any("Experiment(s) active" in l for l in s.log))
            check("packs load with no content-log errors", not s.ant_errors(), "\n   " + "\n   ".join(e[:260] for e in s.ant_errors()[:12]))
            s.js(f"spawn('Tester', 0.5, {FLOOR}, 0.5)")
            s.wait(2)
            s.cmd("scriptevent ants:wild off Tester")   # no surprise wild ants while testing
            check("a new player gets the Ant Guide", "ants:guide" in s.js("inv(P.Tester)"))
            test_every_ant(s)
            test_small_and_safe(s)
            test_climbing(s)
            test_wild(s)
            s.js("P.Tester.disconnect()")
            s.wait(1)
            test_colony(s)
            late = s.ant_errors()
            check("no script errors during the tests", not [e for e in late if "Scripting" in e], "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
