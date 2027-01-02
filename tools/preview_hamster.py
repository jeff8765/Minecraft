"""Pictures of the Hamster Habitat's things.  python tools/preview_hamster.py [rooms hamsters poses robbers food blocks]  ->  HamsterAddon/design/*.png"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402
from hamster import foods, me, mobs, parts, render, rooms, rules, toys  # noqa: E402
from ocean import restaurant_models as rm  # noqa: E402
from park.common import Pack  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "HamsterAddon" / "design"


def sheet(pics, cols, path):
    rm._sheet([rm._label(im, name) for im, name in pics], cols).convert("RGB").save(OUT / path)


BG = (214, 230, 238, 255)


def rooms_():
    sheet([(render.room_picture(r, 130, True, BG), r["name"]) for r in rooms.ROOMS], 4, "rooms.png")


def tubes():
    pics = []
    for t in rooms.TUBES:
        im = Image.new("RGBA", (130, 130), BG)
        im.alpha_composite(render.tube_picture(t, 120), (5, 5))
        pics.append((im, t["name"]))
    sheet(pics, 5, "tubes.png")


def hamsters():
    m = mobs.hamster_model()
    pics = [(render.hamster_picture(i, "stand", .4, 170, model=m, bg=BG), lk["name"]) for i, lk in enumerate(mobs.LOOKS)]
    pics.append((render.hamster_picture(0, "stand", .4, 170, model=m, bg=BG, dirty=True), "dirty"))
    sheet(pics, 8, "hamsters.png")


def odd():
    m = mobs.hamster_model()
    looks = [lk["key"] for lk in mobs.LOOKS]
    pics = [(render.hamster_picture(looks.index(a["key"]) if a["tell"] == "color" else 0, "stand", .4, 170, model=m, bg=BG, item=a["key"] if a["tell"] == "item" else None), a["name"]) for a in rules.ANOMALIES if a["tell"] != "name"]
    pics += [(render.hamster_picture(0, p, .15, 170, yaw=-60, model=m, bg=BG, item=i), f"{i} {p}") for i, p in (("tnt", "sleep"), ("sword", "walk"), ("bag", "sit"), ("glasses", "eat"))]
    for im, name in ((parts.glass_icon(), "glass"), (parts.name_icon(), "name"), (parts.unknown_icon(m), "unknown")):
        big = Image.new("RGBA", (170, 170), BG)
        big.alpha_composite(im.convert("RGBA").resize((128, 128), Image.NEAREST), (21, 30))
        pics.append((big, name))
    sheet(pics, 5, "anomalies.png")


def toys_():
    sheet([(render.toy_picture(t, 220, BG), t["name"]) for t in toys.TOYS], 5, "toys.png")


def poses():
    m = mobs.hamster_model()
    sheet([(render.hamster_picture(4, p, .15, 170, yaw=-60, model=m, bg=BG), p) for p in rules.POSES], 8, "poses.png")


def me_():
    """The player as a hamster (its own model), its paw in first person, the paw sign."""
    bones, skins = me.bones(), mobs.hamster_model()[1]
    an = me.renamed(mobs.hamster_anims())
    pics = []
    for i, h in enumerate(rules.HAMSTERS):
        hide = {me.own(b) for b, keys in mobs.EXTRA.items() if h["key"] not in keys}
        sc = rm.Scene(yaw=-40, pitch=12, zoom=7, size=(170, 170), centre=(.5, .84))
        sc.model(bones, skins[i * 2], rm._pose_at([an[me.MOVES[i % len(me.MOVES)]]], .15), hide)
        pics.append((sc.draw(), f"{h['name']} {me.MOVES[i % len(me.MOVES)]}"))
    b, s = me.sign_model()
    sc = rm.Scene(yaw=-25, pitch=10, zoom=9, size=(170, 170), centre=(.5, .92))
    sc.model(b, s[0], {}, ())
    pics.append((sc.draw(), "paw sign"))
    arm = [{"parent": None, "rotation": (0, 0, 0), "cubes": [], **x} for x in me.arm_geometry()["minecraft:geometry"][0]["bones"]]
    for i in (0, 4):
        sc = rm.Scene(yaw=-25, pitch=10, zoom=9, size=(170, 170), centre=(.8, 1.4))
        sc.model(arm, me.arm_skin(rules.HAMSTERS[i]), {}, ())
        pics.append((sc.draw(), f"paw {rules.HAMSTERS[i]['key']}"))
    sheet(pics, 8, "me.png")


def robbers():
    pics = []
    b, s = mobs.man_model()
    an = mobs.man_anims()
    for i, lk in enumerate(mobs.MEN):
        for pose in ("walk", "carry"):
            sc = rm.Scene(yaw=-30, pitch=10, zoom=5, size=(170, 230), centre=(.5, .88))
            sc.model(b, s[i], rm._pose_at([an["grow"], an[pose]], .2, {"v.size": lk.get("size", 1.0)}), mobs.man_hidden(lk))
            pics.append((sc.draw(), f"{lk['key']} {pose}"))
    b, s = mobs.wheel_model()
    for yaw in (-50, 60):
        sc = rm.Scene(yaw=yaw, pitch=15, zoom=4, size=(170, 230), centre=(.5, .85))
        sc.model(b, s[0], {}, ())
        pics.append((sc.draw(), "wheel"))
    sheet(pics, 7, "robbers.png")


def food():
    pics = [(foods.draw(f["key"]), f["name"]) for f in foods.FOODS]
    pics += [(fn(), name) for name, fn in (("kit", parts.kit_icon), ("handbook", parts.book_icon), ("sponge", parts.sponge_icon), ("hammer", parts.hammer_icon), ("blaster", parts.blaster_icon), ("lock", lambda: parts.lock_icon("ffd23f")))]
    out = []
    for icon, name in pics:
        im = Image.new("RGBA", (96, 110), BG)
        im.alpha_composite(icon.resize((80, 80), Image.NEAREST), (8, 24))
        out.append((im, name))
    sheet(out, 6, "food_and_tools.png")


def blocks():
    got = []
    parts.blocks.add = lambda p, i, n, boxes, **k: got.append((i.split(":")[1], boxes))      # (this process only makes pictures)
    parts.build_blocks(NoFiles())
    pics = []
    for name, boxes in got:
        im = Image.new("RGBA", (130, 140), BG)
        im.alpha_composite(parts.block_icon(boxes).resize((120, 120), Image.BICUBIC), (5, 18))
        pics.append((im, name))
    sheet(pics, 8, "blocks.png")


class NoFiles(Pack):
    def __init__(self):
        super().__init__(OUT, OUT)

    def json(self, path, data):
        pass


SHEETS = {"odd": odd, "me": me_, "tubes": tubes, "toys": toys_, "rooms": rooms_, "hamsters": hamsters, "poses": poses, "robbers": robbers, "food": food, "blocks": blocks}


def one(name):
    SHEETS[name]()
    return name


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(min(4, len(SHEETS))) as ex:
        print("made:", ", ".join(ex.map(one, sys.argv[1:] or SHEETS)), "in", OUT)
