"""Where does the park's time go? Both parks full, in a copy of the add-on whose scripts time themselves: ms a tick for every repeating job, for the
moving parts of every kind of thing ("tick ...") and for the guests on it ("step ..."). A whole tick may take 50 ms.

    python tools/server_slot.py --out log.txt tools/profile_park.py [server-folder] [port] [--water] [--old]
(--water: only the water park; --old: the park that is installed in the game now, without what it does not know yet)
(the numbers are from a clock that counts whole ms, added up over a minute: small ones are rough)
"""
import re
import shutil
import sys
import time
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
WATER = "--water" in sys.argv
OLD = "--old" in sys.argv
SERVER, PORT = args[0] if args else "server_mountain", int(args[1]) if len(args) > 1 else 19380
sys.argv = [sys.argv[0]]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_park_all as A  # noqa: E402
import test_park_winter_all as V  # noqa: E402
from park_bds import ParkServer  # noqa: E402

CX = 134                                               # (beside the water park, as in test_park_both.py)
ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "_work" / f"park_profile_{SERVER}"
GAME = Path.home() / "AppData/Roaming/Minecraft Bedrock/Users/Shared/games/com.mojang"
PROF = '''import { system } from "@minecraft/server";
export const prof = {};
export const timed = (name, fn) => (...a) => {
  const t = Date.now();
  try {
    return fn(...a);
  } finally {
    const p = (prof[name] ??= [0, 0]);
    p[0] += Date.now() - t;
    p[1]++;
  }
};
export const profInterval = (name, fn, n) => system.runInterval(timed(name, fn), n);
'''


def prepare():
    shutil.rmtree(ADDON, ignore_errors=True)              # (our own copy from the last time)
    if OLD:
        for kind in ("behavior", "resource"):
            shutil.copytree(GAME / f"development_{kind}_packs" / f"WaterPark_{kind[0].upper()}P", ADDON / f"{kind}_pack")
        A.PLACED[:] = [t for t in A.PLACED if f'"{t["key"]}"' in (ADDON / "behavior_pack/scripts/things_table.js").read_text(encoding="utf-8")]
    else:
        shutil.copytree(ROOT / "ParkAddon", ADDON, ignore=shutil.ignore_patterns("design", "*.md"))
    scripts = ADDON / "behavior_pack" / "scripts"
    (scripts / "prof.js").write_text(PROF, encoding="utf-8")
    for p in scripts.rglob("*.js"):
        if p.name == "prof.js" or p.name.endswith("_table.js"):
            continue
        t = old = p.read_text(encoding="utf-8")
        t = re.sub(r"system\.runInterval\(", lambda m: f'profInterval("{p.stem}:{old[:m.start()].count(chr(10)) + 1}", ', t)
        if p.name == "rides.js":
            t = t.replace("brain.tick(th, def, T);", 'timed("tick " + def.key, () => brain.tick(th, def, T))();')
        if p.name == "guests.js":
            assert "done = brainOf(def).step(th, def, g);" in t
            t = t.replace("done = brainOf(def).step(th, def, g);", 'done = timed("step " + def.key, () => brainOf(def).step(th, def, g))();')
            assert "!flush(g)" in t
            t = re.sub(r"(?<![\w.])flush\(g\)", 'timed("guests are moved (teleport)", () => flush(g))()', t)
            assert "      stepGuest(g);" in t and "\n  tickThings();" in t
            t = t.replace("      stepGuest(g);", '      timed("guest " + g.state, stepGuest)(g);').replace("\n  tickThings();", '\n  timed("ALL THE THINGS TOGETHER", tickThings)();')
            t += '\naddDebugCommand("prof", (player, words) => {\n  const all = Object.entries(prof).sort((a, b) => b[1][0] - a[1][0]);\n  if (words[0] === "clear") for (const k of Object.keys(prof)) delete prof[k];\n  reply(all.slice(Number(words[1]) || 0, (Number(words[1]) || 0) + 12));\n});\n'
        if t != old:
            up = "../" * (len(p.relative_to(scripts).parts) - 1) or "./"
            p.write_text(f'import {{ prof, timed, profInterval }} from "{up}prof.js";\n' + t, encoding="utf-8")


def main():
    prepare()
    water, winter = A.layout(), V.layout()
    with ParkServer(SERVER, port=PORT, deep=True, addon=ADDON) as s:
        s.area(-80, -80, 79, 79, "park")
        s.area(CX - V.H - 9, V.CZ - V.H - 9, CX + V.H + 9, V.CZ + V.H + 9, "snow")
        s.js(f"spawn('Tester', {CX - 40}.5, {V.GY + 1}, -46.5)")
        s.wait(5)
        st = lambda: s.dump()["state"]["things"]
        built = lambda: s.until(lambda: all(t["built"] for t in st()), 600, every=3)
        s.dbg(f"place checkin1 0 {V.GY} 0 0")
        for t in A.PLACED:
            x, z, f = water[t["key"]]
            s.dbg(f"place {t['key']} {x} {V.GY} {z} {f}")
        if not WATER:
            s.dbg(f"place lodge1 {CX} {V.GY} {V.CZ} 0")
        built()
        s.cmd("scriptevent park:money 900000"), s.cmd("scriptevent park:bucks 100000")
        if not WATER:
            for t in V.SOLD:
                x, z, f = winter[t["key"]]
                s.dbg(f"place {t['key']} {CX + x} {V.GY} {V.CZ + z} {f}")
        built()
        want = len(A.PLACED) + 1 + (0 if WATER else len(V.SOLD) + 1)
        assert len(st()) == want, f"{len(st())} things, not {want}"
        for _ in range(4):
            s.dbg("upgrade")
            for th in st():
                if A.THING[th["key"]].get("up"):
                    s.dbg(f"upgrade {th['id']}")
            s.wait(3)
            built()
        s.dbg("fast 5")
        s.until(lambda: s.dump()["guests"]["n"] >= (90 if WATER else 95), 120, every=5)
        s.dbg("fast 1")
        s.wait(15)
        tick = lambda: s.js("mc.system.currentTick")
        for _ in range(2):
            s.dbg("prof clear")
            a, t0, r0 = s.worked(), tick(), time.time()
            s.wait(60)
            b, t1, r1 = s.worked(), tick(), time.time()
            rows = [r for i in range(0, 60, 12) for r in s.dbg(f"prof show {i}")]
            print(f"\n{s.work(a, b, t1 - t0):.1f} ms of work a tick in all, {(t1 - t0) / (r1 - r0):.1f} ticks a second, {s.dump()['guests']['n']} guests, {len(st())} things", flush=True)
            for name, (ms, n) in rows:
                if ms / (t1 - t0) >= .05:
                    print(f"  {ms / (t1 - t0):6.2f} ms a tick   {ms / max(1, n) * 1000:7.0f} us each   {name}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
