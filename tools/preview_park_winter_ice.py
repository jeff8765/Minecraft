"""Pictures of the two ice rides (tools/park/things/winter_ice.py): every block of each plan, the very boxes of the models, their
bones moved the way the game moves them, and little box people.

Usage: python tools/preview_park_winter_ice.py [view ...] [--out folder]
  ->  ParkAddon/design/winter_ice_preview.png (all on one sheet); with --out one picture for each view as well
Views: pond, rink, above, penguins, skates, catches, rod, icons
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import winter_ice_models as M  # noqa: E402
from park.common import hexc  # noqa: E402
from park.things import winter_ice as W  # noqa: E402
from preview_park_slides import COLOURS, plan_boxes  # noqa: E402
from preview_park_thrill import View, person  # noqa: E402
from preview_park_winter_play import put, stander  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ParkAddon" / "design" / "winter_ice_preview.png"
COLOURS.update({"rink_ice": "cfeaf8", "ice_hole": "f4fbff", "fish_stool": "e8463c", "pink_concrete": "d5658e", "purple_concrete": "64209c", "white_concrete": "e9ecec", "ochre_froglight": "f7dd9a",
                "pearlescent_froglight": "f0dbe6", "verdant_froglight": "d6ecc8", "noteblock": "7a4b34", "jukebox": "6b4030", "barrel": "86643b"})
BONES = {k: getattr(M, f"{k}_bones")() for k in ("penguin", "skate", "lights", "rod", "catch")}


def penguin(at, yaw, kind, do="glide", t=.2):
    return put(BONES["penguin"], at, yaw, M.penguin_moves(do, t), M.penguin_shown(kind))


def skate(at, yaw, i):
    a, b = M.SKATE_COLOURS[i]
    keys = {"A": hexc(a), "B": hexc(b), "W": hexc("fff8ea"), "S": hexc("8a5a34"), "I": M.STEEL}
    r = math.radians(yaw)
    return put(BONES["skate"], at, yaw, keys=keys) + person(at[0] + .12 * math.sin(r), at[1] + M.SKATE_BENCH, at[2] - .12 * math.cos(r), yaw, i)


def rod(at, yaw, state):
    return put(BONES["rod"], at, yaw, {"rod": {"r": (0, 0, -6 if state == 2 else 0)}, "bob": {"y": -.35 if state == 2 else 0}}, lambda n: n != "splash" or state == 2)


def caught(at, yaw, kind):
    return put(BONES["catch"], at, yaw, {"show": {"s": 1.35}}, lambda n: not n.startswith("kind") or n == f"kind{kind}")


def thin(boxes, t):
    """The stools and the water in the holes as they are (plan_boxes makes every block a whole cube)."""
    red, rim = hexc(COLOURS["fish_stool"]), hexc(COLOURS["ice_hole"])
    out = []
    for b in boxes:
        x, y, z = b[:3]
        if b[6] == red and [x + .5, z + .5] in W.POND["stools"]:
            out.append((x + .12, y, z + .12, x + .88, y + .5, z + .88, red))
        else:
            out.append(b)
            if b[6] == rim and y == 0 and [x + .5, z + .5] in W.POND["holes"]:
                out.append((x + .19, 1, z + .19, x + .81, 1.004, z + .81, hexc("1f4f8a")))
    return out


def scene(view):
    """-> (thing, boxes, solids, box looked at)"""
    if view == "pond":
        t, P, s = W.POND_T, W.POND, []
        for i, ((hx, hz), (sx, sz)) in enumerate(zip(P["holes"], P["stools"])):
            left = i < 3
            s += rod((hx, 1, hz), 0 if left else 180, 2 if i == 4 else 1)
            if i != 1:
                s += person(sx, 1.5, sz, 90 if left else -90, i)
        s += caught((3.5, 2.6, 3.5), -90, 3) + caught((11.5, 2.6, 9.5), 90, 1)
        s += penguin((P["lanes"][0], 1, 4.6), -40, 2, "jump") + penguin((P["lanes"][1], 1, 6.5), 90, 0, "jump") + penguin(P["captain"], 180, M.FISHER, "still")
        return t, thin(plan_boxes(t), t), s, None
    if view in ("rink", "above"):
        t, R = W.RINK_T, W.RINK
        s = put(BONES["lights"], (*[W.MID[0]], 1, W.MID[1]), 0, M.lights_moves(3.0 if view == "rink" else 8.0))
        s += penguin(R["dj"], 180, M.DJ, "dance")
        yaw = lambda a: a
        if view == "rink":                  # the conga line
            pts = []
            a, d = 300.0, 0.0
            while len(pts) < 11:
                x, z = W.track(a, .5 + R["WIGGLE"] * math.sin(math.radians(a * R["LOBES"])))
                if not pts or math.dist((x, z), pts[-1][:2]) > R["GAP"]:
                    pts.append((x, z, a))
                a -= .5
            for i, (x, z, a) in enumerate(pts):
                x2, z2 = W.track(a + 2, .5 + R["WIGGLE"] * math.sin(math.radians((a + 2) * R["LOBES"])))
                y = math.degrees(math.atan2(-(x2 - x), z2 - z))
                s += penguin((x, 1, z), y, M.LEADER, "conga") if i == 0 else skate((x, 1, z), y, 1) if i == 1 else penguin((x, 1, z), y, i - 2, "conga", i * .1) if i < 7 else stander(x, 1, z, y, i, True)
        else:
            for p in R["penguins"]:
                x, z = W.track(p["a"], p["lane"])
                s += penguin((x, 1, z), p["a"], p["kind"])
        for i, (x, z) in enumerate(R["racks"]):
            if i != 1:
                s += put(BONES["skate"], (x, 1, z), 0, keys={"A": hexc(M.SKATE_COLOURS[i][0]), "B": hexc(M.SKATE_COLOURS[i][1]), "W": hexc("fff8ea"), "S": hexc("8a5a34"), "I": M.STEEL})
        boxes = plan_boxes(t)
        if view == "above":
            boxes = [b for b in boxes if b[1] < 4]
            s = [q for q in s if max(c[1] for c in q[0]) < 5]
        return t, boxes, s, None
    t = W.RINK_T
    if view == "penguins":
        s = []
        for k in range(8):
            s += penguin((1 + k * 1.5, 0, 0), 180 + (25 if k % 2 else -25), k, ["still", "glide", "dance", "jump", "glide", "conga", "dance", "still"][k], .15)
        return t, [], s, (0, 0, -1, 12.5, 2.2, 1)
    if view == "skates":
        s = []
        for i in range(4):
            s += skate((1.5 + i * 2.8, 0, 0), [150, -130, 40, 180][i], i)
        return t, [], s, (0, 0, -1, 11.5, 1.6, 1)
    if view == "catches":
        s = []
        for k in range(len(M.CATCHES)):
            s += caught((1 + k * 1.5, .8, 0), 145, k)
        return t, [], s, (0, 0, -1, 15.5, 1.7, 1)
    s = rod((0, 0, 0), 0, 1) + rod((4, 0, 0), 0, 2) + person(2, .5, 0, 90, 0) + person(6, .5, 0, 90, 1) + caught((4, 1.6, 0), -90, 9)
    return t, [], s, (-1, 0, -1, 7, 2.6, 1)


VIEWS = {"pond": (20, 32, 34), "rink": (22, 30, 30), "above": (0, 88, 26), "penguins": (0, 8, 75), "skates": (0, 18, 70), "catches": (0, 5, 80), "rod": (0, 14, 90)}


def main():
    args, folder = sys.argv[1:], None
    if "--out" in args:
        i = args.index("--out")
        folder = Path(args[i + 1])
        folder.mkdir(parents=True, exist_ok=True)
        del args[i:i + 2]
    pics = []
    for name in args or VIEWS:
        turn, tilt, scale = VIEWS[name]
        t, boxes, solids, look = scene(name)
        w, d = t["size"]
        v = View(turn, tilt, scale, look or (0, 0, 0, w, 5 if name in ("pond", "above") else t["high"], d))
        for b in boxes:
            v.box(b)
        for c, col in solids:
            v.solid(c, col)
        p = v.picture()
        ImageDraw.Draw(p).text((6, 4), f"{t['name']} ({name})", fill=(20, 20, 40))
        if folder:
            p.save(folder / f"{name}.png")
        pics.append(p)
    icons = Image.new("RGB", (400, 200), (139, 139, 139))
    for i, im in enumerate(W.ICONS.values()):
        big = im.resize((192, 192), Image.NEAREST)
        icons.paste(big, (i * 200 + 4, 4), big)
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
