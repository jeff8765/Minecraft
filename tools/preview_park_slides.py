"""Pictures of the Water Park's slides and Lazy River (tools/park/things/slides.py): every block of each plan, the
chutes' models (the very cubes written into the game's model files), the rubber rings at their places on the river,
and the paths riders take (dots, one every few ticks). Two views of each thing: from its front-left and its back-right.

Usage: python tools/preview_park_slides.py  ->  ParkAddon/design/slides_preview.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import slides_models as M  # noqa: E402
from park.common import hexc, shade  # noqa: E402
from park.things import slides as S  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ParkAddon" / "design" / "slides_preview.png"

COLOURS = {
    "smooth_quartz": "f4f1e6", "white_concrete": "e9ecec", "light_blue_concrete": "3aafd9", "cyan_concrete": "158991",
    "yellow_concrete": "f1af15", "cyan_terracotta": "575b5b", "water": "3f76e4", "sand": "dbd3a0",
    "grass_block": "7cbd6b", "jungle_log": "6b5530", "jungle_leaves": "3f9a2a", "birch_planks": "d7c185",
    "birch_fence": "d7c185", "red_wool": "a12722", "white_wool": "e9ecec", "magenta_wool": "bd44b3", "ladder": "a07c4a",
    "lantern": "f2c230", "ride_sign": "2f7fd0", "sprinkler": "9aa4ab",
}
THIN = {"birch_fence": (0.375, 0.625, 0.375, 0.625), "ladder": None, "lantern": (0.3, 0.7, 0.3, 0.7),
        "ride_sign": (0.15, 0.85, 0.4, 0.6), "sprinkler": (0.35, 0.65, 0.35, 0.65)}


def plan_boxes(t):
    """The plan as boxes (x0, y0, z0, x1, y1, z1, colour) in the thing's own blocks: later boxes win per block."""
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        bid = spec if isinstance(spec, str) else spec["id"]
        name = bid.split(":")[1]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = (name, spec)
    out = []
    for (x, y, z), (name, spec) in cells.items():
        if name == "air":
            continue
        c = hexc(COLOURS.get(name, "b0b0b0"))
        if name == "ladder":
            d = spec["dir"]
            # a thin plate on the wall it hangs on (it faces `d`, so it sits on the opposite side of its square)
            lo, hi = {"-z": (0.8, 1.0), "+z": (0.0, 0.2)}.get(d, (0.0, 1.0)), None
            out.append((x, y, z + lo[0], x + 1, y + 1, z + lo[1], c))
            continue
        if name in THIN and THIN[name]:
            a, b, e, f = THIN[name]
            out.append((x + a, y, z + e, x + b, y + (0.6 if name != "birch_fence" else 1), z + f, c))
            continue
        top = 0.88 if name == "water" else 1.0
        out.append((x, y, z, x + 1, y + top, z + 1, c))
    return out


def model_boxes(geo, origin, at=None, yaw=0.0):
    """A mob model's cubes back in the thing's own blocks (the mob at `origin` looking toward the back, see
    slides_models); for a ring, `at`/`yaw` place it."""
    pal = {}
    out = []
    ox, oy, oz = at or origin
    for c in geo["minecraft:geometry"][0]["bones"][0].get("cubes", []):
        (mx, my, mz), (sx, sy, sz) = c["origin"], c["size"]
        x0, x1 = ox + mx / 16, ox + (mx + sx) / 16
        z1, z0 = oz - mz / 16, oz - (mz + sz) / 16
        out.append((x0, oy + my / 16, z0, x1, oy + (my + sy) / 16, z1, c["uv"]))
    return out


def colour_from(img, uv):
    u, v = uv["up"]["uv"]
    return img.getpixel((u, v))


def render(boxes, size, scale, view, dots=()):
    """boxes in the thing's own blocks; view 0 = from the front-left, 1 = from the back-right (turned half round)."""
    w, d = size
    top_y, low_y = 13, -3
    X0 = 20 + d * scale * 0.87
    Y0 = 20 + top_y * scale + (w + d) * 0.5 * scale
    img = Image.new("RGBA", (int((w + d) * 0.87 * scale + 40), int(Y0 - low_y * scale + 20)), (200, 232, 244, 255))
    dr = ImageDraw.Draw(img)

    def tf(x, y, z):
        return (x, y, z) if view == 0 else (w - x, y, d - z)

    def scr(x, y, z):
        return (X0 + (x - z) * 0.87 * scale, Y0 - y * scale - (x + z) * 0.5 * scale)

    faces = []
    for x0, y0, z0, x1, y1, z1, c in boxes:
        a = tf(x0, y0, z0)
        b = tf(x1, y1, z1)
        x0, x1 = sorted((a[0], b[0]))
        z0, z1 = sorted((a[2], b[2]))
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        faces.append((-cx + y1 - cz, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], c))           # top
        faces.append((-cx + (y0 + y1) / 2 - z0, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], shade(c, -28)))   # front
        faces.append((-x0 + (y0 + y1) / 2 - cz, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], shade(c, -50)))   # left
    for depth, quad, c in sorted(faces, key=lambda f: f[0]):
        dr.polygon([scr(*p) for p in quad], fill=tuple(c[:3]) + (255,))
    for x, y, z in dots:
        p = scr(*tf(x, y, z))
        dr.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=(20, 20, 30, 255))
    return img


def main():
    palette = M.Palette()
    pal_img = None
    tr = S.tracks()
    views = []
    for t in S.THINGS:
        boxes = plan_boxes(t)
        dots = []
        if t["key"] in S.CHUTES:
            chute = S.CHUTES[t["key"]]
            geo, n = M.chute_model("geometry.park.x", chute, palette)
            pal_img = palette.image()
            for b in model_boxes(geo, chute["origin"]):
                boxes.append(b[:6] + (colour_from(pal_img, b[6]),))
            dots = [tuple(p) for p in tr[t["key"]]["pts"][::3]]
        else:
            tp = M.Palette()
            geo, n = M.tube_model("geometry.park.tube", tp)
            track = S.river_track()
            for i in range(S.RIVER_GO["tubes"]):
                x, z, yaw = track[i * len(track) // S.RIVER_GO["tubes"]]
                cols = M.tube_colours(*S.TUBE_COLOURS[i])
                img = tp.image(lambda k: cols[k])
                for b in model_boxes(geo, None, at=(x, S.WATER_TOP, z)):
                    boxes.append(b[:6] + (colour_from(img, b[6]),))
            dots = [(x, S.WATER_TOP + 0.3, z) for x, z, _ in track[::15]]
        row = [render(boxes, t["size"], 34, v, dots) for v in (0, 1)]
        views.append(row)
    W = max(sum(v.width for v in row) for row in views)
    H = sum(max(v.height for v in row) for row in views)
    sheet = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    y = 0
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
