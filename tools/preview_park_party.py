"""A picture of a birthday party: the cake table and the guests in their hats, standing where scripts/party.js puts them.

Usage: python tools/preview_park_party.py  ->  ParkAddon/design/party_preview.png
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean import restaurant_models as rm  # noqa: E402
from park import party as P, people  # noqa: E402
from park import thrill_models as TM  # noqa: E402
from preview_park_thrill import View  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design" / "party_preview.png"


def main():
    v = View(20, 24, 110, (-2.2, 0, -2.2, 2.2, 3.7, 2.2))
    v.box((-2.5, -.05, -2.5, 2.5, 0, 2.5, (126, 178, 88, 255)))
    for b in TM.turned(P.table_bones()):
        v.solid(*b)
    table = v.picture()
    bones, _, skins = people.model()
    floor = Image.new("RGBA", (256, 256), (236, 217, 160, 255))
    pics = []
    for i, hat, yaw in ((4, "crown", -25), (4, "crown", 155), (1, "paper", -25), (3, "paper", -25), (6, "paper", 155), (16, "paper", -25), (12, "paper", -25), (15, "paper", 60)):
        lk = people.LOOKS[i]
        sc = rm.Scene(yaw=yaw, pitch=10, zoom=6.0, size=(170, 290), centre=(0.5, 0.86))
        sc.boxes([{"origin": (-10, -2, -10), "size": (20, 2, 20), "uv": [0, 0]}], floor)
        sc.model(bones, skins[i], people.pose_at(lk, "happy", 0.4), people.hidden(lk, hat))
        pics.append(rm._label(sc.draw(), f"{lk['key']} {hat}"))
    sheet = rm._sheet(pics, 4)
    out = Image.new("RGB", (table.width + sheet.width, max(table.height, sheet.height)), (190, 226, 244))
    out.paste(table, (0, 0))
    out.paste(sheet.convert("RGB"), (table.width, 0))
    out.save(OUT)
    print(OUT, out.size)


if __name__ == "__main__":
    main()
