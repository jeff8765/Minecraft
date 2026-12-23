"""The Aquarium Café (Aquarium Desk -> Aquarium Upgrades): a little café next to the aquarium that sells treats to
visitors - but only while a hired worker works there; with nobody behind the counter it is CLOSED.
-> scripts/cafe_table.js, the café's blocks (the counter, the OPEN / CLOSED board) and its treats (real food).

The family asked (2026-12-18): "Let's also add an aquarium cafe upgrade where you need to hire a worker if you are
going to sell to customers, it's closed without a worker".

Change things here, then run `python tools/make_ocean.py` and deploy:
    UPGRADES   the café and its Bigger Menu: prices and what they say (added to aquarium_gen.AQ_UPGRADES, so they are
               bought on the Aquarium Desk's Upgrades page like the Gift Shop)
    CAFE       how it works (chances, times in seconds)
    MENU       the treats: name, price (Sand Dollars a visitor pays), who likes them, the food they are, when on sale
    SAYS, HINTS, JOB    the words
Where it is built: tools/ocean/cafe_plan.py. The game: scripts/cafe.js. Notes: design/cafe.md.
"""
import json
import math

from PIL import Image

from . import blocks, cafe_plan as plan
from . import restaurant_models as rm
from .common import hexc, shade, mix, outline, Pack

STEP = "cafe"                    # the visitors' step (aquarium.js addVisitorStep)
PLACE = "cafe"                   # the workers' place (workers.js addWorkerPlace; saved in a worker's record)

UPGRADES = [
    {"key": "cafe", "name": "Aquarium Café", "icon": "textures/ocean/items/cafe_ice_cream", "prices": [1300], "part": plan.PART,
     "says": ["A little café next to the aquarium, with a window into the Big Blue Tank! Visitors buy cookies, ice cream "
              "and lemonade there - but only while somebody works behind the counter. Send a hired worker to the café: "
              "Aquarium Desk, Aquarium Café (or tap the worker)."]},
    {"key": "cafe_menu", "name": "Bigger Menu", "icon": "textures/ocean/items/cafe_pancake", "prices": [600], "needs": "cafe",
     "says": ["Two new treats at the Aquarium Café: Jellyfish Jelly and Octopus Pancakes! They cost more, so visitors "
              "who buy them pay more."]},
]

CAFE = {
    "BUY": 0.75,            # share of grown-up visitors who stop for a treat while the café is open...
    "KID_BUY": 0.9,         # ...and of kids
    "CLOSED_LOOK": 0.35,    # while it is closed: share of visitors who walk over anyway and find it closed
    "ORDER": 2.0,           # seconds at the counter while the worker gets the treat
    "EAT": 3.5,             # seconds eating it by the tank glass
    "LOOK": 2.0,            # seconds looking at the closed shutter
    "QUEUE": 8,             # seconds a visitor waits for a free place at the counter before giving up
    "STEP_MOST": 60,        # seconds a whole café visit may take at most (then they go on anyway)
    "TAP_EVERY": 60,        # seconds between two free treats for a player tapping the counter
    "NEAR": 40,             # players this close to the café hear about every sale (on the action bar)
    "LOOK_EVERY": 1,        # seconds between two looks at the shutter and the signs
}

# the treats. price: what a visitor pays. kid / adult: how much kids and grown-ups like it (weights).
# level: 0 = on the first menu, 1 = needs the Bigger Menu. food: [nutrition, saturation]; drink: drunk, not eaten.
MENU = [
    {"key": "cookie", "item": "ocean:cafe_cookie", "name": "Fish Cookie", "short": "Fish Cookie", "price": 5,
     "kid": 3, "adult": 2, "level": 0, "food": [3, 0.4]},
    {"key": "ice_cream", "item": "ocean:cafe_ice_cream", "name": "Sea Ice Cream", "short": "Ice Cream", "price": 6,
     "kid": 4, "adult": 2, "level": 0, "food": [3, 0.3]},
    {"key": "lemonade", "item": "ocean:cafe_lemonade", "name": "Sea-Foam Lemonade", "short": "Lemonade", "price": 7,
     "kid": 2, "adult": 3, "level": 0, "food": [2, 0.6], "drink": True},
    {"key": "jelly", "item": "ocean:cafe_jelly", "name": "Jellyfish Jelly", "short": "Jelly", "price": 10,
     "kid": 3, "adult": 2, "level": 1, "food": [4, 0.4]},
    {"key": "pancake", "item": "ocean:cafe_pancake", "name": "Octopus Pancake", "short": "Pancake", "price": 12,
     "kid": 2, "adult": 3, "level": 1, "food": [6, 0.6]},
]

SAYS = {
    "order": ["One {item}, please!", "Can I have a {item}?", "A {item} for me, please!", "Ooh, a {item}!"],
    "order_kid": ["A {item}! A {item}! Please?", "I want a {item}!", "{item}, please! Yay!"],
    "yum": ["Mmm! Yummy {item}!", "This {item} is delicious!", "Best {item} ever!", "Yum! A {item} with a view!"],
    "yum_kid": ["YUM!", "Mmm, {item}!", "Look, the fish want my {item}!", "So good!"],
    "closed": ["Aw, the café is closed!", "Closed? Oh no...", "No treats today?", "Nobody is working at the café..."],
    "full": ["So busy! Maybe next time.", "What a long line! Never mind."],
    "wait": ["I'll wait my turn.", "Ooh, it's busy!"],
    "hello": ["What would you like?", "Hello! Treats for everyone!", "Coming right up!"],
}
HINTS = {
    "closed": "The Aquarium Café is closed: send a hired worker there (Aquarium Desk, Aquarium Café).",
    "no_crew": "The Aquarium Café needs a worker: hire one (Shack Desk or the café's page), then send them there.",
    "coming": "{name} is on the way to open the Aquarium Café.",
    "menu": "Buy the Bigger Menu (Aquarium Upgrades): two more treats, and they cost more.",
}
# what the worker's menu and status say ({name}: the worker)
JOB = {
    "name": "Aquarium Café",
    "status": "serving treats at the Aquarium Café",
    "walking": "walking to the Aquarium Café",
    "go": "Work at the Aquarium Café\n§8sell treats to visitors",
    "back": "Come back to the dock\n§8from the Aquarium Café",
    "icon": "textures/ocean/items/cafe_ice_cream",
    "sent": "§b{name}§r ties on an apron and heads for the §lAquarium Café§r: \"Who wants ice cream?\"",
    "swap": "§b{old}§r hands the apron to §b{name}§r and goes back to fishing.",
    "none": "§eThe aquarium has no café yet.§r Buy the §lAquarium Café§r at the Aquarium Desk (Aquarium Upgrades) first.",
}


# ---------------------------------------------------------------- the treats' pictures (16 x 16, drawn here)
def _done(img, edge="3a2414"):
    return outline(img, hexc(edge))


def cookie_icon():
    """A golden fish-shaped cookie with chocolate chips."""
    img = rm._pic()
    gold, light, chip = hexc("d9a04e"), hexc("f0c27a"), hexc("5a3317")
    tail = lambda x, y: 10 <= x <= 15.5 and abs(y - 8) <= (x - 10) * 1.2 + 0.4 and not (x > 13.6 and abs(y - 8) < (x - 13.6) * 1.6)
    rm._fill(img, lambda x, y: rm._oval((6.2, 8), 5.4, 4.2)(x, y) or tail(x, y), gold)
    rm._fill(img, rm._oval((5.2, 6.8), 3.4, 1.7), light)
    for x, y in ((5, 9), (8, 7), (7, 10), (9, 9)):
        img.putpixel((x, y), chip)
    img.putpixel((3, 7), hexc("2a1608"))                     # its eye
    return _done(img, "5a3317")


def ice_cream_icon():
    """A waffle cone with a pink scoop, a white drip and a cherry."""
    img = rm._pic()
    cone_c, cone_d = hexc("e0a452"), hexc("b87a30")
    cone = lambda x, y: 8.5 <= y <= 15.5 and abs(x - 8) <= (15.5 - y) * 0.5 + 0.2
    rm._fill(img, cone, lambda x, y: cone_d if (int(x) + int(y)) % 3 == 0 or (int(x) - int(y)) % 3 == 0 else cone_c)
    rm._fill(img, rm._oval((8, 6.2), 4.6, 3.8), hexc("f48fb8"))
    rm._fill(img, rm._oval((6.6, 5), 1.6, 1.1), hexc("ffd0e2"))
    rm._fill(img, lambda x, y: 9.2 <= y <= 10.6 and 4 <= x <= 12, hexc("fbf3ea"))   # the creamy rim
    img.putpixel((5, 11), hexc("fbf3ea"))
    rm._fill(img, rm._oval((8.5, 1.8), 1.4, 1.4), hexc("d8283a"))                    # the cherry
    return _done(img)


def lemonade_icon():
    """A glass of pale lemonade with sea-foam on top, a striped straw and a slice of lemon."""
    img = rm._pic()
    rm._fill(img, lambda x, y: 4 <= x <= 12 and 5 <= y <= 15, hexc("cfeff2"))        # the glass
    rm._fill(img, lambda x, y: 5 <= x <= 11 and 7 <= y <= 14, hexc("f6e57a"))        # the lemonade
    rm._fill(img, lambda x, y: 5 <= x <= 11 and 7 <= y <= 8, hexc("fff7c2"))
    for c in ((5.5, 5.5), (7.5, 4.8), (9.5, 5.4), (11, 4.9)):                         # sea-foam bubbles
        rm._fill(img, rm._oval(c, 1.4, 1.2), hexc("eafcff"))
    rm._fill(img, rm._bar((9.5, 6), (12.5, 0.8), 0.6), lambda x, y: hexc("e8343a") if int(y) % 2 else hexc("ffffff"))
    rm._fill(img, rm._oval((4, 4), 2.2, 2.2), hexc("f7d732"))                        # the lemon slice
    img.putpixel((4, 4), hexc("fff6b0"))
    return _done(img, "2a3a48")


def jelly_icon():
    """A wobbly pink-and-purple jellyfish jelly on a plate, with little jelly tentacles."""
    img = rm._pic()
    rm._fill(img, rm._oval((8, 13.4), 7, 1.8), hexc("f4f4f0"))                       # the plate
    dome = lambda x, y: y <= 10.5 and rm._oval((8, 10.5), 5.5, 7)(x, y)
    rm._fill(img, dome, lambda x, y: mix(hexc("c873e8"), hexc("f49ac8"), (10.5 - y) / 7))
    rm._fill(img, rm._oval((6.2, 6), 1.4, 2), hexc("f8d8ff"))                        # shine
    for x in (4, 6, 8, 10, 12):
        for y in (11, 12):
            img.putpixel((x if y == 11 else x + (1 if x % 4 else -1), y), hexc("b45ad8"))
    img.putpixel((6, 8), hexc("3a1848"))
    img.putpixel((10, 8), hexc("3a1848"))
    return _done(img, "3a1848")


def pancake_icon():
    """A stack of pancakes with a little orange octopus made of jam on top."""
    img = rm._pic()
    for y0 in (13.2, 11.2, 9.2):
        rm._fill(img, rm._oval((8, y0), 6.8, 1.9), hexc("e2a54e"))
        rm._fill(img, lambda x, y, y0=y0: rm._oval((8, y0), 6.8, 1.9)(x, y) and y > y0 + 0.6, hexc("b97a30"))
    rm._fill(img, rm._oval((8, 5.2), 3, 2.8), hexc("f06a2a"))                        # the octopus's head
    for x in (5, 7, 9, 11):
        rm._fill(img, rm._bar((x, 7.2), (x + (0.8 if x > 8 else -0.8), 8.8), 0.6), hexc("e0561e"))
    img.putpixel((7, 5), hexc("1a1010"))
    img.putpixel((9, 5), hexc("1a1010"))
    img.putpixel((7, 3), hexc("ffb48a"))
    return _done(img, "4a2a10")


ICONS = {"cookie": cookie_icon, "ice_cream": ice_cream_icon, "lemonade": lemonade_icon, "jelly": jelly_icon,
         "pancake": pancake_icon}


# ---------------------------------------------------------------- the café's blocks (model front = -z)
PINK = hexc("f49ac1")
WHITE = hexc("f8f4ee")
WOOD = hexc("b5835a")


def _flat(c):
    return lambda face, x, y, w, h: c


def _cabinet(face, x, y, w, h):
    if face == "front":
        if y in (0, h - 1) or x in (0, w - 1):
            return shade(WOOD, -25)
        return PINK if (x // 2) % 2 == 0 else WHITE                       # pink and white stripes
    if face in ("top", "bottom"):
        return shade(WOOD, -10)
    return WHITE if (x + y) % 7 else shade(WHITE, -12)


def _top(face, x, y, w, h):
    return hexc("ecebe6") if (x * 3 + y * 5) % 9 else hexc("d6d4cc")     # a marble top


def _cone(face, x, y, w, h):
    return hexc("d99a4a") if (x + y) % 2 else hexc("b87a30")


def counter_boxes():
    """A café counter: a striped cabinet, a marble top, and three treats on show (a cupcake, a cone, a lemonade)."""
    return [
        {"origin": (-8, 0, -8), "size": (16, 11, 16), "paint": _cabinet},
        {"origin": (-8, 11, -8), "size": (16, 1.5, 16), "paint": _top},
        # a cupcake
        {"origin": (-6, 12.5, -3), "size": (3, 1.5, 3), "paint": _flat(hexc("8a5230"))},
        {"origin": (-6.5, 14, -3.5), "size": (4, 1.5, 4), "paint": _flat(hexc("f7b4d0"))},
        {"origin": (-5, 15.5, -2), "size": (1, 0.5, 1), "paint": _flat(hexc("d8283a"))},
        # an ice cream cone in a little stand
        {"origin": (-0.75, 12.5, -1.75), "size": (1.5, 2, 1.5), "paint": _cone},
        {"origin": (-1.5, 14.5, -2.5), "size": (3, 1.5, 3), "paint": _flat(hexc("a8e6c4"))},
        # a glass of lemonade
        {"origin": (3, 12.5, -2), "size": (2.5, 3, 2.5), "paint": _flat(hexc("f6e57a"))},
        {"origin": (3, 15.5, -2), "size": (2.5, 0.5, 2.5), "paint": _flat(hexc("f4fbff"))},
    ]


def counter_block(pack):
    blocks.add(pack, plan.COUNTER, "Café Counter", counter_boxes(), turn=True, category="items",
               selection={"origin": [-8.0, 0.0, -8.0], "size": [16.0, 16.0, 16.0]},
               collision={"origin": [-8.0, 0.0, -8.0], "size": [16.0, 16.0, 16.0]})


def sign_block(pack):
    """The café's OPEN / CLOSED board (state ocean:open): the Restaurant Sign's shape, with its own pictures."""
    closed, opened = rm.sign_boxes(False), rm.sign_boxes(True)
    short = plan.BOARD.split(":")[1]
    blocks.add(pack, plan.BOARD, "Café Sign", closed, turn=True, category="items",
               states={"ocean:open": [False, True]},
               permutations=[{"condition": "q.block_state('ocean:open')", "components": {
                   "minecraft:material_instances": {"*": {"texture": f"ocean_{short}_open", "render_method": "alpha_test"}}}}])
    need = max(2 * (int(math.ceil(b["size"][0])) + int(math.ceil(b["size"][2]))) for b in closed)
    width = 32 if need <= 32 else 64 if need <= 64 else 128
    bottom = max(b["uv"][1] + int(math.ceil(b["size"][2])) + int(math.ceil(b["size"][1])) for b in closed)
    height = 16
    while height < bottom:
        height *= 2
    for b_closed, b_open in zip(closed, opened):
        b_open["uv"] = b_closed["uv"]
    pictures = {}
    for open_, boxes in ((False, closed), (True, opened)):
        img = rm._layout_paint(boxes, width, height, rm.SIGN_RES)
        board = next(b for b in boxes if tuple(b["origin"]) == rm.SIGN_BOARD["origin"])
        f = blocks.faces(board)
        for face in ("front", "back"):
            fx, fy, fw, fh = f[face]
            img.paste(rm.sign_face(fw, fh, "OPEN" if open_ else "CLOSED", open_), (fx * rm.SIGN_RES, fy * rm.SIGN_RES))
        pictures[open_] = img
    pictures[False].save(pack.rp / f"textures/ocean/blocks/{short}.png")
    blocks.extra_texture(pack, f"{short}_open", pictures[True])
    return pictures


# ---------------------------------------------------------------- checks and the table
def check():
    plan.check()
    keys = [u["key"] for u in UPGRADES]
    assert keys == ["cafe", "cafe_menu"], keys
    for u in UPGRADES:
        assert len(u["prices"]) == len(u["says"]) and all(p > 0 for p in u["prices"]), u["key"]
    assert 1200 <= UPGRADES[0]["prices"][0] <= 1500, "the café costs about 1200-1500"
    levels = {m["level"] for m in MENU}
    assert levels == set(range(len(UPGRADES))), "every level of the menu: the café's own and the Bigger Menu's"
    assert len({m["key"] for m in MENU}) == len(MENU) and len({m["item"] for m in MENU}) == len(MENU)
    assert all(m["key"] in ICONS for m in MENU)
    assert all(0 < m["price"] <= 15 and m["kid"] >= 0 and m["adult"] >= 0 for m in MENU), "modest prices"
    assert all(len(m["short"]) <= 13 and len(f"{m['price']} Sand Dollars") <= 15 for m in MENU), "fits on a sign"
    first = [m for m in MENU if m["level"] == 0]
    # at most two treats a menu board: every treat fits on the boards
    assert len(MENU) <= 2 * len(plan.MENU_SIGNS) and len(first) <= len(plan.MENU_SIGNS)
    assert len(plan.SHUTTER) == len(plan.COUNTERS)
    for k in ("BUY", "KID_BUY", "CLOSED_LOOK"):
        assert 0 <= CAFE[k] <= 1, k
    assert CAFE["ORDER"] + CAFE["EAT"] + CAFE["QUEUE"] + 20 < CAFE["STEP_MOST"] <= 180, "a café visit can't run over"
    return True


def table_js():
    check()
    return ("// MADE BY tools/make_ocean.py from tools/ocean/cafe_gen.py (and cafe_plan.py) - change it there, not here.\n"
            f"export const CAFE = {json.dumps(CAFE)};\n"
            f"export const MENU = {json.dumps(MENU, indent=1)};\n"
            f"export const CAFE_UPGRADES = {json.dumps(UPGRADES, indent=1)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const HINTS = {json.dumps(HINTS)};\n"
            f"export const JOB = {json.dumps(JOB)};\n"
            f"export const SPOT = {json.dumps(plan.SPOTS)};\n"
            f"export const IDS = {json.dumps({'counter': plan.COUNTER, 'board': plan.BOARD, 'step': STEP, 'place': PLACE})};\n")


def build(pack):
    counter_block(pack)
    sign_block(pack)
    for m in MENU:
        comp = Pack.food(m["food"][0], m["food"][1], 1.2 if m.get("drink") else 1.6, always=True)
        if m.get("drink"):
            comp["minecraft:use_animation"] = "drink"
        pack.item(m["item"], m["name"], icon=ICONS[m["key"]](), stack=16, category="items", components=comp)
    pack.text(pack.bp / "scripts/cafe_table.js", table_js())


def preview(out):
    """The treats' pictures, big, side by side (for looking at them): preview(Path) -> the file written."""
    pics = [ICONS[m["key"]]() for m in MENU]
    k = 8
    sheet = Image.new("RGBA", (len(pics) * 16 * k + (len(pics) + 1) * 8, 16 * k + 16), (60, 70, 90, 255))
    for i, p in enumerate(pics):
        sheet.paste(p.resize((16 * k, 16 * k), Image.NEAREST), (8 + i * (16 * k + 8), 8), p.resize((16 * k, 16 * k), Image.NEAREST))
    sheet.save(out)
    return out
