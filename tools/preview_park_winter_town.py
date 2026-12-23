"""Pictures of the Water Park's winter town (tools/park/things/winter_town.py): the Lodges, the food places and the decorations as
planned (with the very mobs in them), Mittens on every stage, the other mobs, the block models, the kits and the treats.

Usage: python tools/preview_park_winter_town.py [mittens] [mobs] [blocks] [plans] [icons] [--only key,key]
  ->  ParkAddon/design/winter_town_<part>.png   (without a part: all of them)
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocean import restaurant_models as rm  # noqa: E402
from ocean import workers_gen as wg  # noqa: E402
from park import blocks, winter_town_models as M  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "ParkAddon" / "design"
NEAREST = Image.NEAREST


def hidden(ident, values):
    """The bones that are not to be seen: `values` {property: number, "blink": bool}."""
    out = []
    for bone, rule in M.MOBS[ident].get("show", {}).items():
        py = rule.replace(M._BLINK, "BLINK").replace("&&", " and ").replace("||", " or ").replace("!(", " not (").replace("false", "False")
        for k in ("stage", "do", "look", "suit", "legs"):
            py = py.replace(f"q.property('park:{k}')", str(values.get(k, 0)))
        if not eval(py, {"BLINK": values.get("blink", False)}):
            out.append(bone)
    return out


class Scene(rm.Scene):
    """rm.Scene hides a hidden bone's children too; the game does not: here only the named bones go. (And it draws a whole side of
    a box at once: every side is a flat parallelogram on the picture.)"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        W, H = self.size
        self.zb, self.rgb = np.full((H, W), np.inf), np.zeros((H, W, 3), np.uint8)
        self.rgb[:] = self.bg[:3]

    def cube(self, c, skin, place, res=1):
        o, s, tex = c["origin"], c["size"], np.asarray(skin.convert("RGBA"))
        W, H = self.size
        light = np.array([-.45, .8, -.4]) / np.linalg.norm([-.45, .8, -.4])
        mid = np.array(place([o[k] + s[k] / 2 for k in range(3)]))
        for _, fx, fy, nu, nv, corner, du, dv in wg.face_frames(c):
            at = lambda a, b: np.array(place([o[k] + (corner[k] + a * du[k] + b * dv[k]) * s[k] for k in range(3)]))
            n = at(nu / 2, nv / 2) - mid
            n = n / (np.linalg.norm(n) or 1)
            cy, sy, cp, sp = self._c
            if -n[1] * sp + (-n[0] * sy + n[2] * cy) * cp > .02:
                continue
            f = .74 + .32 * max(0, float(n @ light))
            p, q, r = (np.array(self.cam(v)) for v in (at(0, 0), at(nu, 0), at(0, nv)))
            m = np.array([[q[0] - p[0], r[0] - p[0]], [q[1] - p[1], r[1] - p[1]]])
            if abs(np.linalg.det(m)) < 1e-6:
                continue
            inv, cs = np.linalg.inv(m), np.array([p, q, r, q + r - p])
            x0, x1 = max(0, int(cs[:, 0].min())), min(W - 1, int(cs[:, 0].max()) + 1)
            y0, y1 = max(0, int(cs[:, 1].min())), min(H - 1, int(cs[:, 1].max()) + 1)
            if x0 > x1 or y0 > y1:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5 - p[0], np.arange(y0, y1 + 1) + .5 - p[1])
            u, v = inv[0, 0] * X + inv[0, 1] * Y, inv[1, 0] * X + inv[1, 1] * Y
            inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
            col = tex[np.clip(fy + (v * nv).astype(int), 0, tex.shape[0] - 1), np.clip(fx + (u * nu).astype(int), 0, tex.shape[1] - 1)]
            D = p[2] + u * (q[2] - p[2]) + v * (r[2] - p[2])
            hit = inside & (col[..., 3] > 0) & (D < self.zb[y0:y1 + 1, x0:x1 + 1] - 1e-6)
            self.zb[y0:y1 + 1, x0:x1 + 1][hit] = D[hit]
            self.rgb[y0:y1 + 1, x0:x1 + 1][hit] = np.clip(col[..., :3][hit] * f, 0, 255).astype(np.uint8)

    def draw(self):
        return Image.fromarray(self.rgb).convert("RGBA")

    def mob(self, ident, anims=(), t=0.0, look=0, values=None, offset=(0, 0, 0), turn=0, scale=1.0):
        m, v = M.MOBS[ident], {"look": look, **(values or {})}
        bones, skin = M.scene_model(ident, look)
        pose = rm._pose_at([{**m["anims"][a], "bones": {b: {c: f if callable(f) else (lambda t, f=f: f) for c, f in ch.items()} for b, ch in m["anims"][a]["bones"].items()}}
                            for a in anims], t)
        gone = hidden(ident, v)
        bones = [{**b, "cubes": [] if b["name"] in gone else b["cubes"]} for b in bones]
        by = {b["name"]: b for b in bones}
        a = math.radians(turn)
        for b in bones:
            for c in b["cubes"]:
                def place(p, name=b["name"]):
                    x, y, z = rm._transform(by, name, p, pose)
                    x, y, z = x * scale, y * scale, z * scale
                    return [x * math.cos(a) + z * math.sin(a) + offset[0], y + offset[1], -x * math.sin(a) + z * math.cos(a) + offset[2]]
                self.cube(c, skin, place)


def one(ident, anims, t, text, look=0, values=None, size=(300, 330), zoom=3.6, yaw=-28, pitch=14, centre=(.5, .9)):
    s = Scene(yaw, pitch, zoom, size, centre)
    s.mob(ident, anims, t, look, values)
    return rm._label(s.draw(), text)


def mittens():
    st = lambda n, d=0, b=False: {"stage": n, "do": d, "blink": b}
    I = M.MITTENS
    pics = [one(I, ["sleep"], 1.0, "0: a snoring hill", values=st(0)), one(I, ["peek"], 0, "1: he opens an eye", values=st(1)),
            one(I, ["sit"], .2, "2: sits up and waves", values=st(2)), one(I, ["dance"], .4, "3: dances", values=st(3)), one(I, ["dance"], 1.2, "3: dances", values=st(3)),
            one(I, ["stand"], 0, "4: stands", values=st(4)), one(I, ["stand", "bow"], 1.0, "4: bows", values=st(4, 1)), one(I, ["stand", "walk"], .4, "5: walks", values=st(5, 2)),
            one(I, ["stand", "sneeze"], 1.05, "ah... ah...", values=st(4, 3)), one(I, ["stand", "sneeze"], 1.3, "TCHOO", values=st(4, 3)),
            one(I, ["stand"], 0, "from the front, blinking", values=st(4, 0, True), yaw=0, pitch=4), one(I, ["stand"], 0, "from behind", values=st(4), yaw=160)]
    rm._sheet(pics, 4).save(OUT / "winter_town_mittens.png")
    s = Scene(-14, 6, 7.5, (560, 520), (.5, 1.25))
    s.mob(I, ["stand"], 0, 0, st(4))
    s.draw().save(OUT / "winter_town_face.png")


def mobs():
    small = dict(size=(260, 260), zoom=5.4)
    pics = [one(M.PENGUIN, ["point"], .8, "Signpost penguin", 0, **small), one(M.PENGUIN, ["flip"], .3, "Grandma", 1, **small), one(M.PENGUIN, ["flip"], 1.9, "...too high", 1, zoom=3.4, size=(260, 260)),
            one(M.PENGUIN, ["flip"], 3.4, "...on her head", 1, **small), one(M.PENGUIN, ["idle"], 1, "Lodge clerk", 2, **small), one(M.PENGUIN, ["idle"], .4, "Cocoa cook", 3, **small),
            one(M.SCOOPS, ["scooping"], 2.1, "Scoops", 1, zoom=3.1, size=(260, 260)), one(M.SCOOPS, ["scooping"], .6, "Scoops digs", 1, zoom=3.1, size=(260, 260)),
            one(M.SNOWMAN, ["still"], 0, "a snowman?", values={"suit": 0}, zoom=4.4, size=(260, 260)), one(M.SNOWMAN, ["shuffle"], .15, "it shuffles", values={"suit": 0}, zoom=4.4, size=(260, 260)),
            one(M.SNOWMAN, ["pop"], .35, "poink!", values={"suit": 1}, zoom=3.6, size=(260, 260)), one(M.SNOWMAN, ["run"], .1, "he runs", values={"suit": 2}, zoom=4.4, size=(260, 260)),
            one(M.BALL, ["kick"], .1, "the runaway snowball", values={"legs": 5}, zoom=4.2, size=(260, 260)), one(M.BALL, [], 0, "from the side", values={"legs": 8}, yaw=70, zoom=4.2, size=(260, 260)),
            one(M.LIGHTS, [], 0, "pine lights", zoom=1.4, size=(260, 260))]
    rm._sheet(pics, 4).save(OUT / "winter_town_mobs.png")
    s = Scene(-14, 8, 2.0, (560, 300), (.5, .95))
    s.mob(M.AURORA, ["ripple"], .5, 2)
    s.draw().save(OUT / "winter_town_aurora.png")


def block_pics():
    pics = []
    for name, b in (("Lodge desk", M.desk_boxes()), ("Snowballs", M.pile_boxes()), ("Log seat", M.seat_boxes()), ("Pretend fire", M.fire_boxes()), ("Cocoa counter", M.cocoa_boxes()),
                    ("Snow cones", M.cone_boxes()), ("Pancakes", M.pancake_boxes()), ("Snow cannon", M.cannon_boxes()), ("Signpost", M.post_boxes()), ("Cocoa table", M.mugs_boxes())):
        img, _, _ = blocks.texture(b)
        s = Scene(-32, 24, 8, (240, 260), (.5, .82))
        for c in b:
            by = {"b": {"name": "b", "parent": None, "pivot": c.get("pivot", [0, 0, 0]), "rotation": c.get("rotation", [0, 0, 0]), "cubes": []}}
            s.cube(c, img, lambda p, by=by: rm._transform(by, "b", p, None))
        pics.append(rm._label(s.draw(), name))
    rm._sheet(pics, 5).save(OUT / "winter_town_blocks.png")


def icons():
    items = [(k, M.icon(k)) for k in M.PICTURES] + [(M.NAMES[i], M.treat_icon(i)) for i in M.COCOA + M.CONES]
    sheet = Image.new("RGBA", (6 * 130, 130 * ((len(items) + 5) // 6)), (190, 200, 210, 255))
    d = ImageDraw.Draw(sheet)
    for i, (n, im) in enumerate(items):
        x, y = i % 6 * 130, i // 6 * 130
        big = im.resize((96, 96), NEAREST)
        sheet.paste(big, (x + 16, y + 20), big)
        d.text((x + 4, y + 4), n[:21], fill=(0, 0, 0, 255))
    sheet.save(OUT / "winter_town_icons.png")


def plans(only=None):
    import preview_park_thrill as PT
    from park.things import winter_town as T
    from park.common import hexc
    PT.COLOURS.update({"snow": "f4faff", "packed_ice": "9cc4f8", "blue_ice": "74a8f4", "spruce_planks": "72542f", "spruce_log": "3f2d18", "spruce_stairs": "72542f", "spruce_slab": "72542f",
                       "stripped_spruce_log": "7c5e38", "spruce_leaves": "3f6a48", "glass": "c8ecf4", "stone_bricks": "7c7c7c", "cobblestone": "808080", "red_carpet": "b02e26", "red_wool": "b02e26",
                       "blue_wool": "3c44aa", "light_blue_wool": "3ab3da", "dark_oak_log": "3c2e1a", "dark_oak_planks": "432b14", "dark_oak_stairs": "432b14", "orange_stained_glass": "f08a28",
                       "yellow_stained_glass": "f0d840", "light_blue_stained_glass": "8cc8f0", "shroomlight": "f7a850", "glowstone": "f8d880", "lodge_desk": "b07a40", "snowball_pile": "e4eef8", "log_seat": "c04038",
                       "pretend_fire": "ff9a28", "cocoa_counter": "8a4a2c", "snow_cone_counter": "a8dcf8", "pancake_counter": "c8a8f0", "snow_cannon": "3f8ff0", "penguin_signpost": "8a6238",
                       "cocoa_mugs": "c98f52", "ride_sign": "2f7fd0", "spruce_fence": "72542f", "smooth_quartz": "f4f1e6", "brown_concrete": "603c20", "pink_concrete": "d5658e", "white_wool": "f4f4f4",
                       "honey_block": "f0a030", "brown_terracotta": "4d3323", "terracotta": "985e43", "stone_brick_stairs": "7c7c7c", "sea_lantern": "cfe8e0", "yellow_wool": "f8c627", "white_carpet": "f4f4f4", "orange_terracotta": "c07038", "yellow_terracotta": "e0a040", "black_concrete": "101018", "black_wool": "181820", "purple_wool": "8a3ac0", "magenta_wool": "c050b8", "light_blue_carpet": "3ab3da", "gold_block": "f8d838", "smoker": "505050", "barrel": "806040", "lime_wool": "70c030", "pink_wool": "f0a0c0", "white_concrete": "f0f2f4"})
    from preview_park_slides import THIN, plan_boxes
    THIN.update({"spruce_fence": THIN["birch_fence"], "log_seat": (0, 1, .2, .8), "cocoa_mugs": (.15, .85, .15, .85), "penguin_signpost": (.3, .7, .3, .7), "ride_sign": (.15, .85, .4, .6)})
    rows = []
    for t in T.THINGS:
        if only and t["key"] not in only:
            continue
        bx, solids = plan_boxes(t), []
        for m in t["mobs"]:
            values = {"stage": 3, "do": 0, "lit": 1, **{k.split(":")[1]: v for k, v in (m.get("props") or {}).items()}}
            if "mittens" in t and m["id"] == M.MITTENS:
                m, values = {**m, "at": t["mittens"]["beside"]}, {**values, "stage": 4}
            if m["id"] in M.MOBS:
                solids += mob_solids(M, m, values, rm)
        w, d = t["size"]
        hi = max(b[4] for b in bx)
        views = []
        for turn, tilt, cut in ((-32, 30, None), (150, 30, None), (-20, 58, t.get("cut", 4))):
            some = [b for b in bx if cut is None or b[1] < cut]
            k = max(9, min(26, (420 if not only else 520) / (w + d)))
            v = PT.View(turn, tilt, k, (-2, 0, -3, w + 2, max(5, hi if cut is None else cut), d + 2))
            for x in range(-2, w + 2):
                for z in range(-3, d + 2):
                    v.box((x, -.1, z, x + 1, 0 if 0 <= x < w and 0 <= z < d else 1, z + 1, hexc("e6f0fa" if (x + z) % 2 else "dce8f4")))
            for b in some:
                v.box(b)
            for c, col in solids:
                if cut is None or min(p[1] for p in c) < cut + 2:
                    v.solid(c, col)
            if cut is not None:
                for p in t.get("nodes") or t.get("mittens", {}).get("stroll", []):
                    v.box((p[0] - .1, p[1] + .1, p[2] - .1, p[0] + .1, p[1] + .5, p[2] + .1, (230, 40, 200)))
                for sp in t["spots"]:
                    p = sp["at"] if isinstance(sp, dict) else sp
                    v.box((p[0] - .15, p[1], p[2] - .15, p[0] + .15, p[1] + 1, p[2] + .15, (255, 140, 0)))
            ex, ez = t["enter"]
            v.box((ex, 1, ez, ex + 1, 1.1, ez + 1, (60, 200, 60)))
            views.append(v.picture().convert("RGBA"))
        rows.append((t, views))
    H = [max(v.height for v in vs) + 18 for _, vs in rows]
    sheet = Image.new("RGBA", (max(sum(v.width + 8 for v in vs) for _, vs in rows), sum(H)), (255, 255, 255, 255))
    y, dr = 0, ImageDraw.Draw(sheet)
    for (t, vs), h in zip(rows, H):
        x = 0
        dr.text((4, y + 2), f"{t['name']}  {t['size'][0]} x {t['size'][1]}", fill=(0, 0, 0, 255))
        for v in vs:
            sheet.paste(v, (x, y + 16))
            x += v.width + 8
        y += h
    sheet.save(OUT / ("winter_town_plans.png" if not only else "winter_town_plan_only.png"))


def mob_solids(M, m, values, rm):
    """A mob's boxes as solids in the plan's own blocks: a mob with yaw 180 looks to the front (-z), as its model does."""
    ident, look = m["id"], values.get("look", 0)
    mm = M.MOBS[ident]
    bones, boxes = mm["model"](look)
    bl = M.bone_list(bones, [{**b, "uv": 0} for b in boxes])
    by = {b["name"]: b for b in bl}
    anim = {M.MITTENS: ["sleep", "peek", "sit", "dance", "stand", "stand"][values.get("stage", 0)], M.SCOOPS: "scooping", M.PENGUIN: ["point", "flip", "idle", "idle"][look], M.AURORA: None}.get(ident)
    pose = rm._pose_at([mm["anims"][anim]], .4) if anim else None
    gone, k = hidden(ident, values), mm.get("scale", 1.0)
    k = k if isinstance(k, float) else 1.0
    a, (ox, oy, oz), out = math.radians(m.get("yaw", 180) - 180), m["at"], []
    for b in boxes:
        if b["bone"] in gone:
            continue
        o, s, c = b["origin"], b["size"], b["paint"]
        if callable(c):
            W, H = max(1, math.ceil(s[0])), max(1, math.ceil(s[1]))
            c = c("front", W // 2, H // 2, W, H)
        if len(c) == 4 and c[3] == 0:
            c = (200, 160, 60)
        cs = []
        for x in (o[0], o[0] + s[0]):
            for y in (o[1], o[1] + s[1]):
                for z in (o[2], o[2] + s[2]):
                    p = [q * k / 16 for q in rm._transform(by, b["bone"], [x, y, z], pose)]
                    cs.append((ox + p[0] * math.cos(a) - p[2] * math.sin(a), oy + p[1], oz + p[0] * math.sin(a) + p[2] * math.cos(a)))
        out.append((cs, c[:3]))
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    only = None
    if "--only" in args:
        only = args[args.index("--only") + 1].split(",")
        args = args[:args.index("--only")]
    parts = {"mittens": mittens, "mobs": mobs, "blocks": block_pics, "icons": icons, "plans": lambda: plans(only)}
    for k in args or parts:
        parts[k]()
        print("drew", k)
