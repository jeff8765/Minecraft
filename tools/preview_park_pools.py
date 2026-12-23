"""A picture of every plan in the pools module (tools/park/things/pools.py), drawn as little blocks seen from the
front-right and above, so the shapes can be checked by eye: ParkAddon/design/pools_preview.png.
Colours are rough block colours; our own blocks are drawn in a bright colour of their own. Mobs are not drawn.

Usage: python tools/preview_park_pools.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park.things import pools as PO  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design" / "pools_preview.png"
COL = {
    "smooth_quartz": "f4f1e6", "light_blue_concrete": "3ab3da", "blue_concrete": "35399d", "water": "3f76e4",
    "sand": "dbd3a0", "sea_lantern": "c8eee0", "quartz_pillar": "eae6dd", "cyan_concrete": "157788",
    "birch_fence": "d7cb8d", "smooth_quartz_slab": "f4f1e6", "ladder": "9a7a4a", "spruce_planks": "6b4f2f",
    "spruce_fence": "6b4f2f", "white_concrete": "e9ecec", "pink_concrete": "d5658f", "red_concrete": "8e2121",
    "barrel": "8a6a40", "smooth_sandstone": "d8cb9b", "azalea_leaves": "5a8a2a", "azalea_leaves_flowered": "b070a0",
    "oak_leaves": "3a7a1a", "lantern": "ffd060", "birch_wall_sign": "c9a46a", "red_wool": "c03030",
    "white_wool": "f0f0f0", "yellow_wool": "f0d030", "pink_wool": "f0a0c0", "blue_wool": "3040a0",
    "lime_wool": "70c030", "orange_wool": "f08020", "birch_slab": "d7cb8d", "birch_stairs": "d7cb8d",
    "spruce_stairs": "6b4f2f", "quartz_stairs": "f4f1e6", "red_concrete_powder": "a02020", "yellow_concrete": "f0c020",
    "smooth_stone": "a0a0a0", "ice_cream_stand": "ff7fbf", "giant_cone": "ffb050", "snack_counter": "ff4040",
    "ride_sign": "2f7fd0", "sprinkler": "9aa4ab",
}
S = 9            # half a block's width on the picture


def rgb(h, k=1.0, a=255):
    return tuple(max(0, min(255, int(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)) + (a,)


def draw_thing(t):
    w, d = t["size"]
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        bid = spec if isinstance(spec, str) else spec["id"]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = bid.split(":")[1]
    cells = {k: v for k, v in cells.items() if v != "air"}
    lo = min(k[1] for k in cells)
    hi = max(k[1] for k in cells)
    span = w + d + 4
    img = Image.new("RGBA", (span * S * 2, (span + (hi - lo) * 2 + 6) * S), (210, 236, 214, 255))
    dr = ImageDraw.Draw(img, "RGBA")
    ox, oy = (d + 2) * S * 2, (hi - lo + 3) * S * 2

    def corner(x, y, z):
        zz = d - z                                    # the front (z 0) nearest
        return ox + (x - zz) * S * 2, oy + (x + zz) * S - (y - lo) * S * 2

    # the blocks back to front, bottom to top
    for (x, y, z), bid in sorted(cells.items(), key=lambda kv: (kv[0][0] - kv[0][2], kv[0][1])):
        col = COL.get(bid, "ff00ff")
        alpha = 150 if bid == "water" else 255
        xa, xb, za, zb, y0, y1 = x, x + 1, z, z + 1, y, y + 1
        if "fence" in bid or "lantern" in bid or "sprinkler" in bid:
            xa, xb, za, zb = x + 0.35, x + 0.65, z + 0.35, z + 0.65
        elif "slab" in bid or "stairs" in bid:
            y1 = y + 0.5
        elif "ladder" in bid or "sign" in bid:
            y1 = y + 0.9
        a, b, c, e = corner(xa, y1, zb), corner(xb, y1, zb), corner(xb, y1, za), corner(xa, y1, za)
        dr.polygon([a, b, c, e], fill=rgb(col, 1.0, alpha))
        if bid == "water":
            continue
        f0, f1 = corner(xa, y0, za), corner(xb, y0, za)
        dr.polygon([e, c, f1, f0], fill=rgb(col, 0.78, alpha))                       # the front
        g0 = corner(xb, y0, zb)
        dr.polygon([c, b, g0, f1], fill=rgb(col, 0.62, alpha))                       # the right side
    return img


def main():
    pics = [(t["name"], draw_thing(t)) for t in PO.THINGS]
    cols = 4
    cw = max(p.width for _, p in pics)
    ch = max(p.height for _, p in pics) + 16
    sheet = Image.new("RGBA", (cw * cols, ch * ((len(pics) + cols - 1) // cols)), (240, 240, 240, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (name, p) in enumerate(pics):
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.alpha_composite(p, (x + (cw - p.width) // 2, y + 14))
        dr.text((x + 6, y + 2), name, fill=(20, 20, 20, 255))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
