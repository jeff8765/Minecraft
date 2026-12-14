"""Ant Colony tests: REINFORCED CRYSTAL, the fourth tool level (the prize for winning the Ultimate Bug Rumble).

Part 1 needs no game: the 32 tool items, the table in tools/ants/shop.py and the level-4 pictures
(the crystal pictures with a grey rim). Part 2 runs a throw-away flat world with a simulated player
"kid" who has a colony: level 4 is locked in the shop, `ants:points reinforced` (the same code the
Rumble calls: unlockReinforced in scripts/shop.js) unlocks it and makes every owned tool level 4,
level 4 can be bought afterwards, and the level-4 numbers really reach the tools.

Usage: python tools/test_ant_reinforced.py [server-folder] [port]      (default server_villages 19400; about 4 minutes)
       python tools/test_ant_reinforced.py files                       (part 1 only, no server)
"""
import json
import re
import sys
import time
from pathlib import Path

from PIL import Image

from ant_bds import AntServer, ADDON, FLOOR
from ants import shop, shop_gen
from ants.model import hexc

sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # the checks print ★ and §
SERVER = sys.argv[1] if len(sys.argv) > 1 else "server_villages"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 19400
results = []
KEYS = [t["key"] for t in shop.TOOLS]
TOOL = {t["key"]: t for t in shop.TOOLS}
TOP = len(shop.TIERS)

# the one line every ants:points command prints
LINE = re.compile(r"\[ants\] points (.+?) ok=(\w+) reason=(\S+) points=(-?\d+) earned=(-?\d+) tools=(\S+) paid=(-?\d+)")


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok else ''}", flush=True)


def pts(s, words, name="kid"):
    """Run /scriptevent ants:points <words> for that player and return its answer line as a dict."""
    start = len(s.log)
    s.send(f"scriptevent ants:points {words} {name}")
    end = time.time() + 10
    while time.time() < end:
        for line in s.log[start:]:
            m = LINE.search(line)
            if m and m.group(1) == name:
                tools = {} if m.group(6) == "-" else {k: int(v) for k, v in (pair.split(":") for pair in m.group(6).split(","))}
                return {"ok": m.group(2) == "true", "reason": m.group(3), "points": int(m.group(4)), "tools": tools, "paid": int(m.group(7))}
        time.sleep(0.1)
    return {"ok": None, "reason": "no answer", "points": -1, "tools": {}, "paid": -1}


def dbg(s, text, wait=0.4, name="kid"):
    s.cmd(f"scriptevent ants:debug {text} {name}")
    s.wait(wait)


def carried(s, name="kid"):
    """The shop tools in that player's inventory: {item id: slot}. (Two copies of one item: the id is listed as 'id x2'.)"""
    out = {}
    for i in s.js(f"invFull(P.{name})"):
        if re.match(r"ants:[a-z]+_\d$", i["id"]) and i["id"].split(":")[1].rsplit("_", 1)[0] in TOOL:
            out[i["id"] if i["id"] not in out else i["id"] + " x2"] = i["slot"]
    return out


def errors(s):
    return [e for e in s.ant_errors() if "[ants] points " not in e]


def put(s, x, y, z, name="kid"):
    s.js(f"P.{name}.teleport({{x: {x}, y: {y}, z: {z}}})")
    s.wait(0.8)


def hold(s, item, slot=8):
    """Put a tool in a hotbar slot and hold it."""
    s.js(f"give(P.kid, '{item}', {slot})")
    s.wait(0.4)


def shop_dump(s, name="kid"):
    return s.dump(name)["shop"]


# ------------------------------------------------------------------------------------- part 1: the files
def test_files():
    bp, rp = ADDON / "behavior_pack", ADDON / "resource_pack"
    names, wrong = [], []
    for tool in shop.TOOLS:
        for level in range(1, TOP + 1):
            path = bp / f"items/{tool['key']}_{level}.json"
            want = shop.TIERS[level - 1] + tool["name"]
            try:
                comp = json.loads(path.read_text(encoding="utf-8"))["minecraft:item"]
                got = (comp["description"]["identifier"], comp["components"]["minecraft:display_name"]["value"])
                glint = comp["components"].get("minecraft:glint", False)
            except (OSError, KeyError, ValueError) as e:
                got, glint = (repr(e), ""), None
            names.append(got[1])
            if got != (f"ants:{tool['key']}_{level}", want) or glint != (level >= 3) or not (rp / f"textures/ants/items/{tool['key']}_{level}.png").exists():
                wrong.append((path.name, got, glint))
    check(f"1a. {len(KEYS) * TOP} tool items (8 tools x 4 levels) with the right ids, names and pictures; levels 3 and 4 shine",
          len(names) == 32 and not wrong, wrong[:4])
    check("1b. level 4 is called 'Reinforced Crystal <tool>'", names[3::4] == ["Reinforced Crystal " + t["name"] for t in shop.TOOLS], names[3::4])
    texts = json.loads((rp / "textures/item_texture.json").read_text(encoding="utf-8"))["texture_data"]
    missing = [f"ants_{k}_{n}" for k in KEYS for n in range(1, TOP + 1) if f"ants_{k}_{n}" not in texts]
    check("1c. every tool picture is on the game's list of item pictures", not missing, missing)

    # the table: level 4 costs more than crystal and every number is at least as good, one of them better
    worse, same, long = [], [], []
    for tool in shop.TOOLS:
        c, r = tool["levels"][2], tool["levels"][3]
        flat = lambda row: {**{k: v for k, v in row.items() if k not in ("dig", "text", "price")}, **{f"dig_{k}": v for k, v in (row.get("dig") or {}).items() if k != "tier"}}  # noqa: E731
        a, b = flat(c), flat(r)
        if set(a) != set(b) or r["price"] <= c["price"]:
            worse.append((tool["key"], "keys or price"))
        better = 0
        for k in a:
            lower_is_better = k in ("cooldown", "feed_cost")
            if (b[k] > a[k]) if lower_is_better else (b[k] < a[k]):
                worse.append((tool["key"], k, a[k], b[k]))
            better += b[k] != a[k]
        if not better:
            same.append(tool["key"])
        if len(r["text"]) > shop_gen.LORE_MAX:
            long.append(tool["key"])
    check("1d. every level-4 row has the keys of the crystal row, costs more, and no number is worse", not worse, worse)
    check("1e. ...and at least one number is better; the text fits on the item (46 letters)", not same and not long, f"{same} {long}")

    # the pictures: crystal with a grey rim
    light, dark = hexc(shop_gen.RIM_LIGHT), hexc(shop_gen.RIM_DARK)
    report, bad = {}, []
    for key in KEYS:
        a = Image.open(rp / f"textures/ants/items/{key}_3.png").convert("RGBA")
        b = Image.open(rp / f"textures/ants/items/{key}_4.png").convert("RGBA")
        pa, pb = a.load(), b.load()
        rows = shop_gen.SHAPES[key][0]
        changed = [(x, y) for y in range(16) for x in range(16) if pa[x, y] != pb[x, y]]
        solid = lambda x, y: 0 <= x < 16 and 0 <= y < 16 and pa[x, y][3] > 0  # noqa: E731
        on_edge = lambda x, y: not all(solid(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))  # noqa: E731
        ok = (all(pb[p] in (light, dark) and on_edge(*p) for p in changed)                     # only edge pixels changed, to grey
              and all((pa[x, y][3] > 0) == (pb[x, y][3] > 0) for y in range(16) for x in range(16))   # same outline
              and pb[shop_gen.SHAPES[key][2]] == hexc("ffffff"))                                 # the sparkle is still there
        body_edge = [(x, y) for y in range(16) for x in range(16) if rows[y][x] in "Gg" and on_edge(x, y)]
        report[key] = f"{len(changed)} grey"
        if not ok or len(changed) < 12 or len(changed) < 0.7 * len(body_edge):   # (loose little bits, like the scent's puffs, get no rim)
            bad.append((key, len(changed), len(body_edge)))
    print("    rim pixels:", report)
    check("1f. each level-4 picture is the crystal picture with its edge pixels turned grey (same outline, sparkle kept)", not bad, bad)


# ------------------------------------------------------------------------------------- part 2: in the game
def test_items(s):
    ids = []
    for key in KEYS:
        ids += s.js(f"[1, 2, 3, 4].map(n => new mc.ItemStack('ants:{key}_' + n).typeId)")
    check("2a. the game knows all 32 tool items", ids == [f"ants:{k}_{n}" for k in KEYS for n in range(1, 5)], ids)
    start = len(s.log)
    for key in KEYS:
        s.send(f"give kid ants:{key}_4")
    s.wait(2)
    said = " ".join(s.log[start:])
    missing = [t["name"] for t in shop.TOOLS if f"Reinforced Crystal {t['name']}" not in said]
    check("2b. /give names them 'Reinforced Crystal ...' in the game", not missing, f"{missing} {s.log[start:][:3]}")
    s.cmd("clear kid")
    s.wait(1)


def test_locked(s):
    pts(s, "reset")
    pts(s, "set 1000")
    pts(s, "level jaws 3")
    r = pts(s, "buy jaws")
    have = carried(s)
    check("3a. level 3 -> 4 can't be bought before the Rumble is won: 'locked', no points taken, still the crystal jaws",
          r["ok"] is False and r["reason"] == "locked" and r["points"] == 1000 and r["tools"] == {"jaws": 3} and list(have) == ["ants:jaws_3"], f"{r} {have}")
    d = shop_dump(s)
    q = d["quotes"]["jaws"]
    check("3b. the shop's numbers for it: locked, not 'the best', next level 4 for 440, no 'how to earn it' tip",
          q["locked"] is True and q["maxed"] is False and q["next"] == 4 and q["cost"] == 440 and q.get("tip") is None, q)
    check("3c. its button: 'Crystal Digging Jaws ★★★☆ / Locked: win the Rumble'", d["buttons"][KEYS.index("jaws")] == "Crystal Digging Jaws ★★★☆\n§8Locked: win the Rumble",
          d["buttons"][KEYS.index("jaws")])
    screen = d["screens"].get("jaws", [])
    check("3d. its screen shows level 4 as a locked line: 'Win the Ultimate Bug Rumble to unlock' (and no price)",
          any(shop.LOCKED_TEXT in line for line in screen) and any("Reinforced Crystal Digging Jaws" in line and "locked" in line for line in screen)
          and not any("Costs" in line for line in screen) and TOOL["jaws"]["levels"][3]["text"] in " ".join(screen), screen)
    check("3e. the top of the shop says how to unlock it", d["reinforced"] is False and shop.LOCKED_TEXT in d["top"], d["top"])
    a, b, c = pts(s, "buy basket"), pts(s, "buy basket"), pts(s, "buy mop")
    check("3f. nothing else changes: levels 1 and 2 are bought as before (basket 25 + 75, the free mop)",
          a["ok"] and b["ok"] and c["ok"] and c["points"] == 900 and c["tools"] == {"jaws": 3, "basket": 2, "mop": 1}, f"{a} {b} {c}")
    q = shop_dump(s)["quotes"]["basket"]
    check("3g. a level-2 tool is not locked: next level 3 for 180", q["locked"] is False and q["next"] == 3 and q["cost"] == 180, q)


def test_unlock(s):
    # kid owns jaws 3, basket 2, mop 1; add a leaf (level 2) whose item got lost, and a stray lower copy of the jaws
    pts(s, "level leaf 2")
    s.js("P.kid.getComponent('minecraft:inventory').container.setItem(slotOf(P.kid, 'ants:leaf_2'), undefined)")
    s.js("P.kid.getComponent('minecraft:inventory').container.setItem(20, new mc.ItemStack('ants:jaws_1', 1))")
    s.js("P.kid.setItem(new mc.ItemStack('minecraft:bread', 3), 7, false)")
    before, money = carried(s), pts(s, "get")["points"]
    r = pts(s, "reinforced")
    s.wait(0.5)
    after = carried(s)
    check("4a. winning the Rumble (unlockReinforced): first time, 4 tools made better, no points taken",
          r["ok"] and r["reason"] == "first_time" and r["paid"] == 4 and r["points"] == money, r)
    check("4b. every owned tool, whatever its level (3, 2, 1), is level 4 now", r["tools"] == {"jaws": 4, "basket": 4, "mop": 4, "leaf": 4}, r["tools"])
    same_slot = all(after.get(f"ants:{k}_4") == before.get(f"ants:{k}_{n}") for k, n in (("jaws", 3), ("basket", 2), ("mop", 1)))
    check("4c. the items are swapped in their slots: one level-4 item each, no old ones left (not even the stray jaws_1)",
          sorted(after) == sorted(f"ants:{k}_4" for k in ("jaws", "basket", "mop", "leaf")) and same_slot, f"{before} -> {after}")
    check("4d. the tool whose item was lost (the leaf) is handed out as level 4", "ants:leaf_4" in after and "ants:leaf_2" not in before, after)
    items = {i["id"]: i for i in s.js("invFull(P.kid)")}
    new = [items.get(f"ants:{k}_4", {}) for k in ("jaws", "basket", "mop", "leaf")]
    check("4e. the new items stay with you when you die and say 'Level 4 of 4'; your other things are untouched",
          all(i.get("keep") is True and len(i.get("lore", [])) == 2 and "Level 4 of 4" in i["lore"][0] for i in new) and "minecraft:bread" in items, new)
    d = shop_dump(s)
    check("4f. the shop: unlocked, the jaws are 'Digging Jaws ★★★★ / Reinforced! The best!', tools you don't own are as before",
          d["reinforced"] is True and d["buttons"][KEYS.index("jaws")] == "Digging Jaws ★★★★\n§6Reinforced! The best!" and d["quotes"]["jaws"]["maxed"]
          and d["quotes"]["stinger"]["level"] == 0 and d["quotes"]["stinger"]["cost"] == 30 and "unlocked" in d["top"], f"{d['buttons']} {d['top']}")
    r = pts(s, "reinforced")
    s.wait(0.5)
    check("4g. calling it again: not the first time, nothing to upgrade, nothing handed out twice",
          r["ok"] and r["reason"] == "again" and r["paid"] == 0 and carried(s) == after and r["tools"] == {"jaws": 4, "basket": 4, "mop": 4, "leaf": 4}, f"{r} {carried(s)}")


def test_buy_after(s):
    pts(s, "level stinger 3")
    slot = carried(s).get("ants:stinger_3")
    pts(s, "set 439")
    r = pts(s, "buy stinger")
    q = shop_dump(s)["quotes"]["stinger"]
    check("5a. after the win level 4 is for sale: 439 points can't buy the 440-point Reinforced Crystal Stinger Tip",
          r["ok"] is False and r["reason"] == "need_points" and r["points"] == 439 and q["locked"] is False and q["missing"] == 1 and q["tip"], f"{r} {q}")
    b = shop_dump(s)["buttons"][KEYS.index("stinger")]
    check("5b. its button: 'Stinger Tip ★★★☆ / Next: 440'", b == "Stinger Tip ★★★☆\n§8Next: 440", b)
    pts(s, "set 440")
    r = pts(s, "buy stinger")
    have = carried(s)
    check("5c. 440 points buy it: points 0, ants:stinger_4 in the slot the crystal one was in",
          r["ok"] and r["points"] == 0 and r["tools"].get("stinger") == 4 and have.get("ants:stinger_4") == slot and "ants:stinger_3" not in have, f"{r} {have}")
    r = pts(s, "buy stinger")
    check("5d. level 4 is the best: 'maxed'", r["ok"] is False and r["reason"] == "maxed", r)
    pts(s, "set 640")
    rs = [pts(s, "buy dropper") for _ in range(4)]
    check("5e. a new tool can be bought all the way up: 25 + 75 + 180 + 360 = 640",
          all(r["ok"] for r in rs) and rs[-1]["points"] == 0 and rs[-1]["tools"].get("dropper") == 4 and "ants:dropper_4" in carried(s), rs)
    pts(s, "set 40")
    pts(s, "buy scent")
    r = pts(s, "reinforced")
    s.wait(0.5)
    have = carried(s)
    check("5f. a tool bought after the win is made level 4 by the next win (not 'first time' any more)",
          r["reason"] == "again" and r["paid"] == 1 and r["tools"].get("scent") == 4 and "ants:scent_4" in have and "ants:scent_1" not in have, f"{r} {have}")


def test_numbers(s):
    wrong = {}
    for key in KEYS:
        hold(s, f"ants:{key}_4")
        held = s.dump("kid")["tools"]["held"] or {}
        want = {k: v for k, v in TOOL[key]["levels"][3].items() if k != "dig"}
        diff = {k: (v, held.get(k)) for k, v in want.items() if held.get(k) != v}
        if diff or held.get("level") != 4:
            wrong[key] = diff or held.get("level")
    check("6. holding each level-4 tool, the tool scripts get exactly the level-4 numbers of shop.py (statsFor)", not wrong, wrong)
    s.js("P.kid.getComponent('minecraft:inventory').container.setItem(8, undefined)")


def test_nest_tools(s, nest):
    """The Ant Mop and Honey Dropper in a real nest."""
    dbg(s, "set J.EGG_COST 999")
    dbg(s, "set J.HATCH_MESS_CHANCE 0")
    dbg(s, "set mess_t 99999")
    dbg(s, "mess 0")
    e = nest["exit"]
    put(s, e["x"] + 0.5, e["y"], e["z"] + 0.5)
    dbg(s, "mess 10")
    spots = s.dump("kid")["jobs"]["mess_at"]
    far = max(((m["x"] - e["x"]) ** 2 + (m["y"] - e["y"]) ** 2 + (m["z"] - e["z"]) ** 2) ** 0.5 for m in spots) if spots else 0
    hold(s, "ants:mop_3")
    s.js("P.kid.useItemInSlot(8)")
    s.wait(0.8)
    left3 = len(s.dump("kid")["jobs"]["mess_at"])
    hold(s, "ants:mop_4")
    s.js("P.kid.useItemInSlot(8)")
    s.wait(0.8)
    left4 = len(s.dump("kid")["jobs"]["mess_at"])
    print(f"    10 messes, the farthest {far:.1f} blocks from the nest door: crystal mop leaves {left3}, reinforced leaves {left4}")
    check("7a. standing at the nest door, the crystal mop reaches hardly any of 10 messes; the level-4 mop gets the whole nest in one go",
          len(spots) == 10 and left3 >= 4 and left4 == 0, f"{len(spots)} messes, {left3} then {left4} left")
    # the dropper: six hungry grubs, fed for free
    c = nest["c"]
    put(s, c["x"] + 1.5, c["y"], c["z"] + 1.5)
    for i in range(6):
        dbg(s, f"brood {i} 1", 0.15)
    dbg(s, "set food 10")
    hold(s, "ants:dropper_4")
    s.js("P.kid.useItemInSlot(8)")
    s.wait(1)
    d = s.dump("kid")
    stages = sorted(b["s"] for b in d["jobs"]["brood"])
    cool = s.js("P.kid.getItemCooldown('ants_tool_dropper')")
    check("7b. the level-4 Honey Dropper feeds all six hungry babies and takes no food from the store (10 stays 10)",
          stages == [2] * 6 and d["colony"]["food"] == 10, f"{stages} food {d['colony']['food']}")
    check("7c. ...and can be used again after 2 seconds", 0 < cool <= 40, cool)
    for i in range(6):
        dbg(s, f"brood {i} none", 0.15)


def test_scent(s, nest):
    crew = [a[0] for a in s.js("crew()")]
    c = nest["c"]
    put(s, c["x"] + 1.5, c["y"], c["z"] + 1.5)
    hold(s, "ants:scent_4")
    s.js("P.kid.useItemInSlot(8)")
    s.wait(1.5)
    fx = [[s.js(f"fx('{a}', 'strength')"), s.js(f"fx('{a}', 'speed')")] for a in crew]
    cool = s.js("P.kid.getItemCooldown('ants_tool_scent')")
    check(f"8. the level-4 Alarm Scent calls every ant ({len(crew)}), whatever its job: Strength 2 and Speed 2; ready again in 5 seconds",
          len(crew) >= 3 and all(f == [2, 2] for f in fx) and 0 < cool <= 100, f"{fx} cooldown {cool}")


def test_arena_tools(s, nest):
    """Stinger Tip, Leaf Glider, Digging Jaws, Food Basket and Home Trail, away from the nest (so no ant joins in)."""
    put(s, 8.5, FLOOR, 8.5)
    s.js(f"P.kid.teleport({{x: 8.5, y: {FLOOR}, z: 8.5}}, {{facingLocation: {{x: 11, y: {FLOOR}, z: 8.5}}}})")
    # --- stinger: bulldog bite 6 + 8, Weakness 12 s, a zap of 5 on enemies up to 5 blocks from the one you bite
    s.js(f"summon('minecraft:camel', 10.0, {FLOOR}, 8.5)")
    s.js(f"summon('minecraft:husk', 13.5, {FLOOR}, 10.5, undefined, 'z1')")
    s.js(f"summon('minecraft:husk', 13.5, {FLOOR}, 6.5, undefined, 'z2')")
    hold(s, "ants:stinger_4")
    s.wait(0.6)
    lost = s.js(f"(S.mob.teleport({{x: 10.0, y: {FLOOR}, z: 8.5}}), hit(P.kid, S.mob))")
    weak = s.js("S.mob.getEffect('weakness')?.duration ?? 0")
    s.wait(0.5)
    husks = s.js("[S.z1, S.z2].map(z => z.isValid ? hp(z) : -1)")
    far = s.js("[S.z1, S.z2].map(z => Math.round(Math.hypot(z.location.x - S.mob.location.x, z.location.z - S.mob.location.z) * 10) / 10)")
    check("9a. Stinger Tip level 4: a bulldog's bite does 6 + 8 = 14 and gives about 12 seconds of Weakness", lost == 14 and 200 < weak <= 240, f"{lost} {weak}")
    check(f"9b. ...and zaps the enemies around it for 5 (two husks {far} blocks away: 20 -> 15; crystal only reaches 3 blocks)",
          all(h in (15, 20) for h in husks) and 15 in husks and all(f <= 5 for f in far), f"{husks} at {far}")
    s.js("[S.z1, S.z2, S.mob].map(z => z.isValid && z.remove())")
    # --- leaf: a higher puff than crystal, ready again in 2 seconds
    tops = {}
    for n in (3, 4):
        put(s, 20.5, FLOOR, 0.5)
        hold(s, f"ants:leaf_{n}", 4)
        s.js("P.kid.useItemInSlot(4)")
        cool = s.js("P.kid.getItemCooldown('ants_tool_leaf')")
        tops[n] = s.js("peak(P.kid, 90)", timeout=20) - FLOOR
        s.wait(6)
    check(f"9c. Leaf Glider level 4 puffs higher ({tops[4]:.1f} blocks) than crystal ({tops[3]:.1f}) and is ready again in 2 seconds",
          tops[4] > tops[3] + 1 and 0 < cool <= 40, f"{tops} cooldown {cool}")
    hp = s.js("hp(P.kid)")
    check("9d. ...and you float down from up there without getting hurt", hp >= 19, hp)
    # --- jaws: at least as fast as crystal in dirt and stone
    s.cmd(f"fill 4 {FLOOR} 36 12 {FLOOR} 36 dirt")
    s.cmd(f"fill 4 {FLOOR} 38 12 {FLOOR} 38 stone")
    s.cmd(f"setblock 8 {FLOOR} 40 diamond_ore")
    took = {}
    for n, x in ((3, 5), (4, 7)):
        hold(s, f"ants:jaws_{n}")
        for z in (36, 38):
            put(s, x + 0.5, FLOOR, z - 0.5)
            took[(n, z)] = s.js(f"timeBreak(P.kid, {x}, {FLOOR}, {z})", timeout=45)
            s.wait(0.5)
    put(s, 8.5, FLOOR, 39.5)
    ore = s.js(f"timeBreak(P.kid, 8, {FLOOR}, 40)", timeout=45)
    s.wait(1)
    got = s.js("inv(P.kid)") + s.js(f"drops(8, {FLOOR}, 40, 4)")
    print("    dig times in ticks (level, dirt 36 / stone 38):", took, "diamond ore:", ore)
    check("9e. Digging Jaws level 4 dig dirt and stone at least as fast as crystal",
          0 < took[(4, 36)] <= took[(3, 36)] and 0 < took[(4, 38)] <= took[(3, 38)] < 30, took)
    check("9f. ...and get the diamond out of diamond ore", 0 < ore < 60 and any("minecraft:diamond" in i for i in got), f"{ore} {got}")
    # --- basket: scoops from 11 blocks (crystal: 8), food counts triple
    put(s, 20.5, FLOOR, 20.5)
    hold(s, "ants:basket_4", 3)
    s.js(f"ow.spawnItem(new mc.ItemStack('minecraft:wheat_seeds', 1), {{x: 31.5, y: {FLOOR}, z: 20.5}}).clearVelocity()")
    s.wait(1.2)
    s.js("P.kid.useItemInSlot(3)")
    s.wait(1)
    items = s.js("inv(P.kid)")
    bonus = shop_dump(s)["foodBonus"]
    check("9g. Food Basket level 4 scoops a dropped item from 11 blocks away, and food you bring counts x3", "minecraft:wheat_seeds" in items and bonus == 3, f"{items} {bonus}")
    # --- home: zip to the queen, ready again in 2 seconds
    hold(s, "ants:home_4", 5)
    s.js("P.kid.useItemInSlot(5)")
    cool = s.js("P.kid.getItemCooldown('ants_tool_home')")
    s.wait(2)
    at = s.js("v3(P.kid.location)")
    c = nest["c"]
    check("9h. Home Trail level 4 zips you from far away to your queen and is ready again in 2 seconds",
          abs(at[0] - (c["x"] + 1.5)) < 0.6 and abs(at[1] - c["y"]) < 0.6 and abs(at[2] - (c["z"] + 1.5)) < 0.6 and 0 < cool <= 40, f"{at} nest {c} cooldown {cool}")
    for slot in (3, 4, 5, 8):
        s.js(f"P.kid.getComponent('minecraft:inventory').container.setItem({slot}, undefined)")


def test_lock_again(s):
    r = pts(s, "back")       # the tests above took tools out of kid's pockets: get the owned ones back first
    owned = dict(r["tools"])
    s.js(f"spawn('dad', 10.5, {FLOOR}, 10.5)")
    s.wait(2)
    pts(s, "level jaws 3", "dad")
    pts(s, "set 1000", "dad")
    r = pts(s, "buy jaws", "dad")
    check("10a. the unlock is each player's own: dad (who has not won) still can't buy level 4",
          r["ok"] is False and r["reason"] == "locked" and r["points"] == 1000 and shop_dump(s, "dad")["reinforced"] is False, r)
    r = pts(s, "reinforced off")
    s.wait(0.5)
    have = carried(s)
    check("10b. 'reinforced off' (for tests): locked again, Reinforced tools go back to Crystal",
          r["reason"] == "locked" and r["tools"] == {k: 3 for k in owned} and sorted(have) == sorted(f"ants:{k}_3" for k in owned)
          and shop_dump(s)["reinforced"] is False, f"{r} {have}")
    pts(s, "set 1000")
    r = pts(s, "buy jaws")
    check("10c. ...and the shop won't sell level 4 any more", r["ok"] is False and r["reason"] == "locked" and r["points"] == 1000, r)
    r = pts(s, "reinforced")
    check("10d. winning again after that counts as the first time, and makes all of them level 4 again",
          r["reason"] == "first_time" and r["paid"] == len(owned) and r["tools"] == {k: 4 for k in owned}, r)
    r = pts(s, "all")
    check("10e. the cheat 'all' sets every tool to the best level, 4", r["tools"] == {k: 4 for k in KEYS} or set(r["tools"].items()) >= {(k, 4) for k in KEYS}, r)
    r = pts(s, "reset")
    d = shop_dump(s)
    check("10f. 'reset' forgets the win too: no tools, level 4 locked", r["tools"] == {} and d["reinforced"] is False and not d["carried"], f"{r} {d['carried']}")


def main():
    test_files()
    if SERVER == "files":
        print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
        sys.exit(0 if all(ok for _, ok in results) else 1)
    with AntServer(SERVER, port=PORT) as s:
        try:
            check("packs load with no content-log errors", not errors(s), "\n   " + "\n   ".join(e[:260] for e in errors(s)[:12]))
            s.cmd("gamerule domobspawning false")
            # (test players don't keep the chunks around them awake, so the places the tests use are kept awake)
            s.cmd("tickingarea add -16 0 -16 47 0 47 arena")
            s.wait(2)
            d = s.colony("kid", "bulldog")
            nest = d["colony"]["nest"]
            s.cmd("scriptevent ants:wild off kid")    # no surprise wild ants
            s.cmd("scriptevent ants:raid off kid")    # no surprise raids
            for test in (test_items, test_locked, test_unlock, test_buy_after, test_numbers):
                try:
                    test(s)
                except Exception as e:  # one broken step must not hide the rest
                    check(f"{test.__name__} ran to the end", False, repr(e)[:400])
            # (the scent goes last: the ants it calls run after kid for 30 seconds and would join the stinger's fight)
            for test in (test_nest_tools, test_arena_tools, test_scent):
                try:
                    test(s, nest)
                except Exception as e:
                    check(f"{test.__name__} ran to the end", False, repr(e)[:400])
            try:
                test_lock_again(s)
            except Exception as e:
                check("test_lock_again ran to the end", False, repr(e)[:400])
            late = errors(s)
            check("no script errors during the tests", not [e for e in late if "Scripting" in e], "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_reinforced_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
