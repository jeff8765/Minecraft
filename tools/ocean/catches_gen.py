"""Fish and sea creatures: an item + picture for each new one, the game's fishing loot (every fish the rod
pulls up becomes "Something on the line!", which scripts/catch.js swaps for a real catch from the table),
and scripts/catch_table.js. The table itself is tools/ocean/catches.py."""
import json
from PIL import Image

from .catches import CATCHES, RARITY, NET, TRAP, NEW_BONUS, MILESTONES, LUCK_TOP, SECRET, CHARM, item_id
from .common import grid, hexc, shade
from . import fish_art


def mystery_fish():
    return grid([
        "................",
        "................",
        "....qqqq........",
        "...qq..qq.......",
        ".......qq.......",
        "......qq...BB...",
        ".....qq...BBBB.F",
        ".....qq..BBBBBBF",
        ".........BkBBBBF",
        ".....qq...BBBB.F",
        "...........BB...",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], {"q": "f6e27a", "B": "7a9ab8", "F": "5a7a98", "k": "1b1b28"})


def shadow(img):
    """A dark silhouette of a picture (for creatures you haven't found yet)."""
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            if px[x, y][3]:
                px[x, y] = (52, 58, 74, 255)
    return out


def pack_icon():
    """The pack's picture: a tuna leaping over a wave at sunset."""
    size = 256
    img = Image.new("RGBA", (size, size))
    px = img.load()
    for y in range(size):
        t = y / size
        sky = (int(250 - 60 * t), int(170 + 20 * t), int(90 + 120 * t), 255)
        for x in range(size):
            px[x, y] = sky
    for y in range(150, size):
        for x in range(size):
            wave = 6 * __import__("math").sin(x / 14 + y / 30)
            if y > 160 + wave:
                d = (y - 150) / 106
                px[x, y] = (int(40 - 20 * d), int(110 - 40 * d), int(170 - 40 * d), 255)
            elif y > 152 + wave:
                px[x, y] = (235, 245, 250, 255)
    tuna = next(r for r in CATCHES if r["key"] == "bluefin_tuna")
    fish = fish_art.draw(tuna).resize((192, 192), Image.NEAREST).rotate(18, resample=Image.NEAREST)
    img.paste(fish, (32, 10), fish)
    return img


def table_js():
    rows = []
    for r in CATCHES:
        rows.append({"key": r["key"], "item": item_id(r), "name": r["name"], "rarity": r["rarity"], "how": r["how"],
                     "where": r["where"], "size": list(r["size"]), "price": r["price"], "fact": r["fact"],
                     **({"boost": r["boost"]} if r.get("boost", 1) != 1 else {})})
    return ("// MADE BY tools/make_ocean.py from tools/ocean/catches.py - change it there, not here.\n"
            f"export const CATCHES = {json.dumps(rows, indent=1, ensure_ascii=False)};\n"
            f"export const RARITY = {json.dumps(RARITY, ensure_ascii=False)};\n"
            f"export const NET = {json.dumps(NET)};\n"
            f"export const TRAP = {json.dumps(TRAP)};\n"
            f"export const NEW_BONUS = {json.dumps(NEW_BONUS)};\n"
            f"export const MILESTONES = {json.dumps(MILESTONES)};\n"
            f"export const LUCK_TOP = {LUCK_TOP}; // luck helps rarities above this only as much as this one\n"
            f"export const CHARM = {json.dumps(CHARM)}; // the Lucky Charm: what every level of it adds (scripts/luck.js)\n"
            f"export const SECRET = {SECRET}; // this rarity is hidden in the Catch Book until caught\n"
            "export const BY_KEY = Object.fromEntries(CATCHES.map((c) => [c.key, c]));\n"
            "export const BY_ITEM = Object.fromEntries(CATCHES.map((c) => [c.item, c]));\n")


def build(pack):
    keys = [r["key"] for r in CATCHES]
    assert len(keys) == len(set(keys)), "two catches with the same key"
    for r in CATCHES:
        assert r["rarity"] in RARITY and r["how"] and set(r["how"]) <= {"rod", "net", "trap", "harpoon"}, r["key"]
        # (no "warm" / "cold": every creature lives in every kind of sea - see the top of catches.py)
        assert set(r["where"]) <= {"sea", "deep", "night", "boat"}, r["key"]
        if "item" in r:
            continue          # a game item (cod, salmon...): nothing to make
        comp = {"minecraft:display_name": {"value": f"{RARITY[r['rarity']]['colour']}{r['name']}"}}
        tags = ["ocean:catch", f"ocean:rarity_{r['rarity']}"]
        if r.get("food"):
            comp.update(pack.food(r["food"], 0.3))
            tags.append("minecraft:is_food")
        if r["rarity"] >= 4:
            comp["minecraft:glint"] = True
        pic = fish_art.draw(r)
        pack.item(f"ocean:{r['key']}", r["name"], icon=pic, components=comp, category="nature", stack=64, tags=tags)
        pack.icon(f"shadow_{r['key']}", shadow(pic))
    pack.icon("unknown", shadow(mystery_fish()))
    # the stand-in the fishing rod pulls up (scripts/catch.js swaps it at once)
    pack.item("ocean:fish_catch", "Something on the line!", icon=mystery_fish(), category="none", stack=64)
    for name in ("fish", "jungle_fish"):
        pack.json(pack.bp / f"loot_tables/gameplay/fishing/{name}.json",
                  {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": "ocean:fish_catch", "weight": 1}]}]})
    pack.text(pack.bp / "scripts/catch_table.js", table_js())
    icon = pack_icon()
    for folder in (pack.bp, pack.rp):
        icon.save(folder / "pack_icon.png")
