"""Pictures of the safety things (tools/park/things/security.py) for checking by eye:
ParkAddon/design/security_preview.png

    top rows     every plan, drawn as little blocks seen from the front-right and above (rough block colours; our
                 own blocks in a bright colour of their own). Mobs are drawn as little figures where the plan puts
                 them: a guard in blue, the dog in gold. The walk squares (the gate's way through) are marked green
                 on the ground, the entrance square white.
    bottom rows  Rex the guard dog in his three poses (park:pose 0 sitting, 1 running, 2 barking), from two sides
                 and at a few moments of each animation, drawn from the game's own model, skin and key frames.

Usage: python tools/preview_park_security.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean import restaurant_models as rm  # noqa: E402
from ocean import waterpark_models as om  # noqa: E402
from park import security_models as M  # noqa: E402
from park.things import security as SE  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design" / "security_preview.png"
COL = {
    "oak_planks": "b8945a", "red_concrete": "c03028", "birch_wall_sign": "e8d8a8", "oak_fence": "b8945a",
    "dog_bowl": "e8463c", "white_concrete": "e9ecec", "blue_concrete": "2c3e9a", "glass_pane": "bfe8f4",
    "light_blue_concrete": "3ab3da", "lantern": "ffd060", "spruce_log": "5a3e24", "spruce_planks": "7a5a36",
    "ladder": "9a7a4a", "spruce_fence": "6b4f2f", "searchlight": "fff4a0", "red_wool": "d03a30",
    "white_wool": "f4f4f4", "yellow_wool": "f2d030", "light_gray_concrete": "a8acb0", "polished_blackstone_slab": "2a2830",
    "xray_screen": "40e060", "xray_lamp": "ff3020", "barrel": "8a6a40", "smooth_sandstone": "d8cb9b",
    "oak_log": "8a6a3c", "birch_planks": "d7cb8d", "light_blue_wool": "60b8f0", "smooth_quartz": "f4f1e6",
    "quartz_pillar": "eae6dd", "yellow_concrete": "f0c020", "iron_bars": "8a9098", "birch_fence": "d7cb8d",
    "azalea_leaves_flowered": "b070a0", "quartz_bricks": "ece8de", "sea_lantern": "c8eee0", "cyan_concrete": "157788",
    "cyan_terracotta": "5a6a6a", "water": "3f76e4", "smooth_stone": "a8a8a8",
}
S = 9            # half a block's width on the picture
THIN = ("fence", "lantern", "iron_bars", "glass_pane", "dog_bowl", "xray_lamp")


def rgb(h, k=1.0, a=255):
    return tuple(max(0, min(255, int(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)) + (a,)


def draw_thing(t):
    w, d = t["size"]
    cells = {}
    for spec, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        bid = spec if isinstance(spec, str) else spec["id"]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cells[(x, y, z)] = bid.split(":")[1]
    cells = {k: v for k, v in cells.items() if v != "air"}
    walk = {(x, z) for x0, z0, x1, z1 in t["walk"] for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}
    ex, ez = t["enter"]
    # the ground: grass, the walk squares green, the entrance white (one row round it too)
    for x in range(-1, w + 1):
        for z in range(-1, d + 1):
            if (x, 0, z) not in cells:
                cells[(x, 0, z)] = "_walk" if (x, z) in walk else "_enter" if (x, z) == (ex, ez) else "_grass"
    # the mobs: little figures (feet at their point)
    figs = []
    for m in t["mobs"]:
        x, y, z = m["at"]
        dog = m["id"] == M.DOG_ID
        figs.append((x, y, z, 0.25 if dog else 0.2, 0.8 if dog else 1.8, "dba35a" if dog else "2b4a8a", "f6dcae" if dog else "d79a6c"))
    lo, hi = 0, max(k[1] for k in cells) + 1
    span = w + d + 6
    img = Image.new("RGBA", (span * S * 2, (span + (hi - lo) * 2 + 6) * S), (220, 236, 244, 255))
    dr = ImageDraw.Draw(img, "RGBA")
    ox, oy = (d + 3) * S * 2, (hi - lo + 3) * S * 2

    def corner(x, y, z):
        zz = d - z                                    # the front (z 0) nearest
        return ox + (x - zz) * S * 2, oy + (x + zz) * S - (y - lo) * S * 2

    def cube(xa, xb, ya, yb, za, zb, col, alpha=255, top_only=False):
        a, b, c, e = corner(xa, yb, zb), corner(xb, yb, zb), corner(xb, yb, za), corner(xa, yb, za)
        dr.polygon([a, b, c, e], fill=rgb(col, 1.0, alpha))
        if top_only:
            return
        f0, f1 = corner(xa, ya, za), corner(xb, ya, za)
        dr.polygon([e, c, f1, f0], fill=rgb(col, 0.78, alpha))                       # the front
        g0 = corner(xb, ya, zb)
        dr.polygon([c, b, g0, f1], fill=rgb(col, 0.62, alpha))                       # the right side

    items = []
    for (x, y, z), bid in cells.items():
        items.append((x - z, y, 0, (x, y, z, bid)))
    for f in figs:
        items.append((f[0] - 0.5 - (f[2] - 0.5), f[1] + 0.01, 1, f))
    for _, _, kind, it in sorted(items, key=lambda i: (i[0], i[1], i[2])):
        if kind == 1:
            x, y, z, r, h, body, head = it
            cube(x - r, x + r, y, y + h * 0.75, z - r, z + r, body)
            cube(x - r * 0.9, x + r * 0.9, y + h * 0.75, y + h, z - r * 0.9, z + r * 0.9, head)
            continue
        x, y, z, bid = it
        if bid.startswith("_"):
            col = {"_walk": "6ed46e", "_enter": "ffffff", "_grass": "7cb860"}[bid]
            cube(x, x + 1, y - 0.1, y + 1, z, z + 1, col, top_only=False)
            continue
        col = COL.get(bid, "ff00ff")
        alpha = 150 if bid == "water" else 255
        xa, xb, za, zb, y0, y1 = x, x + 1, z, z + 1, y, y + 1
        if any(k in bid for k in THIN):
            xa, xb, za, zb = x + 0.35, x + 0.65, z + 0.35, z + 0.65
        elif "slab" in bid:
            y1 = y + 0.5
        elif "ladder" in bid or "sign" in bid:
            y1 = y + 0.9
        cube(xa, xb, y0, y1, za, zb, col, alpha, top_only=bid == "water")
    return img


def dog_pictures():
    bones = M.dog_bones()
    _, skin = om.geometry("geometry.preview", bones, M.DOG_BOUNDS)
    floor = Image.new("RGBA", (128, 64), (124, 184, 96, 255))
    pics = []
    for pose, times in (("sit", (0.0, 2.4, 4.8)), ("run", (0.0, 0.1, 0.2)), ("bark", (0.0, 0.12))):
        for yaw, side in ((-35, "front"), (-90, "side")):
            for t in times if side == "front" or pose != "sit" else times[:1]:
                sc = rm.Scene(yaw=yaw, pitch=14, zoom=9.0, size=(240, 220), centre=(0.5, 0.72))
                sc.boxes([{"origin": (-14, -1, -16), "size": (28, 1, 30), "uv": [0, 0]}], floor)
                sc.model(bones, skin, M.dog_pose_at(pose, t))
                pics.append(rm._label(sc.draw(), f"Rex: {pose} ({M.DOG_POSES[pose]}) t={t} {side}"))
    return pics


def main():
    pics = []
    for t in SE.THINGS:
        im = draw_thing(t)
        dr = ImageDraw.Draw(im)
        dr.text((6, 4), f"{t['name']} ({t['key']}) {t['size'][0]}x{t['size'][1]} high {t['high']}", fill=(20, 20, 20, 255))
        pics.append(im)
    cols = 4
    cw = max(p.width for p in pics)
    ch = max(p.height for p in pics)
    dogs = dog_pictures()
    dw, dh = dogs[0].size
    dcols = max(1, (cw * cols) // dw)
    rows = (len(pics) + cols - 1) // cols
    drows = (len(dogs) + dcols - 1) // dcols
    sheet = Image.new("RGBA", (max(cw * cols, dw * dcols), ch * rows + dh * drows), (240, 240, 240, 255))
    for i, p in enumerate(pics):
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.alpha_composite(p, (x + (cw - p.width) // 2, y + (ch - p.height)))
    for i, p in enumerate(dogs):
        sheet.alpha_composite(p, ((i % dcols) * dw, ch * rows + (i // dcols) * dh))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
