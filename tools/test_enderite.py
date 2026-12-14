"""Enderite gear tests: do the items exist, do the recipes load, does the armor protect,
and do the four ender tricks (blink, ender pocket, dark sight, void rescue) really work?

A dedicated server has no player, so this test turns on the "Beta APIs" experiment in a
throw-away test world and puts a GameTest *simulated player* in The End
(tools/test_pack_enderite). Never use that experiment or pack in a real world.

Usage: python tools/test_enderite.py [server-folder] [port] [--only blink,boots]
  (default server_enderite 19270; --only runs just some of: items give enchant armor sword blink pickaxe helmet boots)
"""
import json
import queue
import re
import struct
import sys
import time
from pathlib import Path

from PIL import Image

import bds

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "EndAddon"
BP, RP = ADDON / "behavior_pack", ADDON / "resource_pack"
ONLY = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
ARGS = [a for i, a in enumerate(sys.argv) if i > 0 and a != "--only" and sys.argv[i - 1] != "--only"]
SERVER = ROOT / (ARGS[0] if ARGS else "server_enderite")
PORT = int(ARGS[1]) if len(ARGS) > 1 else 19270
WORLD = "EnderiteTest"
NAME = "Tester"

# What each item is meant to be (the test checks the game agrees).
ARMOR = {  # piece: (slot, armor points, durability)
    "helmet": ("Head", 3, 385),
    "chestplate": ("Chest", 8, 560),
    "leggings": ("Legs", 6, 525),
    "boots": ("Feet", 3, 455),
}
TOOLS = {"sword": 2200, "pickaxe": 2200}
ITEMS = [f"endx:enderite_{n}" for n in list(TOOLS) + list(ARMOR)]
BLINK_COST, RESCUE_COST = 1, 25

# The test stage: a floating End stone platform in the empty void between the islands.
CX, CY, CZ = 400, 99, 400          # middle of the platform (CY = the floor blocks)
HOME = (CX + 0.5, CY + 1, CZ + 0.5)  # standing in the middle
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


# ---- little helpers
def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def ask(s, event, msg=""):
    return [l for l in s.script(f"endxe:{event}", msg, timeout=40) if l != "END"]


def first(lines, prefix):
    return next((l for l in lines if l.startswith(prefix)), "")


def console(s, command, timeout=10):
    """Run a console command; returns (ok, reply). Like s.cmd, but it also skips the blank
    lines the console prints between script messages."""
    s.drain()
    s.send(command)
    stop = time.time() + timeout
    while time.time() < stop:
        try:
            line = s.lines.get(timeout=1)
        except queue.Empty:
            continue
        if not line.strip() or line.startswith("Failed to execute") or "[Json]" in line or "[Scripting]" in line:
            continue
        m = re.match(r"\[[^\]]*\b(INFO|ERROR|WARN)\] (.*)", line)
        if m:
            return m.group(1) == "INFO", m.group(2)
        return True, line
    return False, "(timeout)"


def end(s, command):
    return console(s, f"execute in the_end run {command}")


def state(s):
    """Where the player is and what it has: dict with pos, health, effects, wearing, inventory."""
    lines = ask(s, "state", NAME)
    st = {"raw": lines}
    m = re.match(r"POS (\S+) (\S+) (\S+) ground=(\w+)", first(lines, "POS"))
    st["pos"] = tuple(float(v) for v in m.groups()[:3]) if m else None
    st["ground"] = bool(m and m.group(4) == "true")
    st["health"] = float((first(lines, "HEALTH").split() + ["0", "0"])[1])
    st["effects"] = first(lines, "EFFECTS")
    st["wearing"] = first(lines, "WEARING")
    st["inventory"] = first(lines, "INVENTORY")
    return st


def near(pos, target, r=1.0):
    return pos is not None and all(abs(a - b) <= r for a, b in zip(pos, target))


def damage_of(text, item):
    m = re.search(rf"{re.escape(item)}x1:damage=(\d+)/(\d+)", text)
    return int(m.group(1)) if m else None


def home(s, settle=1.0):
    ask(s, "tp", f"{NAME} {HOME[0]} {HOME[1]} {HOME[2]}")
    time.sleep(settle)


def use(s, x, y, z):
    """Look at a point and use the held item; returns (start, end) positions."""
    line = first(ask(s, "use", f"{NAME} {x} {y} {z}"), "USED")
    m = re.search(r"from=(\S+) (\S+) (\S+) to=(\S+) (\S+) (\S+)", line)
    nums = [float(v) for v in m.groups()] if m else [0.0] * 6
    return tuple(nums[:3]), tuple(nums[3:]), line


# ---- 1. checks that don't need the game: the files themselves
def static_checks():
    icons = json.loads((RP / "textures/item_texture.json").read_text())["texture_data"]
    lang = (RP / "texts/en_US.lang").read_text(encoding="utf-8")
    known = {json.loads(f.read_text())["minecraft:item"]["description"]["identifier"] for f in (BP / "items").glob("*.json")}
    problems, ingredients = [], set()
    for item_id in ITEMS:
        short = item_id.split(":")[1]
        f = BP / "items" / f"{short}.json"
        if not f.exists():
            problems.append(f"{short}: no item file")
            continue
        item = json.loads(f.read_text())["minecraft:item"]
        comp = item["components"]
        if item["description"]["identifier"] != item_id:
            problems.append(f"{short}: identifier is {item['description']['identifier']}")
        if item["description"].get("menu_category", {}).get("category") != "equipment":
            problems.append(f"{short}: not in the Equipment creative tab")
        icon = icons.get(comp.get("minecraft:icon"), {}).get("textures")
        png = RP / f"{icon}.png" if icon else None
        if not png or not png.exists():
            problems.append(f"{short}: icon texture missing")
        elif Image.open(png).size != (16, 16):
            problems.append(f"{short}: icon is not 16x16")
        if f"item.{item_id}.name=" not in lang:
            problems.append(f"{short}: no name in en_US.lang")
        if "endx:enderite_ingot" not in json.dumps(comp.get("minecraft:repairable", {})):
            problems.append(f"{short}: can't be repaired with an Enderite Ingot")
        if not comp.get("minecraft:enchantable"):
            problems.append(f"{short}: not enchantable")
        # recipe: must make this item from Enderite Ingots, using only real items
        rf = BP / "recipes" / f"{short}.json"
        if not rf.exists():
            problems.append(f"{short}: no recipe file")
            continue
        rec = json.loads(rf.read_text())["minecraft:recipe_shaped"]
        used = {k: v["item"] for k, v in rec["key"].items()}
        letters = set("".join(rec["pattern"]).replace(" ", ""))
        if rec["result"]["item"] != item_id or rec["description"]["identifier"] != item_id:
            problems.append(f"{short}: recipe makes {rec['result']['item']}")
        if letters != set(used):
            problems.append(f"{short}: recipe pattern and key don't match")
        if "endx:enderite_ingot" not in used.values():
            problems.append(f"{short}: recipe doesn't use Enderite Ingots")
        for ing in used.values():
            if ing.startswith("endx:") and ing not in known:
                problems.append(f"{short}: recipe uses unknown item {ing}")
            ingredients.add(ing)
    for piece in ARMOR:
        for suffix in ("", ".player"):
            af = RP / "attachables" / f"enderite_{piece}{suffix}.json"
            if not af.exists():
                problems.append(f"{piece}: attachable {af.name} missing")
                continue
            tex = json.loads(af.read_text())["minecraft:attachable"]["description"]["textures"]["default"]
            png = RP / f"{tex}.png"
            if not png.exists() or Image.open(png).size != (64, 32):
                problems.append(f"{piece}: worn texture {tex} missing or not 64x32")
    main_js = (BP / "scripts/main.js").read_text()
    if 'import "./enderite_gear.js";' not in main_js:
        problems.append("scripts/main.js doesn't import enderite_gear.js")
    for p in problems:
        print("   ", p)
    check("item, recipe, texture, name and attachable files are all there and agree", not problems, f"({len(problems)} problems)")
    return sorted(ingredients)


# ---- 2. in the game
def build_stage(s):
    end(s, f"tickingarea add {CX - 40} 0 {CZ - 40} {CX + 40} 255 {CZ + 40} enderite")
    for _ in range(30):
        time.sleep(2)
        ok, text = end(s, f"fill {CX - 8} {CY} {CZ - 8} {CX + 8} {CY} {CZ + 8} minecraft:end_stone")
        if "filled" in text:
            break
    else:
        return False
    end(s, f"fill {CX - 2} {CY} {CZ + 14} {CX + 2} {CY} {CZ + 16} minecraft:end_stone")   # island across a 5-block gap
    end(s, f"fill {CX - 4} {CY + 1} {CZ - 3} {CX - 4} {CY + 4} {CZ + 3} minecraft:obsidian")  # a wall
    console(s, "gamerule domobspawning false")
    console(s, "gamerule dodaylightcycle false")
    return True


def test_items(s, ingredients):
    lines = ask(s, "items", " ".join(ITEMS + ingredients))
    got = {l.split()[1]: l for l in lines if l.startswith("ITEM")}
    missing = [i for i in ITEMS + ingredients if " ok " not in got.get(i, "")]
    check("every Enderite item (and every recipe ingredient) is a real item", not missing, f"(missing: {missing})")
    wrong = []
    for name, dur in list(TOOLS.items()) + [(p, v[2]) for p, v in ARMOR.items()]:
        line = got.get(f"endx:enderite_{name}", "")
        if f"durability={dur} " not in line or "stack=1 " not in line:
            wrong.append(line)
    for w in wrong:
        print("   ", w)
    check("durability and stack size are as designed", not wrong)
    for i in ITEMS:
        print("   ", got.get(i, i + " ?"))
    check("the sword has its 2-second blink cooldown", re.search(r"cooldown=\S*endx_blink:40 ", got.get("endx:enderite_sword", "")))


def test_give_and_recipes(s):
    ask(s, "clear", NAME)
    replies = {i: console(s, f"give {NAME} {i}") for i in ITEMS}
    time.sleep(0.5)
    inv = state(s)["inventory"]
    missing = [i for i in ITEMS if f"{i}x1" not in inv]
    for i, (ok, text) in replies.items():
        print("   ", text)
    check("/give works for every Enderite item", not missing and all(ok for ok, _ in replies.values()), f"(missing: {missing})")

    ask(s, "clear", NAME)
    console(s, "function end_kit")
    time.sleep(1)
    inv = state(s)["inventory"]
    missing = [i for i in ITEMS if f"{i}x1" not in inv]
    check("/function end_kit hands out the Enderite gear", not missing, f"(missing: {missing})")
    ask(s, "clear", NAME)

    # /recipe only knows recipes the game really registered (a made-up one must fail).
    # Take each recipe away first, so giving it back says "unlocked" rather than "already has".
    ok_fake, fake = console(s, f"recipe give {NAME} endx:enderite_banana")
    print("    made-up recipe ->", fake)
    bad = []
    for i in ITEMS:
        console(s, f"recipe take {NAME} {i}")
        ok, text = console(s, f"recipe give {NAME} {i}")
        print(f"    recipe {i} ->", text)
        if i not in text or "not be found" in text:  # "Unlocked recipe" or "already has recipe unlocked" are both fine
            bad.append(i)
    check("every Enderite recipe is registered in the game", not bad and not ok_fake and "not be found" in fake,
          f"(bad: {bad}; made-up recipe refused: {not ok_fake})")


HIT = 2  # a small hit, so the armor formula below stays on its simple straight-line part


def test_enchanting(s):
    """/enchant only works when the held item accepts that kind of enchantment."""
    wants = {"sword": "sharpness", "pickaxe": "efficiency", "helmet": "respiration", "chestplate": "protection",
             "leggings": "protection", "boots": "feather_falling"}
    bad = []
    for name, ench in wants.items():
        ask(s, "clear", NAME)
        ask(s, "hold", f"{NAME} endx:enderite_{name}")
        ok, text = console(s, f"enchant {NAME} {ench} 1")
        print(f"    enderite_{name} + {ench}: {text}")
        if not ok:
            bad.append(name)
    check("every Enderite item takes its own kind of enchantment", not bad, f"(refused: {bad})")
    ask(s, "clear", NAME)
    ask(s, "hold", f"{NAME} endx:enderite_sword")
    ok, text = console(s, f"enchant {NAME} feather_falling 1")
    check("...and refuses the wrong kind (no Feather Falling sword)", not ok, f"({text})")

    # Unbreaking on the pickaxe: mining still works and wears it no faster than 1 per block
    edge = (CX + 8.5, CY + 1, CZ + 0.5)
    bx, by, bz = CX + 11, CY + 2, CZ
    ask(s, "clear", NAME)
    ask(s, "tp", f"{NAME} {edge[0]} {edge[1]} {edge[2]}")
    time.sleep(1)
    ask(s, "hold", f"{NAME} endx:enderite_pickaxe")
    ok, text = console(s, f"enchant {NAME} unbreaking 3")
    for _ in range(3):
        end(s, f"setblock {bx} {by} {bz} minecraft:stone")
        ask(s, "break", f"{NAME} {bx} {by} {bz}")
    st = state(s)
    worn = damage_of(st["wearing"], "endx:enderite_pickaxe")
    check("Enderite Pickaxe with Unbreaking III: 3 blocks mined, at most 3 durability used", ok and worn is not None and worn <= 3
          and "minecraft:cobblestonex3" in st["inventory"], f"(damage {worn}; {st['inventory']})")
    ask(s, "clear", NAME)


def hit(s, amount=HIT):
    m = re.search(r"lost=(-?[\d.]+)", first(ask(s, "hit", f"{NAME} {amount}"), "HIT"))
    return float(m.group(1)) if m else -1


def armor_points(lost, amount=HIT):
    """Work out the armor points from how much health a hit took.

    The game blocks (points - damage/2) x 4% of a hit (for armor with no "toughness", like ours,
    and as long as that is more than points/5). So: points = 25 x (1 - lost/damage) + damage/2.
    """
    blocked = 25 * (1 - lost / amount)
    return round(blocked + amount / 2, 2) if blocked > 0.01 else 0.0


def test_armor(s):
    ask(s, "clear", NAME)
    home(s)
    bare = hit(s)
    check(f"a {HIT}-damage hit with no armor takes {HIT} health", abs(bare - HIT) < 0.01, f"(lost {bare})")

    for piece, (slot, want, _) in ARMOR.items():
        ask(s, "clear", NAME)
        ask(s, "equip", f"{NAME} {slot} endx:enderite_{piece}")
        lost = hit(s)
        check(f"Enderite {piece.title()} gives {want} armor", abs(armor_points(lost) - want) < 0.05,
              f"({HIT} damage -> lost {lost} = {armor_points(lost)} armor points)")
    ask(s, "clear", NAME)
    for piece, (slot, _, _) in ARMOR.items():
        ask(s, "equip", f"{NAME} {slot} endx:enderite_{piece}")
    lost = hit(s)
    total = sum(v[1] for v in ARMOR.values())
    check(f"the full Enderite suit gives {total} armor", abs(armor_points(lost) - total) < 0.05,
          f"({HIT} damage -> lost {lost} = {armor_points(lost)} armor points)")
    big = hit(s, 10)
    print(f"    a 10-damage hit in the full suit takes {big} health")
    worn = state(s)["wearing"]
    print("   ", worn)
    check("armor wears down when it protects you", all((damage_of(worn, f"endx:enderite_{p}") or 0) > 0 for p in ARMOR))
    # the same measurement on the Endurn suit, to show Enderite sits above it
    ask(s, "clear", NAME)
    for piece, (slot, _, _) in ARMOR.items():
        ask(s, "equip", f"{NAME} {slot} endx:endurn_{piece}")
    endurn = armor_points(hit(s))
    check("Enderite armor is stronger than Endurn armor (16)", abs(endurn - 16) < 0.05 < total - 16, f"(Endurn measured {endurn}, Enderite {total})")
    ask(s, "clear", NAME)


def test_sword_damage(s):
    """Hit a camel (32 health, no armor) once with each sword and see how much health it loses."""
    dealt = {}
    for sword in ("minecraft:air", "endx:ender_sword", "endx:enderite_sword", "endx:celestial_sword"):
        ask(s, "clear", NAME)
        home(s)
        end(s, "kill @e[type=camel]")
        end(s, f"summon camel {CX + 0.5} {CY + 1} {CZ + 2.5}")
        time.sleep(1)
        if sword != "minecraft:air":
            ask(s, "hold", f"{NAME} {sword}")
        line = first(ask(s, "attack", f"{NAME} minecraft:camel"), "ATTACK")
        print(f"    {sword}: {line}")
        m = re.search(r"dealt=(-?[\d.]+)", line)
        dealt[sword] = (float(m.group(1)) if m else -1, damage_of(line, sword))
    end(s, "kill @e[type=camel]")
    time.sleep(0.5)
    end(s, "kill @e[type=item]")
    ender, enderite, celestial = (dealt[f"endx:{n}_sword"][0] for n in ("ender", "enderite", "celestial"))
    # "minecraft:damage": 11 in the item file, plus 1 for the hand holding it
    check("Enderite Sword hits for 12", abs(enderite - 12) < 0.01, f"(dealt {enderite}; bare hand {dealt['minecraft:air'][0]})")
    check("Enderite Sword sits between the Ender Sword and the Celestial Sword", ender < enderite < celestial,
          f"(Ender {ender} < Enderite {enderite} < Celestial {celestial})")
    check("Enderite Sword: hitting uses durability", (dealt["endx:enderite_sword"][1] or 0) >= 1, f"(damage {dealt['endx:enderite_sword'][1]})")
    ask(s, "clear", NAME)


def test_blink(s):
    sword = "endx:enderite_sword"
    ask(s, "clear", NAME)
    home(s)
    print("   ", first(ask(s, "hold", f"{NAME} {sword}"), "HOLDING"))
    # a. look at the floor 7 blocks away -> land on that block
    a, b, line = use(s, CX + 0.5, CY + 1, CZ + 7.5)
    print("   ", line)
    check("sword blink: teleports to the block you look at", near(b, (CX + 0.5, CY + 1, CZ + 7.5), 0.6), f"({a} -> {b})")
    worn = state(s)["wearing"]
    check("sword blink: costs 1 durability", damage_of(worn, sword) == BLINK_COST, f"({worn.split('Mainhand=')[1].split()[0]})")
    # b. straight away again -> still cooling down, so nothing happens
    a2, b2, line = use(s, CX + 0.5, CY + 1, CZ + 0.5)
    print("   ", line)
    check("sword blink: has a cooldown", near(b2, b, 0.3), f"({a2} -> {b2})")
    time.sleep(2.5)
    # c. across a 5-block gap of nothing onto the next island
    a3, b3, line = use(s, CX + 0.5, CY + 1, CZ + 14.5)
    print("   ", line)
    check("sword blink: crosses a gap onto solid ground", near(b3, (CX + 0.5, CY + 1, CZ + 14.5), 0.6), f"({a3} -> {b3})")
    time.sleep(2.5)
    # d. stand on the far edge and look out over the void -> no safe landing, so it refuses
    ask(s, "tp", f"{NAME} {CX + 0.5} {CY + 1} {CZ + 16.5}")
    time.sleep(1)
    a4, b4, line = use(s, CX + 0.5, CY + 2.62, CZ + 60)
    print("   ", line)
    check("sword blink: refuses when there's only void to land in", near(b4, a4, 0.3) and near(a4, (CX + 0.5, CY + 1, CZ + 16.5), 0.3), f"({a4} -> {b4})")
    time.sleep(2.5)
    # e. look at a wall -> stop in front of it, never behind it
    home(s)
    a5, b5, line = use(s, CX - 3.5, CY + 2.5, CZ + 0.5)
    print("   ", line)
    check("sword blink: stops in front of a wall", near(b5, (CX - 2.5, CY + 1, CZ + 0.5), 0.6), f"({a5} -> {b5}, wall at x={CX - 4})")
    time.sleep(2.5)
    # f. no ground straight ahead, but ground a little below the line -> lands on it
    home(s)
    a6, b6, line = use(s, CX + 0.5, CY + 2.62, CZ - 40)
    print("   ", line)
    check("sword blink: looking straight ahead lands on the ground in front", b6[2] < CZ - 4 and abs(b6[1] - (CY + 1)) < 0.3, f"({a6} -> {b6})")
    time.sleep(2.5)
    # g. other items don't blink
    home(s)
    ask(s, "hold", f"{NAME} endx:celestial_sword")
    a7, b7, line = use(s, CX + 0.5, CY + 1, CZ + 7.5)
    check("only the Enderite Sword blinks", near(b7, a7, 0.3), f"({a7} -> {b7})")
    ask(s, "clear", NAME)


def test_pickaxe(s):
    """Mine a block that floats beyond the edge of the platform, over the void."""
    edge = (CX + 8.5, CY + 1, CZ + 0.5)
    bx, by, bz = CX + 11, CY + 2, CZ
    got = {}
    for tool, block, drop in (("minecraft:diamond_pickaxe", "minecraft:stone", "minecraft:cobblestone"),
                              ("endx:enderite_pickaxe", "minecraft:stone", "minecraft:cobblestone"),
                              ("endx:enderite_pickaxe", "endx:enderite_ore", "endx:enderite_ore"),
                              ("endx:enderite_pickaxe", "minecraft:obsidian", "minecraft:obsidian"),
                              ("endx:celestial_pickaxe", "minecraft:stone", "minecraft:cobblestone")):
        ask(s, "clear", NAME)
        ask(s, "tp", f"{NAME} {edge[0]} {edge[1]} {edge[2]}")
        time.sleep(1)
        ask(s, "hold", f"{NAME} {tool}")
        end(s, f"setblock {bx} {by} {bz} {block}")
        line = first(ask(s, "break", f"{NAME} {bx} {by} {bz}"), "BROKE")
        st = state(s)
        print(f"    {tool} on {block}: {line} | {st['inventory']}")
        ticks = int((re.search(r"ticks=(\d+)", line) or [0, 0])[1])
        got[(tool, block)] = ("gone=true" in line, f"{drop}x1" in st["inventory"], damage_of(st["wearing"], tool), ticks)
        end(s, f"setblock {bx} {by} {bz} air")
    plain = got[("minecraft:diamond_pickaxe", "minecraft:stone")]
    ender = got[("endx:enderite_pickaxe", "minecraft:stone")]
    ore = got[("endx:enderite_pickaxe", "endx:enderite_ore")]
    check("a normal pickaxe loses the drop to the void (so the test is fair)", plain[0] and not plain[1], f"(mined={plain[0]}, got drop={plain[1]})")
    check("Enderite Pickaxe: the drop warps to you", ender[0] and ender[1], f"(mined={ender[0]}, got drop={ender[1]})")
    check("Enderite Pickaxe: mines Enderite Ore and warps it to you", ore[0] and ore[1], f"(mined={ore[0]}, got drop={ore[1]})")
    check("Enderite Pickaxe: each block mined uses 1 durability", ender[2] == 1, f"(damage {ender[2]})")
    obsidian = got[("endx:enderite_pickaxe", "minecraft:obsidian")]
    celestial = got[("endx:celestial_pickaxe", "minecraft:stone")]
    check("Enderite Pickaxe: can mine obsidian (diamond level)", obsidian[0] and obsidian[1], f"(mined={obsidian[0]}, got drop={obsidian[1]}, {obsidian[3]} ticks)")
    check("Enderite Pickaxe: digs like diamond, and the Celestial Pickaxe is still faster", ender[3] <= plain[3] and celestial[3] <= ender[3],
          f"(stone: diamond {plain[3]} ticks, Enderite {ender[3]}, Celestial {celestial[3]})")
    print(f"    note: Celestial Pickaxe after mining 1 stone: damage {celestial[2]} (not an Enderite check)")
    # a pickaxe on its very last use breaks, like any other tool
    ask(s, "tp", f"{NAME} {edge[0]} {edge[1]} {edge[2]}")
    time.sleep(1)
    ask(s, "hold", f"{NAME} endx:enderite_pickaxe {TOOLS['pickaxe']}")
    end(s, f"setblock {bx} {by} {bz} minecraft:stone")
    line = first(ask(s, "break", f"{NAME} {bx} {by} {bz}"), "BROKE")
    inv = state(s)["inventory"]
    check("Enderite Pickaxe: wears out and breaks at the end, like any tool (you still get that last drop)",
          "gone=true" in line and "enderite_pickaxe" not in inv and "minecraft:cobblestonex1" in inv, f"({inv})")
    ask(s, "clear", NAME)


def test_helmet(s):
    ask(s, "clear", NAME)
    home(s)
    check("no night vision to begin with", "night_vision" not in state(s)["effects"])
    ask(s, "equip", f"{NAME} Head endx:enderite_helmet")
    time.sleep(2.5)
    fx = state(s)["effects"]
    check("Enderite Helmet: gives night vision while worn", "night_vision" in fx, f"({fx})")
    time.sleep(8)
    fx2 = state(s)["effects"]
    m = re.search(r"night_vision:(\d+)", fx2)
    check("Enderite Helmet: night vision is kept topped up (never in its flickery last 10 s)", bool(m) and int(m.group(1)) >= 200, f"({fx2})")
    ask(s, "equip", f"{NAME} Head")
    time.sleep(2.5)
    fx3 = state(s)["effects"]
    check("Enderite Helmet: night vision stops when you take it off", "night_vision" not in fx3, f"({fx3})")
    ask(s, "equip", f"{NAME} Head endx:endurn_helmet")
    time.sleep(2.5)
    check("other helmets don't give night vision", "night_vision" not in state(s)["effects"])
    ask(s, "clear", NAME)


def fall(s, x, y, z, until_below=None, wait=6.0):
    """Drop the player from (x, y, z). Returns the lowest y seen and the final state."""
    ask(s, "tp", f"{NAME} {x} {y} {z}")
    lowest, st, t0 = y, None, time.time()
    while time.time() - t0 < wait:
        st = state(s)
        if st["pos"]:
            lowest = min(lowest, st["pos"][1])
            if until_below is not None and st["pos"][1] < until_below:
                break
        time.sleep(0.15)
    return lowest, st


def hurts(s, since):
    return [l.split("@@")[1] for l in s.log[since:] if "@@HURT" in l]


def test_boots(s):
    boots = "endx:enderite_boots"
    # a. without Enderite boots you just keep falling (we catch the player after the void's first bite)
    ask(s, "clear", NAME)
    ask(s, "equip", f"{NAME} Feet endx:endurn_boots")
    home(s, 1.5)
    mark = len(s.log)
    lowest, st = fall(s, CX + 30.5, 6, CZ + 0.5, until_below=-16, wait=4)
    home(s, 1.5)
    print(f"    fell to y={lowest:.1f}: {hurts(s, mark)}")
    check("without Enderite Boots a fall into the void keeps going (so the test is fair)", lowest < -16, f"(reached y={lowest})")
    ask(s, "heal", NAME)

    # b. with them: pulled back to where you last stood
    ask(s, "clear", NAME)
    ask(s, "equip", f"{NAME} Feet {boots}")
    home(s, 2)
    mark = len(s.log)
    lowest, st = fall(s, CX + 30.5, 6, CZ + 0.5, wait=5)
    print(f"    fell to y={lowest:.1f}, now at {st['pos']} health {st['health']} | {st['effects']}")
    check("Enderite Boots: pull you out of the void, back to where you last stood", near(st["pos"], HOME, 1.0) and st["ground"], f"(now at {st['pos']})")
    check("Enderite Boots: the rescue happens before the void can hurt you", lowest > -16 and st["health"] >= 19.99 and not hurts(s, mark),
          f"(lowest y seen={lowest:.1f}, health {st['health']}, hurt: {hurts(s, mark)})")
    check(f"Enderite Boots: a rescue costs {RESCUE_COST} durability", damage_of(st["wearing"], boots) == RESCUE_COST, f"({st['wearing'].split('Feet=')[1].split()[0]})")

    # c. the newest spot gets destroyed -> they use the spot before it
    end(s, f"setblock {CX} {CY} {CZ - 20} minecraft:end_stone")
    ask(s, "tp", f"{NAME} {CX + 0.5} {CY + 1} {CZ - 19.5}")
    time.sleep(2)
    on_pillar = state(s)
    mark = len(s.log)
    end(s, f"setblock {CX} {CY} {CZ - 20} air")
    lowest, t0 = 999, time.time()
    while time.time() - t0 < 7:
        st = state(s)
        lowest = min(lowest, st["pos"][1])
        time.sleep(0.15)
    print(f"    stood at {on_pillar['pos']}, block removed, fell to y={lowest:.1f}, now at {st['pos']}")
    check("Enderite Boots: if the last spot is gone they use the one before it", lowest < 20 and near(st["pos"], HOME, 1.0) and st["ground"], f"(now at {st['pos']})")
    check("Enderite Boots: second rescue also costs durability, and a 100-block fall did no harm",
          damage_of(st["wearing"], boots) == 2 * RESCUE_COST and not hurts(s, mark), f"({st['wearing'].split('Feet=')[1].split()[0]}, hurt: {hurts(s, mark)})")

    # c2. dig straight down through an island: every place you stood in the hole is gone,
    #     so the boots put you on the rim of the hole instead
    px, pz, top = CX + 22, CZ - 18, CY  # the middle of a 5x5 pillar of End stone, 13 blocks tall
    end(s, f"fill {px - 2} {top - 12} {pz - 2} {px + 2} {top} {pz + 2} minecraft:end_stone")
    for depth in (0, 3, 6, 9):  # stand in the hole at four depths, like someone digging down
        if depth:
            end(s, f"fill {px} {top - depth + 1} {pz} {px} {top} {pz} air")
        ask(s, "tp", f"{NAME} {px + 0.5} {top - depth + 1} {pz + 0.5}")
        time.sleep(1.5)
    in_hole = state(s)
    mark = len(s.log)
    end(s, f"fill {px} {top - 12} {pz} {px} {top} {pz} air")  # ...and through the bottom
    lowest, t0 = 999, time.time()
    while time.time() - t0 < 7:
        st = state(s)
        lowest = min(lowest, st["pos"][1])
        time.sleep(0.15)
    print(f"    stood in the hole at {in_hole['pos']}, dug through, fell to y={lowest:.1f}, now at {st['pos']}")
    x, y, z = st["pos"]
    on_rim = abs(y - (top + 1)) < 0.2 and abs(x - (px + 0.5)) <= 2.5 and abs(z - (pz + 0.5)) <= 2.5 and (int(x), int(z)) != (px, pz)
    check("Enderite Boots: dig straight down into the void and they put you on the rim of the hole",
          lowest < top - 12 and on_rim and st["ground"] and not hurts(s, mark), f"(now at {st['pos']}, hurt: {hurts(s, mark)})")

    # d. nearly worn-out boots: one last rescue, they are never destroyed, then they stop working
    top = ARMOR["boots"][2]
    ask(s, "clear", NAME)
    ask(s, "equip", f"{NAME} Feet {boots} {top - 10}")
    home(s, 2)
    lowest, st = fall(s, CX + 30.5, 6, CZ + 0.5, wait=5)
    check("Enderite Boots: nearly worn-out boots still rescue once, and never break",
          near(st["pos"], HOME, 1.0) and damage_of(st["wearing"], boots) == top - 1, f"(now at {st['pos']}, {st['wearing'].split('Feet=')[1].split()[0]})")
    home(s, 2)
    lowest, st = fall(s, CX + 30.5, 6, CZ + 0.5, until_below=-8, wait=4)
    home(s, 1.5)
    st = state(s)
    check("Enderite Boots: completely worn-out boots don't rescue (until repaired), but you keep them",
          lowest < -8 and damage_of(st["wearing"], boots) == top - 1, f"(fell to y={lowest:.1f}, {st['wearing'].split('Feet=')[1].split()[0]})")
    ask(s, "heal", NAME)
    ask(s, "clear", NAME)


def main():
    ingredients = static_checks()

    # make the world once so the server writes a level.dat, then switch on Beta APIs
    with bds.Server(SERVER, world=WORLD, port=PORT, test_pack=False):
        pass
    enable_beta_apis(SERVER / "worlds" / WORLD / "level.dat")
    BetaServer.level_dat = (SERVER / "worlds" / WORLD / "level.dat").read_bytes()
    bds.TEST_PACK = ROOT / "tools" / "test_pack_enderite"

    with BetaServer(SERVER, world=WORLD, port=PORT) as s:
        check("Beta APIs experiment on in the test world", any("Experiment(s) active" in l for l in s.log))
        if not build_stage(s):
            check("test platform built in The End", False)
            return
        print("   ", ask(s, "player", f"{NAME} {HOME[0]} {HOME[1]} {HOME[2]}"))
        time.sleep(2)
        check("simulated player is standing on the test platform", near(state(s)["pos"], HOME, 0.6))

        tests = {"items": lambda s: test_items(s, ingredients), "give": test_give_and_recipes, "enchant": test_enchanting, "armor": test_armor,
                 "sword": test_sword_damage, "blink": test_blink, "pickaxe": test_pickaxe, "helmet": test_helmet,
                 "boots": test_boots}
        for name, test in tests.items():
            if ONLY is None or name in ONLY:
                test(s)

        errs = [e for e in s.pack_errors() if "@@" not in e]
        errs = [e for e in errs if f" {NAME} " not in e and "recipe" not in e.lower()]  # replies to our own test commands
        mine = [e for e in errs if "enderite" in e.lower()]
        others = [e for e in errs if e not in mine]
        for e in mine[:20]:
            print("    OURS:", e)
        if others:
            print(f"    ({len(others)} content-log errors/warnings from other features, not Enderite:)")
            for e in others[:10]:
                print("       ", e[:240])
        check("no content-log errors or warnings from the Enderite files", not mine, f"({len(mine)} ours, {len(others)} from other features)")
        (SERVER / "enderite_test.log").write_text("\n".join(s.log), encoding="utf-8")  # the whole console, for a closer look
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
