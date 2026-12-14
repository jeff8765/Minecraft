"""Ant Colony tests: do fruit plants really grow wild in a NORMAL (not flat) world?

For each fruit this finds the nearest biome it should grow in, lets the game make the land there
(about 60 chunks) and counts the plants. World generation is random, so a count of 0 in one biome
is possible by bad luck; run again before believing it.

Usage: python tools/test_ant_fruit_wild.py [server-folder] [port]
"""
import re
import sys

from ant_bds import AntServer
from ants.fruit import FRUITS

args = sys.argv[1:]
SERVER = args[0] if args else "server_cow"
PORT = int(args[1]) if len(args) > 1 else 19350
# fruit key: (plant block, biome to look in - the game's own biome name)
WHERE = {
    "strawberry": ("strawberry_plant", "plains"), "blueberries": ("blueberry_bush", "taiga"), "lemon": ("lemon_tree", "savanna"),
    "cranberry": ("cranberry_bush", "swampland"), "clementine": ("clementine_tree", "jungle"),
    "apricot": ("apricot_tree", "meadow"), "guava": ("guava_tree", "mangrove_swamp"), "mango": ("mango_tree", "savanna"),
    "banana": ("banana_plant", "jungle"), "honeydew": ("honeydew_vine", "plains"), "watermelon": ("watermelon_vine", "jungle"),
}
# (apricot: the birch forest nearest to this world's start is a small one and had none; three other birch
#  forests had 10, 8 and 3, so the test looks in a meadow instead)
assert set(WHERE) == {f["key"] for f in FRUITS}, "a fruit in tools/ants/fruit.py has no biome to look in here"
RADIUS = 4        # chunks of land to make round the spot (4 is the most a ticking area takes)
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)


def count(s, plant, x, z, r):
    code = (f"ow.getBlocks(new mc.BlockVolume({{x: {x - r}, y: 50, z: {z - r}}}, {{x: {x + r}, y: 140, z: {z + r}}}), "
            f"{{includeTypes: ['ants:{plant}']}}, true).getCapacity()")
    return s.js(code, timeout=60)


def main():
    with AntServer(SERVER, world="AntWild", port=PORT, flat=False) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.js("spawn('Tester', 0.5, 200, 0.5, 'Creative')")
            s.wait(2)
            for key, (plant, biome) in WHERE.items():
                # ("The nearest minecraft:plains is at block -96, 66, -160 (186 blocks away)"; the name needs its minecraft:)
                ok, text = s.cmd(f"locate biome minecraft:{biome}", timeout=90)
                nums = [int(v) for v in re.findall(r"-?\d+", text.split("block", 1)[-1].split("(")[0])] if ok else []
                if len(nums) < 2:
                    check(f"{key}: found some {biome} to look in", False, text[:160])
                    continue
                x, z = nums[0], nums[-1]
                s.cmd(f"tickingarea add circle {x} 0 {z} {RADIUS} wild")
                s.wait(25)
                n = count(s, plant, x, z, RADIUS * 16)
                others = {k: count(s, p, x, z, RADIUS * 16) for k, (p, _) in WHERE.items() if k != key}
                check(f"{key}: plants grow wild in {biome}", n >= 1, f"{n} plants near {x}, {z}; other fruit there: {others}")
                s.cmd("tickingarea remove wild")
                s.wait(1)
            late = s.ant_errors()
            check("no script or content errors", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_fruit_wild_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
