"""Checks End Villages, Endurn ore and the village mobs in a local Bedrock Dedicated Server.

Generates End terrain in a few spots, then reports:
- how much Endurn Ore generated (and that none is on the main dragon island)
- where villages grew, with a top-down map of each one
- how many End Villagers / Endurn Golems the Village Hearts spawned
- any content-log errors from our packs

Usage: python tools/test_villages.py [path-to-server-folder] [port]
(Default server folder is ./server. Uses its own world "VillageTest" and port 19150.)
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bds import Server, ROOT  # noqa: E402

AREAS = [  # (name, x1, z1) chunk-aligned 9x9-chunk areas in The End
    ("main_island", -64, -64),
    ("east", 1104, -64),
    ("west", -1248, -64),
    ("north", -64, -1248),
    ("south", -64, 1104),
    ("ne", 896, -1040),
    ("sw", -1040, 896),
    ("far_east", 2000, 304),
    ("far_north", 304, -2000),
    ("far_west", -2144, -400),
]
SIZE = 144
R = 72  # how far from the village center the maps and counts reach (center 23 + a district 48)
CORE = 24  # the town center itself


def parse_found(lines):
    for line in lines:
        if line.startswith("FOUND"):
            parts = line.split()
            return int(parts[2]), [tuple(map(int, p.split(","))) for p in parts[3:]]
    return 0, []


def clusters(points, gap=40):
    groups = []
    for p in points:
        for g in groups:
            if any(abs(p[0] - q[0]) <= gap and abs(p[2] - q[2]) <= gap for q in g):
                g.append(p)
                break
        else:
            groups.append([p])
    return groups


def main():
    server_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "server"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 19150
    with Server(server_dir, port=port) as s:
        time.sleep(3)
        for name, x, z in AREAS:
            print(s.cmd(f"execute in the_end run tickingarea add {x} 0 {z} {x + SIZE - 1} 255 {z + SIZE - 1} {name}")[1])
        print("Waiting for The End to generate...")
        time.sleep(75)

        print("\n=== ENDURN ORE ===")
        for name, x, z in AREAS:
            n, _ = parse_found(s.script("endxtest:find", f"{x} {z} {x + SIZE - 1} {z + SIZE - 1} endx:endurn_ore"))
            print(f"{name:12s} {n}")

        print("\n=== VILLAGES ===")
        villages = []
        for name, x, z in AREAS:
            _, pts = parse_found(s.script("endxtest:find", f"{x} {z} {x + SIZE - 1} {z + SIZE - 1} endx:endurn_block"))
            pts_set = set(pts)
            for g in clusters(pts):
                # The plaza's glowing center is a 3x3 of Endurn blocks: find its middle.
                for (px, py, pz) in g:
                    if all((px + dx, py, pz + dz) in pts_set for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
                        villages.append((name, px, py, pz))
                        break
            print(f"{name:12s} {sum(1 for v in villages if v[0] == name)} squares")

        # A town's square is in the middle of a chunk (x and z = 8 in the chunk). A district's
        # little square is 61 blocks out from its town's middle - or from where the town would be,
        # if its big square had no room (then the district is a hamlet on its own).
        squares = villages
        villages = [v for v in squares if v[1] % 16 == 8 and v[3] % 16 == 8]
        towns = {(v[1], v[3]) for v in villages}
        hamlets = 0
        for name, x, y, z in squares:
            if (x, z) in towns:
                continue
            home = [(x + dx, z + dz) for dx, dz in ((0, 61), (0, -61), (61, 0), (-61, 0)) if (x + dx) % 16 == 8 and (z + dz) % 16 == 8]
            lonely = not any(h in towns for h in home)
            hamlets += lonely
            print(f"   district square at x={x} y={y} z={z}: " + ("a hamlet (no town center)" if lonely else f"part of the town at {home}"))
        print(f"towns: {len(villages)}   hamlets: {hamlets}")
        # a close look at a couple of hamlets: the map is centered on the middle of the district
        # (its square is 13 blocks further out from where the town would be)
        shown = 0
        for name, x, y, z in squares:
            home = [(x + dx, z + dz) for dx, dz in ((0, 61), (0, -61), (61, 0), (-61, 0)) if (x + dx) % 16 == 8 and (z + dz) % 16 == 8]
            if (x, z) in towns or not home or shown >= 3:
                continue
            shown += 1
            mx, mz = x + (home[0][0] - x) * 13 // 61, z + (home[0][1] - z) * 13 // 61
            print(f"\n--- hamlet with its square at x={x} y={y} z={z} (the town would be at {home[0]}) ---")
            for z1 in range(mz - 34, mz + 35, 12):
                for line in s.script("endxtest:map", f"{mx} {mz} 34 0 {z1} {min(z1 + 11, mz + 34)}"):
                    if line.startswith("|"):
                        print("   " + line)
        if not villages and squares:
            villages = squares[:2]   # no town in the test areas: look at a hamlet or two instead

        # Beds = homes. Count the ones that belong to a village with a square, and the ones in
        # districts whose town center never grew (no flat land for the square).
        heads = []
        for name, x, z in AREAS:
            for line in s.script("endxtest:find", f"{x} {z} {x + SIZE - 1} {z + SIZE - 1} minecraft:bed"):
                if line.startswith("FOUND"):
                    heads += [tuple(map(int, q.split(","))) for q in line.split()[3:]]
        in_town = sum(1 for (bx, _, bz) in heads if any(abs(bx - vx) <= R and abs(bz - vz) <= R for vx, vz in towns))
        print(f"bed blocks in the test areas: {len(heads)}  (in towns: {in_town}, in hamlets: {len(heads) - in_town})")

        # Look at each village on its own: load the 9x9 chunks it can reach (center + 4 districts),
        # which also grows any districts that were outside the test areas.
        s.cmd("execute in the_end run tickingarea remove_all")

        def mobs_now():
            found = {}
            for mob in ("endx:end_villager", "endx:endurn_golem"):
                line = next((l for l in s.script("endxtest:mobs", mob) if l.startswith("MOBS")), "")
                found[mob] = [tuple(map(int, q.split(","))) for q in line.split()[3:]]
            return found

        def count(block, cx, cz, r):
            return parse_found(s.script("endxtest:find", f"{cx - r} {cz - r} {cx + r} {cz + r} {block}"))

        totals = []
        for i, (name, cx, cy, cz) in enumerate(villages[:8]):
            s.cmd(f"execute in the_end run tickingarea add {cx - R} 0 {cz - R} {cx + R - 1} 255 {cz + R - 1} village{i}")
            time.sleep(35)
            mobs = mobs_now()
            print(f"\n--- village in {name} at x={cx} y={cy} z={cz}  (tp: /execute in the_end run tp @s {cx} {cy + 6} {cz}) ---")
            for z1 in range(cz - R, cz + R + 1, 12):   # a few rows at a time (a whole map is too slow)
                for line in s.script("endxtest:map", f"{cx} {cz} {R} 0 {z1} {min(z1 + 11, cz + R)}"):
                    if line.startswith("|"):
                        print("   " + line)
            for axis, label in ((0, "west -> east"), (1, "north -> south")):
                print(f"   side view through the plaza, {label}:")
                for line in s.script("endxtest:slice", f"{cx} {cz} {R} {cy - 6} {cy + 14} {axis}"):
                    if "|" in line:
                        print("   " + line)
            n, _ = count("endx:villager_heart", cx, cz, R)
            beds = next((l for l in s.script("endxtest:beds", f"{cx - R + 2} {cz - R + 2} {cx + R - 3} {cz + R - 3}") if l.startswith(("BEDS", "ERR"))), "BEDS ?")
            b = beds.split()
            print(f"   beds: {b[1]}  (both halves OK: {b[2] if len(b) > 2 else '?'}, open above: {b[3] if len(b) > 3 else '?'})"
                  + (f"  BROKEN at {' '.join(b[4:])}" if len(b) > 4 else ""))
            near = {m: sum(1 for (x, _, z) in pts if abs(x - cx) <= R and abs(z - cz) <= R) for m, pts in mobs.items()}
            core = sum(1 for (x, _, z) in mobs["endx:end_villager"] if abs(x - cx) <= CORE and abs(z - cz) <= CORE)
            stairs, pts = count("minecraft:purpur_stairs", cx, cz, R)
            print(f"   villager hearts not yet woken: {n}   villagers here: {near['endx:end_villager']}"
                  f" ({core} in the town center, {near['endx:end_villager'] - core} in the districts)"
                  f"   golems here: {near['endx:endurn_golem']}   purpur stair blocks: {stairs} (4 per two-floor staircase; End cities have them too)")
            totals.append((cx, cz, near["endx:end_villager"], core, stairs))
            s.cmd(f"execute in the_end run tickingarea remove village{i}")
            if villages[i + 1:i + 2]:
                time.sleep(2)

        print("\n=== VILLAGE SIZES ===")
        for cx, cz, total, core, stairs in totals:
            print(f"x={cx} z={cz}: {total} villagers ({core} center + {total - core} districts), {stairs} stair blocks")
        # keep the last village loaded for the checks below
        if villages:
            _, cx, cy, cz = villages[0]
            s.cmd(f"execute in the_end run tickingarea add {cx - 40} 0 {cz - 40} {cx + 40} 255 {cz + 40} last")
            time.sleep(10)

        print("\n=== MOBS (spawned by Village Hearts) ===")
        time.sleep(5)
        for mob in ("endx:end_villager", "endx:endurn_golem"):
            line = next((l for l in s.script("endxtest:mobs", mob) if l.startswith("MOBS")), "")
            parts = line.split()
            print(f"{mob}: {parts[2] if len(parts) > 2 else '?'}  e.g. {' '.join(parts[3:9])}")

        print("\n=== SUMMON TEST ===")
        if villages:  # (only the areas around the villages are still loaded)
            _, cx, cy, cz = villages[0]
            print(s.cmd(f"execute in the_end run summon endx:end_villager {cx + 2} {cy + 1} {cz + 2}"))
            print(s.cmd(f"execute in the_end run summon endx:endurn_golem {cx - 2} {cy + 1} {cz - 2}"))

        print("\n=== STAIRS (which way do they go up?) ===")
        if villages:
            # Our staircases use weirdo_direction 3 and must go UP toward north (-z). Drop an armor
            # stand on each half of one step: the one on the north half should end up higher.
            _, cx, cy, cz = villages[0]
            sx, sy, sz = cx, cy + 40, cz
            print(s.cmd(f'execute in the_end run setblock {sx} {sy} {sz} minecraft:purpur_stairs ["weirdo_direction"=3,"upside_down_bit"=false]'))
            s.cmd(f"execute in the_end run summon minecraft:armor_stand {sx + 0.5} {sy + 1.2} {sz + 0.25}")
            s.cmd(f"execute in the_end run summon minecraft:armor_stand {sx + 0.5} {sy + 1.2} {sz + 0.75}")
            time.sleep(3)
            for half, dz in (("north half", 0.25), ("south half", 0.75)):
                print(f"   {half}:", s.cmd(f"execute in the_end run testfor @e[type=armor_stand,x={sx + 0.5},y={sy + 1.0},z={sz + dz},r=0.2]")[1],
                      "| lower:", s.cmd(f"execute in the_end run testfor @e[type=armor_stand,x={sx + 0.5},y={sy + 0.5},z={sz + dz},r=0.2]")[1])
            s.cmd("execute in the_end run kill @e[type=armor_stand]")
            s.cmd(f"execute in the_end run setblock {sx} {sy} {sz} air")

        print("\n=== CONTENT LOG (our packs) ===")
        errs = [l for l in s.pack_errors() if "end_skeleton" not in l]
        for line in errs[:40]:
            print(line[:300])
        if not errs:
            print("no errors")


if __name__ == "__main__":
    main()
