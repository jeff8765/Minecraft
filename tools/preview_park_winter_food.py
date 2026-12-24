"""Pictures of the module winter_food (tools/park/things/winter_food.py): the three cooks and their counters, the food places as planned,
the kits and the treats.

Usage: python tools/preview_park_winter_food.py  ->  ParkAddon/design/winter_food_mobs.png, winter_food_plans.png, winter_food_icons.png
"""
from PIL import Image

import preview_park_thrill as PT
import preview_park_winter_town as P  # (its scene, sheet and plans)
from ocean import restaurant_models as rm
from park import blocks, winter_food_models as F, winter_town_models as M
from park.things import winter_food as WF, winter_town as T

M.MOBS.update(F.MOBS)
SMALL = dict(size=(260, 260), zoom=5.4)


def mobs():
    pics = [P.one(F.TOASTY, ["toast"], .5, "Toasty", **SMALL), P.one(F.GINGER, ["bake"], .8, "Ginger", **SMALL),
            P.one(F.PUFF, ["cook"], .3, "Puff", **SMALL), P.one(F.PUFF, ["cook"], 2.5, "PUFF!", yaw=-60, **SMALL)]
    for name, boxes in (("Toasting fire", F.toast_boxes()), ("Gingerbread", F.ginger_boxes()), ("Noodles", F.noodle_boxes())):
        img, _, _ = blocks.texture(boxes)
        s = P.Scene(-32, 24, 8, (260, 260), (.5, .82))
        for c in boxes:
            by = {"b": {"name": "b", "parent": None, "pivot": c.get("pivot", [0, 0, 0]), "rotation": c.get("rotation", [0, 0, 0]), "cubes": []}}
            s.cube(c, img, lambda p, by=by: rm._transform(by, "b", p, None))
        pics.append(rm._label(s.draw(), name))
    rm._sheet(pics, 4).save(P.OUT / "winter_food_mobs.png")


def icons():
    items = [F.icon(k) for k in F.PICTURES] + [F.treat_icon(i) for i in F.NAMES]
    sheet = Image.new("RGBA", (70 * len(items), 80), (190, 200, 210, 255))
    for i, im in enumerate(items):
        big = im.resize((64, 64), Image.NEAREST)
        sheet.paste(big, (i * 70 + 3, 8), big)
    sheet.save(P.OUT / "winter_food_icons.png")


def plans():
    PT.COLOURS.update({"toast_fire": "ff9a28", "gingerbread_counter": "b5713a", "noodle_counter": "c8302a", "brown_terracotta": "4d3323", "hardened_clay": "985e43",
                       "lime_wool": "70b919", "pink_wool": "ed8dac", "orange_wool": "f07613", "brick_block": "966153", "black_concrete": "08090d", "orange_terracotta": "a15325", "yellow_terracotta": "ba8523"})
    keep, T.THINGS = T.THINGS, WF.THINGS
    P.plans([t["key"] for t in WF.THINGS])
    T.THINGS = keep
    (P.OUT / "winter_town_plan_only.png").replace(P.OUT / "winter_food_plans.png")


if __name__ == "__main__":
    mobs(), icons(), plans()
    print("drew winter_food_mobs.png, winter_food_icons.png, winter_food_plans.png")
