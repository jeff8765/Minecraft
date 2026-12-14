"""Draws the Fishing Shack's plan (tools/ocean/shack.py) as little block pictures, to check how it looks
without starting the game. Usage: python tools/preview_ocean_shack.py out.png [parts...]
(parts: base bunks bunk_bed_1 bunk_bed_2 bunk_bed_3 lighthouse; default all of them)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean import shack  # noqa: E402

COLOURS = {
    "spruce_planks": (122, 90, 54), "spruce_log": (78, 58, 34), "spruce_fence": (110, 82, 50),
    "dark_oak": (66, 44, 24), "glass_pane": (190, 222, 236), "glass": (200, 232, 242), "lantern": (250, 200, 90),
    "bed": (176, 44, 44), "barrel": (138, 96, 54), "sign": (160, 124, 76), "white_concrete": (236, 236, 236),
    "red_concrete": (186, 40, 40), "sea_lantern": (186, 236, 226), "glowstone": (250, 222, 120),
    "lightning_rod": (206, 126, 86), "ladder": (156, 116, 64), "ocean:": (60, 160, 200),
    "chest": (164, 116, 46), "furnace": (110, 110, 110), "crafting_table": (150, 100, 60),
    "dark_oak_planks": (66, 44, 24), "pale_oak": (222, 210, 200), "grass": (96, 160, 64), "dirt": (134, 96, 67),
}


def colour(block):
    bid = block if isinstance(block, str) else block[1]
    for k, c in COLOURS.items():
        if k in bid:
            return c
    return (255, 0, 255)


def voxels(parts):
    vox = {}
    for name in parts:
        for block, x0, y0, z0, x1, y1, z1 in shack.PARTS[name]:
            bid = block if isinstance(block, str) else block[1]
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        if bid == "minecraft:air":
                            vox.pop((x, y, z), None)
                        else:
                            vox[(x, y, z)] = colour(block)
                            if isinstance(block, tuple) and block[0] == "bed":
                                d = {"+x": (1, 0), "-x": (-1, 0), "+z": (0, 1), "-z": (0, -1)}[block[2]]
                                vox[(x + d[0], y, z + d[1])] = colour(block)
        for x, z in shack.STILTS.get(name, []):
            for y in range(-6, 0):
                vox[(x, y, z)] = COLOURS["spruce_log"]
    hw = shack.BRIDGE["half_width"]
    for z in range(-4, 0):                 # the bridge to the beach
        for x in range(-hw, hw + 1):
            vox[(x, 0, z)] = COLOURS["spruce_planks"]
    y_ = shack.YARD                        # the yard on the land (a bit of it)
    for z in range(-4 - 6, -4):
        for x in range(-y_["half"], y_["half"] + 1):
            vox[(x, 0, z)] = COLOURS["grass"]
            vox[(x, -1, z)] = COLOURS["dirt"]
    if "base" in parts:                    # the Boat Port (scripts/boat.js builds it: old boards, a post, the Old Boat)
        from ocean.shack_gen import port_squares
        for i, (x, z) in enumerate(port_squares()):
            vox[(x, 0, z)] = COLOURS["pale_oak"] if i % 4 == 1 else COLOURS["dark_oak_planks"] if i % 3 == 0 else COLOURS["spruce_planks"]
        bx0, bx1, bz0, bz1 = shack.BOAT_ROOM
        for x in range(bx1 - 3, bx1 + 1):  # the Old Boat waiting past the end
            vox[(x, 0, (bz0 + bz1) // 2)] = (120, 84, 50)
    return vox


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def render(vox, turn=0, size=14):
    def rot(p):
        x, y, z = p
        for _ in range(turn):
            x, z = -z, x
        return x, y, z
    pts = {rot(p): c for p, c in vox.items()}
    xs = [p[0] for p in pts]
    zs = [p[2] for p in pts]
    ys = [p[1] for p in pts]
    w = int((max(xs) - min(xs) + max(zs) - min(zs) + 4) * size)
    h = int((max(xs) - min(xs) + max(zs) - min(zs)) * size / 2 + (max(ys) - min(ys) + 6) * size)
    img = Image.new("RGB", (w, h), (150, 200, 235))
    d = ImageDraw.Draw(img)
    ox = (max(zs) - min(zs) + 2) * size
    oy = (max(ys) + 3) * size

    def scr(x, y, z):
        return (ox + (x - min(xs) - (z - min(zs))) * size, oy + ((x - min(xs)) + (z - min(zs))) * size / 2 - y * size)

    # the sea
    sea = [scr(min(xs) - 3, -0.05, min(zs) - 3), scr(max(xs) + 4, -0.05, min(zs) - 3),
           scr(max(xs) + 4, -0.05, max(zs) + 4), scr(min(xs) - 3, -0.05, max(zs) + 4)]
    d.polygon(sea, fill=(48, 110, 170))
    for (x, y, z), c in sorted(pts.items(), key=lambda kv: (kv[0][0] + kv[0][2], kv[0][1])):
        if y < 0:
            c = shade(c, 0.55)
        top = [scr(x, y + 1, z), scr(x + 1, y + 1, z), scr(x + 1, y + 1, z + 1), scr(x, y + 1, z + 1)]
        right = [scr(x + 1, y + 1, z), scr(x + 1, y + 1, z + 1), scr(x + 1, y, z + 1), scr(x + 1, y, z)]
        left = [scr(x, y + 1, z + 1), scr(x + 1, y + 1, z + 1), scr(x + 1, y, z + 1), scr(x, y, z + 1)]
        if (x, y + 1, z) not in pts:
            d.polygon(top, fill=c, outline=shade(c, 0.8))
        if (x + 1, y, z) not in pts:
            d.polygon(right, fill=shade(c, 0.78), outline=shade(c, 0.6))
        if (x, y, z + 1) not in pts:
            d.polygon(left, fill=shade(c, 0.62), outline=shade(c, 0.5))
    return img


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "shack_preview.png")
    parts = sys.argv[2:] or list(shack.PARTS)
    vox = voxels(parts)
    views = [render(vox, t) for t in (0, 2)]
    sheet = Image.new("RGB", (sum(v.width for v in views), max(v.height for v in views)), (150, 200, 235))
    x = 0
    for v in views:
        sheet.paste(v, (x, 0))
        x += v.width
    sheet.save(out)
    print("saved", out)
