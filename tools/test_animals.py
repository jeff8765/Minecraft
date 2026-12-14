"""Tests the End Animals (Void Boar, Chorus Hen, Ender Chicken) in a local Bedrock Dedicated Server.

Checks: no pack errors, the mobs summon (adults and babies), babies are babies,
Chorus Hens slow-fall, drops (raw, and cooked when killed on fire), the furnace
cooks the raw meat, and /summon still works on the main island (only natural spawns are removed).
Ender Chicken extras: flutter, blinking away when hurt, drop counts from a batch of 20,
its spawn egg (from a dispenser) and arrows crafted with an End Feather (in a crafter).
Natural spawning, breeding, tempting and leads are in test_animal_spawns.py (they need a player).

Usage: python tools/test_animals.py [server-folder] [port]
  (default server_animals 19190 -- copy server/ to server_animals/ first, without worlds/)
"""
import re
import sys
import time
from pathlib import Path

import bds

ROOT = Path(__file__).resolve().parent.parent
bds.TEST_PACK = ROOT / "tools" / "test_pack_animals"  # our own helper pack (see its scripts/test.js)

SERVER = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "server_animals")
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 19190
JUNGLE = (1224, 56)  # seed 20261031: a Voidwood jungle
results = []


def check(name, ok, detail=""):
    results.append((name, ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def ask(s, event, msg=""):
    return s.script(event, msg or "-", timeout=30)


def ground(s, x, z):
    line = next((l for l in ask(s, "endxa:ground", f"{x} {z}") if l.startswith("GROUND")), "GROUND none")
    parts = line.split()
    return (int(parts[1]), parts[2]) if len(parts) > 2 else (None, None)


def listing(s, typ):
    return [l.strip() for l in ask(s, "endxa:list", typ) if "@" in l]


def items(s, x, y, z, r=6):
    line = next((l for l in ask(s, "endxa:items", f"{x} {y} {z} {r}") if l.startswith("ITEMS")), "ITEMS {}")
    return eval(line[6:].replace("true", "True"))  # tiny JSON object of counts


def run(s, c):
    ok, text = s.cmd(c)
    return text


ANIMALS = ("endx:void_boar", "endx:chorus_hen", "endx:ender_chicken")
EC = "endx:ender_chicken"


def height(line):
    return float(re.search(r",([\d.]+),", line).group(1))


def ender_chicken_checks(s, px, py, pz):
    """Everything special about the Ender Chicken, on the test pad (13 x 13 End stone at y = py)."""
    def clear():
        run(s, f"execute in the_end run kill @e[type={EC}]")
        time.sleep(1)
        run(s, "execute in the_end run kill @e[type=item]")

    def summon(n, x, z, event="minecraft:ageable_grow_up", y=py + 1):
        for _ in range(n):
            run(s, f"execute in the_end run summon {EC} {x} {y} {z} 0 0 {event}")

    # --- flutters down like a chicken, no fall damage
    clear()
    summon(1, px, pz, y=py + 20)
    time.sleep(1.5)
    falling = [l for l in listing(s, EC) if height(l) > py + 3]
    print("   falling ender chicken:", falling)
    time.sleep(1)
    later = listing(s, EC)
    y1 = height(falling[0]) if falling else 0
    y2 = height(later[0]) if later else py + 1
    check("ender chicken flutters down like a chicken", bool(falling) and 1.5 < y1 - y2 < 6.5, f"({y1 - y2:.1f} blocks/s)")
    start, landed = time.time(), []
    while time.time() - start < 45 and not landed:
        time.sleep(3)
        landed = [l for l in listing(s, EC) if abs(height(l) - (py + 1)) < 0.6]
    check("ender chicken lands without fall damage", bool(landed) and "hp=4" in landed[0], str(landed))

    # --- blinks a few blocks away when hurt, and always lands back on the pad
    clear()
    summon(4, px, pz)
    time.sleep(1)
    blinks, on_ground, hurts = 0, 0, 0
    for round_no in range(3):
        line = next((l for l in ask(s, "endxa:hurt", f"{EC} 1") if l.startswith("HURT")), "HURT 0")
        print("   hurt ->", line)
        for moved in line.split()[2:]:
            if moved == "gone":
                continue
            hurts += 1
            dist, dy = (float(v) for v in moved.split(":")[:2])
            under = moved.split(":on=")[1]  # the pad, or the top of a furnace left by the tests above
            blinks += 2.0 <= dist <= 7.5
            on_ground += abs(dy) <= 3 and under not in ("minecraft:air", "undefined")
        time.sleep(2.5)  # longer than the blink rest
    check("ender chicken blinks 3-6 blocks away when hurt", hurts == 12 and blinks >= 10, f"({blinks} blinks from {hurts} hurts)")
    check("blinks always land on solid ground (never off the edge)", hurts > 0 and on_ground == hurts, f"({on_ground}/{hurts})")
    hp = [re.search(r"hp=(\d+)", l).group(1) for l in listing(s, EC)]
    check("after 3 small hurts each ender chicken still has 1 health left", hp == ["1"] * 4, str(hp))

    # --- drops: a batch of 20 adults -> exactly 20 raw meat, about 20 End Feathers (0-2 each)
    # (a glass wall round the pad first, so no crowded chicken or dropped item slips off the edge)
    for x1, z1, x2, z2 in ((px - 6, pz - 6, px + 6, pz - 6), (px - 6, pz + 6, px + 6, pz + 6),
                           (px - 6, pz - 6, px - 6, pz + 6), (px + 6, pz - 6, px + 6, pz + 6)):
        run(s, f"execute in the_end run fill {x1} {py + 1} {z1} {x2} {py + 3} {z2} minecraft:glass")
    clear()
    summon(20, px + 2, pz + 2)
    time.sleep(1.5)
    n = len(listing(s, EC))
    run(s, f"execute in the_end run kill @e[type={EC}]")
    time.sleep(2)
    got = items(s, px, py + 1, pz, 16)
    print(f"   drops from {n} ender chickens:", got)
    check("20 ender chickens drop exactly 20 Raw Ender Chicken", n == 20 and got.get("endx:raw_ender_chicken", 0) == 20)
    check("20 ender chickens drop 8-32 End Feathers (0-2 each)", 8 <= got.get("endx:end_feather", 0) <= 32,
          f"({got.get('endx:end_feather', 0)})")
    check("ender chickens drop nothing else", set(got) <= {"endx:raw_ender_chicken", "endx:end_feather"}, str(sorted(got)))
    clear()
    summon(5, px + 2, pz + 2, event="minecraft:entity_born")
    time.sleep(1)
    run(s, f"execute in the_end run kill @e[type={EC}]")
    time.sleep(1.5)
    got = items(s, px, py + 1, pz, 16)
    check("baby ender chickens drop nothing", not got, str(got))

    # --- killed while on fire -> the meat comes out cooked
    clear()
    summon(2, px, pz)
    time.sleep(1)
    print("  ", ask(s, "endxa:burnkill", EC))
    time.sleep(1.5)
    got = items(s, px, py + 1, pz, 16)
    print("   drops on fire:", got)
    check("killed on fire -> cooked ender chicken", got.get("endx:cooked_ender_chicken", 0) == 2 and "endx:raw_ender_chicken" not in got)
    clear()

    # --- furnace cooks the raw meat
    run(s, f"execute in the_end run setblock {px - 3} {py + 1} {pz - 5} furnace")
    time.sleep(0.5)
    print("  ", ask(s, "endxa:furnace", f"{px - 3} {py + 1} {pz - 5} endx:raw_ender_chicken"))
    time.sleep(12)
    slots = ask(s, "endxa:slots", f"{px - 3} {py + 1} {pz - 5}")
    print("   furnace:", slots)
    check("furnace cooks endx:cooked_ender_chicken", any("endx:cooked_ender_chicken" in l for l in slots))

    # --- spawn egg: a dispenser facing up uses the egg when it gets redstone power
    run(s, f'execute in the_end run setblock {px + 4} {py + 1} {pz - 5} dispenser ["facing_direction"=1]')
    time.sleep(0.5)
    print("  ", ask(s, "endxa:put", f"{px + 4} {py + 1} {pz - 5} 0 endx:ender_chicken_spawn_egg 1"))
    run(s, f"execute in the_end run setblock {px + 5} {py + 1} {pz - 5} redstone_block")
    time.sleep(2)
    hatched = listing(s, EC)
    print("   from the spawn egg:", hatched)
    check("ender chicken spawn egg spawns an ender chicken", len(hatched) == 1)
    clear()

    # --- End Feather use: flint + stick + End Feather -> 4 arrows (a crafter does the crafting)
    cx, cy, cz = px + 1, py + 1, pz - 5
    run(s, f'execute in the_end run setblock {cx} {cy} {cz} crafter ["orientation"="up_north"]')
    time.sleep(0.5)
    for slot, item in ((1, "flint"), (4, "stick"), (7, "endx:end_feather")):  # top, middle, bottom of the grid
        print("  ", run(s, f"execute in the_end run replaceitem block {cx} {cy} {cz} slot.container {slot} {item} 1"))
    run(s, f"execute in the_end run setblock {cx} {cy} {cz - 1} redstone_block")
    time.sleep(3)
    got = items(s, cx, cy, cz, 8)
    print("   crafter made:", got)
    check("flint + stick + End Feather crafts 4 arrows", got.get("minecraft:arrow", 0) == 4, str(got))
    run(s, "execute in the_end run kill @e[type=item]")


def main():
    with bds.Server(SERVER, world="AnimalsTest", port=PORT) as s:
        jx, jz = JUNGLE
        run(s, f"execute in the_end run tickingarea add {jx - 48} 0 {jz - 48} {jx + 48} 255 {jz + 48} jungle")
        run(s, "execute in the_end run tickingarea add -40 0 -40 40 255 40 mainisland")
        y = None
        for _ in range(30):  # wait for the chunks to generate
            time.sleep(2)
            y, top = ground(s, jx, jz)
            if y:
                break
        print("jungle ground:", y, top)
        if not y:
            check("jungle area loaded", False)
            return
        run(s, "gamerule domobspawning false")

        # Flat test pad in the air next to the jungle so the tests don't fall off anything.
        px, py, pz = jx + 20, 150, jz + 20
        run(s, f"execute in the_end run fill {px - 6} {py} {pz - 6} {px + 6} {py} {pz + 6} minecraft:end_stone")

        # --- summon adults and babies
        for t in ANIMALS:
            run(s, f"execute in the_end run summon {t} {px - 3} {py + 1} {pz - 3} 0 0 minecraft:ageable_grow_up")
            run(s, f"execute in the_end run summon {t} {px - 3} {py + 1} {pz + 3} 0 0 minecraft:entity_born")
        time.sleep(2)
        for t in ANIMALS:
            lst = listing(s, t)
            print("\n".join("   " + l for l in lst))
            adults = [l for l in lst if "baby=0" in l]
            babies = [l for l in lst if "baby=1" in l]
            check(f"{t} summons", len(lst) == 2, f"({len(lst)} found)")
            check(f"{t} one adult + one baby (born event)", len(adults) == 1 and len(babies) == 1)
            check(f"{t} is leashable", all("leash=1" in l for l in lst))

        # --- Chorus Hen slow fall
        run(s, f"execute in the_end run summon endx:chorus_hen {px} {py + 20} {pz}")
        time.sleep(1.5)
        falling = [l for l in listing(s, "endx:chorus_hen") if float(re.search(r",([\d.]+),", l).group(1)) > py + 3]
        print("   falling hen:", falling)
        vy = float(re.search(r"vy=(-?[\d.]+)", falling[0]).group(1)) if falling else 0
        time.sleep(1)
        later = [l for l in listing(s, "endx:chorus_hen") if float(re.search(r",([\d.]+),", l).group(1)) > py + 1.5]
        y1 = float(re.search(r",([\d.]+),", falling[0]).group(1)) if falling else 0
        y2 = float(re.search(r",([\d.]+),", later[0]).group(1)) if later else py + 1
        speed = y1 - y2  # blocks fallen in about one second (a chicken falls about 4/s, a stone ~20+)
        check("chorus hen flutters down like a chicken", bool(falling) and 1.5 < speed < 6.5, f"({speed:.1f} blocks/s)")
        start, landed = time.time(), []
        while time.time() - start < 45:
            time.sleep(3)
            hens = listing(s, "endx:chorus_hen")
            landed = [l for l in hens if abs(float(re.search(r",([\d.]+),", l).group(1)) - (py + 1)) < 0.6]
            if len(landed) == 3:
                break
        print(f"   landed after {time.time() - start:.0f}s:", landed)
        hp_ok = all("hp=4" in l for l in landed if "baby=0" in l)
        check("chorus hen lands without fall damage", len(landed) == 3 and hp_ok, f"({len(landed)} on the pad)")

        # --- drops
        run(s, f"execute in the_end run kill @e[type=item]")
        for i in range(3):
            run(s, f"execute in the_end run summon endx:void_boar {px + 3} {py + 1} {pz + 3} 0 0 minecraft:ageable_grow_up")
            run(s, f"execute in the_end run summon endx:chorus_hen {px + 3} {py + 1} {pz + 3} 0 0 minecraft:ageable_grow_up")
        time.sleep(1)
        run(s, f"execute in the_end run kill @e[type=endx:void_boar,x={px + 3},y={py + 1},z={pz + 3},r=3]")
        run(s, f"execute in the_end run kill @e[type=endx:chorus_hen,x={px + 3},y={py + 1},z={pz + 3},r=3]")
        time.sleep(1.5)
        got = items(s, px + 3, py + 1, pz + 3)
        print("   drops:", got)
        check("void boar drops raw void pork (1-3 each)", 3 <= got.get("endx:raw_void_pork", 0) <= 9)
        check("chorus hen drops raw chorus chicken", got.get("endx:raw_chorus_chicken", 0) >= 3)
        check("chorus hen drops feathers (0-2 each)", "minecraft:feather" in got)
        run(s, "execute in the_end run kill @e[type=item]")
        run(s, f"execute in the_end run kill @e[type=endx:void_boar]")
        run(s, f"execute in the_end run kill @e[type=endx:chorus_hen]")
        time.sleep(1)
        run(s, "execute in the_end run kill @e[type=item]")
        for i in range(2):
            run(s, f"execute in the_end run summon endx:void_boar {px} {py + 1} {pz} 0 0 minecraft:ageable_grow_up")
            run(s, f"execute in the_end run summon endx:chorus_hen {px} {py + 1} {pz} 0 0 minecraft:ageable_grow_up")
        time.sleep(1)
        print("  ", ask(s, "endxa:burnkill", "endx:void_boar"), ask(s, "endxa:burnkill", "endx:chorus_hen"))
        time.sleep(1.5)
        got = items(s, px, py + 1, pz)
        print("   drops on fire:", got)
        check("killed on fire -> cooked void pork", got.get("endx:cooked_void_pork", 0) >= 2 and "endx:raw_void_pork" not in got)
        check("killed on fire -> cooked chorus chicken", got.get("endx:cooked_chorus_chicken", 0) >= 2)
        run(s, "execute in the_end run kill @e[type=item]")

        # --- furnace + smoker
        for kind, dx, item, cooked in (("furnace", -5, "endx:raw_void_pork", "endx:cooked_void_pork"),
                                       ("smoker", -4, "endx:raw_chorus_chicken", "endx:cooked_chorus_chicken")):
            run(s, f"execute in the_end run setblock {px + dx} {py + 1} {pz - 5} {kind}")
            time.sleep(0.5)
            print("  ", ask(s, "endxa:furnace", f"{px + dx} {py + 1} {pz - 5} {item}"))
        time.sleep(12)
        for kind, dx, cooked in (("furnace", -5, "endx:cooked_void_pork"), ("smoker", -4, "endx:cooked_chorus_chicken")):
            slots = ask(s, "endxa:slots", f"{px + dx} {py + 1} {pz - 5}")
            print(f"   {kind}:", slots)
            check(f"{kind} cooks {cooked}", any(cooked in l for l in slots))

        # --- Ender Chicken: flutter, blink, drops, cooking, spawn egg, End Feather arrows
        ender_chicken_checks(s, px, py, pz)

        # --- main island: a spawn with nobody around is removed, out here it stays
        my, _ = ground(s, 10, 10)
        print("main island ground:", my)
        if my:
            run(s, f"execute in the_end run summon endx:void_boar 10 {my + 1} 10")
            run(s, f"execute in the_end run summon endx:chorus_hen 10 {my + 1} 10")
            run(s, f"execute in the_end run summon endx:ender_chicken 10 {my + 1} 10")
            time.sleep(2)
            near = [l for l in listing(s, "") if l.startswith(tuple(t + "@" for t in ANIMALS)) and
                    abs(float(l.split("@")[1].split(",")[0])) < 100]
            check("a /summon on the main island with no player around is kept", len(near) == 3, str(near))

        # Natural spawning needs a player nearby: see tools/test_animal_spawns.py.

        errs = s.pack_errors()
        for e in errs[:30]:
            print("   ", e)
        check("no pack errors/warnings", not errs, f"({len(errs)})")

    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")


if __name__ == "__main__":
    main()
