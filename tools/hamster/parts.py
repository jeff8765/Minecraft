"""Our own blocks and items, their pictures and the little particles. A block's front is -z (see tools/park/blocks.py)."""
import math

from concurrent.futures import ProcessPoolExecutor
from functools import partial

from PIL import Image, ImageDraw

from park import blocks
from park.common import hexc, outline, shade

from . import mobs, render, rooms, rules, toys

c = hexc
FREE = {"minecraft:loot": "loot_tables/park/%s.json"}


def b(x, y, z, w, h, d, paint, **more):
    return {"origin": (x, y, z), "size": (w, h, d), "paint": c(paint) if isinstance(paint, str) else paint, **more}


def lit(colour, grain=10):
    k = c(colour)

    def paint(face, x, y, w, h):
        return shade(k, {"top": 10, "bottom": -18, "back": -8}.get(face, -2) + ((x * 7 + y * 13) % 5 - 2) * grain / 10)
    return paint


def port_paint(face, x, y, w, h):
    """A round hatch with a big plus on it."""
    r = math.hypot(x - 7.5, y - 7.5)
    if (abs(x - 7.5) < 1.6 and abs(y - 7.5) < 4.6) or (abs(y - 7.5) < 1.6 and abs(x - 7.5) < 4.6):
        return c("ffffff")
    if r < 6.6:
        return c("4fc45a") if r < 5.6 else c("3a9c45")
    return c("ffd23f") if r < 7.9 else c("f0b52a")


def straw(face, x, y, w, h):
    return shade(c("e0bb62"), ((x * 5 + y * 3) % 7 - 3) * 7)


def face_paint(main, belly):
    """A hamster's face on the front of a box."""
    def paint(face, x, y, w, h):
        if face == "front":
            if y in (h // 2 - 2, h // 2 - 1) and x in (1, 2, w - 3, w - 2):
                return c("17141c")
            if abs(x - (w - 1) / 2) < 1 and y == h // 2:
                return c("f08aa0")
            if y >= h // 2:
                return c(belly)
        return shade(c(main), {"top": 12, "bottom": -18}.get(face, 0) + ((x * 3 + y * 5) % 4 - 1.5) * 4)
    return paint


def little_hamster(main, belly, y=0, pink="f3b3b0"):
    return [b(-5, y, -4, 10, 9, 10, face_paint(main, belly)), b(-4, y + 2, -7.5, 8, 7, 4, face_paint(main, belly)), b(-4.6, y + 8, -5, 3, 3, 1, pink), b(1.6, y + 8, -5, 3, 3, 1, pink), b(-1, y + 3, 6, 2, 2, 1, pink)]


def screen_paint(face, x, y, w, h):
    """The film: a hamster chases a giant seed."""
    if face != "front":
        return c("26262c")
    if x in (0, w - 1) or y in (0, h - 1):
        return c("17171c")
    if y > h - 5:
        return c("6fc24a")
    if math.hypot(x - 8, y - 9) < 4.2:
        return c("17141c") if (x, y) in ((6, 8), (7, 8)) else c("e8a050")
    if math.hypot((x - 19) * 1.5, y - 9) < 4:
        return c("33302e") if x % 2 else c("d8d4cc")
    return c("8fd3ff") if math.hypot(x - 24, y - 3) > 2.4 else c("ffe36e")


def computer_boxes():
    def monitor(face, x, y, w, h):
        if face == "front" and 0 < x < w - 1 and 0 < y < h - 1:
            if math.hypot(x - (w - 1) / 2, y - (h - 1) / 2 - .5) < 3.1:
                return c("17141c") if y == h // 2 - 1 and x in (w // 2 - 2, w // 2 + 1) else c("e8a050")
            return c("9fe0ff")
        return c("fff2dc")
    return [b(-8, 0, -4, 16, 2, 12, blocks.wood(c("c9924a"))), b(-7, 2, -3, 14, 7, 10, blocks.wood(c("d9a860"))), b(-8, 9, -5, 16, 2, 13, blocks.wood(c("c9924a"))), b(-6, 12, 0, 12, 10, 3, monitor), b(-2, 11, 0, 4, 1, 3, "8a8f98"),
            b(-5, 11, -4, 8, 1, 3, lambda f, x, y, w, h: c("ffffff") if (x + y) % 2 else c("c9cfd4")), b(5, 11, -3, 2, 3, 2, "e8463c")]


def arcade_boxes():
    """An arcade game: the front is -z."""
    side = lambda f, x, y, w, h: c("ffd23f") if f in ("left", "right") and (x + y) % 9 < 2 else c("8a3fd0")

    def game(face, x, y, w, h):
        if face != "front":
            return c("26262c")
        if x in (0, w - 1) or y in (0, h - 1):
            return c("26262c")
        if y == h - 2:
            return c("8fe06a") if abs(x - w // 2) < 2 else c("17142c")
        return c(["ff5a5a", "ffe04a", "5fd06a"][y // 2 % 3]) if y % 2 and x % 3 == 1 and y < 6 else c("17142c")
    return [b(-7, 0, -5, 14, 10, 13, side), b(-7, 10, -6, 14, 2, 14, "26262c"), b(-7, 12, 0, 14, 12, 8, side), b(-6, 12.5, -.6, 12, 9, .6, game), b(-7, 22, -4, 14, 5, 12, lambda f, x, y, w, h: c("ff6fb5") if f == "front" and (x + y) % 3 else c("ffd23f")),
            b(-4, 12, -5, 1, 3, 1, "c9cfd4"), b(-4.5, 14.5, -5.5, 2, 2, 2, "e8463c"), b(1, 12, -5, 2, 1, 2, "ffe04a"), b(4, 12, -5, 2, 1, 2, "5fd06a")]


def phone_icon():
    im, d = pic()
    d.rounded_rectangle([3, 0, 12, 15], 1, fill=c("26262c")), d.rectangle([4, 2, 11, 12], fill=c("8fe0ff")), d.rectangle([5, 3, 9, 5], fill=c("ffffff")), d.rectangle([7, 7, 10, 9], fill=c("5fd06a")), d.point([(7, 14), (8, 14)], fill=c("c9cfd4"))
    d.point([(6, 4), (8, 4)], fill=c("8d96a3"))
    return outline(im)


def patch_boxes(kind, ripe):
    out = [b(-8, 0, -8, 16, 4, 16, lambda f, x, y, w, h: shade(c("6b4a2c"), -14 if f == "top" and y % 5 == 0 else ((x * 3 + y * 7) % 5 - 2) * 4))]
    green = lit("4fae45", 30)
    for i, (x, z) in enumerate(((-5, -5), (3, -4), (-4, 3), (4, 4))):
        out.append(b(x - 2, 4, z - 1, 4, 4 if ripe else 2, 1, green))
        out.append(b(x - .5, 4, z - 2.5, 1, 5 if ripe else 3, 4, green))
        if ripe and kind == "veg":
            out.append(b(x - 1.5, 4, z + 1, 3, 3, 3, ["ff8a1f", "e8382f", "8fd04a", "ffd23f"][i]))
        elif ripe:
            out += [b(x + 1, 6, z - 2, 2, 2, 2, ["ef2f45", "3f5fd0"][i % 2]), b(x - 2, 5, z + 1, 2, 2, 2, ["ef2f45", "3f5fd0"][i % 2])]
    return out


def branch_boxes(ripe):
    leaf = lambda f, x, y, w, h: shade(c("4a8a2a"), ((x * 7 + y * 11) % 9 - 4) * 7) if (x * 5 + y * 3) % 7 else (0, 0, 0, 0)
    out = [b(-8, 10, -8, 16, 6, 16, leaf), b(-1, 8, -1, 2, 8, 2, "7a5a2a")]
    for x, z in ((-5, -4), (3, -5), (-3, 4), (5, 3)) if ripe else ():
        out += [b(x - 1.5, 5, z - 1.5, 3, 4, 3, "a8622a"), b(x - 2, 9, z - 2, 4, 1, 4, "e0bd8a")]
    return out


def maker_boxes(ripe):
    out = [b(-8, 0, -8, 16, 8, 16, lambda f, x, y, w, h: c("9aa4ab") if x in (0, w - 1) or y in (0, h - 1) else (c("5fd06a") if ripe else c("e8463c")) if f == "front" and 2 <= x <= 4 and 2 <= y <= 4 else c("dfe4e8")),
           b(-6, 8, -6, 12, 1, 12, "c9cfd4"), b(-7, 8, 5, 2, 8, 2, "9aa4ab"), b(-7, 14, -1, 2, 2, 6, "9aa4ab")]
    return out + ([b(-4, 9, -4, 8, 5, 8, cheese)] if ripe else [])


def cheese(face, x, y, w, h):
    return c("d9a020") if (x * 5 + y * 7) % 23 in (0, 1, 5) else shade(c("ffcf3a"), 10 if face == "top" else 0)


def ball_boxes():
    cols = ["ff5a5a", "ffd23f", "4fa8f0", "5fd06a", "ff6fb5", "b07ae8", "ff9f3a"]
    return [b(-8, 0, -8, 16, 6, 16, lambda f, x, y, w, h: c(cols[(x // 4 * 3 + y // 4 * 5) % 7]))] + \
           [b(-8 + 4 * i, 6, -8 + 4 * j, 4, 3 + (i * 3 + j * 5) % 4, 4, lit(cols[(i * 3 + j * 5) % 7])) for i in range(4) for j in range(4)]


def water(a_top, a_side, colour="6fc0f5"):
    return lambda f, x, y, w, h: (*shade(c(colour), 14 if (x * 3 + y * 5) % 11 == 0 else 0)[:3], a_top if f in ("top", "bottom") else a_side)


def build_blocks(pack):
    none = {"category": "none"}
    add = lambda key, name, boxes, **more: blocks.add(pack, f"hamster:{key}", name, boxes, **{**none, **more})
    add("port", "Build Hatch", [b(-8, 0, -8, 16, 16, 16, port_paint)], light=6, sound="stone")
    add("computer", "Habitat Computer", computer_boxes(), turn=True, light=6)
    add("nest", "Hamster Nest", [b(-8, 0, -8, 16, 1, 16, straw), b(-8, 1, -8, 16, 4, 3, straw), b(-8, 1, 5, 16, 4, 3, straw), b(-8, 1, -5, 3, 4, 10, straw), b(5, 1, -5, 3, 4, 10, straw), b(-5, 1, -5, 10, 1, 10, "ffd9e4")], sound="grass",
        collision={"origin": [-8, 0, -8], "size": [16, 4, 16]})
    rim = lit("e8463c")
    for n, (key, name) in enumerate((("bowl", "Food Bowl"), ("bowl_some", "Food Bowl"), ("bowl_full", "Food Bowl"))):
        food = [b(-5, 1, -5, 10, [1, 3, 4][n], 10, lambda f, x, y, w, h, n=n: c("b8302a") if n == 0 else c(["ff8a1f", "8fd04a", "ffd23f", "a8622a", "ef2f45"][(x // 2 * 3 + y // 2 * 7) % 5]))]
        if n == 2:
            food += [b(-3, 5, -3, 3, 2, 3, "ff8a1f"), b(1, 5, 0, 3, 2, 2, "ffcf3a"), b(-2, 5, 2, 2, 2, 2, "8fd04a")]
        add(key, name, [b(-7, 0, -7, 14, 1, 14, rim), b(-7, 1, -7, 14, 4, 2, rim), b(-7, 1, 5, 14, 4, 2, rim), b(-7, 1, -5, 2, 4, 10, rim), b(5, 1, -5, 2, 4, 10, rim), *food], sound="stone", collision={"origin": [-7, 0, -7], "size": [14, 5, 14]})
    add("bottle", "Water Bottle", [b(-3, 5, 1, 6, 10, 6, lambda f, x, y, w, h: c("d8f2ff") if y < 3 else c("8fd0f0")), b(-3, 15, 1, 6, 1, 6, "3f9be8"), b(-1, 3, 2, 2, 2, 2, "3f9be8"), b(-.5, 1.5, -1, 1, 2, 4, "c9cfd4")], turn=True, sound="glass")
    add("bubbles", "Bubble Bath", [b(-8, 0, -8, 16, 9, 16, water(255, 255, "8fd0f5"))] + [b(x, 9, z, s, 2 + (x + z) % 3, s, lambda f, i, j, w, h: c("ffffff") if (i + j) % 3 else c("d8f0ff"))
        for x, z, s in ((-8, -8, 5), (-2, -7, 6), (4, -8, 4), (-7, -2, 6), (1, 0, 6), (-5, 4, 4), (4, 4, 4), (-1, 5, 3))], collision=False, sound="slime")
    add("puddle", "Warm Water", [b(-8, 0, -8, 16, 7, 16, water(190, 60))], collision=False, material="blend", sound="slime")
    add("shower", "Shower", [b(-1, 13, -1, 2, 3, 2, "9aa4ab"), b(-5, 11, -5, 10, 2, 10, lambda f, x, y, w, h: c("6fc0f5") if f == "bottom" and (x + y) % 2 else c("dfe4e8"))], sound="metal")
    add("balls", "Ball Pit", ball_boxes(), collision=False, sound="cloth")
    for key, kind, name in (("veg_patch", "veg", "Vegetable Patch"), ("berry_patch", "fruit", "Fruit Patch")):
        for ripe in (False, True):
            add(key + ("_ripe" if ripe else ""), name + (" (ripe!)" if ripe else ""), patch_boxes(kind, ripe), sound="grass", collision={"origin": [-8, 0, -8], "size": [16, 4, 16]})
    for ripe in (False, True):
        add("nut_branch" + ("_ripe" if ripe else ""), "Nut Branch" + (" (ripe!)" if ripe else ""), branch_boxes(ripe), sound="grass")
        add("cheese_maker" + ("_ripe" if ripe else ""), "Cheese Maker" + (" (ready!)" if ripe else ""), maker_boxes(ripe), sound="metal", turn=True, light=7 if ripe else 0)
    add("cheese_block", "Cheese", [b(-8, 0, -8, 16, 16, 16, cheese)], sound="cloth", category="items")
    add("disco_ball", "Disco Ball", [b(-1, 13, -1, 2, 3, 2, "9aa4ab"), b(-5, 2, -5, 10, 10, 10, lambda f, x, y, w, h: c(["ffffff", "c9d8ff", "ffd0f0", "9aa8d8", "fff0b0"][(x // 2 * 3 + y // 2 * 7) % 5])), b(-3, 1, -3, 6, 12, 6, "e8e8ff"), b(-6, 4, -3, 12, 6, 6, "dfe4ff"), b(-3, 4, -6, 6, 6, 12, "dfe4ff")],
        light=10, collision=False, sound="glass", category="items")
    add("big_screen", "Movie Screen", [b(-14, 0, 4, 28, 18, 2, screen_paint)], turn=True, light=9, sound="metal")
    add("arcade", "Arcade Game", arcade_boxes(), turn=True, light=8, sound="metal")
    add("statue", "Golden Hamster Statue", little_hamster("ffc82a", "ffe98a", pink="e8a81f"), turn=True, light=5, sound="metal", category="items")
    # ---- the safety blocks: you place these yourself, and they drop themselves
    own = lambda key: {"minecraft:loot": f"loot_tables/park/{key}.json"}
    safe = lambda key, name, boxes, **more: (blocks.add(pack, f"hamster:{key}", name, boxes, components=own(key), **more), pack.json(pack.bp / f"loot_tables/park/{key}.json", {
        "pools": [{"rolls": 1, "entries": [{"type": "item", "name": f"hamster:{key}", "weight": 1}]}]}))
    safe("alarm", "Squeaky Alarm", [b(-5, 0, -5, 10, 2, 10, "f4f4ee"), b(-4, 2, -4, 8, 7, 8, lit("e8463c")), b(-2, 9, -2, 4, 2, 4, "ffd23f"), b(-3, 4, -5, 6, 3, 1, "26262c")], turn=True, light=4, sound="metal")
    safe("honey_mat", "Honey Mat", [b(-8, 0, -8, 16, 1, 16, lambda f, x, y, w, h: c("ffd76a") if (x * 5 + y * 3) % 13 < 2 else c("c97a10") if (x // 4 + y // 4) % 3 == 0 else c("f0a020"))], collision=False, sound="honey_block",
         selection={"origin": [-8, 0, -8], "size": [16, 2, 16]})
    safe("camera", "Security Camera", [b(-1, 0, -1, 2, 11, 2, "8d96a3"), b(-3, 0, -3, 6, 1, 6, "5a606a"), b(-3, 10, -6, 6, 5, 10, lit("f4f4ee")), b(-2, 11, -7, 4, 3, 1, lambda f, x, y, w, h: c("3f9be8") if x in (1, 2) and y == 1 else c("17171c")), b(1, 15, 1, 1, 1, 1, "ff2f2f")], turn=True, sound="metal")
    safe("cannon", "Seed Cannon", [b(-6, 0, -6, 12, 3, 12, lit("6b4a2c")), b(-2, 3, -2, 4, 4, 4, "8d96a3"), b(-3, 6, -8, 6, 6, 13, lit("4fae45")), b(-2, 7, -8.5, 4, 4, 1, "17171c"), b(-4, 12, -1, 8, 4, 6, lambda f, x, y, w, h: c("33302e") if f == "top" and (x + y) % 2 else c("ffd23f"))], turn=True, sound="metal")
    safe("decoy", "Toy Hamster", [*little_hamster("ff9fc0", "ffffff"), b(-.5, 9, 0, 1, 2, 1, "c9cfd4"), b(-2, 11, 0, 4, 2, 1, "ffd23f")], turn=True, sound="cloth")


# ================================================================ items and pictures
def pic(size=16):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def kit_icon():
    im, d = pic()
    d.rectangle([1, 6, 14, 14], fill=c("c9924a")), d.rectangle([1, 6, 14, 8], fill=c("e0b06a")), d.rectangle([7, 6, 8, 14], fill=c("ff9f3a"))
    d.polygon([(2, 5), (7, 1), (8, 1), (13, 5)], fill=c("e8463c")), d.ellipse([5, 9, 10, 14], fill=c("fff2dc")), d.ellipse([6, 10, 9, 13], fill=c("4a4032"))
    return outline(im)


def book_icon():
    im, d = pic()
    d.rectangle([2, 1, 13, 14], fill=c("ff9f3a")), d.rectangle([2, 1, 4, 14], fill=c("c96a10")), d.rectangle([12, 2, 13, 13], fill=c("fff8e6"))
    d.ellipse([6, 5, 11, 11], fill=c("ffe2b8")), d.point([(7, 7), (10, 7)], fill=c("17141c")), d.point((8, 9), fill=c("f08aa0")), d.point([(6, 4), (11, 4)], fill=c("ffe2b8"))
    return outline(im)


def sponge_icon():
    im, d = pic()
    d.rounded_rectangle([1, 6, 13, 13], 2, fill=c("ffd23f"))
    for x, y in ((3, 8), (6, 11), (9, 8), (11, 11), (5, 7)):
        d.point((x, y), fill=c("d9a020"))
    for x, y, r in ((4, 4, 2), (9, 3, 2), (13, 5, 1), (7, 5, 1)):
        d.ellipse([x - r, y - r, x + r, y + r], fill=c("d8f0ff")), d.point((x - 1, y - 1), fill=c("ffffff"))
    return outline(im)


def hammer_icon():
    im, d = pic()
    d.line([(3, 14), (9, 7)], fill=c("ffd23f"), width=2)
    d.polygon([(5, 4), (9, 1), (14, 6), (11, 10)], fill=c("e8463c")), d.line([(6, 5), (11, 9)], fill=c("ffffff")), d.line([(8, 2), (13, 7)], fill=c("ff8a80"))
    return outline(im)


def blaster_icon():
    im, d = pic()
    d.rectangle([1, 5, 12, 8], fill=c("4fae45")), d.rectangle([0, 6, 2, 7], fill=c("17171c")), d.rectangle([9, 8, 12, 13], fill=c("ff9f3a")), d.rectangle([5, 2, 9, 4], fill=c("ffd23f"))
    d.point([(6, 3), (8, 3)], fill=c("33302e")), d.point((7, 10), fill=c("c96a10")), d.rectangle([3, 5, 11, 5], fill=c("8fe06a"))
    return outline(im)


def glass_icon():
    im, d = pic()
    d.line([(9, 9), (13, 13)], fill=c("8a5a2a"), width=3)
    d.ellipse([1, 1, 10, 10], fill=c("bfeaff"), outline=c("ffc82a")), d.ellipse([2, 2, 9, 9], outline=c("ffc82a")), d.line([(4, 5), (5, 4)], fill=c("ffffff"))
    d.point([(5, 7), (7, 7), (7, 5)], fill=c("b07ae8"))
    return outline(im)


def name_icon():
    """A name tag on which the letters have gone wrong."""
    im, d = pic()
    d.rectangle([0, 4, 15, 11], fill=c("26262c"))
    for x, y, h, col in ((1, 6, 4, "ffe04a"), (3, 5, 2, "ff5fe0"), (5, 7, 3, "ffe04a"), (7, 5, 5, "4fe0ff"), (9, 6, 2, "ffe04a"), (10, 8, 2, "ff5fe0"), (12, 5, 4, "ffe04a"), (14, 7, 3, "4fe0ff")):
        d.line([(x, y), (x, y + h - 1)], fill=c(col))
    d.point([(2, 7), (4, 9), (8, 6), (11, 5), (13, 8)], fill=c("ffe04a"))
    return im


def unknown_icon(model):
    """Somebody in the dark: an anomaly nobody has found yet."""
    im = render.hamster_picture(0, model=model)
    im.putdata([(58, 40, 84, p[3]) for p in im.getdata()])
    d = ImageDraw.Draw(im)
    q = [(26, 24, 40, 29), (35, 29, 40, 38), (30, 36, 35, 43), (30, 47, 35, 52)]
    for box in q:
        d.rectangle(box, fill=c("ffe04a"))
    return im


def lock_icon(col):
    im, d = pic()
    d.arc([4, 1, 11, 10], 180, 360, fill=c("8d96a3"), width=2), d.rectangle([4, 5, 5, 7], fill=c("8d96a3")), d.rectangle([10, 5, 11, 7], fill=c("8d96a3"))
    d.rounded_rectangle([2, 7, 13, 14], 1, fill=c(col)), d.ellipse([6, 9, 9, 11], fill=c("26262c")), d.rectangle([7, 11, 8, 12], fill=c("26262c"))
    return outline(im)


def block_icon(boxes):
    """A block's own model as a picture (for the shop)."""
    from ocean import restaurant_models as rm
    img, _, _ = blocks.texture(boxes)
    sc = rm.Scene(yaw=-32, pitch=24, zoom=9.5, size=(480, 480), centre=(.5, .7), bg=(1, 2, 3, 255))
    sc.boxes(boxes, img)
    im = sc.draw().convert("RGBA")
    im.putdata([(0, 0, 0, 0) if p[:3] == (1, 2, 3) else p for p in im.getdata()])
    # (big or small, it fills the picture)
    x0, y0, x1, y1 = im.getbbox()
    side = max(x1 - x0, y1 - y0) + 8
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    out.paste(im.crop((x0, y0, x1, y1)), ((side - x1 + x0) // 2, (side - y1 + y0) // 2))
    return out.resize((64, 64), Image.LANCZOS)


SHOP_BLOCKS = {}


def hamster_icon(model, job):
    _, look, item = job
    return render.hamster_picture(look, model=model, item=item)


def build(pack):
    # (the models of the safety blocks are wanted again for their pictures)
    real = blocks.add

    def keep(p, identifier, name, boxes, **more):
        if identifier.split(":")[1] in {s["key"] for s in rules.SAFETY} | {"bowl_full", "port", "arcade"}:
            SHOP_BLOCKS[identifier.split(":")[1]] = boxes
        return real(p, identifier, name, boxes, **more)
    blocks.add = keep
    try:
        build_blocks(pack)
    finally:
        blocks.add = real
    pack.json(pack.bp / "loot_tables/park/empty.json", {"pools": []})
    hand = {"minecraft:hand_equipped": True}
    pack.item("hamster:home_kit", "Hamster Habitat Kit", icon=kit_icon(), stack=1)
    pack.item("hamster:handbook", "Hamster Handbook", icon=book_icon(), stack=1)
    pack.item("hamster:sponge", "Bubble Sponge", icon=sponge_icon(), stack=1)
    pack.item("hamster:hammer", "Squeaky Hammer", icon=hammer_icon(), stack=1, components=hand)
    pack.item("hamster:blaster", "Seed Blaster", icon=blaster_icon(), stack=1, components={**hand, "minecraft:cooldown": {"category": "hamster_blaster", "duration": .6}})
    pack.item("hamster:glass", "Magnifying Glass", icon=glass_icon(), stack=1, components=hand)
    # the shop's pictures
    model = mobs.hamster_model()
    jobs = [(f"odd_{key}", 0, key) for key in rules.ODD_ITEMS] + [(f"look_{lk['key']}", i, None) for i, lk in enumerate(mobs.LOOKS)]
    with ProcessPoolExecutor(6) as ex:             # (each takes seconds: several at a time)
        for (name, *_), im in zip(jobs, ex.map(partial(hamster_icon, model), jobs)):
            pack.icon(name, im)
    pack.icon("odd_name", name_icon().resize((64, 64), Image.NEAREST)), pack.icon("odd_unknown", unknown_icon(model))
    for r in rooms.ROOMS:
        pack.icon(f"room_{r['key']}", render.room_picture(r))
    for t in toys.TOYS:
        pack.icon(f"toy_{t['key']}", render.toy_picture(t))
    pack.icon("phone", phone_icon().resize((64, 64), Image.NEAREST))
    men = mobs.man_model()
    for r in rules.ROBBERS:
        pack.icon(f"robber_{r['key']}", render.robber_picture(next(i for i, m in enumerate(mobs.MEN) if m["key"] == r["looks"][0]), men))
    for t in rooms.TUBES:
        pack.icon(f"tube_{t['key']}", render.tube_picture(t))
    for way in ("up", "down"):
        pack.icon(f"tube_spiral_{way}", render.spiral_picture(way == "up"))
    for key, boxes in SHOP_BLOCKS.items():
        pack.icon(f"shop_{key}", block_icon(boxes))
    for i, col in enumerate(("c9cfd4", "ffd23f", "62ece6")):
        pack.icon(f"lock_{i}", lock_icon(col))
    # bubbles, and Zs over somebody who sleeps
    im, d = pic(8)
    d.ellipse([0, 0, 7, 7], fill=(200, 235, 255, 120), outline=(255, 255, 255, 255)), d.point((2, 2), fill=(255, 255, 255, 255))
    z, d = pic(8)
    d.line([(1, 1), (6, 1), (1, 6), (6, 6)], fill=(255, 255, 255, 255))
    folder = pack.rp / "textures/park/particle"
    folder.mkdir(parents=True, exist_ok=True)
    im.save(folder / "bubble.png"), z.save(folder / "zzz.png")
    for name, n, area, up, life, size in (("bubble", 3, .5, .7, "math.random(0.8, 1.6)", "0.06 + 0.08 * v.particle_random_1"), ("zzz", 1, .1, .4, "1.6", "0.08 + 0.06 * v.particle_age")):
        pack.json(pack.rp / f"particles/{name}.json", {"format_version": "1.10.0", "particle_effect": {
            "description": {"identifier": f"hamster:{name}", "basic_render_parameters": {"material": "particles_alpha", "texture": f"textures/park/particle/{name}"}},
            "components": {"minecraft:emitter_rate_instant": {"num_particles": n}, "minecraft:emitter_lifetime_once": {"active_time": .1},
                           "minecraft:emitter_shape_box": {"half_dimensions": [area, .1, area], "direction": [0, 1, 0]}, "minecraft:particle_initial_speed": up,
                           "minecraft:particle_motion_dynamic": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": life},
                           "minecraft:particle_appearance_billboard": {"size": [size, size], "facing_camera_mode": "lookat_xyz", "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
                           "minecraft:particle_appearance_lighting": {}}}})
