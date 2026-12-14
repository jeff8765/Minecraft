"""Ant Colony tests: do beetles really turn up in a NORMAL (not flat) world, in a real forest?

Finds the nearest forest, lets the game make the land there, stands a test player on the ground among the
trees and asks for beetles ("now", ten times) and then lets them come by themselves. Every beetle must be
standing on real ground under the open sky or under a tree (never up in the leaves, in a trunk, in water or
underground) and near a log.

Usage: python tools/test_ant_beetle_wild.py [server-folder] [port]
A run takes about 3 minutes. The land is the same every run (fixed seed) but where a beetle turns up is random.
"""
import math
import re
import sys

from ant_bds import AntServer

args = sys.argv[1:]
SERVER = args[0] if args else "server_animals"
PORT = int(args[1]) if len(args) > 1 else 19390
GROUND = ["grass_block", "dirt", "coarse_dirt", "podzol", "moss_block", "mud", "dirt_with_roots", "gravel", "sand", "stone", "snow", "grass_path"]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}  {detail}", flush=True)


def info(s):
    return s.dump()["beetles"]


def dbg(s, text):
    s.cmd(f"scriptevent ants:debug {text} Tester")
    s.wait(0.3)


def now(s):
    for line in s.script("ants:beetles", "now Tester", timeout=10):
        if line.startswith("BEETLES"):
            return line[len("BEETLES"):].strip()
    return "?"


def look(s, at):
    """What is at a beetle's spot: [block under it, block it stands in, block above, logs within 3 blocks (and 8 up/down), sky column ok]."""
    x, y, z = math.floor(at["x"]), int(at["y"]), math.floor(at["z"])
    under, here, above = (s.js(f"blk({x}, {y + d}, {z})").replace("minecraft:", "") for d in (-1, 0, 1))
    logs = s.js(f"ow.getBlocks(new mc.BlockVolume({{x: {x - 3}, y: {y - 8}, z: {z - 3}}}, {{x: {x + 3}, y: {y + 8}, z: {z + 3}}}), {{includeTags: ['log']}}, true).getCapacity()")
    # everything above the spot, up to the sky, is air, leaves or the top half of a tall plant (so: not in a cave, not under a rock)
    roof = s.js(f"(() => {{ for (let h = {y + 1}; h < {y} + 40; h++) {{ const t = blk({x}, h, {z}); if (t !== 'minecraft:air' && !/leaves|vine|tall_grass|fern|peony|lilac|rose_bush/.test(t)) return t; }} return ''; }})()")
    return under, here, above, logs, roof


def main():
    with AntServer(SERVER, world="AntWild", port=PORT, flat=False) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("difficulty normal")
            s.cmd("gamerule doMobSpawning true")
            s.cmd("gamerule doDaylightCycle false")
            s.js("spawn('Tester', 0.5, 200, 0.5, 'Creative')")
            s.wait(2)
            ok, text = s.cmd("locate biome minecraft:forest", timeout=90)
            nums = [int(v) for v in re.findall(r"-?\d+", text.split("block", 1)[-1].split("(")[0])] if ok else []
            if len(nums) < 2:
                check("found a forest to look in", False, text[:160])
                return
            x, z = nums[0], nums[-1]
            s.cmd(f"tickingarea add circle {x} 0 {z} 4 wild")
            s.wait(25)
            top = None
            for step in range(12):          # a spot where the ground itself is the top (not a tree trunk, not water)
                top = s.js(f"(() => {{ const b = ow.getTopmostBlock({{x: {x + step}, z: {z}}}); return [b.typeId.replace('minecraft:', ''), b.y]; }})()")
                if top[0] in GROUND:
                    x += step
                    break
            s.js(f"P.Tester.teleport({{x: {x + 0.5}, y: {top[1] + 1}, z: {z + 0.5}}})")
            s.wait(2)
            d = info(s)
            B = d["B"]
            check("there are logs round the test player (it stands in a forest)", d["logs"] > 0, f"{d['logs']} logs within {B['WOOD']} blocks of {x}, {top[1] + 1}, {z} (standing on {top[0]})")

            made, bad, seen = 0, [], []
            for _ in range(10):
                res = now(s)
                if "made=1" in res:
                    made += 1
                    at = info(s)["log"][-1]
                    under, here, above, logs, roof = look(s, at)
                    far = math.hypot(at["x"] - x - 0.5, at["z"] - z - 0.5)
                    seen.append((at["x"], at["y"], at["z"], under, here, logs))
                    if (under not in GROUND or roof or logs < 1 or at["wood"] is not True or not B["MIN"] <= far <= B["MAX"] + 0.8
                            or abs(at["y"] - top[1] - 1) > B["HIGH"]):
                        bad.append((at, under, here, above, logs, roof, round(far, 1)))
                else:
                    seen.append(res)
                s.js("gone('ants:beetle')")
                s.wait(0.3)
            check('"now" brings a beetle most times in a forest (at least 6 of 10)', made >= 6, f"{made} of 10: {seen}")
            check("every one stands on real ground, open to the sky or under leaves, with a log within 3 blocks, 10-20 blocks from the player",
                  made and not bad, bad)

            # by themselves
            dbg(s, "beetleset EVERY 2")
            dbg(s, "beetleset CHANCE 1")
            n0 = len(info(s)["log"]) and info(s)["log"][-1]["tick"]
            s.cmd("scriptevent ants:beetles on Tester")
            s.wait(12)
            s.cmd("scriptevent ants:beetles off Tester")
            d = info(s)
            new = [e for e in d["log"] if e["tick"] > n0]
            beetles = s.js("beetles()")
            check("left alone in the forest, beetles turn up by themselves (for the wood)", new and all(e["wood"] for e in new), new)
            check(f"...and never more than {B['CAP']} of them", 1 <= len(beetles) <= B["CAP"], beetles)
            late = s.ant_errors()
            check("no script or content errors", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_beetle_wild_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
