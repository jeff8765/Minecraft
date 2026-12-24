"""Pictures of the Trampoline Park's guests in their jumping poses, Big Bob, the kangaroo and the special blocks.

Usage: python tools/preview_bounce_mobs.py  ->  BounceAddon/design/guests.png, mobs.png
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402
from bounce import core  # noqa: E402

core.install()
from bounce import parts as B  # noqa: E402
from ocean import restaurant_models as rm  # noqa: E402
from park import people, thrill_models as TM  # noqa: E402
from preview_park_thrill import View  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "BounceAddon" / "design"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bones, _, skins = people.model()
    pics = []
    looks = [(i, "stand", 0) for i in range(8)] + [(1, "jump", .3), (2, "flip", .19), (2, "flip", .4), (3, "backflip", .25), (4, "star", .3), (5, "seat", .3), (6, "throw", .3), (core.bob_look(), "stand", 0)]
    for i, pose, t in looks:
        lk = people.LOOKS[i]
        sc = rm.Scene(yaw=-25, pitch=10, zoom=5.0, size=(150, 230), centre=(0.5, 0.86))
        sc.model(bones, skins[i], people.pose_at(lk, pose, t), people.hidden(lk, "none"))
        pics.append(rm._label(sc.draw(), f"{lk['key']} {pose}"))
    rm._sheet(pics, 8).convert("RGB").save(OUT / "guests.png")
    views = []
    for name, what, box in (("roo", B.roo_bones(), (-1.4, 0, -1.4, 1.4, 2.3, 1.4)), ("ball", B.ball_bones(), (-.4, 0, -.4, .4, .8, .4))):
        for yaw in (-30, 90, 160):
            v = View(yaw, 15, 60 if name == "roo" else 120, box)
            for b in TM.turned(what):
                v.solid(*b)
            views.append(v.picture())
    W, H = sum(p.width for p in views), max(p.height for p in views)
    sheet, x = Image.new("RGB", (W, H), (190, 226, 244)), 0
    for p in views:
        sheet.paste(p.convert("RGB"), (x, 0))
        x += p.width
    sheet.save(OUT / "mobs.png")


if __name__ == "__main__":
    main()
