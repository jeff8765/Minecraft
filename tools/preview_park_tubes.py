"""Pictures of the tube slides (tools/park/things/tubes.py): each from the front and from behind, with riders on them, and the creatures.

Usage: python tools/preview_park_tubes.py [key ...]  ->  ParkAddon/design/tubes_<key>.png, tubes_creatures.png, tubes_icons.png
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import coasters_models as CM  # noqa: E402
from park import tube_models as M  # noqa: E402
from park.common import hexc  # noqa: E402
from park.things import tubes as T  # noqa: E402
from preview_park_slides import COLOURS, plan_boxes  # noqa: E402
from preview_park_thrill import View, person  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design"
COLOURS.update({"lime_concrete": "5ea818", "lime_wool": "70b919", "yellow_wool": "f8c527", "stone_bricks": "7a7979", "mossy_stone_bricks": "737969", "cracked_stone_bricks": "767576",
                "gray_concrete": "36393d", "verdant_froglight": "d3ebd0", "slime": "6fc05b", "iron_bars": "9a9c9a", "smooth_stone": "9e9e9e", "polished_deepslate": "484849", "red_wool": "a12722",
                "red_concrete": "8e2020", "cobblestone_wall": "7f7f7f", "sandstone": "d8cb9b", "smooth_sandstone": "dfd6aa", "orange_terracotta": "a15325", "orange_wool": "f07613",
                "purple_concrete": "641f9c", "magenta_concrete": "a9309f", "purple_wool": "792aac", "black_wool": "15151a", "black_concrete": "08090d", "blue_concrete": "2c2e8f",
                "quartz_block": "ece6df", "light_blue_terracotta": "716c89", "gold_block": "f8d33c", "light_gray_concrete": "7d7d73", "sea_lantern": "cfe0d8", "prismarine": "63a297",
                "dark_prismarine": "335b4b", "cyan_wool": "158991", "cyan_concrete": "157788", "white_concrete": "cfd5d6"})


def scene(key, turn, tilt, scale=16, cut=None):
    V = T.T[key]
    t = V["thing"]
    boxes = [b for b in plan_boxes(t) if not (cut and cut(b)) and b[6] != hexc(COLOURS.get("glass", "b0b0b0"))]
    full = {b[:3] for b in boxes if b[3] - b[0] == 1 and b[4] - b[1] == 1 and b[5] - b[2] == 1}       # (squares nobody can see are left out)
    boxes = [b for b in boxes if not all((b[0] + x, b[1] + y, b[2] + z) in full for x, y, z in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))]
    v = View(turn, tilt, scale, (0, -1, 0, t["size"][0], t["high"], t["size"][1]))
    for b in boxes:
        v.box(b)
    for k in V["lanes"]:
        for c, col in M.turned(T.lane_bones(key, k)):
            v.solid(c, col)
        pts = T.track(key, k)["pts"]
        for n, i in enumerate(range(12, len(pts) - 14, 40)):
            (x, y, z), q = pts[i], pts[i + 1]
            for c, col in person(x, y + .05, z, CM.yaw_deg(q[0] - x, q[2] - z), n):
                v.solid(c, col)
    for ident, at, yaw, (_, bones, _) in V["extra"]:
        for b in (bones or M.sharks)():
            for c, col in M.turned([{**b, "pivot": (0, 0, 0), "rot": (0, yaw, 0)}]):
                v.solid([(x + at[0], y + at[1] - (6 if ident == "tube_sharks" else 0), z + at[2]) for x, y, z in c], col)
    return v.picture()


def beside(pics):
    out = Image.new("RGB", (sum(p.width for p in pics), max(p.height for p in pics)), (190, 226, 244))
    x = 0
    for p in pics:
        out.paste(p, (x, 0))
        x += p.width
    return out


def main():
    for key in sys.argv[1:] or list(T.T):
        pics = [scene(key, 28, 22), scene(key, 205, 30)]
        if key == "sewer_slide":
            pics.append(scene(key, 25, 48, cut=lambda b: b[4] > 11 or b[2] < 7.5 and b[4] > 1))
        beside(pics).save(OUT / f"tubes_{key}.png")
    pics = []
    for bones in (M.gator(), M.rat(hexc("23232e")), M.sharks()):
        v = View(150, 18, 70 if len(bones) < 4 else 40, (-3, 0, -2.2, 3, 2, 2))
        for c, col in M.turned(bones):
            v.solid(c, col)
        pics.append(v.picture())
    beside(pics).save(OUT / "tubes_creatures.png")
    icons = [V["thing"]["_icon"].resize((96, 96), Image.NEAREST) for V in T.T.values()]
    sheet = Image.new("RGB", (len(icons) * 104, 104), (139, 139, 139))
    for i, im in enumerate(icons):
        sheet.paste(im, (i * 104 + 4, 4), im)
    sheet.save(OUT / "tubes_icons.png")
    print("drew", OUT)


if __name__ == "__main__":
    main()
