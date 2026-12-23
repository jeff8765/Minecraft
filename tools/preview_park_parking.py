"""A picture of the Parking Lot's three levels with cars in them, and the car and bus close up.

Usage: python tools/preview_park_parking.py  ->  ParkAddon/design/parking_preview.png
"""
import math
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import thrill_models as TM  # noqa: E402
from park.common import hexc  # noqa: E402
from park.things import parking as P  # noqa: E402
from preview_park_slides import COLOURS, plan_boxes  # noqa: E402
from preview_park_thrill import View, person  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design" / "parking_preview.png"
COLOURS.update({"gray_concrete": "3b3e42", "light_gray_concrete": "8b8b82", "blue_concrete": "2c5fd0", "black_concrete": "101114",
                "stone_bricks": "7d7d7d", "sea_lantern": "e4f2ec", "azalea_leaves": "6f8f34", "azalea_leaves_flowered": "b07aa8"})


def vehicle(bones, cols, x, z, yaw, load=None):
    """The model's boxes as solids, its front turned to yaw (0 = +z, -90 = +x)."""
    a = math.radians(yaw)
    out = []
    for b in bones:
        if b["name"].startswith("load_") and b["name"] != f"load_{load}":
            continue
        for q in b["boxes"]:
            pts = [(u, v, w) for u in (q[0], q[3]) for v in (q[1], q[4]) for w in (q[2], q[5])]
            out.append(([(x + u * math.cos(a) - w * math.sin(a), 1 + v, z + u * math.sin(a) + w * math.cos(a)) for u, v, w in pts], cols[q[6] + "s"]))
    return out


def main():
    car, bus = P.car_bones(), P.bus_bones()
    pics = []
    v = View(28, 22, 60, (-5, 0, -3, 6, 4, 3))
    v.box((-5, .9, -3, 6, 1, 3, hexc("3b3e42")))
    for s in vehicle(car, P.colours(*P.CAR_COLOURS[0]), -3.6, 0, -120, "ring") + vehicle(car, P.colours(*P.CAR_COLOURS[1]), -1, 0, 160, "board") + \
            vehicle(bus, P.colours(*P.BUS_COLOURS), 3, 0, -125):
        v.solid(*s)
    pics.append(v.picture())
    for t in P.THINGS:
        w, d = t["size"]
        L = t["PARKING"]
        v = View(-20, 38, 26, (0, 0, 0, w, 8, d))
        for b in plan_boxes(t):
            v.box(b)
        for i, (x, row) in enumerate(L["bays"]):
            if i % 4 != 3:
                for s in vehicle(car, P.colours(*P.CAR_COLOURS[i % 8]), x, L["lane"] + row * L["stop"], 180 if row < 0 else 0, P.EXTRAS[(i + 1) % 4]):
                    v.solid(*s)
        if "bus" in L:
            for s in vehicle(bus, P.colours(*P.BUS_COLOURS), L["bus"]["stop"], L["bus"]["z"], -90):
                v.solid(*s)
        for n in range(3):
            for s in person(7 + n * 1.2, 1, .8, 180, n):
                v.solid(*s)
        pics.append(v.picture())
    rows = [pics[:2], pics[2:]]
    out = Image.new("RGB", (max(sum(p.width for p in r) for r in rows), sum(max(p.height for p in r) for r in rows)), (190, 226, 244))
    y = 0
    for r in rows:
        x = 0
        for p in r:
            out.paste(p, (x, y))
            x += p.width
        y += max(p.height for p in r)
    out.save(OUT)
    print(OUT, out.size)


if __name__ == "__main__":
    main()
