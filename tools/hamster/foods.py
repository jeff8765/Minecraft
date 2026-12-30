"""What hamsters eat: vegetables, fruits, nuts and seeds, cheeses, bugs, and greens and grains, with their pictures.

price = a bag of PACK pieces; food / joy = what one piece gives (0..100). Only things a real hamster may nibble, too
(so no onion, chocolate, oranges or bitter almonds).
"""
import math

from PIL import Image, ImageDraw

from park.common import hexc, outline, shade

PACK = 8
GROUPS = [("veg", "Vegetables", "crunchy and healthy"), ("fruit", "Fruits", "sweet treats"), ("nut", "Nuts and seeds", "very filling"), ("cheese", "Cheeses", "big smiles"),
          ("bug", "Bugs and protein", "special treats: extra joy!"), ("green", "Greens and grains", "leaves, flowers and crispy bits")]
MEAL = ["veg", "fruit", "nut", "cheese"]       # these make a healthy meal together; the other groups are extras
FOODS = [
    dict(key="carrot", name="Carrot Stick", group="veg", price=4, food=24, joy=3), dict(key="broccoli", name="Broccoli", group="veg", price=4, food=25, joy=2),
    dict(key="cucumber", name="Cucumber Slice", group="veg", price=4, food=20, joy=4), dict(key="corn", name="Corn on the Cob", group="veg", price=6, food=30, joy=4),
    dict(key="peas", name="Sweet Peas", group="veg", price=5, food=22, joy=4), dict(key="pepper", name="Bell Pepper", group="veg", price=6, food=24, joy=5),
    dict(key="apple", name="Apple Slice", group="fruit", price=6, food=20, joy=6), dict(key="strawberry", name="Strawberry", group="fruit", price=8, food=18, joy=8),
    dict(key="blueberry", name="Blueberries", group="fruit", price=8, food=18, joy=8), dict(key="banana", name="Banana Slice", group="fruit", price=7, food=22, joy=7),
    dict(key="watermelon", name="Watermelon", group="fruit", price=8, food=20, joy=8), dict(key="pear", name="Pear", group="fruit", price=7, food=22, joy=6),
    dict(key="sunflower", name="Sunflower Seeds", group="nut", price=3, food=20, joy=4), dict(key="pumpkin_seed", name="Pumpkin Seeds", group="nut", price=5, food=26, joy=4),
    dict(key="peanut", name="Peanut", group="nut", price=8, food=36, joy=5), dict(key="walnut", name="Walnut", group="nut", price=10, food=40, joy=5),
    dict(key="hazelnut", name="Hazelnut", group="nut", price=10, food=38, joy=6), dict(key="cashew", name="Cashew", group="nut", price=12, food=40, joy=7),
    dict(key="cheddar", name="Cheddar", group="cheese", price=12, food=28, joy=10), dict(key="swiss", name="Swiss Cheese", group="cheese", price=14, food=28, joy=11),
    dict(key="mozzarella", name="Mozzarella Ball", group="cheese", price=16, food=30, joy=12), dict(key="gouda", name="Gouda Wheel", group="cheese", price=20, food=32, joy=14),
    dict(key="cottage", name="Cottage Cheese", group="cheese", price=14, food=34, joy=9), dict(key="parmesan", name="Parmesan", group="cheese", price=24, food=34, joy=16),
    dict(key="mealworm", name="Mealworm", group="bug", price=10, food=24, joy=15), dict(key="cricket", name="Cricket", group="bug", price=14, food=28, joy=17),
    dict(key="grasshopper", name="Grasshopper", group="bug", price=18, food=30, joy=19), dict(key="beetle", name="Crunchy Beetle", group="bug", price=30, food=32, joy=24),
    dict(key="egg", name="Boiled Egg", group="bug", price=12, food=36, joy=12), dict(key="chicken", name="Chicken Bite", group="bug", price=15, food=40, joy=12),
    dict(key="dandelion", name="Dandelion", group="green", price=3, food=16, joy=7), dict(key="clover", name="Lucky Clover", group="green", price=5, food=16, joy=9),
    dict(key="lettuce", name="Romaine Lettuce", group="green", price=4, food=20, joy=4), dict(key="oats", name="Oats", group="green", price=5, food=34, joy=3),
    dict(key="millet", name="Millet", group="green", price=6, food=30, joy=7), dict(key="popcorn", name="Popcorn", group="green", price=8, food=18, joy=10),
]
# the game's own food works as well
VANILLA = {"carrot": "carrot", "golden_carrot": "carrot", "beetroot": "peas", "apple": "apple", "melon_slice": "watermelon", "sweet_berries": "strawberry", "glow_berries": "blueberry",
           "pumpkin_seeds": "pumpkin_seed", "wheat_seeds": "sunflower", "melon_seeds": "sunflower", "beetroot_seeds": "sunflower",
           "dandelion": "dandelion", "wheat": "oats", "cooked_chicken": "chicken"}


def _img():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _dots(im, spots, c):
    for x, y in spots:
        if im.getpixel((x, y))[3]:
            im.putpixel((x, y), c)


def _wedge(main, rind, holes=(), hole=None):
    """A wedge of cheese, point to the left."""
    im, d = _img()
    d.polygon([(1, 9), (11, 3), (14, 6), (14, 13), (1, 13)], fill=hexc(main))
    d.polygon([(1, 8), (11, 3), (14, 6), (13, 7)], fill=shade(hexc(main), 26))
    d.line([(14, 6), (14, 13)], fill=hexc(rind))
    for x, y, r in holes:
        d.ellipse([x - r, y - r, x + r, y + r], fill=hexc(hole))
    return im


def draw(key):
    im, d = _img()
    c = lambda h: hexc(h)
    if key == "carrot":
        for i in range(9):
            w = 2 if i < 5 else 1
            d.rectangle([10 - i - w // 2, 5 + i, 10 - i + w, 5 + i], fill=shade(c("ff8a1f"), 14 if i % 3 else -24))
        d.line([(12, 4), (14, 1)], fill=c("3fae4a")), d.line([(11, 4), (11, 1)], fill=c("57c95f")), d.line([(12, 5), (15, 4)], fill=c("3fae4a"))
    elif key == "broccoli":
        d.rectangle([7, 9, 9, 14], fill=c("a5d06a"))
        for x, y in ((5, 7), (8, 4), (11, 7), (8, 8)):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=c("3b8f3a"))
        _dots(im, [(4, 6), (7, 3), (10, 5), (12, 7), (8, 7), (6, 9), (9, 2)], c("6cc45a"))
    elif key == "cucumber":
        d.ellipse([2, 2, 13, 13], fill=c("2f7d32")), d.ellipse([3, 3, 12, 12], fill=c("d5efb0")), d.ellipse([5, 5, 10, 10], fill=c("bfe28e"))
        _dots(im, [(7, 5), (9, 6), (10, 8), (8, 10), (6, 9), (5, 7)], c("f6fbe4"))
    elif key == "corn":
        d.ellipse([5, 1, 10, 13], fill=c("ffd23f"))
        _dots(im, [(x, y) for x in range(5, 11) for y in range(1, 14) if (x + y) % 2 == 0], c("f2b01f"))
        d.polygon([(3, 7), (6, 14), (8, 14), (5, 10)], fill=c("57a83f")), d.polygon([(12, 7), (9, 14), (7, 14), (10, 10)], fill=c("3f8f34"))
    elif key == "peas":
        d.arc([1, -4, 15, 12], 20, 160, fill=c("3f9f3a"), width=4)
        for x, y in ((4, 9), (7, 11), (10, 11), (13, 8)):
            d.ellipse([x - 1, y - 2, x + 1, y], fill=c("8fe06a"))
    elif key == "pepper":
        d.rounded_rectangle([3, 5, 12, 14], 3, fill=c("e8382f")), d.line([(6, 6), (6, 13)], fill=c("b8241f")), d.line([(9, 6), (9, 13)], fill=c("b8241f")), d.line([(4, 7), (4, 10)], fill=c("ff8a80"))
        d.rectangle([7, 2, 8, 5], fill=c("3f9f3a"))
    elif key == "apple":
        d.pieslice([0, 0, 15, 15], 20, 160, fill=c("e8382f")), d.pieslice([1, 0, 14, 13], 20, 160, fill=c("fff3cf"))
        _dots(im, [(7, 9), (9, 9)], c("6b3e1f"))
    elif key == "strawberry":
        d.polygon([(2, 5), (13, 5), (13, 8), (8, 14), (7, 14), (2, 8)], fill=c("ef2f45")), d.polygon([(3, 5), (5, 2), (7, 4), (8, 1), (9, 4), (11, 2), (12, 5)], fill=c("4db24a"))
        _dots(im, [(5, 7), (8, 7), (11, 7), (6, 10), (9, 10), (8, 12)], c("ffe27a"))
    elif key == "blueberry":
        for x, y in ((5, 9), (11, 9), (8, 5)):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=c("3f5fd0")), d.point((x - 1, y - 2), fill=c("a9c0ff")), d.point((x, y), fill=c("22357f"))
    elif key == "banana":
        d.ellipse([2, 2, 13, 13], fill=c("f7d44a")), d.ellipse([3, 3, 12, 12], fill=c("fff4c4"))
        _dots(im, [(7, 6), (9, 7), (6, 8), (8, 9)], c("a8793a"))
    elif key == "watermelon":
        d.pieslice([0, -6, 15, 13], 10, 170, fill=c("2f8f3a")), d.pieslice([1, -5, 14, 11], 10, 170, fill=c("dff2c4")), d.pieslice([2, -5, 13, 10], 10, 170, fill=c("ff4a5a"))
        _dots(im, [(5, 6), (8, 7), (11, 6), (7, 9), (9, 5)], c("2a1a14"))
    elif key == "pear":
        d.ellipse([3, 6, 12, 15], fill=c("bcd84a")), d.ellipse([5, 2, 10, 9], fill=c("c9e25a")), d.line([(8, 2), (9, 0)], fill=c("6b3e1f")), d.line([(5, 9), (5, 11)], fill=c("eef7b0"))
    elif key == "sunflower":
        for x, y in ((4, 5), (10, 4), (7, 10), (12, 11)):
            d.ellipse([x - 2, y - 3, x + 1, y + 3], fill=c("33302e")), d.line([(x - 1, y - 2), (x - 1, y + 2)], fill=c("d8d4cc"))
    elif key == "pumpkin_seed":
        for x, y in ((4, 5), (10, 4), (7, 10), (12, 11)):
            d.ellipse([x - 2, y - 3, x + 1, y + 3], fill=c("e9dfb4")), d.line([(x, y - 2), (x, y + 2)], fill=c("c2b276"))
    elif key == "peanut":
        d.ellipse([2, 7, 9, 14], fill=c("d9a860")), d.ellipse([7, 2, 14, 9], fill=c("d9a860")), d.rectangle([6, 6, 10, 10], fill=c("d9a860"))
        _dots(im, [(4, 9), (6, 11), (8, 8), (10, 5), (12, 6), (5, 13), (11, 3), (9, 10)], c("a8763a"))
    elif key == "walnut":
        d.ellipse([2, 3, 13, 14], fill=c("b9854a")), d.line([(7, 3), (8, 14)], fill=c("7a5226"))
        _dots(im, [(4, 6), (5, 9), (4, 11), (10, 6), (11, 9), (9, 11), (6, 5), (10, 12)], c("8a5f2e"))
    elif key == "hazelnut":
        d.ellipse([3, 4, 12, 14], fill=c("a8622a")), d.rectangle([4, 4, 11, 6], fill=c("e0bd8a")), d.point((7, 14), fill=c("6b3a14")), d.line([(5, 8), (5, 11)], fill=c("d08a4a"))
    elif key == "cashew":
        d.arc([1, 1, 14, 14], 60, 280, fill=c("f1dcae"), width=5), d.arc([2, 2, 13, 13], 90, 250, fill=c("d9bd84"), width=1)
    elif key == "cheddar":
        im = _wedge("ff9f1f", "c96a10")
    elif key == "swiss":
        im = _wedge("ffe27a", "d9b03f", [(5, 10, 1), (9, 11, 1), (11, 8, 1)], "c99a2a")
    elif key == "mozzarella":
        d.ellipse([2, 4, 13, 14], fill=c("fbfbf4")), d.ellipse([4, 5, 8, 8], fill=c("ffffff")), d.arc([2, 4, 13, 14], 20, 160, fill=c("d5d8d0"), width=1), d.rectangle([6, 2, 9, 4], fill=c("f0f0e6"))
    elif key == "gouda":
        d.ellipse([1, 5, 14, 14], fill=c("c62828")), d.ellipse([1, 3, 14, 11], fill=c("e8463c")), d.pieslice([1, 3, 14, 11], 20, 80, fill=c("ffe08a"))
    elif key == "cottage":
        d.rectangle([2, 8, 13, 13], fill=c("5fa8e8")), d.rectangle([4, 13, 11, 14], fill=c("3f86c8"))
        for x, y in ((4, 7), (7, 5), (10, 6), (12, 7), (6, 7), (9, 7)):
            d.ellipse([x - 2, y - 2, x + 1, y + 1], fill=c("fdfdf6"))
        _dots(im, [(5, 6), (8, 5), (10, 7), (7, 7)], c("dcdccb"))
    elif key == "parmesan":
        im = _wedge("f6e2a0", "8a5a24", [(6, 11, 0), (9, 9, 0), (11, 11, 0)], "dfc478")
        ImageDraw.Draw(im).line([(1, 13), (14, 13)], fill=c("8a5a24"))
    elif key == "mealworm":
        for i, (x, y) in enumerate(((3, 11), (5, 9), (7, 8), (9, 7), (11, 5), (12, 3))):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=c("e0a850" if i % 2 else "c98a35"))
        _dots(im, [(12, 2), (13, 4)], c("2a1a14"))
    elif key in ("cricket", "grasshopper"):
        body, dark = ("8a5a34", "5f3a20") if key == "cricket" else ("7cc443", "4b8f2c")
        d.polygon([(0, 8), (10, 6), (11, 11), (5, 11)], fill=c(body)), d.ellipse([9, 5, 14, 11], fill=c(body)), d.line([(1, 8), (9, 7)], fill=shade(c(body), 34))
        d.line([(8, 10), (4, 4)], fill=c(dark), width=2), d.line([(4, 4), (2, 14)], fill=c(dark)), d.line([(10, 11), (10, 14)], fill=c(dark))
        d.line([(13, 5), (13, 3)], fill=c(dark)), d.line([(13, 3), (9, 1)], fill=c(dark)), d.rectangle([12, 7, 13, 8], fill=c("17141c"))
    elif key == "beetle":
        for y in (6, 9, 12):
            d.line([(1, y), (14, y)], fill=c("33302e"))
        d.ellipse([3, 4, 12, 14], fill=c("2f9f8f")), d.ellipse([5, 1, 10, 5], fill=c("33302e")), d.line([(7, 5), (7, 14)], fill=c("1c6358")), d.line([(5, 6), (5, 9)], fill=c("8ff0dc"))
        _dots(im, [(6, 2), (9, 2)], c("ffffff"))
    elif key == "egg":
        d.ellipse([3, 1, 12, 14], fill=c("fdfdf6")), d.ellipse([5, 6, 10, 11], fill=c("ffc02f")), d.point((6, 7), fill=c("fff0b0"))
    elif key == "chicken":
        d.rounded_rectangle([2, 4, 11, 12], 3, fill=c("e0a050")), d.rounded_rectangle([3, 4, 10, 7], 2, fill=c("f0bd74")), d.polygon([(11, 7), (14, 10), (11, 12)], fill=c("c98238"))
        d.line([(4, 9), (9, 9)], fill=c("a8642a")), d.line([(4, 11), (9, 11)], fill=c("a8642a"))
    elif key == "dandelion":
        d.line([(8, 7), (7, 14)], fill=c("57a83f")), d.polygon([(7, 14), (2, 11), (3, 9)], fill=c("3f8f34")), d.polygon([(7, 14), (13, 12), (12, 9)], fill=c("57a83f"))
        d.ellipse([4, 0, 12, 8], fill=c("ffd23f"))
        _dots(im, [(6, 2), (10, 2), (5, 5), (11, 5), (8, 7), (8, 1)], c("fff08a")), d.ellipse([7, 3, 9, 5], fill=c("f2a01f"))
    elif key == "clover":
        d.line([(8, 8), (10, 14)], fill=c("3f8f34"))
        for x, y in ((5, 4), (11, 4), (5, 9), (11, 9)):
            d.ellipse([x - 3, y - 3, x + 2, y + 2], fill=c("4db24a")), d.point((x - 1, y - 1), fill=c("b8f09a"))
    elif key == "lettuce":
        d.ellipse([3, 1, 12, 13], fill=c("6cc443")), d.line([(7, 3), (7, 14)], fill=c("eaf7c8"), width=2)
        _dots(im, [(3, 5), (12, 6), (4, 9), (11, 3), (11, 10), (5, 3)], c("a5e06a")), d.line([(8, 8), (11, 5)], fill=c("c8eba0")), d.line([(7, 9), (4, 6)], fill=c("c8eba0"))
    elif key == "oats":
        for x, y in ((5, 3), (10, 4), (4, 8), (9, 9), (12, 11), (6, 13)):
            d.ellipse([x - 2, y - 1, x + 2, y + 1], fill=c("e8cf96")), d.line([(x - 1, y), (x + 1, y)], fill=c("b8935a"))
    elif key == "millet":
        d.line([(2, 14), (8, 8)], fill=c("8fa84a"))
        for i in range(9):
            for j in (-1, 0, 1):
                x, y = 5 + i + j, 11 - i + j
                if 0 <= x < 16 and 0 <= y < 16:
                    im.putpixel((x, y), c("f0c050" if (i + j) % 2 else "d99a30"))
    elif key == "popcorn":
        for x, y in ((5, 6), (10, 5), (7, 10), (11, 10), (4, 10)):
            d.ellipse([x - 3, y - 3, x + 2, y + 2], fill=c("fff8e0")), d.point((x, y), fill=c("f2b01f")), d.point((x - 1, y + 1), fill=c("e8d9a0"))
    return outline(im, (58, 36, 22, 255))


def build(pack):
    for f in FOODS:
        pack.item(f"hamster:{f['key']}", f["name"], icon=draw(f["key"]), components=pack.food(3, .3, 1.2, True))


def check():
    assert len({f["key"] for f in FOODS}) == len(FOODS) and all(sum(f["group"] == g for f in FOODS) == 6 for g, _, _ in GROUPS)
    assert set(MEAL) <= {g for g, _, _ in GROUPS}
    assert set(VANILLA.values()) <= {f["key"] for f in FOODS} and math.isfinite(PACK)
