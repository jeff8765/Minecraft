"""Pictures of the Trampoline Park's own things (tools/bounce/things.py, decor.py): each plan from its front-left and from its
back-right, with dots along the way the guests take. Colours of our own blocks come from tools/bounce/parts.py.

Usage: python tools/preview_bounce.py  ->  BounceAddon/design/things_1.png ... things_4.png, icons.png
"""
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw  # noqa: E402
import preview_park_slides as PS  # noqa: E402
from bounce import core  # noqa: E402

core.install()
from bounce import decor, parts, things as T  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "BounceAddon" / "design"
DYE = {"white": "e9ecec", "orange": "f07613", "magenta": "bd44b3", "light_blue": "3aafd9", "yellow": "f8c527", "lime": "70b919", "pink": "ed8dac", "gray": "3e4447", "light_gray": "8e8e86",
       "cyan": "158991", "purple": "792aac", "blue": "35399d", "brown": "724728", "green": "546d1b", "red": "a12722", "black": "15151a"}
for d, h in DYE.items():
    for kind in ("concrete", "wool", "carpet", "stained_glass", "stained_glass_pane", "terracotta"):
        PS.COLOURS[f"{d}_{kind}"] = h
for name, table in (("mat", parts.MATS), ("low_mat", parts.MATS), ("puff", parts.COLOURS), ("low_puff", parts.COLOURS), ("glow", parts.GLOW)):
    PS.COLOURS.update({f"{name}_{c}": h for c, h in table.items()})
PS.COLOURS.update({"foam_0": "ff8a2a", "foam_1": "7be04a", "foam_2": "ffd23f", "foam_3": "23c2b4", "cloud": "f4f8ff", "fuzz": "6a3fb8", "hoop": "ff6a1a", "big_bell": "ffcf2e", "ball_rack": "c9a46a",
                   "sock_stand": "ff6fb5", "iron_block": "d8d8d8", "iron_bars": "9a9a9a", "gold_block": "f2c230", "sea_lantern": "dff0ee", "oak_planks": "a88754", "stripped_oak_log": "b8945a",
                   "acacia_log": "68615a", "acacia_leaves": "5a8a2a", "acacia_fence": "a85a32", "red_sand": "be6621", "hardened_clay": "985e44", "quartz_stairs": "ece6df", "quartz_pillar": "ece6df",
                   "birch_wall_sign": "d7c185", "smooth_stone": "9a9a9a", "azalea_leaves": "5f8a3a", "azalea_leaves_flowered": "c878c0", "oak_leaves": "4a8a2a", "spruce_stairs": "7a5a36",
                   "poppy": "e8463c", "lava_foam_0": "ff8a1a", "lava_foam_1": "ff9a22", "giant_popcorn": "fff0b8", "blackstone": "2a2430", "polished_blackstone": "35303c", "smooth_basalt": "48484e",
                   "polished_blackstone_stairs": "4a4452", "stone": "7d7d7d", "andesite": "88888a", "moss_block": "596d2d", "oak_stairs": "a88754", "dandelion": "ffd23f", "cornflower": "4f7fe0"})
PS.COLOURS.update({f"hold_{c}": h for c, h in parts.HOLDS.items()})
PS.THIN.update({f"hold_{c}": (.2, .8, .5, 1) for c in parts.HOLDS})
for n in [k for k in PS.COLOURS if k.endswith("_pane")]:
    PS.THIN[n] = (.4, .6, .4, .6)
for n in ("birch_wall_sign", "acacia_fence", "iron_bars", "hoop", "big_bell"):
    PS.THIN[n] = (.3, .7, .3, .7)


def boxes(t):
    out = []
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        name = (spec if isinstance(spec, str) else spec["id"]).split(":")[1]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = name
    for x0, y0, z0, x1, y1, z1, c in PS.plan_boxes(t):
        name = cells[(math.floor(x0 + .01), math.floor(y0 + .01), math.floor(z0 + .01))]
        out.append((x0, y0, z0, x1, y0 + .5 if name.startswith("low_") else y1, z1, c))
    return out


def dots(t):
    out = []
    for ln in t.get("LANES", [])[-2:] or [{"legs": t["BLOB"]["fly"]}] if t.get("LANES") or "BLOB" in t else []:
        at = None
        for q in ln["legs"]:
            if q[0] == "j" and at:
                n = q[5] + q[6]
                for i in range(0, n + 1, 3):
                    top, up, dn = q[4], q[5], q[6]
                    y = top - (top - at[1]) * ((up - i) / up) ** 2 if i < up else top - (top - q[2]) * ((i - up) / dn) ** 2
                    out.append((at[0] + (q[1] - at[0]) * i / n, y, at[2] + (q[3] - at[2]) * i / n))
            if q[0] in "wj":
                at = q[1:4]
                out.append(tuple(at))
    return out


def one(i):
    t = [*T.THINGS, *decor.THINGS][i]
    scale = 9 if max(*t["size"], t["high"]) > 14 else 14
    pics = []
    for view in (0, 1):
        img = PS.render(boxes(t), t["size"], scale, view, dots(t) if view == 0 else ())
        big = Image.new("RGBA", (img.width, img.height + 260), (200, 232, 244, 255))
        if t["high"] > 13:                       # (a tall one: more sky above it)
            PS_top = PS.render([(a, b - (t["high"] - 12), c, d, e - (t["high"] - 12), f, g) for a, b, c, d, e, f, g in boxes(t)], t["size"], scale, view,
                               [(x, y - (t["high"] - 12), z) for x, y, z in dots(t)] if view == 0 else ())
            img = PS_top
        pics.append(img)
        del big
    w, h = sum(p.width for p in pics), max(p.height for p in pics) + 16
    out = Image.new("RGBA", (w, h), (200, 232, 244, 255))
    x = 0
    for p in pics:
        out.paste(p, (x, 16))
        x += p.width
    ImageDraw.Draw(out).text((6, 3), f"{t['name']}  ${t['price']}  {t['stars']} stars  {t['size'][0]} x {t['size'][1]}", fill=(20, 20, 30, 255))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    all_ = [*T.THINGS, *decor.THINGS]
    with ProcessPoolExecutor(6) as ex:
        pics = list(ex.map(one, range(len(all_))))
    for s in range(0, len(pics), 9):
        rows = [pics[s:s + 9][i:i + 3] for i in range(0, 9, 3)]
        rows = [r for r in rows if r]
        W, H = max(sum(p.width for p in r) for r in rows), sum(max(p.height for p in r) for r in rows)
        sheet = Image.new("RGBA", (W, H), (200, 232, 244, 255))
        y = 0
        for r in rows:
            x = 0
            for p in r:
                sheet.paste(p, (x, y))
                x += p.width
            y += max(p.height for p in r)
        sheet.save(OUT / f"things_{s // 9 + 1}.png")
    icons = [t["_icon"] for t in all_ if t["_icon"]]
    sheet = Image.new("RGBA", (12 * 72, (len(icons) // 12 + 1) * 72), (90, 90, 98, 255))
    for i, im in enumerate(icons):
        im = im.resize((64, 64), Image.NEAREST)
        sheet.paste(im, (i % 12 * 72 + 4, i // 12 * 72 + 4), im)
    sheet.save(OUT / "icons.png")


if __name__ == "__main__":
    main()
