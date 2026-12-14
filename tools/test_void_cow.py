"""Tests the Void Cow and its Void Milk in a local Bedrock Dedicated Server.

Checks: the pack loads with no errors from the cow's files; the cow summons (adult and calf)
and comes out of its spawn egg; an empty bucket on a grown-up cow gives a Bucket of Void Milk
(not on a calf, not with other items); drinking it clears effects, gives Slow Falling and hands
back the bucket; drops (beef + leather, cooked beef when on fire, nothing from calves);
breeding and tempting with wheat and chorus fruit; leads; herds appear on the End Plains grass
and on plain End stone of the outer islands, and never on the main dragon island.

Milking, drinking and natural spawning need a player, and a dedicated server has none, so this
test turns on the "Beta APIs" experiment in a throw-away test world and uses GameTest
*simulated players* (tools/test_pack_void_cow). Never use that experiment or pack in a real world.

Usage: python tools/test_void_cow.py [server-folder] [port] [spawn-wait-seconds]
  (default server_cow 19310 240 -- copy server/ to server_cow/ first, without worlds/)
"""
import re
import struct
import sys
import time
from pathlib import Path

import bds

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "server_cow")
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 19310
SPAWN_WAIT = int(sys.argv[3]) if len(sys.argv) > 3 else 240
WORLD = "VoidCowTest"
COW = "endx:void_cow"
MILK = "endx:void_milk_bucket"
# seed 20261031, 144 x 144 block areas (x1, z1):
PLAINS = (-208, 1296)  # End Plains (the "south_plains" area of tools/test_plains.py)
STONE = (1104, -64)    # no plains here: a jungle, Void Stone and plain End stone
SIZE = 144
MINE = ("void_cow", "void_milk", "cow_test")  # words that mark a log line as about the cow's files
OTHER_ANIMALS = ("endx:void_boar", "endx:chorus_hen", "endx:ender_chicken")
results = []


# ---- level.dat: little-endian NBT, kept type-exact so we can switch on one experiment
def _read(data, pos, k):
    def take(fmt):
        nonlocal pos
        v = struct.unpack_from(fmt, data, pos)
        pos += struct.calcsize(fmt)
        return v[0]
    simple = {1: "<b", 2: "<h", 3: "<i", 4: "<q", 5: "<f", 6: "<d"}
    if k in simple:
        return take(simple[k]), pos
    if k == 8:
        n = take("<H")
        return data[pos:pos + n], pos + n
    if k in (7, 11, 12):
        n, size = take("<i"), {7: 1, 11: 4, 12: 8}[k]
        return data[pos:pos + n * size], pos + n * size
    if k == 9:
        item_kind, n = take("<b"), take("<i")
        items = []
        for _ in range(n):
            v, pos = _read(data, pos, item_kind)
            items.append(v)
        return (item_kind, items), pos
    if k == 10:
        entries = []
        while True:
            t = take("<b")
            if t == 0:
                return entries, pos
            name, pos = _read(data, pos, 8)
            v, pos = _read(data, pos, t)
            entries.append([t, name, v])
    raise ValueError(k)


def _write(out, k, v):
    simple = {1: "<b", 2: "<h", 3: "<i", 4: "<q", 5: "<f", 6: "<d"}
    if k in simple:
        out += struct.pack(simple[k], v)
    elif k == 8:
        out += struct.pack("<H", len(v)) + v
    elif k in (7, 11, 12):
        out += struct.pack("<i", len(v) // {7: 1, 11: 4, 12: 8}[k]) + v
    elif k == 9:
        item_kind, items = v
        out += struct.pack("<bi", item_kind, len(items))
        for it in items:
            _write(out, item_kind, it)
    elif k == 10:
        for t, name, val in v:
            out += struct.pack("<b", t)
            _write(out, 8, name)
            _write(out, t, val)
        out += b"\0"


def enable_beta_apis(level_dat):
    data = level_dat.read_bytes()
    version = struct.unpack_from("<i", data, 0)[0]
    name, pos = _read(data, 9, 8)
    root, _ = _read(data, pos, 10)
    ex = next((e for e in root if e[1] == b"experiments"), None)
    if ex is None:
        ex = [10, b"experiments", []]
        root.append(ex)
    for key in (b"gametest", b"experiments_ever_used", b"saved_with_toggled_experiments"):
        e = next((e for e in ex[2] if e[1] == key), None)
        if e:
            e[2] = 1
        else:
            ex[2].append([1, key, 1])
    body = bytearray(b"\x0a")
    _write(body, 8, name)
    _write(body, 10, root)
    level_dat.write_bytes(struct.pack("<ii", version, len(body)) + bytes(body))


class BetaServer(bds.Server):
    """A bds.Server whose fresh world keeps a level.dat with Beta APIs on."""
    level_dat = None

    def setup(self):
        super().setup()
        if self.level_dat:
            (self.dir / "worlds" / self.world / "level.dat").write_bytes(self.level_dat)


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def ask(s, event, msg="-"):
    return [l for l in s.script(f"endxc:{event}", msg, timeout=30) if l != "END"]


def first(lines, prefix):
    return next((l for l in lines if l.startswith(prefix)), "")


def end(s, command):
    return s.cmd(f"execute in the_end run {command}")[1]


def find_top(s, block, area):
    """Wait for an area to generate, then return (x, z, y) of its flattest spot topped by `block`."""
    x1, z1 = area
    last, line = None, ""
    for _ in range(60):
        time.sleep(3)
        line = first(ask(s, "findtop", f"{block} {x1} {z1} {x1 + SIZE - 1} {z1 + SIZE - 1}"), "TOP")
        m = re.match(r"TOP (-?\d+) (-?\d+) (-?\d+) flat=(\d+)/81 total=(\d+)", line)
        if m and m.group(5) == last:  # same answer twice running: the area has finished generating
            print(f"   {block}: {line}")
            return int(m.group(1)), int(m.group(2)), int(m.group(3))
        last = m.group(5) if m else None
    print(f"   {block}: {line or 'nothing found'}")
    return None


def cows(s, r=16):
    return first(ask(s, "list", f"Farmer {COW} {r}"), "LIST")


def clear_pad(s):
    end(s, f"kill @e[type={COW}]")
    time.sleep(1)
    end(s, "kill @e[type=item]")
    ask(s, "clear", "Farmer")


def pad_tests(s, px, py, pz):
    """Everything on a fenced End stone pad high in the air (17 x 17 at y = py), with the Farmer."""
    def summon(n, dx, dz, event="minecraft:ageable_grow_up"):
        for _ in range(n):
            end(s, f"summon {COW} {px + dx} {py + 1} {pz + dz} 0 0 {event}")

    # --- summon a grown-up and a calf
    summon(1, 3, 3)
    summon(1, -3, 3, "minecraft:entity_born")
    time.sleep(1.5)
    lst = cows(s)
    print("  ", lst)
    check("void cow summons (a grown-up and a calf)", lst.startswith("LIST 2") and lst.count("baby=1") == 1)
    check("void cow has 10 health and can take a lead", lst.count("hp=10") == 2 and lst.count("leash=1") == 2)

    # --- spawn egg, used by the player on the ground
    clear_pad(s)
    egg = first(ask(s, "egg", f"Farmer {COW}_spawn_egg {px + 3} {py} {pz}"), "EGG")
    time.sleep(1.5)
    lst = cows(s)
    print("  ", egg, "->", lst)
    check("void cow spawn egg spawns a void cow", "used=true" in egg and lst.startswith("LIST 1"))

    # --- milking
    clear_pad(s)
    summon(1, 2, 0)
    time.sleep(1)
    got = first(ask(s, "interact", f"Farmer {COW} adult minecraft:bucket 1"), "INTERACT")
    print("   empty bucket on a grown-up:", got)
    check("an empty bucket on a grown-up void cow gives a Bucket of Void Milk",
          f"0={MILK}x1" in got and "minecraft:bucket" not in got, got)
    ask(s, "clear", "Farmer")
    got = first(ask(s, "interact", f"Farmer {COW} adult minecraft:bucket 3"), "INTERACT")
    print("   a stack of 3 buckets:", got)
    check("milking with a stack of buckets uses one bucket", "minecraft:bucketx2" in got and f"{MILK}x1" in got, got)
    ask(s, "clear", "Farmer")
    got = first(ask(s, "interact", f"Farmer {COW} adult minecraft:stick 1"), "INTERACT")
    check("no milk without a bucket", MILK not in got and "minecraft:stickx1" in got, got)
    clear_pad(s)
    summon(1, 2, 0, "minecraft:entity_born")
    time.sleep(1)
    got = first(ask(s, "interact", f"Farmer {COW} baby minecraft:bucket 1"), "INTERACT")
    print("   empty bucket on a calf:", got)
    check("a calf gives no milk", MILK not in got and "0=minecraft:bucketx1" in got, got)

    # --- drinking: clears effects like milk, then Slow Falling for 30 seconds, bucket comes back
    clear_pad(s)
    ask(s, "effect", "Farmer slowness 120")
    ask(s, "effect", "Farmer night_vision 120")
    ask(s, "hold", f"Farmer {MILK}")
    before = first(ask(s, "effects", "Farmer"), "EFFECTS")
    drank = first(ask(s, "drink", "Farmer"), "DRANK")
    print("   before:", before)
    print("   after: ", drank)
    effects = [e.replace("minecraft:", "") for e in drank.split("effects:")[1].split()] if "effects:" in drank else []
    check("drinking Void Milk gives the empty bucket back", "inv: 0=minecraft:bucketx1 effects" in drank, drank)
    check("drinking Void Milk clears the effects you had", "slowness" in before and "night_vision" in before
          and not any(e.startswith(("slowness", "night_vision")) for e in effects), str(effects))
    float_s = [int(re.search(r":(\d+)s", e).group(1)) for e in effects if e.startswith("slow_falling")]
    check("drinking Void Milk gives Slow Falling for about 30 seconds",
          len(effects) == 1 and len(float_s) == 1 and 25 <= float_s[0] <= 30, str(effects))

    # --- drops: 20 grown-ups -> 20-60 raw beef (1-3 each), up to 40 leather (0-2 each)
    clear_pad(s)
    summon(20, -3, -3)
    time.sleep(1.5)
    n = int(cows(s, 24).split()[1])
    end(s, f"kill @e[type={COW}]")
    time.sleep(2)
    got = eval(first(ask(s, "items", f"{px} {py + 1} {pz} 20"), "ITEMS")[6:])
    print(f"   drops from {n} void cows:", got)
    check("20 void cows drop 20-60 raw beef (1-3 each)", n == 20 and 20 <= got.get("minecraft:beef", 0) <= 60)
    check("20 void cows drop 5-40 leather (0-2 each)", 5 <= got.get("minecraft:leather", 0) <= 40)
    check("void cows drop nothing else", set(got) <= {"minecraft:beef", "minecraft:leather"}, str(sorted(got)))
    clear_pad(s)
    summon(5, -3, -3, "minecraft:entity_born")
    time.sleep(1)
    end(s, f"kill @e[type={COW}]")
    time.sleep(1.5)
    got = eval(first(ask(s, "items", f"{px} {py + 1} {pz} 20"), "ITEMS")[6:])
    check("calves drop nothing", not got, str(got))
    clear_pad(s)
    summon(3, -3, -3)
    time.sleep(1)
    print("  ", ask(s, "burnkill", COW))
    time.sleep(1.5)
    got = eval(first(ask(s, "items", f"{px} {py + 1} {pz} 20"), "ITEMS")[6:])
    print("   drops on fire:", got)
    check("killed on fire -> cooked beef (steak)", got.get("minecraft:cooked_beef", 0) >= 3 and "minecraft:beef" not in got)

    # --- breeding, with each food
    for food in ("minecraft:wheat", "minecraft:chorus_fruit"):
        clear_pad(s)
        summon(1, 2, 0)
        summon(1, -2, 0)
        time.sleep(1)
        fed = first(ask(s, "feed", f"Farmer {COW} {food}"), "FED")
        babies, lst = 0, ""
        for _ in range(12):
            time.sleep(1.5)
            lst = cows(s, 12)
            babies = lst.count("baby=1")
            if babies:
                break
        print("  ", food, fed, lst)
        check(f"void cows breed with {food.split(':')[1]}", fed.count("true") == 2 and babies == 1, f"({fed}, calves={babies})")

    # --- tempting: a cow 9 blocks away walks over to a player holding the food
    for food in ("minecraft:wheat", "minecraft:chorus_fruit"):
        clear_pad(s)
        summon(1, 7, 6)
        ask(s, "hold", f"Farmer {food} 16")
        time.sleep(0.5)
        d0 = float(re.search(r"d=([\d.]+)", cows(s)).group(1))
        time.sleep(8)
        lst = cows(s)
        d1 = float(re.search(r"d=([\d.]+)", lst).group(1)) if "d=" in lst else 99
        check(f"void cow follows a player holding {food.split(':')[1]}", d1 < d0 - 3, f"(distance {d0} -> {d1})")

    # --- lead (the same cow, now standing next to the Farmer)
    leash = ""
    for _ in range(3):  # the first try sometimes misses
        leash = first(ask(s, "lead", f"Farmer {COW}"), "LEASHED")
        if "isLeashed=true" in leash:
            break
        time.sleep(1)
    check("void cow can be put on a lead", "isLeashed=true" in leash, leash)
    clear_pad(s)


def main():
    # 1. make the world once so the server writes a level.dat, then switch on Beta APIs
    with bds.Server(SERVER, world=WORLD, port=PORT, test_pack=False):
        pass
    enable_beta_apis(SERVER / "worlds" / WORLD / "level.dat")
    BetaServer.level_dat = (SERVER / "worlds" / WORLD / "level.dat").read_bytes()
    bds.TEST_PACK = ROOT / "tools" / "test_pack_void_cow"

    with BetaServer(SERVER, world=WORLD, port=PORT) as s:
        check("Beta APIs experiment on in the test world", any("Experiment(s) active" in l for l in s.log))
        for name, (x1, z1) in (("plains", PLAINS), ("stone", STONE)):
            print("  ", end(s, f"tickingarea add {x1} 0 {z1} {x1 + SIZE - 1} 255 {z1 + SIZE - 1} {name}"))
        end(s, "tickingarea add -48 0 -48 48 255 48 mainisland")
        s.cmd("gamerule domobspawning false")
        s.cmd("difficulty peaceful")  # animals still spawn; End Skeletons (who shove players about) don't
        grass = find_top(s, "endx:end_grass", PLAINS)
        stone = find_top(s, "minecraft:end_stone", STONE)
        check("found End Plains grass and plain End stone to test on", grass and stone, f"(grass {grass}, stone {stone})")
        if not (grass and stone):
            return
        gx, gz, gy = grass
        sx, sz, sy = stone

        # 2. the pad tests, high above the plains
        px, py, pz = gx, 170, gz
        end(s, f"fill {px - 8} {py} {pz - 8} {px + 8} {py} {pz + 8} minecraft:end_stone")
        for x1, z1, x2, z2 in ((px - 8, pz - 8, px + 8, pz - 8), (px - 8, pz + 8, px + 8, pz + 8),
                               (px - 8, pz - 8, px - 8, pz + 8), (px + 8, pz - 8, px + 8, pz + 8)):
            end(s, f"fill {x1} {py + 1} {z1} {x2} {py + 2} {z2} minecraft:glass")  # fence
        print("  ", ask(s, "player", f"Farmer {px} {py + 1} {pz}"))
        time.sleep(1)
        pad_tests(s, px, py, pz)
        early = [l for l in s.log if "@@SPAWNED" in l and "on=endx:end_grass" in l]
        check("no plains herds while Mob Spawning is switched off", not early, f"({len(early)})")

        # 3. natural spawning: the Farmer down on the plains, an Explorer on plain End stone,
        #    and a Dragonfan on the main island
        ask(s, "tp", f"Farmer {gx} {gy + 1} {gz}")
        end(s, f"fill {px - 8} {py} {pz - 8} {px + 8} {py + 2} {pz + 8} air")
        print("  ", ask(s, "player", f"Explorer {sx} {sy + 1} {sz}"))
        my = re.match(r"GROUND (\d+)", first(ask(s, "ground", "0 30"), "GROUND"))
        my = int(my.group(1)) if my else None
        check("main island loaded", my)
        if my:
            print("  ", ask(s, "player", f"Dragonfan 0 {my + 1} 30"))
            # a "natural-looking" spawn 30 blocks from the main-island player is cleaned up...
            end(s, f"summon {COW} 0 {my + 1} 0")
            # ...but one right next to them (a spawn egg or /summon) stays
            end(s, f"summon {COW} 2 {my + 1} 30")
            time.sleep(2)
            line = first(ask(s, "all", COW), "ALL")
            near = [tuple(int(v) for v in p.split(":")[0].split(",")) for p in line.split()[3:]]
            near = [(x, z) for x, z in near if abs(x) < 100 and abs(z) < 100]
            check("a natural-style spawn on the main island is removed, a summon next to a player stays",
                  len(near) == 1 and abs(near[0][0] - 2) <= 6 and abs(near[0][1] - 30) <= 6, line[:200])
            end(s, f"kill @e[type={COW}]")
        end(s, "tickingarea remove mainisland")
        time.sleep(1)
        print("   Farmer:", first(ask(s, "where", "Farmer"), "WHERE"), "  Explorer:", first(ask(s, "where", "Explorer"), "WHERE"))
        s.cmd("gamerule domobspawning true")
        print(f"waiting {SPAWN_WAIT}s for natural spawns...")
        start = time.time()
        while time.time() - start < SPAWN_WAIT:
            time.sleep(20)
            line = first(ask(s, "all", COW), "ALL")
            print(f"  t={int(time.time() - start)}s cows alive: {line.split()[2] if line else '?'}")
            for t in OTHER_ANIMALS:  # the other End animals share the game's animal limit; make room for cows
                end(s, f"kill @e[type={t}]")
        natural = []
        for l in s.log:
            m = re.search(r"@@SPAWNED \S+ (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) cause=(\S+) on=(\S+)", l)
            if m and m.group(4) == "Spawned":
                natural.append((float(m.group(1)), float(m.group(3)), m.group(5), float(m.group(2))))
        # leave out the pad tests' cows (summoned up at y = 170) and the main-island ones
        outer = [n[:3] for n in natural if n[0] ** 2 + n[1] ** 2 >= 600 ** 2 and n[3] < 150]
        on = {}
        for x, z, block in outer:
            where = "plains area" if abs(x - gx) < 150 and abs(z - gz) < 150 else "stone area"
            on[(where, block)] = on.get((where, block), 0) + 1
        print("   void cow spawns on the outer islands (where, standing on): count =", on)
        line = first(ask(s, "all", COW), "ALL")
        print("  ", line[:900])
        alive = [p.split(":") for p in line.split()[3:]]  # "x,z", block namespace, block name, herd or other
        herd_grass = [a for a in alive if a[-1] == "plains_herd"]
        check("herds appear on the End Plains grass", on.get(("plains area", "endx:end_grass"), 0) >= 2 and len(herd_grass) >= 2,
              f"({on.get(('plains area', 'endx:end_grass'), 0)} placed, {len(herd_grass)} alive)")
        check("plains herds stop at the cap (5 nearby, so never more than 7)", len(herd_grass) <= 7, f"({len(herd_grass)})")
        stone_spawns = sum(n for (where, block), n in on.items() if block == "minecraft:end_stone")
        check("void cows spawn on plain End stone of the outer islands (spawn rule)", stone_spawns >= 1, f"({stone_spawns})")
        main_alive = [a for a in alive if int(a[0].split(",")[0]) ** 2 + int(a[0].split(",")[1]) ** 2 < 600 ** 2]
        check("no void cows living on the main island", not main_alive, f"({len(main_alive)})")

        errs = [e for e in s.pack_errors() if "@@" not in e]
        mine = [e for e in errs if any(w in e.lower() for w in MINE)]
        for e in mine[:20]:
            print("    COW:", e)
        others = [e for e in errs if e not in mine]
        if others:
            print(f"   ({len(others)} content-log errors/warnings from other features' files, not the cow:)")
            for e in others[:10]:
                print("     ", e[:220])
        check("no pack errors/warnings from the void cow's files", not mine, f"({len(mine)})")
        check("no pack errors/warnings at all", not errs, f"({len(errs)})")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")


if __name__ == "__main__":
    main()
