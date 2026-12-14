"""Checks Void Stone Fields in a local Bedrock Dedicated Server.

Generates End terrain in a few spots (seed 20261031), then reports:
- how much Void Stone and how many Void Crystals generated per area (none on the main island)
- how many fields there are (groups of columns topped with Void Stone - crystals also grow on the
  Endstone Mountains now, so they no longer mark a field), and how many spires (stone columns 8+
  blocks deep from their top, counting the ground)
- a top-down map and a side view of one field
- any content-log errors from our packs
Legend: # Void Stone  ^ Void Crystal  . End stone  , End moss  L log  * leaves

Usage: python tools/test_void_stone.py [path-to-server-folder] [port]
(Default server folder is ./server_stone, port 19210, world "StoneTest".)
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bds import Server, ROOT  # noqa: E402
from test_villages import AREAS, SIZE, parse_found, clusters  # noqa: E402


def tall(s, x1, z1, x2, z2, min_run=8):
    for line in s.script("endxtest:tall", f"{x1} {z1} {x2} {z2} endx:void_stone {min_run}", timeout=120):
        if line.startswith("TALL"):
            return [tuple(map(int, p.split(","))) for p in line.split()[2:]]
    return []


def stone_tops(s, x, z):
    """Columns in a 144 x 144 area whose top block is Void Stone (asked for in small pieces)."""
    cols = []
    for bx in range(x, x + SIZE, 36):
        for bz in range(z, z + SIZE, 36):
            cols += [c[:3] for c in tall(s, bx, bz, bx + 35, bz + 35, min_run=1)]
    return cols


def main():
    server_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "server_stone"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 19210
    with Server(server_dir, world="StoneTest", port=port) as s:
        time.sleep(3)
        for name, x, z in AREAS:
            s.cmd(f"execute in the_end run tickingarea add {x} 0 {z} {x + SIZE - 1} 255 {z + SIZE - 1} {name}")
        print("Waiting for The End to generate...")
        time.sleep(75)

        print("\n=== VOID STONE PER AREA (144 x 144 blocks each) ===")
        print(f"{'area':12s} {'void_stone':>10s} {'crystals':>9s} {'fields':>7s} {'moss':>7s}")
        fields = []
        for name, x, z in AREAS:
            box = f"{x} {z} {x + SIZE - 1} {z + SIZE - 1}"
            stone, _ = parse_found(s.script("endxtest:find", f"{box} endx:void_stone"))
            nc, crystals = parse_found(s.script("endxtest:find", f"{box} endx:void_crystal"))
            moss, _ = parse_found(s.script("endxtest:find", f"{box} endx:end_moss"))
            groups = [g for g in clusters(stone_tops(s, x, z), gap=16) if len(g) >= 12]  # (a field, not a stray rock)
            for g in groups:
                cx = sorted(p[0] for p in g)[len(g) // 2]
                cz = sorted(p[2] for p in g)[len(g) // 2]
                cy = sorted(p[1] for p in g)[len(g) // 2]
                near = sum(1 for c in crystals if any(abs(c[0] - p[0]) <= 3 and abs(c[2] - p[2]) <= 3 for p in g))
                fields.append((name, cx, cy, cz, near))
            print(f"{name:12s} {stone:10d} {nc:9d} {len(groups):7d} {moss:7d}")
        print("(fields = groups of Void Stone; crystals also counts the ones on Endstone Mountains; moss = jungle floor, for comparison)")

        print("\n=== FIELDS ===")
        all_spires = set()
        best = None
        for name, cx, cy, cz, n in fields:
            if name == "main_island":
                continue
            cols = tall(s, cx - 18, cz - 18, cx + 18, cz + 18)
            spires = clusters([(x, y, z) for x, y, z, _ in cols], gap=2)
            all_spires.update(min(g) for g in spires)
            top = max((c[3] for c in cols), default=0)
            print(f"{name:12s} x={cx} z={cz}: {n} crystals, {len(spires)} spires (tallest stack {top})"
                  f"   tp: /execute in the_end run tp @s {cx} {cy + 3} {cz}")
            if best is None or len(spires) > best[0]:
                best = (len(spires), name, cx, cy, cz, cols)
        tops = clusters(sorted(all_spires), gap=2)  # the same spire can show up near two fields
        print(f"total: {len(tops)} spires in {sum(1 for f in fields if f[0] != 'main_island')} fields")

        if best:
            _, name, cx, cy, cz, cols = best
            print(f"\n=== TOP-DOWN MAP: field in {name} around x={cx} z={cz} ===")
            for line in s.script("endxtest:map", f"{cx} {cz} 18 0"):
                if "|" in line:
                    print("   " + line)
            print("   heights (last digit of y):")
            for line in s.script("endxtest:map", f"{cx} {cz} 18 1"):
                if "|" in line:
                    print("   " + line)
            tallest = max(cols, key=lambda c: c[3]) if cols else (cx, cy, cz, 0)
            sx, sy, sz, _ = tallest
            print(f"\n=== SIDE VIEW along x through z={sz} (tallest spire at x={sx} y={sy}) ===")
            for line in s.script("endxtest:slice", f"{sx} {sz} 18 {sy - 20} {sy + 2} 0"):
                if "|" in line:
                    print("   " + line)
            # each spire, seen from two sides (leaning ones show their bend)
            for g in clusters([c[:3] for c in cols], gap=2)[:4]:
                px, py, pz = max(g, key=lambda c: c[1])
                views = [s.script("endxtest:slice", f"{px} {pz} 6 {py - 16} {py + 1} {axis}") for axis in (0, 1)]
                views = [[l.split("|", 1)[1] for l in v if "|" in l] for v in views]
                print(f"\n--- spire top at x={px} y={py} z={pz}: along x | along z ---")
                for y, (a, b) in enumerate(zip(*views)):
                    print(f"   {py + 1 - y:3d}|{a}   |{b}")

        print("\n=== END FINDER: scriptevent endx:find stone (twice: search, then remembered) ===")
        # the finder needs a ticking area of its own, and the test areas above use up all 10
        s.cmd("execute in the_end run tickingarea remove_all")
        time.sleep(2)
        for _ in range(2):
            s.drain()
            s.send("scriptevent endx:find stone")
            end = time.time() + 240
            while time.time() < end:
                try:
                    line = s.lines.get(timeout=1)
                except Exception:
                    continue
                if "[EndFinder]" in line:
                    print("   " + line.split("[EndFinder]", 1)[1].strip())
                    if "FOUND" in line or "No " in line or "failed" in line:
                        break
            else:
                print("   (no answer)")
        s.drain()
        s.send("scriptevent endx:sites")
        time.sleep(3)
        for line in list(s.log)[-12:]:
            if "[EndFinder]" in line:
                print("   " + line.split("[EndFinder]", 1)[1].strip())

        print("\n=== CONTENT LOG (our packs) ===")
        errs = s.pack_errors()
        for line in errs[:40]:
            print(line[:300])
        if not errs:
            print("no errors")


if __name__ == "__main__":
    main()
