"""Do End Skeletons turn up on their own? Follows every skeleton's spawn / death / removal
while a simulated player stands in a Voidwood jungle.

Needs the Beta APIs test world, like tools/test_animal_spawns.py (throw-away worlds only).

Usage: python tools/test_skeleton_spawns.py [server-folder] [port] [wait-seconds]
  (default server_animals 19190 240)
"""
import re
import sys
import time

import bds
import test_animal_spawns as t

WAIT = int(sys.argv[3]) if len(sys.argv) > 3 else 240
WORLD = "SkeletonSpawnTest"


def watch(s, name, seconds, mark):
    """Poll for `seconds`; returns (SKEL event lines logged since `mark`, most alive at once)."""
    start, peak = time.time(), 0
    while time.time() - start < seconds:
        time.sleep(20)
        line = t.first(t.ask(s, "endxs:skels", name), "SKELS")
        print(f"  t={int(time.time() - start)}s", line[:400])
        m = re.match(r"SKELS (\d+)", line)
        peak = max(peak, int(m.group(1)) if m else 0)
    return [l.split("@@")[1] for l in s.log[mark:] if "@@SKEL " in l], peak


def main():
    with bds.Server(t.SERVER, world=WORLD, port=t.PORT, test_pack=False):
        pass
    t.enable_beta_apis(t.SERVER / "worlds" / WORLD / "level.dat")
    t.BetaServer.level_dat = (t.SERVER / "worlds" / WORLD / "level.dat").read_bytes()
    bds.TEST_PACK = t.ROOT / "tools" / "test_pack_animal_spawns"

    with t.BetaServer(t.SERVER, world=WORLD, port=t.PORT) as s:
        jx, jz = t.JUNGLE
        s.cmd(f"execute in the_end run tickingarea add {jx - 64} 0 {jz - 64} {jx + 64} 255 {jz + 64} jungle")
        for _ in range(30):
            time.sleep(2)
            if re.match(r"GROUND \d+", t.first(t.ask(s, "endxs:ground", f"{jx} {jz}"), "GROUND")):
                break
        s.cmd("gamerule dodaylightcycle false")
        print("  ", t.first(t.ask(s, "endxs:surface", f"{jx - 44} {jz - 44} {jx + 44} {jz + 44}"), "SURFACE"))
        fy = int(t.first(t.ask(s, "endxs:floor", f"{jx} {jz}"), "FLOOR").split()[1])
        print(t.ask(s, "endxs:player", f"Explorer {jx} {fy + 1} {jz}"))
        s.cmd("execute in the_end run tickingarea remove jungle")

        print(f"--- in the jungle for {WAIT}s")
        mark = len(s.log)
        events, peak = watch(s, "Explorer", WAIT, mark)
        for e in events:
            print("   ", e)
        spawns = [e for e in events if e.startswith("SKEL spawn")]
        gone = [e for e in events if e.startswith(("SKEL die", "SKEL remove"))]
        t.check("skeletons spawn in the jungle", len(spawns) >= 2, f"({len(spawns)} spawns, {len(gone)} died/removed)")
        # (the skeletons' arrows can shove the simulated player into the void late in a long run,
        # which unloads everything - so judge by the most seen at once, not the final count)
        t.check("skeletons stay around the player", peak >= 2, f"(most alive at once: {peak})")
        errs = [e for e in s.pack_errors() if "@@" not in e]
        for e in errs[:20]:
            print("   ", e)
        t.check("no pack errors/warnings", not errs, f"({len(errs)})")
    print(f"\n{sum(ok for _, ok in t.results)}/{len(t.results)} passed")


if __name__ == "__main__":
    main()
