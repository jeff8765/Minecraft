"""Pictures of the four winter play rides (tools/park/things/winter_play.py): every block of each plan, the very boxes of the
models, their bones moved the way the game moves them, and little box people.

Usage: python tools/preview_park_winter_play.py [view ...] [--out folder]
  ->  ParkAddon/design/winter_play_preview.png (all on one sheet); with --out one picture for each view as well
Views: yard, men, curling, pots, globe, inside, toss0..toss3, icons
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import winter_play_models as M  # noqa: E402
from park.common import hexc  # noqa: E402
from park.things import winter_play as W  # noqa: E402
from preview_park_slides import COLOURS, plan_boxes  # noqa: E402
from preview_park_thrill import SHIRT, SKIN, View, person  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ParkAddon" / "design" / "winter_play_preview.png"
COLOURS.update({"snow": "f2f8fc", "packed_ice": "a5c6f2", "spruce_fence": "72542f", "spruce_log": "4a3320", "spruce_leaves": "3f6b47", "spruce_stairs": "72542f",
                "globe_base": "a8683a", "globe_button": "ff7fc0", "glass": "cfeaf5"})


def put(bones, at, yaw=0.0, moves=None, shown=lambda n: True, size=1.0, keys=None):
    """A model's boxes where its mob stands, looking along yaw."""
    a = math.radians(yaw)
    out = []
    for corners, col, name in M.posed(bones, moves):
        if shown(name):
            out.append(([(at[0] + size * (x * math.cos(a) - z * math.sin(a)), at[1] + size * y, at[2] + size * (x * math.sin(a) + z * math.cos(a))) for x, y, z in corners],
                        keys[col] if keys else col))
    return out


def stander(x, y, z, yaw, i, up=False):
    a = math.radians(yaw)
    fx, fz = -math.sin(a), math.cos(a)
    out = []

    def part(f0, f1, l0, l1, y0, y1, c):
        out.append(([(x + fx * f + fz * l, y + h, z + fz * f - fx * l) for f in (f0, f1) for h in (y0, y1) for l in (l0, l1)], c))
    part(-.12, .12, -.22, .22, .6, 1.25, SHIRT[i % 6])
    part(-.2, .2, -.2, .2, 1.25, 1.65, SKIN)
    part(-.1, .1, -.22, .22, 0, .6, SHIRT[(i + 2) % 6])
    for s in (-1, 1):
        lo, hi = sorted((s * .22, s * .36))
        part(-.08, .08, lo, hi, *((1.2, 1.9) if up else (.6, 1.2)), SKIN)
    return out


def man(at, yaw, k, size=1.0, dance=0, **look):
    bones = man.bones
    look = look or M.random_look(k)
    t = dance * 13
    return put(bones, at, yaw, {"dance": {"r": (0, 0, t)}, "arm_l": {"r": (0, 0, -18 - 2 * t)}, "arm_r": {"r": (0, 0, 18 - 2 * t)}, "head": {"r": (0, 0, t)}},
               M.snowman_shown(bones, **look), size)


man.bones = M.snowman_bones()


def pots():
    out = []
    for i, (a, b) in enumerate(M.POT_COLOURS):
        c = {"A": hexc(a), "B": hexc(b), "W": hexc("fff6dc"), "S": hexc("8a5a34")}
        out.append(c)
    return out


def scene(view):
    """-> (thing, boxes, solids, box looked at)"""
    if view in ("yard", "men"):
        t, s = W.YARD_T, []
        for i, p in enumerate(W.YARD["men"]):
            s += man(p, 180, i + 3, dance=(-1) ** i)
        for i, g in enumerate(W.YARD["guests"][:3]):
            s += man(g["man"], 180, i + 20, W.YARD["SMALL"]) + stander(*g["stand"], 90 if g["stand"][0] < 7 else -90, i)
        s += man(W.YARD["work"], 180, 1, hat=2, nose=2, scarf=5, arms=4)
        ch = M.choice_bones()
        for i, p in enumerate(W.YARD["choices"]):
            s += put(ch, p, 180, {"item": {"r": (0, 180, 0)}}, lambda n, i=i: not n.startswith("item") or n == f"item{i}")
        if view == "men":
            s = []
            for i in range(6):
                s += man((1.5 + i * 2.6, 1, 6), 180, 0, hat=i % 5 + 1, nose=i + 1, scarf=i % 5 + 1, arms=i % 5 + 1, awake=i != 5)
            return t, [], s, (0, 1, 5, 16, 4.6, 7)
        return t, plan_boxes(t), s, None
    if view in ("curling", "pots"):
        t, s, cols, bones = W.CURL_T, [], pots(), M.pot_bones()
        places = [(2.0, 5.0, 0), (3.95, 6.0, 0), (24.2, 5.6, 40), (21.3, 3.4, 200), (13, 4.6, 90)] if view == "curling" else [(3, 5, 0), (6, 5, 180), (9, 5, 90)]
        for i, (x, z, a) in enumerate(places):
            s += put(bones, (x, 1, z), -90 + a if view == "curling" else a, keys=cols[i]) + person(x, 1 + M.POT_BENCH, z, -90 + a if view == "curling" else a, i)
        sw = M.sweeper_bones()
        if view == "pots":
            return t, [], s + put(sw, (11.5, 1, 5), 180) + put(sw, (13, 1, 5), 60) + put(M.arrow_bones(), (3, 1, 5), -90), (1, 1, 3, 14, 3, 6)
        s += put(M.rings_bones(), (*[W.CURL["goal"][0]], 1, W.CURL["goal"][1])) + put(sw, (15.2, 1, 4.0), -90) + put(sw, (15.2, 1, 5.6), -90)
        s += put(M.arrow_bones(), (6.3, 1.02, 5), -90)
        return t, plan_boxes(t), s, None
    if view in ("globe", "inside"):
        t = W.GLOBE_T
        up = 0 if view == "globe" else 1
        boxes = [b for b in plan_boxes(t) if up == 0 or b[6] != hexc(COLOURS["glass"]) or b[1] < 3]
        s = put(M.village_bones(), W.GLOBE["mid"])
        H = W.GLOBE["UP"][2]
        for i in range(6):
            a = math.radians(i * 60 + 20)
            s += stander(6.5 + 3.1 * math.cos(a), 3 + up * H * (.5 + .1 * i), 6.5 + 3.1 * math.sin(a), i * 77, i, True)
        if up:
            s += put(M.flake_bones(), W.GLOBE["mid"], 0, {f"fly{i}": {"y": .5 + H * 1.25 * M.flake_place(i)[2]} for i in range(M.FLAKES)} | {f"flake{i}": {"r": (0, i * 60, 10)} for i in range(M.FLAKES)})
        return t, boxes, s, None
    n = 0 if view == "face" else int(view[-1])
    t, T = W.TOSS_T, W.TOSS
    c, a, look, (y, z), oops = [(T["SIT"], T["LOW"], 0, W.held(T["SIT"], T["LOW"]), 0), (0, 80, 45, (19, W.held(0, 80)[1]), 0),
                                (1.5, 0, 45, W.flight(19, 80, -80)[38], 1), (1.0, -50, 0, W.held(1.0, -50), 0)][n]
    yeti = M.yeti_bones()
    s = put(yeti, Y_AT, 0, M.yeti_moves(c, a, look), lambda m: m != ("face_happy" if oops else "face_oops"))
    s += put(M.basket_bones(), (Y_AT[0], y, z))
    for i, (sx, sy, sz, yaw) in enumerate(T["seats"][:4]):
        s += person(Y_AT[0] + sx, y + sy, z + sz, yaw, i)
    if view == "face":
        return t, [], s, (4, 4, 5, 11, 12, 11)
    return t, plan_boxes(t), s, None


Y_AT = W.TOSS["at"]
VIEWS = {"yard": (20, 25, 34), "men": (0, 5, 40), "curling": (15, 32, 30), "pots": (15, 20, 60), "globe": (22, 18, 28), "inside": (22, 18, 28),
         "toss0": (25, 15, 24), "toss1": (25, 12, 18), "toss2": (75, 10, 18), "toss3": (150, 15, 24),
         "face": (10, 6, 50)}


def main():
    args = sys.argv[1:]
    folder = None
    if "--out" in args:
        i = args.index("--out")
        folder = Path(args[i + 1])
        folder.mkdir(parents=True, exist_ok=True)
        del args[i:i + 2]
    pics = []
    for name in args or [q for q in VIEWS if q != "face"]:
        turn, tilt, scale = VIEWS[name]
        t, boxes, solids, look = scene(name)
        w, d = t["size"]
        top = {"toss0": 14, "toss3": 14, "curling": 4, "yard": 5}.get(name, t["high"])
        v = View(turn, tilt, scale, look or (0, 0, 0, w, top, d))
        for b in boxes:
            v.box(b)
        for c, col in solids:
            v.solid(c, col)
        p = v.picture()
        ImageDraw.Draw(p).text((6, 4), f"{t['name']} ({name})", fill=(20, 20, 40))
        if folder:
            p.save(folder / f"{name}.png")
        pics.append(p)
    icons = Image.new("RGB", (4 * 100, 100), (139, 139, 139))
    for i, im in enumerate(W.ICONS.values()):
        big = im.resize((96, 96), Image.NEAREST)
        icons.paste(big, (i * 100 + 2, 2), big)
    pics.append(icons)
    if folder:
        icons.save(folder / "icons.png")
    if args:
        return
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
