"""Pictures of the Water Park's kids' rides (tools/park/things/kids.py): every block of each plan, the mobs' models at
their places (the seahorses, the whales, the chutes - the very cubes written into the game's model files), the jelly
pads, the paths a slide rider takes (dots, one every few ticks) and, on the trampoline, where a kid's hops reach.
Two views of each thing (from its front-left and from its back-right), and the five kit pictures along the top.

Usage: python tools/preview_park_kids.py  ->  ParkAddon/design/kids_preview.png
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_park_slides as PS  # noqa: E402  (its block drawing: plan_boxes, model_boxes, render)
from ocean import rides_models as RM  # noqa: E402
from park import slides_models as M  # noqa: E402
from park.things import kids as K  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ParkAddon" / "design" / "kids_preview.png"

PS.COLOURS.update({
    "pink_concrete": "d5658f", "lime_concrete": "5ea918", "jelly_pad": "ff7ad1", "carousel_pole": "e8463c",
    "gold_block": "f2c230", "white_carpet": "e9ecec", "light_blue_carpet": "3aafd9", "blue_carpet": "35399d",
    "yellow_carpet": "f8c527", "pink_carpet": "f38baa", "purple_carpet": "792aac", "lime_carpet": "70b919",
    "orange_carpet": "f07613", "red_carpet": "a12722", "smooth_quartz": "f4f1e6",
})
CARPETS = {n for n in PS.COLOURS if n.endswith("_carpet")}


def plan_boxes(t):
    """The plan's boxes, with carpets and jelly pads as thin as they are in the game."""
    out = []
    for x0, y0, z0, x1, y1, z1, c in PS.plan_boxes(t):
        out.append((x0, y0, z0, x1, y1, z1, c))
    cells = K._cells(t)
    fixed = []
    for b in out:
        x, y, z = math.floor(b[0]), math.floor(b[1]), math.floor(b[2])
        name = cells.get((x, y, z), "").split(":")[-1]
        if name in CARPETS:
            b = (b[0], b[1], b[2], b[3], b[1] + 1 / 16, b[5], b[6])
        elif name == "jelly_pad":
            b = (b[0], b[1], b[2], b[3], b[1] + RM.PAD_HIGH / 16, b[5], b[6])
        fixed.append(b)
    return fixed


def mob_boxes(model, at, yaw):
    """A mob model (rides_models: bones of painted cubes, front toward -z) standing at `at` (the thing's own point),
    looking `yaw` (the thing's own: 0 = toward its back) -> boxes in the thing's blocks (corners turned, then wrapped)."""
    fx, fz = -math.sin(math.radians(yaw)), math.cos(math.radians(yaw))       # forward
    rx, rz = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))        # the model's +x
    out = []
    for bone in model["bones"]:
        for c in bone["cubes"]:
            (mx, my, mz), (sx, sy, sz) = c["origin"], c["size"]
            xs, zs = [], []
            for px in (mx, mx + sx):
                for pz in (mz, mz + sz):
                    xs.append(at[0] + px / 16 * rx - pz / 16 * fx)
                    zs.append(at[2] + px / 16 * rz - pz / 16 * fz)
            w, h = max(1, int(sx)), max(1, int(sz))
            col = c["paint"]("top", w // 2, h // 2, w, h) if callable(c["paint"]) else c["paint"]
            out.append((min(xs), at[1] + my / 16, min(zs), max(xs), at[1] + (my + sy) / 16, max(zs), col))
    return out


def chute_boxes(key):
    palette = M.Palette()
    chute = K.CHUTES[key]
    if key == "kiddie_slide":
        geo, n = K.kiddie_geometry(palette)
    else:
        geo, n = M.chute_model("geometry.park.x", chute, palette)
    img = palette.image()
    return [b[:6] + (PS.colour_from(img, b[6]),) for b in PS.model_boxes(geo, chute["origin"])]


def scene(t):
    key = t["key"]
    boxes = plan_boxes(t)
    dots = []
    if key == "rocking_whales":
        for x, y, z, yaw in K.WHALES["whales"]:
            boxes += mob_boxes(RM.whale(), (x, y, z), yaw)
    elif key == "carousel":
        cx, cz = K.CAROUSEL["centre"]
        for i, colours in enumerate(RM.SEAHORSE_COLOURS):
            a = math.radians(i * 90)
            bob = math.sin(math.radians(i * 90)) * K.K["BOB"]
            at = (cx + K.CAROUSEL["radius"] * math.cos(a), K.CAROUSEL["base"] + bob, cz + K.CAROUSEL["radius"] * math.sin(a))
            yaw = math.degrees(math.atan2(math.sin(a), math.cos(a)))            # (lyaw(-sin a, cos a))
            boxes += mob_boxes(RM.seahorse(colours), at, yaw)
    elif key in K.CHUTES:
        boxes += chute_boxes(key)
        for lane in K.tracks()[key]:
            dots += [tuple(p) for p in lane["pts"][::3]]
    elif key == "trampoline":
        top = K.TRAMP["top"]
        for x, z in K.TRAMP["pads"][::4]:
            dots += [(x + 0.5, top + K.K["HOP_HIGH"] * 4 * f * (1 - f), z + 0.5) for f in (0.1, 0.3, 0.5, 0.7, 0.9)]
    return boxes, dots


def main():
    views = []
    icons = Image.new("RGBA", (len(K.THINGS) * 80 + 20, 84), (255, 255, 255, 255))
    for i, t in enumerate(K.THINGS):
        icons.paste(t["_icon"].resize((64, 64), Image.NEAREST), (20 + i * 80, 10), t["_icon"].resize((64, 64), Image.NEAREST))
    for t in K.THINGS:
        boxes, dots = scene(t)
        row = []
        for v in (0, 1):
            img = PS.render(boxes, t["size"], 30, v, dots)
            # (cut away the empty sky above and around it)
            bg = Image.new("RGBA", img.size, img.getpixel((0, 0)))
            box = ImageChops.difference(img.convert("RGB"), bg.convert("RGB")).getbbox()
            if box:
                img = img.crop((max(0, box[0] - 12), max(0, box[1] - 12), min(img.width, box[2] + 12), min(img.height, box[3] + 12)))
            row.append(img)
        views.append(row)
    W = max(icons.width, max(sum(v.width for v in row) for row in views))
    H = icons.height + sum(max(v.height for v in row) for row in views)
    sheet = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    sheet.paste(icons, (0, 0))
    y = icons.height
    for row in views:
        x = 0
        for v in row:
            sheet.paste(v, (x, y))
            x += v.width
        y += max(v.height for v in row)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
