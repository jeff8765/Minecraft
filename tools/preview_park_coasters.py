"""Pictures of the Water Park's coasters (tools/park/things/coasters.py): every block of each plan, the track models
(the very boxes written into the game's model files), the cars waiting at the station, and the path the front car
takes (dots every few ticks: blue slow, red fast). Two views of each: from the front-left and from the back-right,
plus the Loop Coaster seen from straight above (its ring with the gap).

Usage: python tools/preview_park_coasters.py  ->  ParkAddon/design/coasters_preview.png
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import coasters_models as CM  # noqa: E402
from park import slides_models as SM  # noqa: E402
from park.common import hexc, shade  # noqa: E402
from park.things import coasters as C  # noqa: E402
from preview_park_slides import plan_boxes, model_boxes, colour_from, COLOURS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ParkAddon" / "design" / "coasters_preview.png"
COLOURS.update({"orange_concrete": "f07613", "orange_wool": "f07613", "blue_wool": "35399d",
                "light_blue_concrete": "3aafd9", "white_wool": "e9ecec"})


def render(boxes, size, scale, view, dots=(), top_y=20, low_y=-3):
    """boxes (x0, y0, z0, x1, y1, z1, colour) in the thing's own blocks; view 0 from the front-left, 1 from the
    back-right; dots (x, y, z, colour)."""
    w, d = size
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
        a, b = tf(x0, y0, z0), tf(x1, y1, z1)
        x0, x1 = sorted((a[0], b[0]))
        z0, z1 = sorted((a[2], b[2]))
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        faces.append((-cx + y1 - cz, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], c))
        faces.append((-cx + (y0 + y1) / 2 - z0, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], shade(c, -28)))
        faces.append((-x0 + (y0 + y1) / 2 - cz, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], shade(c, -50)))
    for depth, quad, c in sorted(faces, key=lambda f: f[0]):
        dr.polygon([scr(*p) for p in quad], fill=tuple(c[:3]) + (255,))
    for x, y, z, c in dots:
        p = scr(*tf(x, y, z))
        dr.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=c)
    return img


def top_view(boxes, size, scale, dots=()):
    """Straight down from above (x to the right, the front at the bottom); higher boxes drawn last."""
    w, d = size
    img = Image.new("RGBA", (int(w * scale) + 20, int(d * scale) + 20), (200, 232, 244, 255))
    dr = ImageDraw.Draw(img)
    for x0, y0, z0, x1, y1, z1, c in sorted(boxes, key=lambda b: b[4]):
        dr.rectangle([10 + x0 * scale, 10 + (d - z1) * scale, 10 + x1 * scale, 10 + (d - z0) * scale], fill=tuple(c[:3]) + (255,))
    for x, y, z, c in dots:
        dr.ellipse([10 + x * scale - 2, 10 + (d - z) * scale - 2, 10 + x * scale + 2, 10 + (d - z) * scale + 2], fill=c)
    return img


def car_boxes(G, frame, colours):
    """The cars at the station (level, facing along x or z) as boxes."""
    parts, _ = CM.car_parts(G["rows"])
    out = []
    x, y, z, yaw = frame[:4]
    fx, fz = -math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    lx, lz = fz, -fx
    for f0, f1, l0, l1, u0, u1, k in parts:
        xs = [x + fx * f + lx * l for f in (f0, f1) for l in (l0, l1)]
        zs = [z + fz * f + lz * l for f in (f0, f1) for l in (l0, l1)]
        out.append((min(xs), y + u0, min(zs), max(xs), y + u1, max(zs), colours[k + "s"]))
    return out


def speed_colour(v):
    t = min(1.0, v / 12.0)
    return (int(40 + 215 * t), int(80 * (1 - t)), int(230 * (1 - t)), 255)


def main():
    palette = SM.Palette()
    geos = {"spiral_slide": SM.chute_model("geometry.park.x", C.SPIRAL_CHUTE, palette)[0]}
    for key in C.GO:
        spec = C.TRACKS[key]
        vox = CM.track_voxels(C.path(key), spec)
        CM.add_posts(vox, C.path(key), spec)
        geos[key] = CM.voxel_model("geometry.park.x", vox, spec["origin"], palette)[0]
    pal = palette.image()
    rows = []
    for t in C.THINGS:
        key = t["key"]
        boxes = plan_boxes(t)
        origin = C.SPIRAL_CHUTE["origin"] if key == "spiral_slide" else C.TRACKS[key]["origin"]
        for b in model_boxes(geos[key], origin):
            boxes.append(b[:6] + (colour_from(pal, b[6]),))
        dots = []
        if key == "spiral_slide":
            tr = C.spiral_track()
            dots = [tuple(p) + (speed_colour(v),) for p, v in zip(tr["pts"][::4], tr["speeds"][::4])]
        else:
            G = C.GO[key]
            R = C.ride(key)
            for c, fr in enumerate(R["frames"][0]):
                cols = CM.car_colours(*G["colours"][c])
                boxes += car_boxes(G, fr, cols)
            P = C.path(key)
            dots = [CM.frame_at(P, s)["p"] + (speed_colour(v),) for s, v in zip(R["s"][::3], R["speeds"][::3])]
        top = t["high"] + 1
        scale = 34 if t["size"][0] < 20 else 24
        row = [render(boxes, t["size"], scale, v, dots, top_y=top) for v in (0, 1)]
        if key == "loop_coaster":
            row.append(top_view(boxes, t["size"], 44, dots))
        rows.append(row)
    W = max(sum(v.width for v in row) for row in rows)
    H = sum(max(v.height for v in row) for row in rows)
    sheet = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    y = 0
    for row in rows:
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
