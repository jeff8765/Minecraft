"""Pictures of the Lightspeed Water Coaster (tools/park/things/lightspeed.py) -> ParkAddon/design/lightspeed_preview.png:
the train waiting in front of the tunnel, and up in the sky seen from the back; its kit picture. With --deep the same
for the Deep Sea Coaster (deepsea.py; its glass and water left out, so that you can look in) -> deepsea_preview.png.

Usage: python tools/preview_park_lightspeed.py [--deep]
"""
import math
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import coasters_models as CM, thrill_models as M  # noqa: E402
from park.common import hexc  # noqa: E402
from park.things import deepsea, lightspeed  # noqa: E402
from preview_park_slides import COLOURS  # noqa: E402
from preview_park_thrill import View, person, plan_boxes  # noqa: E402

DEEP = "--deep" in sys.argv
L = deepsea if DEEP else lightspeed
RIDE = L.THINGS[0]
OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design" / ("deepsea_preview.png" if DEEP else "lightspeed_preview.png")
COLOURS.update({"dark_prismarine": "335c4d", "prismarine_bricks": "63aa9c", "smooth_sandstone": "e0d6a8", "spruce_planks": "735431", "stripped_spruce_log": "745a34",
                "tuff": "6c6d66", "gold_block": "f8d030", "mossy_cobblestone": "6a775a", "cyan_wool": "158991", "white_wool": "e9ecec",
                **{f"{k}_concrete": c for k, c in (("lime", "5ea818"), ("green", "495b24"), ("pink", "d5658f"), ("magenta", "a9309f"), ("purple", "64209c"))}})
COLOURS.update({"black_concrete": "14161c", "black_stained_glass": "2c2c34", "purple_wool": "7a2aac", "red_concrete": "8e2121", "orange_concrete": "e06100",
                "yellow_concrete": "f0c020", "sea_lantern": "cfeef0", "quartz_pillar": "eae6dd", **{k: c for k, (_, c) in lightspeed.NEON.items()}})


def cars(tick):
    out = []
    parts = CM.car_parts(1)[0] + (L.SUB if DEEP else L.ROCKET)
    for n, (x, y, z, yaw, pitch, _) in enumerate(L.ride()["frames"][tick]):
        cols = {**CM.car_colours(*L.GO["colours"][n]), "Gs": hexc("ffd23f")}
        a, p = math.radians(yaw), math.radians(pitch)
        for f0, f1, l0, l1, u0, u1, k in parts:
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
    vox = CM.track_voxels(L.path(), L.TRACK)
    M.add_posts(vox, L.path(), L.TRACK)
    plan = dict(RIDE, _blocks=[b for b in RIDE["_blocks"] if not (DEEP and b[0] in ("minecraft:glass", "minecraft:water"))])
    boxes = plan_boxes(plan) + [(*(q / 8 for q in b[:6]), b[6]) for b in M.boxes_of({k: c for k, (_, c) in vox.items()})]
    w, d = L.SIZE
    pics = []
    for tick, turn, tilt in ((L.ride()["drop"] - 20, 25, 28), (L.ride()["drop"] + 52, 205, 28)) if not DEEP else ((230, 25, 28), (360, 205, 30)):
        v = View(turn, tilt, 22, (0, -1, 0, w, RIDE["high"], d))
        for b in boxes:
            v.box(b)
        for c, col in cars(tick):
            v.solid(c, col)
        pics.append(v.picture().convert("RGBA"))
    sheet = Image.new("RGBA", (max(p.width for p in pics), sum(p.height for p in pics)), (240, 240, 240, 255))
    y = 0
    for p in pics:
        sheet.paste(p, (0, y))
        y += p.height
    ic = RIDE["_icon"].resize((96, 96), Image.NEAREST)
    sheet.alpha_composite(ic, (8, 24))
    sheet.save(OUT)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
