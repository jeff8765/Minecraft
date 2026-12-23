"""Pictures of the three cafeteria levels and of a Cafeteria and a Food Court with add-ons (tools/park/things/cafeteria.py), drawn as little blocks seen from the
front-right and above: each level whole, and again with the roof off (everything from y 3 up taken away) so the
counters, tables and walking lines show. The helpers are drawn as dark blue posts, the seats as orange dots, the
queue spots as white dots and the entrance square as a green square. Its kit picture is in the corner.
The last rows: our own block models (the counters, the table), from the front-right, and the treats.
-> ParkAddon/design/cafeteria_preview.png

Usage: python tools/preview_park_cafeteria.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park.things import cafeteria as CA  # noqa: E402
from park import cafeteria_models as M  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design" / "cafeteria_preview.png"
COL = {
    "smooth_quartz": "f4f1e6", "light_blue_concrete": "3ab3da", "cyan_concrete": "157788", "white_concrete": "e9ecec",
    "yellow_concrete": "f0c020", "orange_concrete": "e06100", "red_concrete": "8e2121", "pink_concrete": "d5658f",
    "quartz_pillar": "eae6dd", "glass": "c0e8f0", "birch_fence": "d7cb8d", "lantern": "ffd060",
    "birch_wall_sign": "c9a46a", "azalea_leaves_flowered": "b070a0", "oak_leaves": "3a7a1a",
    "red_wool": "c03030", "white_wool": "f0f0f0", "yellow_wool": "f0d030", "pink_wool": "f0a0c0",
    "light_blue_wool": "60b0e0", "lime_wool": "70c030", "orange_wool": "f08020",
    "oak_stairs": "a8864a", "birch_stairs": "d7cb8d", "acacia_stairs": "c06030",
    "pizza_counter": "ff5a3a", "burger_counter": "ffb030", "sundae_counter": "ff9ad0", "cafe_table": "e04040",
    "ride_sign": "2f7fd0", "fries_counter": "ffd23f", "soda_machine": "3f8fe0", "snack_shack_counter": "ff8fc0", "cotton_candy_cart": "ffb0d8",
    "cupcake_counter": "c890f0", "chocolate_fountain": "5e3218", "lemonade_stand": "ffe14d", "ice_cream_stand": "ffb0d0", "snack_counter": "ff4040",
    "popcorn_cart": "e8463c", "smoothie_counter": "ff9a2a", "donut_counter": "f58fc0", "cherry_stairs": "e8b8b8", "magenta_concrete": "a9309f",
    "purple_concrete": "64209c", "lime_concrete": "5ea818", "purple_wool": "7a2aac", "magenta_wool": "bd44b3", "smooth_sandstone": "d8b070",
    "red_terracotta": "a03c28", "yellow_carpet": "f8c627", "orange_terracotta": "c07038", "brown_terracotta": "4d3323", "stripped_oak_log": "b08a55",
}
S = 9            # half a block's width on the picture


def rgb(h, k=1.0, a=255):
    return tuple(max(0, min(255, int(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)) + (a,)


def draw_thing(t, cut=None):
    w, d = t["size"]
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        bid = spec if isinstance(spec, str) else spec["id"]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = bid.split(":")[1]
    cells = {k: v for k, v in cells.items() if v != "air" and (cut is None or k[1] < cut)}
    lo, hi = min(k[1] for k in cells), max(t["high"], max(k[1] for k in cells))
    span = w + d + 4
    img = Image.new("RGBA", (span * S * 2, (span + (hi - lo) * 2 + 6) * S), (210, 236, 214, 255))
    dr = ImageDraw.Draw(img, "RGBA")
    ox, oy = (d + 2) * S * 2, (hi - lo + 3) * S * 2

    def corner(x, y, z):
        zz = d - z                                    # the front (z 0) nearest
        return ox + (x - zz) * S * 2, oy + (x + zz) * S - (y - lo) * S * 2

    def dot(x, y, z, col, r=4):
        cx, cy = corner(x, y, z)
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgb(col), outline=(30, 30, 30, 255))

    ex, ez = t["enter"]
    dr.polygon([corner(ex, 1, ez), corner(ex + 1, 1, ez), corner(ex + 1, 1, ez + 1), corner(ex, 1, ez + 1)],
               fill=rgb("40c040", 1.0, 200))
    items = [(k, v) for k, v in cells.items()]
    if cut is not None:
        items += [((m["at"][0] - 0.5, 1, m["at"][2] - 0.5), "_staff") for m in t["mobs"]]
    for (x, y, z), bid in sorted(items, key=lambda kv: (kv[0][0] - kv[0][2], kv[0][1])):
        if bid == "_staff":
            xa, xb, za, zb, y0, y1, col = x + 0.3, x + 0.7, z + 0.3, z + 0.7, 1, 2.8, "28308a"
        else:
            col = COL.get(bid, "ff00ff")
            xa, xb, za, zb, y0, y1 = x, x + 1, z, z + 1, y, y + 1
            if "fence" in bid or "lantern" in bid:
                xa, xb, za, zb = x + 0.35, x + 0.65, z + 0.35, z + 0.65
            elif "stairs" in bid:
                y1 = y + 0.5
            elif "sign" in bid:
                y1 = y + 0.9
            elif "table" in bid:
                xa, xb, za, zb, y0 = x + 0.1, x + 0.9, z + 0.1, z + 0.9, y + 0.9
        alpha = 170 if bid == "glass" else 255
        a, b, c, e = corner(xa, y1, zb), corner(xb, y1, zb), corner(xb, y1, za), corner(xa, y1, za)
        dr.polygon([a, b, c, e], fill=rgb(col, 1.0, alpha))
        f0, f1 = corner(xa, y0, za), corner(xb, y0, za)
        dr.polygon([e, c, f1, f0], fill=rgb(col, 0.78, alpha))                       # the front
        g0 = corner(xb, y0, zb)
        dr.polygon([c, b, g0, f1], fill=rgb(col, 0.62, alpha))                       # the right side
    if cut is not None:
        for s in t["seats"]:
            dot(*s["at"], "ff9020")
        for k, (cx, _) in enumerate(t["counters"]):
            for i in range(3):
                dot(cx + 0.5, 1, max(t["front_z"], t["queue_z"] - i), "ffffff", 3)
    return img


def draw_model(boxes, k=4):
    """One of our block models, pixel by pixel: the front, the right side (side_b) and the top of every box."""
    img = Image.new("RGBA", (40 * k, 44 * k), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img, "RGBA")
    ox, oy = 20 * k, 28 * k

    def corner(x, y, z):                              # model pixels: x -8..8, y 0..16, z -8..8 (front -z)
        return ox + (x + z) * k * 0.9, oy + (x - z) * k * 0.45 - y * k

    def quad(pts, col):
        dr.polygon([corner(*q) for q in pts], fill=col)

    for b in sorted(boxes, key=lambda b: (b["origin"][1], -(b["origin"][2]) + b["origin"][0])):
        (x0, y0, z0), (w, h, d) = b["origin"], b["size"]
        paint = b["paint"] if callable(b["paint"]) else (lambda f, x, y, w_, h_, c=b["paint"]: c)
        W, H, D = (max(1, int(-(-v // 1))) for v in (w, h, d))
        for i in range(W):
            for j in range(H):                        # the front (-z): j 0 is the top row
                c = paint("front", i, j, W, H)
                if c[3]:
                    xa, xb = x0 + w * i / W, x0 + w * (i + 1) / W
                    ya, yb = y0 + h - h * j / H, y0 + h - h * (j + 1) / H
                    quad([(xa, ya, z0), (xb, ya, z0), (xb, yb, z0), (xa, yb, z0)], tuple(int(v * 0.85) for v in c[:3]) + (255,))
        for i in range(D):
            for j in range(H):                        # the right side (+x)
                c = paint("side_b", i, j, D, H)
                if c[3]:
                    za, zb = z0 + d * i / D, z0 + d * (i + 1) / D
                    ya, yb = y0 + h - h * j / H, y0 + h - h * (j + 1) / H
                    quad([(x0 + w, ya, za), (x0 + w, ya, zb), (x0 + w, yb, zb), (x0 + w, yb, za)], tuple(int(v * 0.7) for v in c[:3]) + (255,))
        for i in range(W):
            for j in range(D):                        # the top
                c = paint("top", i, j, W, D)
                if c[3]:
                    xa, xb = x0 + w * i / W, x0 + w * (i + 1) / W
                    za, zb = z0 + d - d * j / D, z0 + d - d * (j + 1) / D
                    quad([(xa, y0 + h, za), (xb, y0 + h, za), (xb, y0 + h, zb), (xa, y0 + h, zb)], tuple(c[:3]) + (255,))
    return img


def main():
    rows = []
    keys = [a["key"] for a in CA.ADDONS]
    some = CA.compose(CA.CAFETERIA1, [["hot_dogs", "r"], ["snack_shack", "l"]])
    full = CA.compose(CA.CAFETERIA3, [[k, "rl"[i % 2]] for i, k in enumerate(keys)])
    for t in CA.THINGS + [some, full]:
        rows.append((t, draw_thing(t), draw_thing(t, cut=3)))
    cw = max(max(a.width, b.width) for _, a, b in rows)
    ch = max(max(a.height, b.height) for _, a, b in rows) + 18
    models = [("Pizza Counter", M.pizza_boxes()), ("Burger Counter", M.burger_boxes()), ("Sundae Counter", M.sundae_boxes()),
              ("Fries Counter", M.fries_boxes()), ("Soda Machine", M.soda_boxes()), ("Snack Shack", M.shack_boxes()), ("Cupcakes", M.cupcake_boxes()),
              ("Chocolate Fountain", M.choc_boxes()), ("Cafe Table", M.table_boxes())]
    pics = [draw_model(b) for _, b in models]
    treats = [M.pizza_icon(), M.burger_icon(), M.sundae_icon(), M.fries_icon(), M.soda_icon(), M.chips_icon(), M.cupcake_icon(), M.strawberry_icon()]
    mh = max(p.height for p in pics) + 24
    sheet = Image.new("RGBA", (max(cw * 2, sum(p.width + 20 for p in pics) + 10), ch * len(rows) + mh + 130),
                      (240, 240, 240, 255))
    dr = ImageDraw.Draw(sheet)
    for r, (t, a, b) in enumerate(rows):
        y = r * ch
        for c, p in enumerate((a, b)):
            sheet.alpha_composite(p, (c * cw + (cw - p.width) // 2, y + 16))
        up = f"  up -> {t['up']['key']} ${t['up']['price']}" if "up" in t else ""
        dr.text((6, y + 2), f"{t['name']} ({t['key']}): {t['size'][0]}x{t['size'][1]}, ticket ${t['ticket']}, "
                f"fun {t['fun']}, beauty {t['beauty']}, cap {t['cap']}{up}", fill=(20, 20, 20, 255))
        dr.text((cw + 6, y + 2), "roof off: seats orange, queue white, helpers blue", fill=(20, 20, 20, 255))
        icon = t["_icon"].resize((64, 64), Image.NEAREST)
        sheet.alpha_composite(icon, (8, y + 20))
    y = ch * len(rows)
    x = 6
    for (name, _), p in zip(models, pics):
        dr.text((x, y + 2), name, fill=(20, 20, 20, 255))
        sheet.alpha_composite(p, (x, y + 16))
        x += p.width + 20
    x, y = 6, y + mh
    for name, ic in zip(("Slice of Pizza", "Burger", "Ice Cream Sundae", "Fries", "Soda", "Bag of Chips", "Cupcake", "Choc Strawberry"), treats):
        dr.text((x, y + 2), name, fill=(20, 20, 20, 255))
        sheet.alpha_composite(ic.resize((96, 96), Image.NEAREST), (x, y + 20))
        x += 130
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
