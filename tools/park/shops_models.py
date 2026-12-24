"""Models for the gift shops and the Supply Store (tools/park/things/shops.py): the soft toys (one for every ride that can
have a gift shop at its exit, and two that every gift shop sells), the shelves, the till, the crates of supplies, the
order board, and the hats and the balloon a player can take.

A toy is one list of little boxes, used three times: as a block (it squeaks: put it wherever you like), as the giant
toy on a shop's roof (the same model, a mob drawn bigger), and as a 16 x 16 picture.
Block models: pixels, x and z -8..8, y 0..16, the front toward -z (tools/park/blocks.py).
"""
from PIL import Image

from . import blocks
from .common import grid, hexc, outline, shade

SHELF, HAT_STAND, BALLOONS, TILL, BOARD, MUGS = ("park:gift_shelf", "park:hat_stand", "park:balloon_bunch", "park:gift_till",
                                                "park:order_board", "park:mug_shelf")
GIANT = "park:giant_toy"
BALLOON, HAT_SHARK, HAT_DUCK = "park:balloon", "park:hat_shark", "park:hat_duck"
toy_id = lambda key: f"park:toy_{key}"
crate_id = lambda kind: f"park:crate_{kind}"        # the crate on the store's shelf (a block)
box_id = lambda kind: f"park:supply_{kind}"          # the crate a player carries (an item)

W, K, Y, R, B, G = "fbfbf4", "1c1c24", "ffd23f", "e8463c", "3f9be8", "3fae4a"
WOOD, WOOD_D = hexc("c99a5c"), hexc("8f6636")


def felt(c):
    """A soft, slightly fluffy colour with a darker seam at the bottom."""
    c = hexc(c) if isinstance(c, str) else c

    def paint(face, x, y, w, h):
        k = shade(c, {"top": 10, "bottom": -30, "side_a": -10, "side_b": -10, "back": -14}.get(face, 0))
        return shade(k, -7) if (x * 5 + y * 3) % 7 == 0 else k
    return paint


def b(x, y, z, w, h, d, c):
    return {"origin": (x, y, z), "size": (w, h, d), "paint": felt(c)}


def eyes(y, z, x=2, c=K):
    """Two shiny button eyes just in front of z."""
    return [b(-x - 1, y, z - .5, 1, 2, 1, c), b(x, y, z - .5, 1, 2, 1, c)]


# ================================================================ the toys: key -> (name, boxes)
TOYS = {
    "dolphin": ("Dolphin Toy", [b(-3, 1, -4, 6, 6, 9, "5fa8dc"), b(-2, 1, -4.4, 4, 2, 8, W), b(-1, 2, -7, 2, 2, 3, "5fa8dc"), b(-1, 7, -1, 2, 3, 3, "3f86bc"),
                                b(-5, 2, -2, 2, 1, 3, "3f86bc"), b(3, 2, -2, 2, 1, 3, "3f86bc"), b(-4, 4, 5, 8, 1, 3, "3f86bc"), *eyes(4, -4)]),
    "whale": ("Whale Toy", [b(-5, 0, -5, 10, 8, 10, "3f6fb8"), b(-4, 0, -5.4, 8, 3, 9, W), b(-1, 8, -2, 2, 3, 2, "9fe0f4"), b(-3, 11, -2, 6, 1, 2, "9fe0f4"),
                              b(-7, 2, -2, 2, 1, 4, "2f558f"), b(5, 2, -2, 2, 1, 4, "2f558f"), b(-3, 5, 5, 6, 1, 3, "2f558f"), *eyes(4, -5, 3)]),
    "crab": ("Crab Toy", [b(-5, 2, -3, 10, 5, 7, R), b(-3, 7, -2, 1, 3, 1, R), b(2, 7, -2, 1, 3, 1, R), b(-4, 9, -3, 3, 3, 3, W), b(1, 9, -3, 3, 3, 3, W),
                            b(-3, 10, -3.5, 1, 1, 1, K), b(2, 10, -3.5, 1, 1, 1, K), b(-8, 4, -6, 3, 4, 4, "ff6a4a"), b(5, 4, -6, 3, 4, 4, "ff6a4a"),
                            b(-6, 0, -1, 2, 2, 4, "b8302a"), b(4, 0, -1, 2, 2, 4, "b8302a")]),
    "shark": ("Shark Toy", [b(-3, 1, -5, 6, 7, 11, "8a98a8"), b(-2.5, 1, -5.4, 5, 3, 9, W), b(-1, 8, -1, 2, 4, 3, "6a7888"), b(-6, 2, -2, 3, 1, 3, "6a7888"), b(3, 2, -2, 3, 1, 3, "6a7888"),
                              b(-1, 2, 6, 2, 7, 2, "6a7888"), b(-2, 4, -5.8, 1, 1, 1, "ffffff"), b(0, 4, -5.8, 1, 1, 1, "ffffff"), *eyes(5, -5)]),
    "parrot": ("Parrot Toy", [b(-3, 1, -3, 6, 7, 6, R), b(-3, 8, -4, 6, 5, 6, R), b(-1, 9, -6, 2, 3, 2, Y), b(-5, 2, -2, 2, 5, 4, B), b(3, 2, -2, 2, 5, 4, B), b(-1, 13, -2, 2, 2, 3, Y),
                                b(-1, 0, 3, 2, 3, 4, G), b(-4, 10, -4.5, 3, 3, 1, K), b(1, 10.5, -4.5, 1, 2, 1, K)]),
    "puffer": ("Pufferfish Toy", [b(-5, 1, -5, 10, 9, 10, "f6b83a"), b(-4, 1, -5.4, 8, 3, 9, "fff2d0"), b(-1, 10, -3, 2, 2, 2, "c98a1a"), b(-4, 10, 1, 2, 2, 2, "c98a1a"), b(3, 10, 1, 2, 2, 2, "c98a1a"),
                                    b(-7, 4, -1, 2, 2, 2, "c98a1a"), b(5, 4, -1, 2, 2, 2, "c98a1a"), b(-1, 3, -6.4, 2, 1, 1, R), *eyes(6, -5, 3)]),
    "penguin": ("Penguin Toy", [b(-4, 1, -3, 8, 10, 7, "26304a"), b(-3, 1, -3.5, 6, 6, 1, W), b(-3, 11, -3, 6, 2, 6, "26304a"), b(-1, 7, -5, 2, 1, 2, "ff8a2a"), b(-6, 3, -1, 2, 6, 3, "26304a"),
                                  b(4, 3, -1, 2, 6, 3, "26304a"), b(-4, 0, -5, 3, 1, 4, "ff8a2a"), b(1, 0, -5, 3, 1, 4, "ff8a2a"), *eyes(9, -3, 1, W), b(-4.5, 6, -4, 9, 1, 9, R)]),
    "duck": ("Quackers Toy", [b(-4, 0, -3, 8, 6, 9, Y), b(-3, 6, -5, 6, 6, 6, Y), b(-2, 7, -8, 4, 2, 3, "ff8a2a"), b(-5, 2, -1, 1, 3, 5, "f0b820"), b(4, 2, -1, 1, 3, 5, "f0b820"),
                               b(-1, 12, -3, 2, 1, 2, Y), *eyes(9, -5)]),
    "dragon": ("Lava Dragon Toy", [b(-3, 0, -2, 6, 7, 7, "c23a22"), b(-2, 0, -2.4, 4, 6, 1, "ff9a2a"), b(-3, 7, -5, 6, 5, 6, "c23a22"), b(-2, 7, -7, 4, 3, 2, "e85a30"), b(-3, 12, -1, 1, 3, 1, Y),
                                     b(2, 12, -1, 1, 3, 1, Y), b(-8, 4, 1, 5, 5, 1, "ff9a2a"), b(3, 4, 1, 5, 5, 1, "ff9a2a"), b(-1, 0, 5, 2, 2, 3, "ff9a2a"), *eyes(10, -5)]),
    "seahorse": ("Seahorse Toy", [b(-2, 4, -2, 4, 6, 5, "ff8fc0"), b(-2, 10, -3, 4, 4, 5, "ff8fc0"), b(-1, 10, -6, 2, 2, 3, "ff6fb5"), b(-1, 1, 0, 3, 3, 3, "ff6fb5"), b(-1, 0, -2, 2, 2, 3, "ff6fb5"),
                                    b(-1, 14, -1, 2, 2, 2, Y), b(-1, 6, 3, 2, 4, 2, "b07ae8"), *eyes(12, -3, 1)]),
    "octopus": ("Octopus Toy", [b(-4, 4, -4, 8, 8, 8, "9a6ae0"), b(-7, 0, -5, 3, 4, 3, "7a4ac0"), b(4, 0, -5, 3, 4, 3, "7a4ac0"), b(-3, 0, -6, 2, 4, 2, "7a4ac0"), b(1, 0, -6, 2, 4, 2, "7a4ac0"),
                                  b(-7, 0, 1, 3, 4, 3, "7a4ac0"), b(4, 0, 1, 3, 4, 3, "7a4ac0"), b(-2, 12, -2, 4, 1, 4, "ff6fb5"), b(-1, 5, -4.4, 2, 1, 1, K), *eyes(7, -4)]),
    "rocket": ("Rocket Toy", [b(-3, 3, -3, 6, 9, 6, W), b(-2, 12, -2, 4, 2, 4, R), b(-1, 14, -1, 2, 2, 2, R), b(-2, 7, -3.5, 4, 3, 1, "3ff0ff"), b(-6, 1, -1, 3, 5, 2, "7a3cff"), b(3, 1, -1, 3, 5, 2, "7a3cff"),
                                b(-1, 1, 3, 2, 5, 3, "7a3cff"), b(-2, 1, -2, 4, 2, 4, "ff9a2a"), b(-1, 0, -1, 2, 1, 2, Y)]),
    "angler": ("Anglerfish Toy", [b(-5, 1, -4, 10, 9, 10, "2f4a6a"), b(-4, 2, -5, 8, 3, 1, K), b(-4, 4, -5.5, 1, 1, 1, W), b(-1, 4, -5.5, 1, 1, 1, W), b(2, 4, -5.5, 1, 1, 1, W),
                                    b(-1, 10, -2, 1, 4, 1, "4a6a8a"), b(-1, 13, -6, 1, 1, 4, "4a6a8a"), b(-2, 11, -7, 3, 3, 3, "aaff6a"), b(-1, 3, 6, 2, 6, 2, "4a6a8a"), *eyes(7, -4, 2, "fff6a0")]),
    "cloud": ("Happy Cloud Toy", [b(-6, 2, -3, 12, 5, 6, W), b(-4, 7, -3, 5, 3, 6, W), b(0, 7, -2, 4, 5, 5, W), b(-1, 4, -3.5, 2, 1, 1, "ff6fb5"), b(-5, 0, -1, 1, 2, 1, "6fc8ff"), b(-1, 0, 0, 1, 2, 1, "6fc8ff"),
                                    b(3, 0, -1, 1, 2, 1, "6fc8ff"), *eyes(4, -3, 3)]),
    "yeti": ("Little Mittens Toy", [b(-4, 1, -3, 8, 8, 7, "eaf4fb"), b(-3, 9, -4, 6, 5, 6, "eaf4fb"), b(-2, 9, -4.5, 4, 4, 1, "9fc8e0"), b(-7, 3, -2, 3, 6, 4, "eaf4fb"), b(4, 3, -2, 3, 6, 4, "eaf4fb"),
                                      b(-7, 1, -2, 3, 2, 4, R), b(4, 1, -2, 3, 2, 4, R), b(-4, 13, -2, 2, 2, 2, "c9a46a"), b(2, 13, -2, 2, 2, 2, "c9a46a"), *eyes(11, -4.5, 1)]),
    "turtle": ("Turtle Toy", [b(-5, 2, -4, 10, 5, 10, "3f8a4a"), b(-3, 7, -2, 6, 1, 6, "6cc05a"), b(-2, 3, -8, 4, 4, 4, "9ad06a"), b(-7, 0, -4, 3, 2, 3, "9ad06a"), b(4, 0, -4, 3, 2, 3, "9ad06a"),
                                b(-6, 0, 4, 3, 2, 3, "9ad06a"), b(3, 0, 4, 3, 2, 3, "9ad06a"), *eyes(5, -8, 1)]),
    "star": ("Starfish Toy", [b(-3, 4, -2, 6, 6, 4, "ff9a5a"), b(-1, 10, -2, 3, 5, 3, "ff9a5a"), b(-8, 6, -2, 5, 3, 3, "ff9a5a"), b(3, 6, -2, 5, 3, 3, "ff9a5a"), b(-5, 0, -2, 3, 5, 3, "ff9a5a"),
                                b(2, 0, -2, 3, 5, 3, "ff9a5a"), b(-1, 5, -2.5, 2, 1, 1, R), *eyes(7, -2, 1)]),
}
ALL_TOYS = list(TOYS)


def picture(boxes):
    """A toy seen from the front, 16 x 16."""
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for q in sorted(boxes, key=lambda q: -q["origin"][2]):
        (x0, y0, _), (w, h, _) = q["origin"], (int(round(v)) for v in q["size"])
        for i in range(w):
            for j in range(h):
                x, y = int(x0 + 8) + i, 15 - (int(y0) + h - 1 - j)
                if 0 <= x < 16 and 0 <= y < 16:
                    px[x, y] = q["paint"]("front", i, j, w, h)
    return outline(img)


# ================================================================ shelves, the till, crates
def plank(face, x, y, w, h):
    k = WOOD if (y // 4) % 2 == 0 else shade(WOOD, -10)
    return shade(k, -40) if x in (0, w - 1) or y in (0, h - 1) else k


def _flat(c):
    c = hexc(c)
    return lambda face, x, y, w, h: shade(c, {"top": 8, "bottom": -26, "side_a": -10, "side_b": -10}.get(face, 0))


def bx(x, y, z, w, h, d, paint):
    return {"origin": (x, y, z), "size": (w, h, d), "paint": paint if callable(paint) else _flat(paint)}


def shelf_boxes():
    """Two boards with little toys on them."""
    out = [bx(-8, 0, 6, 16, 16, 2, plank), bx(-8, 0, -5, 16, 2, 11, plank), bx(-8, 8, -5, 16, 1, 11, plank), bx(-8, 0, -5, 1, 16, 11, plank), bx(7, 0, -5, 1, 16, 11, plank)]
    for i, (c, e) in enumerate(((Y, "ff8a2a"), ("5fa8dc", W), ("ff8fc0", "b07ae8"))):
        out += [bx(-6 + i * 5, 2, -2, 3, 3, 4, c), bx(-5 + i * 5, 5, -2, 2, 2, 2, c), bx(-5 + i * 5, 3, -3, 1, 1, 1, e)]
    for i, (c, e) in enumerate((("9a6ae0", Y), (R, W), (G, Y))):
        out += [bx(-6 + i * 5, 9, -2, 3, 3, 4, c), bx(-5 + i * 5, 12, -2, 2, 2, 2, c), bx(-5 + i * 5, 10, -3, 1, 1, 1, e)]
    return out


def mug_boxes():
    """Mugs, snow globes and folded T-shirts."""
    out = [bx(-8, 0, 6, 16, 16, 2, plank), bx(-8, 0, -5, 16, 2, 11, plank), bx(-8, 8, -5, 16, 1, 11, plank), bx(-8, 0, -5, 1, 16, 11, plank), bx(7, 0, -5, 1, 16, 11, plank)]
    for i, c in enumerate((B, R, G)):
        out += [bx(-6 + i * 5, 9, -2, 3, 4, 3, c), bx(-6 + i * 5, 10, -3, 1, 2, 1, c)]
    for i, c in enumerate(("ff8fc0", Y, "3fd0d4")):
        out += [bx(-6 + i * 5, 2 + j, -3, 4, 1, 6, c if j % 2 == 0 else W) for j in range(4)]
    return out


def hat_boxes():
    """A stand with a shark hat and a duck hat."""
    return [bx(-6, 0, -4, 12, 1, 8, plank), bx(-4, 1, 0, 1, 7, 1, plank), bx(3, 1, 0, 1, 7, 1, plank),
            bx(-7, 8, -3, 6, 3, 6, "8a98a8"), bx(-5, 11, -1, 2, 3, 3, "6a7888"), bx(-7, 8, -3.5, 6, 1, 1, "ffffff"),
            bx(1, 8, -3, 6, 4, 6, Y), bx(2, 8, -6, 4, 1, 3, "ff8a2a"), bx(2, 10, -3.5, 1, 1, 1, K), bx(5, 10, -3.5, 1, 1, 1, K)]


def balloon_boxes():
    out = [bx(-3, 0, -3, 6, 3, 6, "7a5434")]
    for x, y, z, c in ((-6, 9, -2, R), (1, 10, -4, Y), (-2, 11, 1, B), (2, 8, 2, "ff6fb5")):
        out += [bx(x, y, z, 5, 5, 5, c), bx(x + 2, 3, z + 2, .5, y - 3, .5, W)]
    return out


def till_boxes():
    def stripes(face, x, y, w, h):
        return hexc("ff6fb5") if (x // 2) % 2 else hexc(W)
    return [bx(-8, 0, -6, 16, 10, 12, stripes), bx(-8, 10, -7, 16, 1, 14, plank), bx(-6, 11, -2, 7, 3, 6, "3a3f4c"), bx(-6, 14, 1, 7, 2, 3, "9ff0b0"),
            bx(3, 11, -4, 3, 4, 2, "ff6fb5"), bx(3, 15, -3.5, 1, 1, 1, W), bx(5, 15, -3.5, 1, 1, 1, W)]


# kind -> (name, what lies in the crate: colour, colour, the shape's size)
KINDS = {"flour": ("Crate of Flour", ("f4efe2", "e2d6bc")), "cheese": ("Crate of Cheese", ("ffd23f", "f0b020")), "potatoes": ("Crate of Potatoes", ("c99a5c", "a87a40")),
         "fruit": ("Crate of Fruit", ("e8463c", "7ac83a")), "toys": ("Crate of Toys", ("ff8fc0", "5fa8dc")), "hats": ("Crate of Hats", ("8a98a8", "ffd23f"))}


def crate_boxes(kind):
    a, c = KINDS[kind][1]

    def slats(face, x, y, w, h):
        return shade(WOOD_D, -20) if face not in ("top", "bottom") and y % 4 == 3 else plank(face, x, y, w, h)
    out = [bx(-7, 0, -7, 14, 9, 14, slats), bx(-8, 0, -8, 2, 11, 2, plank), bx(6, 0, -8, 2, 11, 2, plank), bx(-8, 0, 6, 2, 11, 2, plank), bx(6, 0, 6, 2, 11, 2, plank)]
    for i, (x, z) in enumerate(((-6, -6), (-1, -6), (3, -5), (-6, -1), (-1, -1), (3, 0), (-5, 3), (0, 3))):
        out.append(bx(x, 8, z, 4 if i % 3 else 5, 3 + (i * 2) % 3, 4, a if i % 2 else c))
    return out


def crate_picture(kind):
    a, c = KINDS[kind][1]
    return outline(grid([
        "................",
        "................",
        "....AA..CC......",
        "...AAAACCCCAA...",
        "..CCAAAACCAAAA..",
        "..CCCAACCCCAAA..",
        ".PPPPPPPPPPPPPP.",
        ".PwwwwwwwwwwwwP.",
        ".PDDDDDDDDDDDDP.",
        ".PwwwwwwwwwwwwP.",
        ".PwwwwwwwwwwwwP.",
        ".PDDDDDDDDDDDDP.",
        ".PwwwwwwwwwwwwP.",
        ".PPPPPPPPPPPPPP.",
        "................",
        "................"], {"A": a, "C": c, "P": "8f6636", "w": "c99a5c", "D": "a87a40"}))


def board_boxes():
    def notes(face, x, y, w, h):
        if face != "front" or x in (0, w - 1) or y in (0, h - 1):
            return shade(WOOD_D, 0)
        for x0, y0, c in ((2, 2, W), (8, 1, "fff0a0"), (3, 8, "c8f0c0"), (9, 7, W)):
            if x0 <= x < x0 + 4 and y0 <= y < y0 + 5:
                return hexc("5a5a6a") if (y - y0) in (1, 3) and x0 < x < x0 + 3 else hexc(c)
        return hexc("c99a5c")
    return [bx(-7, 2, 5, 14, 13, 3, notes)]


# ================================================================ hats and the balloon
BALLOON_ART = ["................", ".....RRRRR......", "....RRwRRRR.....", "...RRwRRRRRR....", "...RRwRRRRRR....", "...RRRRRRRRR....", "...RRRRRRRRR....", "....RRRRRRR.....",
               ".....RRRRR......", "......RRR.......", ".......D........", ".......s........", "......s.........", "......s.........", ".......s........", "................"]
SHARK_ART = ["................", "................", "........gg......", ".......ggg......", "......gggg......", "...ggGGGGGggg...", "..GGGGGGGGGGGG..", ".GGkGGGGGGGkGGG.",
             ".GGGGGGGGGGGGGG.", ".wRwRwRwRwRwRwR.", ".RRRRRRRRRRRRRR.", ".RwRwRwRwRwRwRw.", ".GGGGGGGGGGGGGG.", "................", "................", "................"]
DUCK_ART = ["................", ".......Y........", "......YYY.......", "....YYYYYYY.....", "...YYYYYYYYY....", "..YYYYYYYYYYY...", "..YYkYYYYkYYY...", "..YYYYYYYYYYY...",
            "..YYYooooYYYY...", ".YYYooooooYYYY..", ".YYYYooooYYYYY..", ".YYYYYYYYYYYYY..", "................", "................", "................", "................"]
# the hats' boxes on a head (the head is x -4..4, y 24..32, z -4..4; the face toward -z): the same for guests and players
SHARK_HAT = [((-4.7, 29.2, -4.7), (9.4, 3.6, 9.4), "shark"), ((-3.5, 32.8, -3.5), (7, 1.6, 7), "shark"), ((-0.7, 34.2, -1.5), (1.4, 3.6, 3.4), "shark_fin"), ((-4.2, 28.4, -5.2), (8.4, 1, 1), "teeth")]
DUCK_HAT = [((-4.7, 29.4, -4.7), (9.4, 3.8, 9.4), "duck"), ((-3.4, 33.2, -3.4), (6.8, 1.6, 6.8), "duck"), ((-2.2, 29.6, -7.2), (4.4, 1.2, 2.8), "beak"), ((-3.4, 31.2, -5.1), (1.2, 1.4, .6), "hat_eye"),
            ((2.2, 31.2, -5.1), (1.2, 1.4, .6), "hat_eye"), ((-.8, 34.8, -.8), (1.6, 1.2, 1.6), "duck")]
HAT_COLOURS = {"shark": "8a98a8", "shark_fin": "6a7888", "teeth": "ffffff", "duck": "ffd23f", "beak": "ff8a2a", "hat_eye": "1c1c24"}


def build_hat(pack, identifier, name, art, colours, parts):
    short = identifier.split(":")[1]
    pack.item(identifier, name, icon=outline(grid(art, colours)), category="equipment", stack=1, group="minecraft:itemGroup.name.helmet",
              components={"minecraft:wearable": {"slot": "slot.armor.head", "protection": 1}})
    cubes = [{"origin": o, "size": s, "paint": felt(HAT_COLOURS[c])} for o, s, c in parts]
    img, w, h = blocks.texture(cubes, width=64)
    folder = pack.rp / "textures/park/models"
    folder.mkdir(parents=True, exist_ok=True)
    img.save(folder / f"{short}.png")
    pack.json(pack.rp / f"models/entity/{short}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.park.{short}", "texture_width": w, "texture_height": h, "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]}, {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
                  {"name": "head", "parent": "body", "pivot": [0, 24, 0], "cubes": [{"origin": list(c["origin"]), "size": list(c["size"]), "uv": c["uv"]} for c in cubes]}]}]})
    # (one for players and one for others, like the Fishing Shack's flippers: tools/ocean/dive_gen.py attachable())
    base = {"materials": {"default": "armor", "enchanted": "armor_enchanted"}, "geometry": {"default": f"geometry.park.{short}"},
            "textures": {"default": f"textures/park/models/{short}", "enchanted": "textures/misc/enchanted_actor_glint"}, "render_controllers": ["controller.render.armor"]}
    setup = "v.helmet_layer_visible = 0.0;"
    for name, d in ((short, dict(base, identifier=identifier, scripts={"parent_setup": setup})),
                    (f"{short}.player", dict(base, identifier=f"{identifier}.player", item={identifier: "query.owner_identifier == 'minecraft:player'"},
                                             scripts={"parent_setup": setup, "animate": ["offset"]}, animations={"offset": "animation.armor.helmet.offset"}))):
        pack.json(pack.rp / f"attachables/{name}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": d}})


# ================================================================ writing it all
def build(pack):
    from ocean import waterpark_gen as og
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 0.8}}
    pets = {}
    for key, (name, boxes) in TOYS.items():
        loot = f"loot_tables/park/toy_{key}.json"
        pack.json(pack.bp / loot, {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": toy_id(key)}]}]})
        blocks.add(pack, toy_id(key), name, boxes, turn=True, sound="cloth", components={**tap, "minecraft:loot": loot, "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.2}})
        pack.icon(f"toy_{key}", picture(boxes))
        img, w, h = blocks.texture(boxes)
        geo = blocks.geometry(f"geometry.park.giant_{key}", boxes, w, h)
        geo["minecraft:geometry"][0]["description"].update(visible_bounds_width=6, visible_bounds_height=6, visible_bounds_offset=[0, 2, 0])
        pack.json(pack.rp / f"models/entity/giant_{key}.geo.json", geo)
        pets[key] = f"textures/park/blocks/toy_{key}"
    wall = {"origin": [-8, 0, -5], "size": [16, 16, 13]}
    for ident, name, boxes, box in ((SHELF, "Toy Shelf", shelf_boxes(), wall), (MUGS, "Mugs and T-shirts", mug_boxes(), wall), (HAT_STAND, "Hat Stand", hat_boxes(), True),
                                    (BALLOONS, "Balloons", balloon_boxes(), True), (TILL, "Gift Shop Till", till_boxes(), True), (BOARD, "Order Board", board_boxes(), True)):
        blocks.add(pack, ident, name, boxes, turn=True, category="none", components=tap, collision=box, selection=box)
    for kind, (name, _) in KINDS.items():
        blocks.add(pack, crate_id(kind), name, crate_boxes(kind), category="none", components=tap)
        pack.item(box_id(kind), name, icon=crate_picture(kind), stack=16)
    pack.item(BALLOON, "Balloon", icon=outline(grid(BALLOON_ART, {"R": R, "w": "ffb0a8", "D": "b02a22", "s": "d8d8d8"})), stack=1, components={"minecraft:hand_equipped": True})
    build_hat(pack, HAT_SHARK, "Shark Hat", SHARK_ART, {"g": "6a7888", "G": "8a98a8", "k": K, "w": "ffffff", "R": "7a1f2a"}, SHARK_HAT)
    build_hat(pack, HAT_DUCK, "Duck Hat", DUCK_ART, {"Y": Y, "k": K, "o": "ff8a2a"}, DUCK_HAT)

    # the giant toy on the roof: every toy's model in one mob (park:kind), slowly turning
    n = len(ALL_TOYS)
    pack.json(pack.rp / "render_controllers/giant_toy.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {"controller.render.park.giant_toy": {
        "arrays": {"geometries": {"Array.models": [f"Geometry.{k}" for k in ALL_TOYS]}, "textures": {"Array.skins": [f"Texture.{k}" for k in ALL_TOYS]}},
        "geometry": f"Array.models[math.clamp(q.property('park:kind'), 0, {n - 1})]", "materials": [{"*": "Material.default"}],
        "textures": [f"Array.skins[math.clamp(q.property('park:kind'), 0, {n - 1})]"]}}})
    pack.json(pack.rp / "animations/giant_toy.animation.json", {"format_version": "1.8.0", "animations": {"animation.park.giant_toy.turn": {
        "loop": True, "bones": {"block": {"rotation": [0, "q.life_time * 24", 0], "position": [0, "math.sin(q.life_time * 90) * 0.8 + 0.8", 0]}}}}})
    ent = og._client(GIANT, pets, "geometry.park.giant_duck", "controller.render.park.giant_toy", anims={"turn": "animation.park.giant_toy.turn"}, scripts={"animate": ["turn"], "scale": "3.0"})
    d = ent["minecraft:client_entity"]["description"]
    d["geometry"] = {k: f"geometry.park.giant_{k}" for k in ALL_TOYS}
    d["materials"] = {"default": "entity_alphatest"}
    pack.json(pack.rp / "entity/giant_toy.entity.json", ent)
    beh = og._mob(GIANT, (.5, .5), props={"park:kind": {"type": "int", "range": [0, n - 1], "default": 0, "client_sync": True}}, family="park_giant_toy")
    pack.json(pack.bp / "entities/giant_toy.json", beh)
    pack.lang(f"entity.{GIANT}.name", "Giant Toy")
