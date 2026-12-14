"""End Animals tests that need a player: natural spawning, breeding, tempting, leashing,
and the Ender Chicken blinking away from a real hit (but not when it is on a lead).

Bedrock only spawns mobs near players, and a dedicated server has none, so this test
turns on the "Beta APIs" experiment in a throw-away test world and puts GameTest
*simulated players* in The End (tools/test_pack_animal_spawns). Never use that
experiment or pack in a real world.

Usage: python tools/test_animal_spawns.py [server-folder] [port] [spawn-wait-seconds]
  (default server_animals 19190 300)
"""
import re
import struct
import sys
import time
from pathlib import Path

import bds

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "server_animals")
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 19190
SPAWN_WAIT = int(sys.argv[3]) if len(sys.argv) > 3 else 300
WORLD = "AnimalSpawnTest"
JUNGLE = (1224, 56)  # seed 20261031: a Voidwood jungle
BARE = (-1108, -1124)  # seed 20261031: an island of mostly plain End stone (where Ender Chickens live)
ANIMALS = ("endx:void_boar", "endx:chorus_hen", "endx:ender_chicken")
EC = "endx:ender_chicken"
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
    results.append((name, ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def ask(s, event, msg):
    return [l for l in s.script(event, msg, timeout=30) if l != "END"]


def first(lines, prefix):
    return next((l for l in lines if l.startswith(prefix)), "")


def main():
    # 1. make the world once so the server writes a level.dat, then switch on Beta APIs
    with bds.Server(SERVER, world=WORLD, port=PORT, test_pack=False):
        pass
    enable_beta_apis(SERVER / "worlds" / WORLD / "level.dat")
    BetaServer.level_dat = (SERVER / "worlds" / WORLD / "level.dat").read_bytes()
    bds.TEST_PACK = ROOT / "tools" / "test_pack_animal_spawns"

    with BetaServer(SERVER, world=WORLD, port=PORT) as s:
        check("Beta APIs experiment on in the test world", any("Experiment(s) active" in l for l in s.log))
        jx, jz = JUNGLE
        s.cmd(f"execute in the_end run tickingarea add {jx - 64} 0 {jz - 64} {jx + 64} 255 {jz + 64} jungle")
        s.cmd("execute in the_end run tickingarea add -48 0 -48 48 255 48 mainisland")
        bx, bz = BARE
        s.cmd(f"execute in the_end run tickingarea add {bx - 48} 0 {bz - 48} {bx + 48} 255 {bz + 48} barestone")
        gy = None
        for _ in range(30):
            time.sleep(2)
            m = re.match(r"GROUND (\d+) (\S+)", first(ask(s, "endxs:ground", f"{jx} {jz}"), "GROUND"))
            if m:
                gy = int(m.group(1))
                break
        if not gy:
            check("jungle loaded", False)
            return
        s.cmd("gamerule domobspawning false")
        s.cmd("gamerule dodaylightcycle false")

        # 2. breeding / tempting / leash on a test pad high above the jungle
        px, py, pz = jx + 30, 170, jz + 30
        s.cmd(f"execute in the_end run fill {px - 8} {py} {pz - 8} {px + 8} {py} {pz + 8} minecraft:end_stone")
        for x1, z1, x2, z2 in ((px - 8, pz - 8, px + 8, pz - 8), (px - 8, pz + 8, px + 8, pz + 8),
                               (px - 8, pz - 8, px - 8, pz + 8), (px + 8, pz - 8, px + 8, pz + 8)):
            s.cmd(f"execute in the_end run fill {x1} {py + 1} {z1} {x2} {py + 2} {z2} minecraft:glass")  # fence
        print(ask(s, "endxs:player", f"Farmer {px} {py + 1} {pz}"))
        for t in ANIMALS:
            s.cmd(f"execute in the_end run kill @e[type={t}]")
            s.cmd(f"execute in the_end run summon {t} {px + 2} {py + 1} {pz} 0 0 minecraft:ageable_grow_up")
            s.cmd(f"execute in the_end run summon {t} {px - 2} {py + 1} {pz} 0 0 minecraft:ageable_grow_up")
            time.sleep(1)
            fed = first(ask(s, "endxs:feed", f"Farmer {t}"), "FED")
            print("  ", t, fed)
            babies = 0
            for _ in range(10):
                time.sleep(1.5)
                lst = first(ask(s, "endxs:list", f"Farmer {t} 10"), "LIST")
                babies = lst.count("baby=1")
                if babies:
                    break
            print("  ", lst)
            check(f"{t} breeds with chorus fruit", fed.count("true") == 2 and babies == 1, f"({fed}, babies={babies})")

        # tempt: an animal 7 blocks away walks over to a player holding chorus fruit
        # Ender Chicken: a real hit from a player makes it blink away, and its spawn egg works
        s.cmd(f"execute in the_end run kill @e[type={EC}]")
        s.cmd(f"execute in the_end run summon {EC} {px + 1} {py + 1} {pz + 1} 0 0 minecraft:ageable_grow_up")
        time.sleep(1)
        moved = first(ask(s, "endxs:attack", f"Farmer {EC}"), "MOVED")
        print("   attacked ender chicken:", moved)
        m = re.search(r"d=([\d.]+) hp=([\d.]+)", moved)
        check("an ender chicken hit by a player blinks away", bool(m) and 2 <= float(m.group(1)) <= 7.5 and float(m.group(2)) < 4, moved)
        s.cmd(f"execute in the_end run kill @e[type={EC}]")
        time.sleep(0.5)
        egg = first(ask(s, "endxs:egg", f"Farmer endx:ender_chicken_spawn_egg {px + 2} {py} {pz + 2}"), "EGG")
        time.sleep(1)
        lst = first(ask(s, "endxs:list", f"Farmer {EC} 10"), "LIST")
        print("   spawn egg:", egg, lst)
        check("a player's ender chicken spawn egg spawns an ender chicken", lst.startswith("LIST 1"), f"({egg}; {lst})")

        for t in ANIMALS:
            s.cmd(f"execute in the_end run kill @e[type={t}]")
        # (grown-ups on purpose: a plain summon is a baby 1 time in 10, and the lead check below needs adults)
        s.cmd(f"execute in the_end run summon endx:void_boar {px + 7} {py + 1} {pz + 6} 0 0 minecraft:ageable_grow_up")
        s.cmd(f"execute in the_end run summon endx:chorus_hen {px - 7} {py + 1} {pz + 6} 0 0 minecraft:ageable_grow_up")
        s.cmd(f"execute in the_end run summon {EC} {px + 7} {py + 1} {pz - 6} 0 0 minecraft:ageable_grow_up")
        ask(s, "endxs:hold", "Farmer minecraft:chorus_fruit 16")
        start_d = {}
        time.sleep(0.5)
        for t in ANIMALS:
            start_d[t] = float(re.search(r"d=([\d.]+)", first(ask(s, "endxs:list", f"Farmer {t} 16"), "LIST")).group(1))
        time.sleep(8)
        for t in ANIMALS:
            lst = first(ask(s, "endxs:list", f"Farmer {t} 16"), "LIST")
            d = float(re.search(r"d=([\d.]+)", lst).group(1)) if "d=" in lst else 99
            check(f"{t} is tempted by chorus fruit", d < start_d[t] - 3, f"(distance {start_d[t]} -> {d})")

        for t in ANIMALS:
            leash = first(ask(s, "endxs:lead", f"Farmer {t}"), "LEASHED")
            print("  ", t, leash)
            check(f"{t} can be put on a lead", "isLeashed=true" in leash, leash)
            if t == EC and "isLeashed=true" in leash:
                # a chicken on a lead stays with you even when it gets hurt
                moved = first(ask(s, "endxs:hurt", f"Farmer {EC}"), "MOVED")
                print("   hurt on a lead:", moved)
                m = re.search(r"d=([\d.]+) hp=([\d.]+) leashed=true", moved)
                check("an ender chicken on a lead does not blink away", bool(m) and float(m.group(1)) < 2 and float(m.group(2)) < 4, moved)
        for t in ANIMALS:
            s.cmd(f"execute in the_end run kill @e[type={t}]")
        s.cmd(f"execute in the_end run fill {px - 8} {py} {pz - 8} {px + 8} {py + 2} {pz + 8} air")

        # 3. natural spawning: one player in the jungle, one on the main island, one on plain End stone
        print("  ", first(ask(s, "endxs:surface", f"{jx - 44} {jz - 44} {jx + 44} {jz + 44}"), "SURFACE"))
        fy = int(first(ask(s, "endxs:floor", f"{jx} {jz}"), "FLOOR").split()[1])  # jungle floor under the canopy
        # (each watcher stands in a little glass box, so End Skeleton arrows can't knock them into the void)
        s.cmd(f"execute in the_end run fill {jx - 1} {fy} {jz - 1} {jx + 1} {fy + 3} {jz + 1} minecraft:glass hollow")
        print(ask(s, "endxs:player", f"Explorer {jx} {fy + 1} {jz}"))
        my = re.match(r"GROUND (\d+)", first(ask(s, "endxs:ground", "0 30"), "GROUND"))
        if my:
            print(ask(s, "endxs:player", f"Dragonfan 0 {int(my.group(1)) + 1} 30"))
        # and one on plain End stone far from any jungle, where the Ender Chickens live
        by = re.match(r"GROUND (\d+) minecraft:end_stone", first(ask(s, "endxs:ground", f"{bx} {bz}"), "GROUND"))
        if by:
            wy = int(by.group(1))
            s.cmd(f"execute in the_end run fill {bx - 1} {wy} {bz - 1} {bx + 1} {wy + 3} {bz + 1} minecraft:glass hollow")
            print(ask(s, "endxs:player", f"Wanderer {bx} {wy + 1} {bz}"))
        else:
            print("   (no End stone at the bare-island spot: only the jungle player looks for Ender Chickens)")
        # a "natural-looking" spawn 30 blocks from the main-island player is cleaned up
        if my:
            for t in ("endx:void_boar", EC):
                s.cmd(f"execute in the_end run summon {t} 0 {int(my.group(1)) + 1} 0")
                time.sleep(2)
                line = first(ask(s, "endxs:all", t), "ALL")
                main = [p for p in line.split()[3:] if abs(int(p.split(",")[0])) < 100]
                check(f"natural-style {t} spawn near a player on the main island is removed", not main, line[:200])
        s.cmd("execute in the_end run tickingarea remove mainisland")
        spawning_from = len(s.log)  # console lines after this are from the natural-spawn wait only
        s.cmd("gamerule domobspawning true")
        print(f"waiting {SPAWN_WAIT}s for natural spawns...")
        start = time.time()
        while time.time() - start < SPAWN_WAIT:
            time.sleep(30)
            counts = [first(ask(s, "endxs:all", t), "ALL") for t in ANIMALS]
            print(f"  t={int(time.time() - start)}s", [" ".join(c.split()[:3]) for c in counts])
        spawned = [l for l in s.log if "@@SPAWNED" in l]
        natural = [l.split("@@")[1] for l in spawned if "cause=Spawned" in l]
        near_main, outer = [], []
        for l in natural:
            m = re.search(r"SPAWNED (\S+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) cause=\S+ on=(\S+)", l)
            if m:
                x, z = float(m.group(2)), float(m.group(4))
                (near_main if x * x + z * z < 600 ** 2 else outer).append((m.group(1), m.group(5)))
        on = {}
        for typ, block in outer:
            on[(typ, block)] = on.get((typ, block), 0) + 1
        print("   natural spawns on outer islands (type, block): count =", on)
        print("   natural spawns that appeared near the main island:", len(near_main))
        alive = {}
        for t in ANIMALS:
            line = first(ask(s, "endxs:all", t), "ALL")
            print("  ", line[:600])
            pts = [p.split(":")[0].split(",") for p in line.split()[3:]]
            alive[t] = [(int(x), int(z)) for x, z in pts]
        moss = sum(1 for _, b in outer if b == "endx:end_moss")
        check("moss herds spawn in the jungle", moss >= 4, f"({moss} moss spawns of {len(outer)} attempts)")
        alive_lines = [first(ask(s, "endxs:all", t), "ALL") for t in ("endx:void_boar", "endx:chorus_hen")]
        # (only the animals around the jungle: the bare-island player is there for the Ender Chickens)
        in_jungle = [e for l in alive_lines for e in l.split()[3:] if abs(int(e.split(",")[0]) - jx) < 200]
        herd = sum(e.endswith(":moss_herd") for e in in_jungle)
        other = sum(e.endswith(":other") for e in in_jungle)
        check("most animals alive at the end came from moss herds", herd > other, f"(moss herds {herd}, End stone {other})")
        skeletons = first(ask(s, "endxs:all", "endx:end_skeleton"), "ALL")
        print("end skeletons alive:", skeletons)
        check("end skeletons appear in the jungle", skeletons is not None and not re.match(r"ALL \S+ 0\b", skeletons))
        check("void boars spawn naturally on the outer islands", any(t == "endx:void_boar" for t, _ in outer))
        check("chorus hens spawn naturally on the outer islands", any(t == "endx:chorus_hen" for t, _ in outer))
        # Ender Chickens: scripts/end_animals.js places them on open End stone near players on the
        # outer islands. Only spawns during the wait count (not the test's own summons).
        ec_on, ec_site, ec_main = {}, {"jungle": 0, "bare island": 0, "elsewhere": 0}, 0
        for l in s.log[spawning_from:]:
            m = re.search(rf"SPAWNED {EC} (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) cause=Spawned on=(\S+)", l)
            if not m:
                continue
            x, z = float(m.group(1)), float(m.group(3))
            if x * x + z * z < 600 ** 2:
                ec_main += 1
                continue
            ec_on[m.group(4)] = ec_on.get(m.group(4), 0) + 1
            site = "jungle" if abs(x - jx) < 150 and abs(z - jz) < 150 else \
                "bare island" if abs(x - bx) < 150 and abs(z - bz) < 150 else "elsewhere"
            ec_site[site] += 1
        ec_total = sum(ec_on.values())
        others = sum(1 for t, _ in outer if t != EC)
        print(f"   ender chickens that appeared on outer islands: {ec_total} {ec_site}, standing on {ec_on}; "
              f"boars + hens (all ways): {others}")
        check("ender chickens appear near the jungle player", ec_site["jungle"] >= 1, f"({ec_site['jungle']})")
        if by:
            check("ender chickens appear near the bare-island player", ec_site["bare island"] >= 1, f"({ec_site['bare island']})")
        check("ender chickens only appear on plain End stone", ec_total >= 1 and set(ec_on) <= {"minecraft:end_stone"}, str(ec_on))
        check("no ender chickens appear near the main island", ec_main == 0, f"({ec_main})")
        check("ender chickens are rarer than boars + hens", ec_total < others, f"({ec_total} vs {others})")
        for who, wx, wz in (("Explorer", jx, jz), ("Wanderer", bx, bz)) if by else (("Explorer", jx, jz),):
            print(f"   {who}:", first(ask(s, "endxs:where", who), "WHERE"), f"(started at {wx} {wz})")
            n = sum(1 for x, z in alive[EC] if (x - wx) ** 2 + (z - wz) ** 2 <= 64 ** 2)
            check(f"never a crowd: at most 3 ender chickens within 64 blocks of {who} (+1 if one wandered in)", n <= 4, f"({n})")
        main_alive = [p for ps in alive.values() for p in ps if p[0] ** 2 + p[1] ** 2 < 600 ** 2]
        check("none living on the main island", not main_alive, f"({len(near_main)} tried to spawn there, {len(main_alive)} alive)")
        errs = [e for e in s.pack_errors() if "@@" not in e]
        for e in errs[:20]:
            print("   ", e)
        check("no pack errors/warnings", not errs, f"({len(errs)})")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")


if __name__ == "__main__":
    main()
