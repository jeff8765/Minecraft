"""Pictures of the snowy hills (tools/park/things/winter_hills.py) -> ParkAddon/design/winter_hills_<part>.png.

Usage: python tools/preview_park_winter_hills.py [tube] [ski] [avalanche] [mobs] [map]      (nothing named: all)
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import coasters_models as CM, thrill_models as M, winter_hills_models as W  # noqa: E402
from park.common import hexc  # noqa: E402
from park.things import winter_hills as H  # noqa: E402
import preview_park_lightspeed  # noqa: E402,F401  (its colours)
from preview_park_slides import COLOURS, THIN  # noqa: E402
from preview_park_thrill import View, person, plan_boxes  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design"
COLOURS.update({"snow": "f3fafb", "packed_ice": "8db4fa", "blue_ice": "74a8fd", "spruce_log": "3a2510", "spruce_leaves": "3d6b3d", "spruce_fence": "735431", "spruce_stairs": "735431", "stone": "7d7d7d",
                "andesite": "88888a", "pink_wool": "ed8dac", "black_concrete": "14161c", "carved_pumpkin": "e08a1e", "lantern": "f2c230", "red_concrete": "c0302c", "glass": "d8eef8"})
THIN["spruce_fence"] = THIN["birch_fence"]


def geo_boxes(geo, img, origin):
    """Every cube of a model without turned bones, back in the thing's own blocks."""
    ox, oy, oz = origin
    out = []
    for b in geo["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            (mx, my, mz), (sx, sy, sz) = c["origin"], c["size"]
            # (to_model mirrors x? no: only z)
            u, v = c["uv"]["up"]["uv"]
            out.append((ox + mx / 16, oy + my / 16, oz - (mz + sz) / 16, ox + (mx + sx) / 16, oy + (my + sy) / 16, oz - mz / 16, img.getpixel((u, v))))
    return out


def bone_solids(bones, at=(0, 0, 0), yaw=0.0, pitch=0.0, colours=None, k=1.0, hide=()):
    a, p = math.radians(yaw), math.radians(pitch)
    out = []
    for cs, col in M.turned([b if b["name"] not in hide else {**b, "boxes": []} for b in bones]):
        q = []
        for x, y, z in cs:
            x, y, z = x * k, y * k, z * k
            y, z = y * math.cos(p) + z * math.sin(p), -y * math.sin(p) + z * math.cos(p)
            q.append((at[0] + x * math.cos(a) - z * math.sin(a), at[1] + y, at[2] + x * math.sin(a) + z * math.cos(a)))
        out.append((q, colours[col + "s"] if colours and isinstance(col, str) else col))
    return out


def shot(name, thing, boxes, solids, views, scale, icon=True, clip=None):
    w, d = thing["size"]
    pics = []
    for turn, tilt in views:
        v = View(turn, tilt, scale, clip or (0, -1, 0, w, thing["high"], d))
        for b in boxes:
            v.box(b)
        for c, col in solids:
            v.solid(c, col)
        pics.append(v.picture().convert("RGBA"))
    side = scale < 16
    sheet = Image.new("RGBA", (max(p.width for p in pics), sum(p.height for p in pics)) if side else (sum(p.width for p in pics), max(p.height for p in pics)), (240, 240, 240, 255))
    x = 0
    for p in pics:
        sheet.paste(p, (0, x) if side else (x, 0))
        x += p.height if side else p.width
    if icon:
        sheet.alpha_composite(thing["_icon"].resize((80, 80), Image.NEAREST), (6, 6))
    sheet.save(OUT / f"winter_hills_{name}.png")
    print("wrote", name, sheet.size)


def cars(frame):
    out = []
    for n, (x, y, z, yaw, pitch, _) in enumerate(frame):
        cols = {**CM.car_colours(*H.AV_GO["colours"][n]), "Gs": hexc("ffd23f")}
        a, p = math.radians(yaw), math.radians(pitch)
        for f0, f1, l0, l1, u0, u1, k in CM.car_parts(1)[0] + H.SLEDGE:
            cs = []
            for f in (f0, f1):
                for lf in (l0, l1):
                    for u in (u0, u1):
                        du = u - CM.HP
                        F, U = f * math.cos(p) - du * math.sin(p), f * math.sin(p) + du * math.cos(p) + CM.HP
                        cs.append((x - math.sin(a) * F + math.cos(a) * lf, y + U, z + math.cos(a) * F + math.sin(a) * lf))
            out.append((cs, cols[k + "s"]))
        out += person(x + .25 * math.cos(a), y + CM.BENCH, z + .25 * math.sin(a), yaw, n)
    return out


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("-")] or ["tube", "ski", "avalanche", "mobs", "map"]
    geos, pal = H.models()
    img = pal.image()
    if "tube" in want:
        t = H.TUBE_HILL
        so = []
        for n, (z, y, pitch) in enumerate((H.tube_tracks()[0][20], H.tube_tracks()[1][34], H.tube_tracks()[2][9])):
            so += bone_solids(W.snow_tube(), (W.TUBE["lanes"][n], y, z), 180, pitch, W.tube_colours(*W.TUBES[n]))
            so += person(W.TUBE["lanes"][n], y + .3, z, 180, n)
        shot("tube", t, plan_boxes(t) + geo_boxes(geos["tube_snow"][0], img, H.TUBE_ORIGIN), so, ((25, 30), (-40, 38)), 26)
    if "ski" in want:
        t = H.SKI_SLALOM
        so = []
        tr = H.lift_path()
        for i in range(W.LIFT["chairs"]):
            x, y, z, yaw = tr[(i * len(tr) // W.LIFT["chairs"] + 20) % len(tr)]
            so += bone_solids(W.ski_chair(), (x, y, z), yaw)
            if i < 4:
                so += person(x, y, z - .42, yaw, i)
        so += bone_solids(W.penguin_row(), (W.SKI["penguin_x"], 1, W.SKI["mid"]), -90)
        for i, x in enumerate((30.2, 21.0, 12.0)):
            z = W.SKI["mid"] if i == 0 else W.GATE_Z[min(range(10), key=lambda k: abs(W.GATE_X[k] - x))]
            so += bone_solids(W.ski_set(), (x, W.ski_height(x), z), 90, -20 if i else 0) + person(x, W.ski_height(x) + .44, z, 90, i + 2)
        shot("ski", t, plan_boxes(t) + geo_boxes(geos["ski_snow"][0], img, H.SKI_ORIGIN) + geo_boxes(geos["lift"][0], img, H.LIFT_ORIGIN), so, ((-25, 32), (-62, 26)), 15.9)
    if "avalanche" in want:
        t = H.AVALANCHE
        R = H.av_rides()
        bx = plan_boxes(t)
        for k in ("track_a", "track_b", "track_c"):
            bx += geo_boxes(geos[k][0], img, H.AV_ORIGIN)
        bx += geo_boxes(geos["signs"][0], img, H.SIGNS_AT)
        yeti = bone_solids(W.yeti(), H.YETI_AT, 180)
        for name, tick, view in (("avalanche_front", R["go"] + 40, (25, 26)), ("avalanche_back", R["marks"]["fly"] + 8, (205, 28)), ("avalanche_top", R["fork"], (120, 40))):
            so = yeti + cars(R["frames"][tick])
            a = R["ava"][tick]
            if a:
                so += bone_solids(W.avalanche(), a[:3], a[3], k=a[4])
            shot(name, t, bx, so, (view,), 24, icon=name.endswith("front"))
    if "mobs" in want:
        ready = [bone_solids(W.yeti(), (0, 0, 0), 200), bone_solids(W.avalanche(), (7, 0, 0), 200), bone_solids(W.penguin_row(), (16, 0, 0), 190),
                 bone_solids(W.snow_tube(), (24, 0, 0), 200, colours=W.tube_colours(*W.TUBES[0])), bone_solids(W.ski_set(), (28, 0, 0), 215), bone_solids(W.ski_chair(), (32, 0, 0), 205),
                 bone_solids(W.snow_coat(), (36, 0, 0), 200) + person(36, 0, 0, 200, 1)]
        v = View(0, 18, 34, (-3, 0, -2, 38, 6, 2))
        for s in ready:
            for c, col in s:
                v.solid(c, col)
        v.picture().save(OUT / "winter_hills_mobs.png")
    if "map" in want:                                        # the train's ways from above, and the mountain cut open
        k = 22
        w, d = H.AV_SIZE
        im = Image.new("RGB", (w * k, d * k), (225, 240, 250))
        dr = ImageDraw.Draw(im)
        for (x, y, z), c in sorted(H.cached("mountain", H._mountain_cells).items(), key=lambda q: q[0][1]):
            g = 120 + y * 6
            dr.rectangle((x * k, (d - 1 - z) * k, x * k + k, (d - z) * k), fill=(g, g, min(255, g + 15)))
        for way, col in (("a", (40, 90, 220)), ("b", (240, 120, 20))):
            for q in H.av_path(way)[::4]:
                x, y, z = q["p"]
                dr.ellipse((x * k - 3, (d - z) * k - 3, x * k + 3, (d - z) * k + 3), fill=(col[0], min(255, int(y * 11)), col[2]))
        im.save(OUT / "winter_hills_map.png")


if __name__ == "__main__":
    main()
