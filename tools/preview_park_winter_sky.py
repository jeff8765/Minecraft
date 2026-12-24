"""Pictures of Husky Sled Dash and Snowflake Flyer (tools/park/things/winter_sky.py) -> ParkAddon/design/winter_sky_<part>.png: every block of
the plans and the very boxes of the models, posed by the very animations the game gets (their formulas are worked out here).

Usage: python tools/preview_park_winter_sky.py [sled] [flyer] [mobs]      (nothing named: all)
"""
import math
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park import winter_sky_models as S  # noqa: E402
from park.common import hexc  # noqa: E402
from park.things import winter_sky as K  # noqa: E402
import preview_park_lightspeed  # noqa: E402,F401  (its colours)
from preview_park_slides import COLOURS, THIN, plan_boxes  # noqa: E402
from preview_park_thrill import View, person  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design"
COLOURS.update({"snow": "f3fafb", "packed_ice": "8db4fa", "blue_ice": "74a8fd", "spruce_log": "3a2510", "spruce_leaves": "3d6b3d", "spruce_fence": "735431", "spruce_stairs": "735431", "spruce_slab": "735431", "black_wool": "14161c",
                "lantern": "f2c230", "red_concrete": "c0302c", "light_blue_wool": "9ed4f0", "blue_wool": "35399d", "sea_lantern": "e4f6f0"})
THIN["spruce_fence"] = THIN["birch_fence"]
sin, cos, rad = math.sin, math.cos, math.radians


# ---------------------------------------------------------------- the game's formulas, worked out in Python
class _Math:
    sin = staticmethod(lambda a: sin(rad(a)))
    cos = staticmethod(lambda a: cos(rad(a)))
    abs, min, max, floor = staticmethod(abs), staticmethod(min), staticmethod(max), staticmethod(math.floor)
    mod = staticmethod(lambda a, b: math.fmod(a, b))


class _Box:
    pass


def value(text, v, t, props):
    if not isinstance(text, str):
        return float(text)
    m = re.fullmatch(r"(.*) \? (\S+) : (\S+)", text)
    if m:
        text = f"(({m[2]}) if ({m[1]}) else ({m[3]}))"
    q = _Box()
    q.life_time = t
    q.property = lambda n: props.get(n, 0)
    b = _Box()
    b.__dict__.update(v)
    return float(eval(text.replace("||", " or "), {"math": _Math, "q": q, "v": b}))


def pose(anims, v=None, t=0.3, props=None):
    """{bone: (rotation, position, scale)} of some animations playing together."""
    out = {}
    for a in anims:
        for name, ch in a["bones"].items():
            r, p, s = out.get(name, ((0, 0, 0), (0, 0, 0), (1, 1, 1)))
            get = lambda c, d: tuple(value(x, v or {}, t, props or {}) for x in (c if isinstance(c, (list, tuple)) else (c,) * 3)) if c is not None else d
            r = tuple(x + y for x, y in zip(r, get(ch.get("rotation"), (0, 0, 0))))
            p = tuple(x + y for x, y in zip(p, get(ch.get("position"), (0, 0, 0))))
            s = tuple(x * y for x, y in zip(s, get(ch.get("scale"), (1, 1, 1))))
            out[name] = (r, p, s)
    return out


def solids(bones, moves=None, at=(0, 0, 0), yaw=0.0, colours=None):
    moves = moves or {}
    by = {b["name"]: b for b in bones}

    def apply(b, p):
        r, mv, sc = moves.get(b["name"], ((0, 0, 0), (0, 0, 0), (1, 1, 1)))
        rx, ry, rz = (rad(a + c) for a, c in zip(r, b["rot"]))
        x, y, z = ((p[i] - b["pivot"][i]) * sc[i] for i in range(3))
        x, y = x * cos(rz) + y * sin(rz), -x * sin(rz) + y * cos(rz)
        x, z = x * cos(ry) - z * sin(ry), x * sin(ry) + z * cos(ry)
        y, z = y * cos(rx) - z * sin(rx), y * sin(rx) + z * cos(rx)
        q = (x + b["pivot"][0] + mv[0] / 16, y + b["pivot"][1] + mv[1] / 16, z + b["pivot"][2] - mv[2] / 16)
        return apply(by[b["parent"]], q) if b["parent"] else q
    a = rad(yaw)
    out = []
    for b in bones:
        for x0, y0, z0, x1, y1, z1, c in b["boxes"]:
            cs = []
            for p in [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]:
                x, y, z = apply(b, p)
                cs.append((at[0] + x * cos(a) - z * sin(a), at[1] + y, at[2] + x * sin(a) + z * cos(a)))
            if max(math.dist(cs[0], c2) for c2 in cs) > .001:
                out.append((cs, colours[c + "s"] if colours and isinstance(c, str) else c))
    return out


def picture(boxes, things, views, scale, box, name, icon=None, across=True):
    pics = []
    for turn, tilt in views:
        v = View(turn, tilt, scale, box)
        for b in boxes:
            v.box(b)
        for c, col in things:
            v.solid(c, col)
        pics.append(v.picture().convert("RGBA"))
    sheet = Image.new("RGBA", (sum(p.width for p in pics), max(p.height for p in pics)) if across else (max(p.width for p in pics), sum(p.height for p in pics)), (190, 226, 244, 255))
    at = 0
    for p in pics:
        sheet.paste(p, (at, 0) if across else (0, at))
        at += p.width if across else p.height
    if icon:
        sheet.alpha_composite(icon.resize((80, 80), Image.NEAREST), (6, 6))
    sheet.save(OUT / f"winter_sky_{name}.png")
    print("wrote", name, sheet.size)


def team(k, s, off, act="run", riders=2, rows=None):
    L = K.lanes()
    row = L[k][round((s % S.LAP) / S.LAP * len(L[k])) % len(L[k])]
    p, d = S.row_at(L[k], s, off), S.row_at(L[k], s + row[5], off)
    rope = ((math.degrees(math.atan2(-(d[0] - p[0]), d[2] - p[2])) - p[3] + 540) % 360) - 180
    cols = S.team_colours(k)
    A = S.husky_anims()
    out = solids(S.sled(), {"tilt": ((-p[4], 0, 0), (0, 0, 0), (1, 1, 1)), "rope": ((0, rope, 0), (0, 0, 0), (1, 1, 1))}, p[:3], p[3], cols)
    m = pose([A[act]], {"ph": 40 + 90 * k, "run": 1}, .4)
    m["root"] = ((-d[4], 0, 0), (0, 0, 0), (1, 1, 1))
    out += solids(S.huskies(), m, d[:3], d[3], cols)
    a = rad(p[3])
    for i, f in enumerate(S.SLED["places"][:riders]):
        out += person(p[0] - sin(a) * f, p[1] + S.SLED["bench"], p[2] + cos(a) * f, p[3], i + 2 * k)
    return out


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("-")] or ["sled", "flyer", "mobs"]
    if "sled" in want:
        t = K.HUSKY_SLED
        good, pre = S.goodies_anim()
        props = {"park:g0": 1 + 7 * 4 + 49 * 2 + 343 * 5 + 2401 * 1, "park:g1": 2 + 7 * 6 + 49 * 1 + 343 * 3 + 2401 * 2, "park:g2": 5 + 7 * 2 + 49 * 1 + 343 * 4 + 2401 * 2, "park:g3": 1 + 7 * 1 + 49 * 6 + 343 * 2 + 2401 * 3}
        v = {}
        for line in pre:
            n, f = line.rstrip(";").split(" = ", 1)
            v[n[2:]] = value(f, {}, 0, props)
        items = solids(S.course()) + solids(S.goodies(K.lanes()), pose([good], v, .5, props))
        P = S.row_at(K.lanes()[2], 23)
        pm = pose([S.penguin_anims()["slide"]])
        race = team(0, 26, .6) + team(1, 21.5, -.6, riders=1) + solids(S.penguin(), pm, P[:3], P[3])
        box = (0, 0, 0, 27, 9, 19)
        picture(plan_boxes(t), items + race, ((20, 42),), 34, box, "sled_front", t["_icon"])
        rest = team(0, 0, 0, "sit") + team(1, 0, 0, "eat") + solids(S.penguin(), pose([S.penguin_anims()["stand"]]), S.row_at(K.lanes()[2], 0)[:3], -90)
        picture(plan_boxes(t), items + rest, ((200, 38),), 34, box, "sled_back")
        picture([b for b in plan_boxes(t) if b[1] < 4], items + rest, ((0, 78),), 34, box, "sled_top")
    if "flyer" in want:
        t = K.SNOW_FLYER
        rows = K.flyer_rows()
        shots = []
        for k, view in ((0, (22, 24)), (290, (22, 14))):
            row = rows[k]
            F = S.FLYER
            mid = (F["centre"][0], F["rest"] + F["L"] + row[1], F["centre"][1])
            so = solids(S.flake(), {"spin": ((0, row[0], 0), (0, 0, 0), (1, 1, 1))}, mid)
            for i in range(len(S.SEAT_ANGLES)):
                own = (0, 1, 0, -1, 0, 0)[i % 6]
                x, y, z, yaw, sw, ln = S.flyer_seat(row, i, own)
                so += solids(S.flyer_chair(), pose([S.chair_anim()], {"sw": sw, "ln": ln}), (x, y, z), yaw, S.chair_colours(i // 2))
                if i % 3 != 2:
                    so += person(x, y, z, yaw, i)
            shots.append((so, view))
        pics = []
        for so, view in shots:
            v = View(*view, 24, (0, 0, 0, 15, 24, 15))
            for b in plan_boxes(t):
                v.box(b)
            for c, col in so:
                v.solid(c, col)
            pics.append(v.picture().convert("RGBA"))
        sheet = Image.new("RGBA", (sum(p.width for p in pics), max(p.height for p in pics)), (190, 226, 244, 255))
        x = 0
        for p in pics:
            sheet.paste(p, (x, sheet.height - p.height))
            x += p.width
        sheet.alpha_composite(t["_icon"].resize((80, 80), Image.NEAREST), (6, 6))
        sheet.save(OUT / "winter_sky_flyer.png")
        print("wrote flyer", sheet.size)
    if "mobs" in want:                                           # close by: the huskies' four moods, a sled, the penguin's three, a chair
        so = []
        A = S.husky_anims()
        for i, act in enumerate(A):
            cols = S.team_colours(i % 2)
            so += solids(S.huskies(), pose([A[act]], {"ph": 40, "run": 1}, .4), (i * 2.2, 0, 0), 215, cols)
        so += solids(S.sled(), {}, (9.2, 0, 0), 215, S.team_colours(0)) + person(9.2 + sin(rad(35)) * .18, .5, -cos(rad(35)) * .18, 215, 1)
        for i, a in enumerate(S.penguin_anims().values()):
            so += solids(S.penguin(), pose([a], {}, .2), (11.6 + i * 1.5, 0, 0), 215)
        so += solids(S.flyer_chair(), pose([S.chair_anim()], {"sw": 25, "ln": 3.2}), (16.6, .5, 0), 200, S.chair_colours(1)) + person(16.6, .5, 0, 200, 4)
        picture([(-1.5, -.1, -2, 18, 0, 2, hexc("e6f0f8"))], so, ((0, 22), (180, 22)), 62, (-1.5, 0, -1.5, 18, 3.6, 1.5), "mobs", across=False)


if __name__ == "__main__":
    main()
