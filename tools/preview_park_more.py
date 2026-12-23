"""Pictures of the module `more` (tools/park/things/more.py), drawn as little blocks by our own code (not the game):
    ParkAddon/design/more_preview.png         every thing from the front-right and above, with its kit picture
    ParkAddon/design/more_preview_inside.png  the walk-in places with everything from y 5 (or `cut`) up taken away,
                                              guests' stops as orange dots, their paths as white lines
    ParkAddon/design/more_preview_models.png  the counters, the cannon, the friends, the treats and the kit pictures

Usage: python tools/preview_park_more.py [thing ...]     (with names: only those, big, into _work/more_<name>.png)
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park.things import more as MO  # noqa: E402
from park import more_models as M  # noqa: E402
from preview_park_cafeteria import draw_model  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ParkAddon" / "design"
CONCRETE = {"white": "d4dadb", "orange": "e06100", "magenta": "a9309f", "light_blue": "2489c7", "yellow": "f0af15", "lime": "5ea818",
            "pink": "d5658e", "cyan": "157788", "purple": "641f9c", "blue": "2c2e8f", "green": "495b24", "red": "8e2020", "black": "101216"}
WOOL = {"white": "eceff0", "orange": "f07613", "light_blue": "3aafd9", "yellow": "f8c627", "lime": "70b919", "pink": "ed8dac",
        "purple": "792aac", "red": "a12722", "black": "1c1c20", "blue": "35399d"}
COL = {"smooth_quartz": "ece6df", "quartz_pillar": "ebe6e0", "sea_lantern": "cfe8e0", "smooth_sandstone": "dfd6aa", "moss_block": "596d2d",
       "snow": "f8fdfd", "packed_ice": "8db4fa", "blue_ice": "74a7fd", "birch_fence": "c0af79", "dark_oak_planks": "432b14",
       "spruce_planks": "735531", "birch_planks": "c0af79", "dark_oak_log": "3c2e1a", "jungle_log": "554319", "jungle_leaves": "30a010",
       "birch_stairs": "c0af79", "bamboo_stairs": "d8c050", "quartz_stairs": "ebe6e0", "barrel": "8a6538", "lantern": "ffd060",
       "prismarine": "639c97", "prismarine_bricks": "63ab9e", "dark_prismarine": "335b4b", "shiny_gold": "ffd23f", "white_carpet": "eceff0",
       "poppy": "ed302c", "dandelion": "ffec4f", "cornflower": "466aeb", "allium": "b878ed", "azure_bluet": "f0f0f0", "oxeye_daisy": "f8f8f8",
       "pink_tulip": "f0b0d0", "ride_sign": "2f7fd0", "sprinkler": "9aa4ab", "flower_pot": "7c4536", "sandstone": "d8cb9b", "cut_sandstone": "d9ce9f",
       "sandstone_slab": "d8cb9b", "smooth_quartz_slab": "ebe6e0", "stone_bricks": "7a7a7a", "stripped_oak_log": "b19056", "birch_wall_sign": "c0af79",
       "popcorn_cart": "e8463c", "cotton_candy_cart": "f7a8c8", "smoothie_counter": "ff9a2a", "donut_counter": "f58fc0",
       "foam_cannon": "2f9fe0", "bubble_machine": "9a6ae0", "water": "3f76e4", "glass": "d8f0f8"}
THIN = ("fence", "lantern", "poppy", "dandelion", "cornflower", "allium", "azure", "daisy", "tulip", "sprinkler", "flower_pot")
SEE = 110


def colour(n):
    for a, b in (("_concrete", CONCRETE), ("_wool", WOOL), ("_stained_glass", WOOL)):
        if n.endswith(a):
            return b[n[:-len(a)]]
    return COL[n]


def rgb(h, k=1.0, a=255):
    return tuple(max(0, min(255, int(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)) + (a,)


def draw(t, S=6, cut=None, mirror=False):
    w, d = t["size"]
    cells = {k: v.split(":")[1] for k, v in M.cells_of(t).items() if v != "minecraft:air" and (cut is None or k[1] < cut)}
    if mirror:
        cells = {(w - 1 - x, y, z): v for (x, y, z), v in cells.items()}
    see = lambda n: n is None or "glass" in n or n == "water" or any(q in n for q in THIN + ("stairs", "slab", "sign", "carpet")) and n != "sea_lantern"
    lo, hi = min(k[1] for k in cells), max(k[1] for k in cells)
    img = Image.new("RGBA", ((w + d + 2) * S * 2, (w + d + (hi - lo) * 2 + 6) * S), (196, 226, 240, 255))
    dr = ImageDraw.Draw(img, "RGBA")
    ox, oy = (d + 1) * S * 2, (hi - lo + 3) * S * 2

    def at(x, y, z):
        zz = d - z
        return ox + (x - zz) * S * 2, oy + (x + zz) * S - (y - lo) * S * 2
    dr.polygon([at(-0.9, 1, -0.9), at(w + 0.9, 1, -0.9), at(w + 0.9, 1, d + 0.9), at(-0.9, 1, d + 0.9)], fill=rgb("7ab050"))
    ex, ez = t["enter"]
    ex = w - 1 - ex if mirror else ex
    dr.polygon([at(ex, 1, ez), at(ex + 1, 1, ez), at(ex + 1, 1, ez + 1), at(ex, 1, ez + 1)], fill=rgb("ffffff"))
    for (x, y, z), n in sorted(cells.items(), key=lambda kv: (kv[0][0] - kv[0][2], kv[0][1])):
        col = colour(n)
        a = SEE if "glass" in n else 90 if n == "water" else 255
        if n == "water" and cells.get((x, y + 1, z)) == "water" and cells.get((x + 1, y, z)) == "water" and cells.get((x, y, z - 1)) == "water":
            continue
        xa, xb, za, zb, y0, y1 = x, x + 1, z, z + 1, y, y + 1
        if any(q in n for q in THIN) and n != "sea_lantern":
            xa, xb, za, zb = x + 0.32, x + 0.68, z + 0.32, z + 0.68
        elif "slab" in n or "stairs" in n:
            y1 = y + 0.6
        elif "carpet" in n:
            y1 = y + 0.08
        elif n == "ride_sign":
            za, zb = z + 0.3, z + 0.45
        full = not see(n)
        top, right, front = cells.get((x, y + 1, z)), cells.get((x + 1, y, z)), cells.get((x, y, z - 1))
        same = lambda o: o == n and not full or o is not None and not see(o)
        e = 0.93 if (x + y + z) % 2 else 1.0                      # (a faint checker shows the squares)
        p = at
        if not same(front):
            dr.polygon([p(xa, y1, za), p(xb, y1, za), p(xb, y0, za), p(xa, y0, za)], fill=rgb(col, 0.88 * e, a))
        if not same(right):
            dr.polygon([p(xb, y1, za), p(xb, y1, zb), p(xb, y0, zb), p(xb, y0, za)], fill=rgb(col, 0.68 * e, a))
        if not same(top):
            dr.polygon([p(xa, y1, zb), p(xb, y1, zb), p(xb, y1, za), p(xa, y1, za)], fill=rgb(col, 1.08 * e, a))
    if cut is not None and "nodes" in t:
        n = t["nodes"]
        for a, b, *_ in t["links"]:
            dr.line([at(*n[a]), at(*n[b])], fill=(255, 255, 255, 255), width=2)
        for s in t["stops"]:
            x, y = at(*n[s["n"]])
            dr.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 140, 30, 255), outline=(30, 30, 30, 255))
        for m in t["mobs"]:
            x, y = at(*m["at"])
            dr.rectangle([x - 4, y - 8, x + 4, y], fill=(40, 40, 60, 255), outline=(255, 255, 255, 255))
    return img


def front(t, S=14):
    """Straight on from the front: the nearest block of every column of sight (glass and water let you see on)."""
    w, d = t["size"]
    c = {k: v.split(":")[1] for k, v in M.cells_of(t).items() if v != "minecraft:air"}
    hi = max(k[1] for k in c)
    img = Image.new("RGBA", (w * S, (hi + 1) * S), (196, 226, 240, 255))
    dr = ImageDraw.Draw(img, "RGBA")
    for x in range(w):
        for y in range(0, hi + 1):
            seen, box = [], [x * S, (hi - y) * S, x * S + S - 1, (hi - y) * S + S - 1]
            for z in range(d):
                n = c.get((x, y, z))
                if n is None:
                    continue
                seen.append((n, z))
                if not ("glass" in n or n == "water" or any(q in n for q in THIN) and n != "sea_lantern"):
                    break
            for n, z in reversed(seen):
                a = 90 if "glass" in n else 60 if n == "water" else 255
                b = [box[0] + 4, box[1], box[2] - 4, box[3]] if any(q in n for q in THIN) and n != "sea_lantern" else box
                dr.rectangle(b, fill=rgb(colour(n), 1.05 - 0.45 * z / max(d, 8), a))
    return img


def sheet(pics, width):
    """pics: [(label, image)] -> one picture, row by row."""
    rows, row, x = [], [], 0
    for lab, im in pics:
        if row and x + im.width > width:
            rows.append(row)
            row, x = [], 0
        row.append((lab, im))
        x += im.width + 10
    rows.append(row)
    out = Image.new("RGBA", (width, sum(max(i.height for _, i in r) + 24 for r in rows)), (244, 244, 244, 255))
    dr = ImageDraw.Draw(out)
    y = 0
    for r in rows:
        x = 4
        for lab, im in r:
            dr.text((x, y + 4), lab, fill=(20, 20, 20, 255))
            out.alpha_composite(im, (x, y + 18))
            x += im.width + 10
        y += max(i.height for _, i in r) + 24
    return out


def with_icon(t, img):
    ic = t["_icon"].resize((64, 64), Image.NEAREST)
    img.alpha_composite(ic, (4, 4))
    return img


CUTS = {"foam_party": 9, "bubble_garden": 3, "pirate_playground": 6, "ice_world": 4, "mermaid_grotto": 4, "sea_tunnel": 4, "rainbow_castle": 5}


def main():
    want = sys.argv[1:]
    if want:
        for t in MO.THINGS:
            if t["key"] in want:
                pics = [("", draw(t, 9)), ("", draw(t, 9, mirror=True)), ("", front(t))]
                if t["key"] in CUTS:
                    pics.append(("", draw(t, 9, CUTS[t["key"]])))
                sheet(pics, sum(p.width + 10 for _, p in pics)).save(ROOT / "_work" / f"more_{t['key']}.png")
        return
    info = lambda t: f"{t['name']} {t['size'][0]}x{t['size'][1]} ${t['price']} {t['stars']}*"
    sheet([(info(t), with_icon(t, draw(t, 6 if t["size"][0] > 12 else 7))) for t in MO.THINGS], 1900).save(OUT / "more_preview.png")
    sheet([(t["name"], draw(t, 7, CUTS[t["key"]])) for t in MO.THINGS if t["key"] in CUTS], 1900).save(OUT / "more_preview_inside.png")
    models = [("popcorn", M.popcorn_boxes()), ("cotton candy", M.cotton_boxes()), ("smoothie", M.smoothie_boxes()), ("donut", M.donut_boxes()),
              ("cannon (level here)", M.cannon_boxes()), ("bubble machine", M.machine_boxes())]
    models += [(f"penguin {i}", M.penguin_model(i)[1]) for i in range(2)] + [(f"fish {i}", M.fish_model(i)[1]) for i in range(4)] + [("mermaid", M.mermaid_model()[1])]
    pics = [(n, draw_model(b, 5)) for n, b in models]
    for tr in (M.POPCORN, M.COTTON, M.SMOOTHIE, M.DONUT):
        pics.append((tr, M.treat_icon(tr).resize((112, 112), Image.NEAREST)))
    pics += [(t["key"], t["_icon"].resize((112, 112), Image.NEAREST)) for t in MO.THINGS]
    sheet(pics, 1300).save(OUT / "more_preview_models.png")
    print("wrote", OUT / "more_preview*.png")


if __name__ == "__main__":
    main()
