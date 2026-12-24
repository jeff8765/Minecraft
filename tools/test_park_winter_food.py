"""Water Park tests: the module `winter_food` (tools/park/things/winter_food.py, scripts/brains/winter_food.js): Toasty's Marshmallow
Fire, the Gingerbread Bakery, the Dragon Noodle Igloo. The plain part (blocks and mobs in all four turns, guests who eat and pay,
nothing left when packed up) is test_park_winter_town.py's; here is what is special about these three.

    python tools/server_slot.py --out log.txt tools/test_park_winter_food.py [server-folder] [port] [marshmallows] [gingerbread] [noodles] [--quick]
(builds its own copy first: starter + winter_town + winter_food into _work/park_winter_food_<server>)
"""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_park_winter_town as W  # noqa: E402
from park import winter_food_models as F  # noqa: E402
from park.plan import Table  # noqa: E402
from park.things import winter_food as WF  # noqa: E402

KEYS = [t["key"] for t in WF.THINGS]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
only = [a for a in args if a in KEYS] or KEYS
rest = [a for a in args if a not in KEYS]
SERVER, PORT = rest[0] if rest else "server_plains", int(rest[1]) if len(rest) > 1 else 19390
ADDON = W.ROOT / "_work" / f"park_winter_food_{SERVER}"
_tab = Table()
for _t in WF.THINGS:
    _tab.add(_t)
W.THING.update({t["key"]: t for t in _tab.things if t["key"] in KEYS})
W.RAW.update({t["key"]: t for t in WF.THINGS})
W.OTHERS[:] = only
check = W.check


def has(s, item):
    return s.js(f"count(P.Tester,'{item}')")


def eat(s, key, item):
    s.js("(P.Tester.getComponent('minecraft:player.hunger').setCurrentValue(8), 1)")
    s.js(f"(hold(P.Tester, '{item}'), P.Tester.useItemInSlot(0), 1)")
    s.wait(2.6)
    s.js("(P.Tester.stopUsingItem(), 1)")
    left, full = has(s, item), s.js("P.Tester.getComponent('minecraft:player.hunger').currentValue")
    check(f"{key}: a player can eat the {F.NAMES[item]}", left == 0 and full > 8, (left, full))


def food(s, ths, key):
    d = W.THING[key]
    counter = min(k for k, b in W.M.cells_of(W.RAW[key]).items() if b == d["counter"])
    fun = lambda: s.dump()["winterfood"]
    if key == "marshmallows":
        for th in ths:
            W.stand_before(s, th, counter)
            W.tap(s, th, counter)
            check(f"{key}: a tap puts a marshmallow in the fire (turn {th.f})", len(fun()["toasting"]) == 1 and s.js("inv(P.Tester)") == ["minecraft:stick"], fun())
            ok = s.until(lambda: not fun()["toasting"], WF.TOAST["OUT"] + 30, every=0.5)
            check(f"{key}: ...left in, it comes out black by itself (turn {th.f})", ok and [has(s, t) for t in F.MARSH] == [0, 0, 1], [has(s, t) for t in F.MARSH])
        i = ths[0].id
        # (the moment is chosen by the add-on's own clock: a busy computer's server runs slowly)
        for n, (lo, name) in enumerate(((0.5, "too early: squishy"), (WF.TOAST["GOLD"] + .4, "in time: GOLDEN"), (WF.TOAST["BURN"] + .4, "too late: black"))):
            s.js("(clearInv(P.Tester), 1)")
            s.dbg(f"toast {i}")
            s.until(lambda: (fun()["toasting"] or [99])[0] >= lo, 40, every=0.15)
            got = s.dbg(f"toast {i}")
            check(f"{key}: pulled out {name}", got == n and [has(s, t) for t in F.MARSH] == [int(k == n) for k in range(3)], (got, [has(s, t) for t in F.MARSH], fun()))
        check(f"{key}: nothing burns, nobody is hurt", s.js("S.hp()") == 20, s.js("S.hp()"))
    elif key == "gingerbread":
        for th in ths:
            W.stand_before(s, th, counter)
            for _ in d["treats"]:
                s.wait(1.2)
                W.tap(s, th, counter)
            got = [has(s, t) for t in d["treats"]]
            check(f"{key}: three taps give a man, a star and a heart (turn {th.f})", got == [1, 1, 1], got)
    else:
        for th in ths:
            W.stand_before(s, th, counter)
            W.tap(s, th, counter)
            check(f"{key}: a tap opens the menu and does nothing else (turn {th.f})", s.js("inv(P.Tester)") == ["minecraft:stick"], s.js("inv(P.Tester)"))
    for n, t in enumerate(d["treats"]):
        if not has(s, t):
            s.dbg(f"noodles {n}") if key == "noodles" else s.js(f"(give(P.Tester,'{t}'),1)")
        check(f"{key}: the {F.NAMES[t]} can be had", has(s, t) == 1)
        eat(s, key, t)
        if key == "noodles":
            check(f"{key}: {'you breathe fire' if n == 2 else 'no fire breath'} after the {F.NAMES[t]}", fun()["fiery"] == int(n == 2), fun())
    if key == "noodles":
        s.wait(3)
        check(f"{key}: the fire breath hurts nobody", s.js("S.hp()") == 20 and not s.js("P.Tester.getComponent('minecraft:onfire')?1:0"))
        check(f"{key}: ...and is over after a while", s.until(lambda: fun()["fiery"] == 0, WF.FIERY + 60, every=2), fun())


W.food = food


def main():
    for k in list(W.THING):
        if k in KEYS or k.startswith("lodge"):
            W.make_plan(k)
    r = subprocess.run([sys.executable, str(W.ROOT / "tools" / "make_park.py"), "--things", "starter,winter_town,winter_food", "--addon", str(ADDON)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    t0 = time.time()
    with W.OwnServer(SERVER, port=PORT, addon=ADDON) as s:
        s.area(-16, -16, 32, 32, "park")
        s.area(W.CX - W.H - 9, W.CZ - W.H - 9, W.CX + W.H + 9, W.CZ + W.H + 9, "snow")
        W.helpers(s)
        s.js(f"spawn('Tester', 0.5, {W.FL}, 0.5)")
        s.wait(5)
        got = s.dbg(f"place checkin1 0 {W.GY} 4 0")
        check("the Check-In Station is placed", isinstance(got, int) and W.built(s, got, 60), got)
        try:
            W.part_things(s, only, "--quick" in sys.argv)
        except Exception as e:
            check("the test ran to the end", False, repr(e))
        errors = [e for e in s.park_errors() if "kit_tube_hill" not in e]
        check("no content-log errors", not errors, errors[:8])
    bad = [n for n, ok in W.results if not ok]
    print(f"\n{len(W.results) - len(bad)}/{len(W.results)} checks passed in {time.time() - t0:.0f} s")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
