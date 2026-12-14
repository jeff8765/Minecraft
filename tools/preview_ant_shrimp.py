"""Pictures of Billy Bob's Normal-Sized Shrimp without starting the game, to check shapes and colours:

    shrimp_icons.png    the eight food pictures, blown up (on grey, the way the inventory shows them)
    shrimp_cook.png     Billy Bob from five sides, and his skin
    shrimp_shack.png    the shack as a block model seen from the front right and from the back left
                        (rough colours, one box per block), with the giant shrimp on the roof
    shrimp_trays.png    every tray with its food, the fryer (boxes in one colour each)

The pictures are made from tools/ants/shrimp.py and shrimp_gen.py, the same tables the game files come from.

Usage: python tools/preview_ant_shrimp.py [out_dir]      (default: preview/ next to tools/)
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ants import bosses_gen, restaurants_gen, shrimp, shrimp_gen  # noqa: E402
from ants.model import hexc, shade  # noqa: E402

KIND = shrimp.KIND
# rough colours for the blocks of the plan (only for these pictures)
COLOURS = {
    "minecraft:birch_planks": "d8c58a", "minecraft:spruce_planks": "7a5a34", "minecraft:stripped_spruce_log": "8a6a3e",
    "minecraft:light_blue_concrete": "3aa0d8", "minecraft:white_concrete": "e8eced", "minecraft:glass": "bfe6f2",
    "minecraft:sandstone": "dccf9a", "minecraft:smooth_stone": "a0a0a0", "minecraft:barrel": "8a6234",
    "minecraft:spruce_slab": "7a5a34", "minecraft:sea_lantern": "c8f0e8", "minecraft:pink_carpet": "f0a0c0",
    "minecraft:cauldron": "505058", "minecraft:spruce_fence": "6a4a2a", "minecraft:web": "f4f4f4",
    "minecraft:spruce_wall_sign": "5a4020", "ants:shrimp_fryer": "b8bcc4", "ants:soda_machine": "7b4fc9",
    "minecraft:ladder": "9a7a4a", "minecraft:bed": "c83030", "minecraft:cyan_carpet": "2a9d9d",
    "minecraft:pink_concrete": "f58ab0", "minecraft:black_concrete": "101014", "minecraft:orange_concrete": "f08020",
    "minecraft:red_concrete": "c02828",
}
SMALL = {"minecraft:spruce_slab": (0, 0.5, 1, 1), "minecraft:pink_carpet": (0, 0, 1, 0.1), "minecraft:cyan_carpet": (0, 0, 1, 0.1),
         "minecraft:spruce_fence": (0.35, 0, 0.65, 1), "minecraft:bed": (0, 0, 1, 0.55), "minecraft:spruce_wall_sign": (0.1, 0.3, 0.9, 0.8),
         "tray": (0.1, 0, 0.9, 0.35)}       # (from, bottom, to, top) for things that are not whole blocks


def cuboid(draw, origin, size, colour, unit, at):
    """One box in a drawing seen from the +x, +z side: its top, its +z face and its +x face."""
    x0, y0, z0 = origin
    w, h, d = size
    ox, oy = at

    def pt(x, y, z):
        return ox + (x - z) * unit, oy + (x + z) * unit * 0.5 - y * unit

    top = [pt(x0, y0 + h, z0), pt(x0 + w, y0 + h, z0), pt(x0 + w, y0 + h, z0 + d), pt(x0, y0 + h, z0 + d)]
    front = [pt(x0, y0 + h, z0 + d), pt(x0 + w, y0 + h, z0 + d), pt(x0 + w, y0, z0 + d), pt(x0, y0, z0 + d)]
    side = [pt(x0 + w, y0 + h, z0), pt(x0 + w, y0 + h, z0 + d), pt(x0 + w, y0, z0 + d), pt(x0 + w, y0, z0)]
    draw.polygon(top, fill=shade(colour, 18), outline=shade(colour, -40))
    draw.polygon(front, fill=colour, outline=shade(colour, -40))
    draw.polygon(side, fill=shade(colour, -22), outline=shade(colour, -50))


def shack(turned=False, unit=14):
    """The whole plan as boxes. turned: seen from the back left instead of the front right."""
    sx, sy, sz = restaurants_gen.plan_size(KIND)
    trays = restaurants_gen.letter_tray(KIND)
    img = Image.new("RGBA", (int((sx + sz) * unit + 80), int((sx + sz) * unit * 0.5 + sy * unit + 80)), (150, 200, 235, 255))
    draw = ImageDraw.Draw(img)
    at = (sz * unit + 40, sy * unit + 30)
    cells = []
    for ly, layer in enumerate(KIND["plan"]):
        for lz, row in enumerate(layer):
            for lx, ch in enumerate(row):
                if ch in ". @":
                    continue
                block = "tray" if ch in trays else restaurants_gen.block_of(KIND, ch)
                x, z = (sx - 1 - lx, sz - 1 - lz) if turned else (lx, lz)
                cells.append((x + z, ly, x, z, block))
    for _, ly, x, z, block in sorted(cells):
        lo, bottom, hi, top = SMALL.get(block, (0, 0, 1, 1))
        colour = hexc(shrimp_gen.TRAY_COLOUR if block == "tray" else COLOURS.get(block, "ff00ff"))
        cuboid(draw, (x + lo, ly + bottom, z + lo), (hi - lo, top - bottom, hi - lo), colour, unit, at)
    return img


def boxes_picture(boxes, unit=9):
    """A block's little boxes (model pixels) in one colour each, on a 16 x 16 floor."""
    img = Image.new("RGBA", (16 * unit * 2 + 20, 16 * unit + 18 * unit + 20), (111, 174, 74, 255))
    draw = ImageDraw.Draw(img)
    at = (16 * unit + 10, 18 * unit + 10)
    order = sorted((b for b in boxes if b.get("bone") != "lid"), key=lambda b: (b["origin"][1], b["origin"][0] + b["origin"][2]))
    for b in order:
        paint = b.get("paint", (200, 200, 200, 255))
        w, h, d = b["size"]
        colour = paint("top", int(w) // 2, int(d) // 2, max(1, int(w)), max(1, int(d))) if callable(paint) else paint
        cuboid(draw, b["origin"], b["size"], colour, unit, at)
    return img


def main(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    # the food pictures
    keys = [m["key"] for m in shrimp.MEALS]
    sheet = Image.new("RGBA", (len(keys) * 168 + 8, 2 * 168 + 8), (139, 139, 139, 255))
    ImageDraw.Draw(sheet).rectangle([0, 172, sheet.width, sheet.height], fill=(255, 255, 255, 255))
    for i, key in enumerate(keys):
        pic = shrimp_gen.ICONS[key]().resize((160, 160), Image.NEAREST)
        sheet.paste(pic, (8 + i * 168, 8), pic)
        sheet.paste(pic, (8 + i * 168, 176), pic)
    sheet.save(out_dir / "shrimp_icons.png")
    files.append(out_dir / "shrimp_icons.png")
    # Billy Bob
    bones, skin = restaurants_gen.cook_model(KIND)
    w, h = 360, 420
    sheet = Image.new("RGBA", (w * 4, h * 2), (255, 255, 255, 255))
    for n, view in enumerate(bosses_gen.VIEWS):
        sheet.paste(bosses_gen.render(bones, skin, view, (w, h), 8.0, ground=0.5 if view == "top" else 0.9), ((n % 4) * w, (n // 4) * h))
    sheet.paste(skin.resize((skin.width * 4, skin.height * 4), Image.NEAREST), (3 * w + 20, h + 20))
    sheet.save(out_dir / "shrimp_cook.png")
    files.append(out_dir / "shrimp_cook.png")
    # the shack
    a, b = shack(False), shack(True)
    Z = 26                              # ...and the giant shrimp as you see it from the front door
    sign = Image.new("RGBA", (9 * Z + 20, a.height), (150, 200, 235, 255))
    for y, row in enumerate(shrimp.SHRIMP_SIGN):
        for x, ch in enumerate(row):
            if ch != ".":
                colour = hexc(COLOURS[restaurants_gen.block_of(KIND, ch)])
                ImageDraw.Draw(sign).rectangle([10 + x * Z, 40 + y * Z, 9 + x * Z + Z, 39 + y * Z + Z], fill=colour, outline=shade(colour, -40))
    sheet = Image.new("RGBA", (a.width + b.width + sign.width, a.height), (150, 200, 235, 255))
    sheet.paste(a, (0, 0))
    sheet.paste(b, (a.width, 0))
    sheet.paste(sign, (a.width + b.width, 0))
    sheet.save(out_dir / "shrimp_shack.png")
    files.append(out_dir / "shrimp_shack.png")
    # the trays and the fryer
    pics = [boxes_picture(restaurants_gen.tray_boxes(t["meal"])) for t in shrimp.TRAYS] + [boxes_picture(shrimp_gen.grill_boxes())]
    cols = 5
    sheet = Image.new("RGBA", (cols * pics[0].width, ((len(pics) + cols - 1) // cols) * pics[0].height), (111, 174, 74, 255))
    for i, pic in enumerate(pics):
        sheet.paste(pic, ((i % cols) * pic.width, (i // cols) * pic.height))
    sheet.save(out_dir / "shrimp_trays.png")
    files.append(out_dir / "shrimp_trays.png")
    return files


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "preview"
    for f in main(out):
        print(f)
