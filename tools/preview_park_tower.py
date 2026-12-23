"""A picture of the Giant Slide Tower (tools/park/things/tower.py): its blocks, its four chutes and riders on them.

Usage: python tools/preview_park_tower.py  ->  ParkAddon/design/tower_preview.png
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import coasters_models as CM  # noqa: E402
from park import thrill_models as TM  # noqa: E402
from park.things import tower as T  # noqa: E402
from preview_park_slides import COLOURS, plan_boxes  # noqa: E402
from preview_park_thrill import View, person  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design" / "tower_preview.png"
COLOURS.update({"light_gray_concrete": "7d7d73", "blue_concrete": "2c2e8f", "red_concrete": "a02a22", "black_concrete": "101114",
                "gold_block": "f8d33c", "white_concrete": "cfd5d6"})


def main():
    boxes, solids = plan_boxes(T.GIANT_SLIDES), []
    for k in T.LANES:
        vox = CM.track_voxels(T.path(k), T.spec(k))
        if T.LANES[k]["posts"]:
            TM.add_posts(vox, T.path(k), T.spec(k))
        boxes += [(*(q / 8 for q in b[:6]), b[6]) for b in TM.boxes_of({v: c for v, (_, c) in vox.items()})]
        pts = T.track(k)["pts"]
        for n, i in enumerate(range(25, len(pts) - 20, 75)):
            (x, y, z), q = pts[i], pts[i + 1]
            solids += person(x, y + .05, z, CM.yaw_deg(q[0] - x, q[2] - z), n)
    pics = []
    for turn, tilt in ((12, 8), (200, 25)):
        v = View(turn, tilt, 20, (0, -1, 0, T.W, T.HIGH, T.D))
        for b in boxes:
            v.box(b)
        for c, col in solids:
            v.solid(c, col)
        pics.append(v.picture())
    out = Image.new("RGB", (sum(p.width for p in pics), max(p.height for p in pics)), (190, 226, 244))
    x = 0
    for p in pics:
        out.paste(p, (x, 0))
        x += p.width
    out.save(OUT)
    print(OUT, out.size)


if __name__ == "__main__":
    main()
