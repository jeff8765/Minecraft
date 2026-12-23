"""Pictures of the Water Park's big moving rides (tools/park/things/thrill.py): every block of each plan and the very
boxes of the models, turned the way the game turns their bones, with little box people in the seats.

Usage: python tools/preview_park_thrill.py [ride ...] [--out folder]
  ->  ParkAddon/design/thrill_preview.png (all of them on one sheet), and with --out one picture for each view
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import coasters_models as CM  # noqa: E402
from park import slides_models as SM  # noqa: E402
from park import thrill_models as M  # noqa: E402
from park.common import hexc, shade  # noqa: E402
from park.things import coasters as CO  # noqa: E402
from park.things import thrill as T  # noqa: E402
from preview_park_slides import COLOURS, plan_boxes  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ParkAddon" / "design" / "thrill_preview.png"
COLOURS.update({"orange_concrete": "e06101", "yellow_concrete": "f1af15", "lime_concrete": "5ea818", "red_concrete": "8e2020",
                "light_blue_concrete": "2389c6", "purple_concrete": "64209c", "pink_concrete": "d5658e", "cyan_concrete": "157788",
                "sea_lantern": "cfe8e0", "shroomlight": "f19649", "blackstone": "2a252c", "brown_terracotta": "4d3323",
                "gray_terracotta": "392a24", "packed_mud": "8e6a4f", "moss_block": "596d2d", "smooth_sandstone": "e0d6aa",
                "spruce_planks": "72542f", "spruce_slab": "72542f", "dark_oak_planks": "422b14", "light_blue_wool": "3aafd9",
                "blue_wool": "35399d", "lime_wool": "70b919", "yellow_wool": "f8c627"})
SKIN, SHIRT = hexc("f1c6a0"), [hexc(c) for c in ("e8463c", "3f8fe0", "3fae4a", "ffd23f", "b07ae8", "ff8a2a")]


class View:
    """A flat picture (no far-away-is-smaller) from a side (turn: degrees round; tilt: degrees down), with a z-buffer."""

    def __init__(self, turn, tilt, scale, box):
        a, b = math.radians(turn), math.radians(tilt)
        self.right = np.array([math.cos(a), 0, math.sin(a)])
        fwd = np.array([-math.sin(a) * math.cos(b), -math.sin(b), math.cos(a) * math.cos(b)])
        self.fwd, self.up, self.k = fwd, np.cross(fwd, self.right) * -1, scale
        if self.up[1] < 0:
            self.up = -self.up
        c = np.array([[x, y, z] for x in (box[0], box[3]) for y in (box[1], box[4]) for z in (box[2], box[5])], float)
        u, v = c @ self.right, c @ self.up
        self.u0, self.v1 = u.min() - .5, v.max() + .5
        self.w, self.h = int((u.max() - u.min() + 1) * scale), int((v.max() - v.min() + 1) * scale)
        self.img = np.zeros((self.h, self.w, 3), np.uint8)
        self.img[:] = (190, 226, 244)
        self.z = np.full((self.h, self.w), 1e9)
        self.sun = np.array([-.45, .8, -.55]) / np.linalg.norm([-.45, .8, -.55])

    def quad(self, p, colour):
        n = np.cross(p[1] - p[0], p[3] - p[0])
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            return
        n = n / ln
        if n @ self.fwd > 0:
            n = -n
        light = .72 + .3 * max(-.4, float(n @ self.sun))
        col = np.clip(np.array(colour[:3]) * light, 0, 255).astype(np.uint8)
        x, y, d = (p @ self.right - self.u0) * self.k, (self.v1 - p @ self.up) * self.k, p @ self.fwd
        for t in ((0, 1, 2), (0, 2, 3)):
            ax, bx, cx = x[list(t)]
            ay, by, cy = y[list(t)]
            area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(area) < 1e-9:
                continue
            x0, x1 = max(0, math.floor(min(ax, bx, cx))), min(self.w - 1, math.ceil(max(ax, bx, cx)))
            y0, y1 = max(0, math.floor(min(ay, by, cy))), min(self.h - 1, math.ceil(max(ay, by, cy)))
            if x0 > x1 or y0 > y1:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            wb = ((X - ax) * (cy - ay) - (cx - ax) * (Y - ay)) / area
            wc = ((bx - ax) * (Y - ay) - (X - ax) * (by - ay)) / area
            inside = (wb >= -1e-6) & (wc >= -1e-6) & (wb + wc <= 1 + 1e-6)
            D = d[t[0]] + wb * (d[t[1]] - d[t[0]]) + wc * (d[t[2]] - d[t[0]])
            Z = self.z[y0:y1 + 1, x0:x1 + 1]
            hit = inside & (D < Z - 1e-6)
            Z[hit] = D[hit]
            self.img[y0:y1 + 1, x0:x1 + 1][hit] = col

    def solid(self, corners, colour):
        """Eight corners in x, y, z order (the last changes fastest)."""
        c = np.array(corners, float)
        for f in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
            self.quad(c[list(f)], colour)

    def box(self, b):
        self.solid([(x, y, z) for x in (b[0], b[3]) for y in (b[1], b[4]) for z in (b[2], b[5])], b[6])

    def picture(self):
        return Image.fromarray(self.img)


def person(x, y, z, yaw, i):
    """A sitting box person, its seat at (x, y, z)."""
    a = math.radians(yaw)
    fx, fz = -math.sin(a), math.cos(a)
    out = []

    def part(f0, f1, w, y0, y1, c):
        out.append(([(x + fx * f + fz * l, y + h, z + fz * f - fx * l) for f in (f0, f1) for h in (y0, y1) for l in (-w, w)], c))
    part(-.12, .12, .22, 0, .65, SHIRT[i % 6])
    part(-.2, .2, .2, .65, 1.05, SKIN)
    part(.1, .55, .2, 0, .18, shade(SHIRT[(i + 2) % 6], -40))
    part(-.22, .1, .21, .95, 1.12, hexc("5a3a20"))
    return out


def scene(key, tick):
    """-> (boxes, solids [(8 corners, colour)]) of a ride on a tick."""
    t = T.THING[key]
    boxes, solids = plan_boxes(t), []
    if key in T.GO:
        rows, _ = T.motion(key)
        row = rows[min(tick, len(rows) - 1)]
        bones = {"pirate_ship": M.ship_model, "drop_tower": M.ring_model, "octopus_ride": M.octo_model}[key]()
        ox, oy, oz = T.ORIGIN.get(key, (0, 0, 0))
        mx, my, mz = T.mob_at(key, row)
        moves = {}
        if key == "pirate_ship":
            moves["swing"] = (0, -row[0])
        if key == "octopus_ride":
            moves["spin"] = (row[0], 0)
            for a in range(8):
                e = M.octo_lift(row, a)
                moves[f"lift{a}"], moves[f"tub{a}"] = (0, -e), (0, e)
        solids += [([(x + mx - ox, y + my - oy, z + mz - oz) for x, y, z in c], col) for c, col in M.turned(bones, moves)]
        if key == "pirate_ship":
            px, _, pz = M.SHIP["pivot"]
            solids += [([(x + px, y + 1, z + pz) for x, y, z in c], col) for c, col in M.turned(M.frame_model())]
        for i in range(0, len(T.SEATS[key])):
            if i % 5 != 4:
                solids += person(*M.seat_at(key, row, i), i)
    elif key == "bumper_boats":
        bones = M.boat_model()
        for i, (x, z, yaw) in enumerate(((3, 6, 20), (6.2, 9, 100), (8.4, 6.4, -50), (10.4, 10.6, 200), (13, 7, 160), (14.3, 11, 70), (4.5, 11.4, -120))):
            a, b = T.M.BOAT_COLOURS[i]
            cols = {"A": hexc(a), "B": hexc(b), "S": hexc("3a4a66"), "D": hexc("5a636e"), "W": hexc("2a2f38"), "Y": hexc("fff2a8")}
            r = math.radians(yaw)
            # (the model's middle looks at the thing's back, own +z)
            solids += [([(x + cx * math.cos(r) - cz * math.sin(r), T.WATER_TOP + cy, z + cx * math.sin(r) + cz * math.cos(r)) for cx, cy, cz in c], cols[k])
                       for c, k in M.turned(bones)]
            if i % 3 != 2:
                solids += person(x + .2 * math.sin(r), T.WATER_TOP + M.BOAT_BENCH, z - .2 * math.cos(r), yaw, i)
    elif key == "volcano_slide":
        vox = CM.track_voxels(T.volcano_path(), T.VOLCANO_TRACK)
        boxes += [(*(q / 8 for q in b[:6]), b[6]) for b in M.boxes_of({k: c for k, (_, c) in vox.items()})]
        pts = T.volcano_track()["pts"]
        for i, k in enumerate((40, 130, 230)):
            (x, y, z), q = pts[k], pts[k + 1]
            solids += person(x, y + .05, z, CM.yaw_deg(q[0] - x, q[2] - z), i)
    else:
        vox = CM.track_voxels(T.sky_path(), T.SKY_TRACK)
        M.add_posts(vox, T.sky_path(), T.SKY_TRACK)
        boxes += [(*(q / 8 for q in b[:6]), b[6]) for b in M.boxes_of({k: c for k, (_, c) in vox.items()})]
        parts, _ = CM.car_parts(1)
        for n, (x, y, z, yaw, pitch, roll) in enumerate(T.sky_ride()["frames"][tick]):
            cols = CM.car_colours(*CO.TALL_GO["colours"][n % 3])
            a, p = math.radians(yaw), math.radians(pitch)
            for f0, f1, l0, l1, u0, u1, k in parts:
                cs = []
                for f in (f0, f1):
                    for l in (l0, l1):
                        for u in (u0, u1):
                            du = u - CM.HP
                            F, U = f * math.cos(p) - du * math.sin(p), f * math.sin(p) + du * math.cos(p) + CM.HP
                            cs.append((x - math.sin(a) * F + math.cos(a) * l, y + U, z + math.cos(a) * F + math.sin(a) * l))
                solids.append((cs, cols[k + "s"]))
    return boxes, solids


# ride: [(tick, turn, tilt, scale)]
VIEWS = {
    "pirate_ship": [(0, 25, 18, 26), (205, 0, 8, 26)],
    "bumper_boats": [(0, 25, 35, 26)],
    "drop_tower": [(0, 25, 22, 22), (128, 25, 12, 22)],
    "volcano_slide": [(0, 25, 28, 24), (0, 200, 28, 24)],
    "octopus_ride": [(0, 20, 22, 26), (250, 20, 22, 26)],
    "sky_coaster": [(262, 25, 24, 18), (400, 205, 24, 18)],
}


def main():
    args = sys.argv[1:]
    folder = None
    if "--out" in args:
        i = args.index("--out")
        folder = Path(args[i + 1])
        folder.mkdir(parents=True, exist_ok=True)
        del args[i:i + 2]
    pics = []
    for key in args or VIEWS:
        w, d = T.THING[key]["size"]
        for n, (tick, turn, tilt, scale) in enumerate(VIEWS[key]):
            boxes, solids = scene(key, tick)
            v = View(turn, tilt, scale, (0, -1, 0, w, T.THING[key]["high"], d))
            for b in boxes:
                v.box(b)
            for c, col in solids:
                v.solid(c, col)
            p = v.picture()
            ImageDraw.Draw(p).text((6, 4), f"{T.THING[key]['name']}  (tick {tick})", fill=(20, 20, 40))
            if folder:
                p.save(folder / f"{key}_{n}.png")
            pics.append(p)
    icons = Image.new("RGB", (6 * 100, 100), (139, 139, 139))
    for i, im in enumerate(T.ICONS.values()):
        big = im.resize((96, 96), Image.NEAREST)
        icons.paste(big, (i * 100 + 2, 2), big)
    if folder:
        icons.save(folder / "icons.png")
    if args:
        return
    pics.append(icons)
    # rows of pictures, no wider than 1500
    rows, row = [], []
    for p in pics:
        if row and sum(q.width for q in row) + p.width > 1500:
            rows.append(row)
            row = []
        row.append(p)
    rows.append(row)
    sheet = Image.new("RGB", (max(sum(p.width for p in r) for r in rows), sum(max(p.height for p in r) for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        x = 0
        for p in r:
            sheet.paste(p, (x, y))
            x += p.width
        y += max(p.height for p in r)
    sheet.save(OUT)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
