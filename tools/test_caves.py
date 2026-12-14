"""Checks End Caves and their ores in a local Bedrock Dedicated Server.

Reports how much of each ore generated per area (none should be on the main
dragon island) and prints side views through a few Celestial Gem ores, so you
can see the hollow caves inside the islands.
Legend: . end stone  (space) air/cave  O End Ore  X Enderite Ore  @ Celestial Gem Ore

Usage: python tools/test_caves.py [path-to-server-folder]
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bds import Server, ROOT  # noqa: E402
from test_villages import AREAS, SIZE, parse_found  # noqa: E402

ORES = ["endx:endurn_ore", "endx:enderite_ore", "endx:celestial_gem_ore"]


def main():
    server_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "server"
    with Server(server_dir, world="CaveTest", port=19140) as s:
        time.sleep(3)
        for name, x, z in AREAS:
            s.cmd(f"execute in the_end run tickingarea add {x} 0 {z} {x + SIZE - 1} 255 {z + SIZE - 1} {name}")
        print("Waiting for The End to generate...")
        time.sleep(75)

        print("\n=== ORES PER AREA ===")
        print(f"{'area':12s} " + " ".join(f"{o.split(':')[1]:>18s}" for o in ORES))
        gems = []
        for name, x, z in AREAS:
            row = []
            for ore in ORES:
                n, pts = parse_found(s.script("endxtest:find", f"{x} {z} {x + SIZE - 1} {z + SIZE - 1} {ore}"))
                row.append(n)
                if ore == "endx:celestial_gem_ore" and pts:
                    gems.append((name, pts[0]))
            print(f"{name:12s} " + " ".join(f"{n:18d}" for n in row))

        print("\n=== SIDE VIEWS THROUGH CAVES ===")
        for name, (gx, gy, gz) in gems[:4]:
            print(f"\n--- {name}: gem ore at x={gx} y={gy} z={gz} "
                  f"(tp: /execute in the_end run tp @s {gx} {gy + 1} {gz}) ---")
            for line in s.script("endxtest:slice", f"{gx} {gz} 18 {gy - 10} {gy + 14} 0"):
                if "|" in line:
                    print("   " + line)

        print("\n=== CONTENT LOG (our packs) ===")
        errs = s.pack_errors()
        for line in errs[:40]:
            print(line[:300])
        if not errs:
            print("no errors")


if __name__ == "__main__":
    main()
