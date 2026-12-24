"""Gift shops and the Supply Store.

  gift_cart, gift_shop -> gift_shop2       shops you buy like any other thing (page "Gift shops and supplies")
  snow_shop                                the winter park's own (Winter Bucks)
  exit_shop_r, exit_shop_l                 "exit through the gift shop": built flush onto a ride's right or left side from the
                                           ride's own page. Riders walk out through its side door, look round, buy something and
                                           leave by its front. One plan for all rides; THEMES below dresses it (colours, sign,
                                           the toy on the roof and on the shelves, prices).
  supply_store                             where the player fetches crates for the Cafeteria and the gift shops

How a thing is written: tools/park/plan.py. Models: tools/park/shops_models.py. What happens there: scripts/brains/shops.js
(guests, exits, what a player can take) and scripts/brains/supply.js (crates, fresh stock, rush orders).
Notes: ParkAddon/design/shops.md.
"""
import importlib
import json
import re
from collections import deque

from .. import people
from .. import shops_models as M
from ..common import grid, outline
from ..core_gen import SIGN_ID
from ..plan import AIR, PAY, facing, lantern, sign, thing
from .starter import staff

BRAINS = ["brains/shops.js", "brains/supply.js"]
mc = lambda n: f"minecraft:{n}"
QUARTZ, WHITE, GLASS = mc("smooth_quartz"), mc("white_concrete"), mc("glass")

# ---- the numbers (tickets before PAY)
CART = {"price": 280, "stars": 1, "ticket": 4, "fun": 6, "cap": 2}
SHOP = {"price": 1500, "stars": 3, "ticket": 8, "fun": 12, "cap": 10, "up": 6500}
SHOP2 = {"ticket": 13, "fun": 22, "cap": 16}
SNOW = {"price": 350, "stars": 2, "ticket": 6, "fun": 10, "cap": 10}
STORE = {"price": 450, "stars": 1, "beauty": 4}
EXIT = {"price": 0.2, "ticket": 0.4, "fun": 5, "cap": 7}          # price and what a guest pays: parts of the ride's own
GO = {
    "WALK": 3.0,                     # blocks a second inside a shop
    "LOOK": [36, 76], "TILL": 26,    # ticks at a shelf, and at the till
    "SECOND": 0.45,                  # how often a guest looks at a second shelf
    "BUYS": 0.8, "BUYS_EXIT": 0.9,   # how many buy something
    "TREAT_REST": 20,                # ticks between two things a player takes
    "ALL_TOYS": 500 * PAY,           # dollars for a player who has found every toy
}
SUPPLY = {
    "UNITS": 8, "MOST": 16,          # how many sales a crate is good for, and how many of one kind a shop can store
    "FRESH": 2,                      # what guests pay for something fresh: this many times the price
    "CARRY": 6,                      # crates a player can carry
    "PAY": 8 * PAY, "PAY_STAR": 2 * PAY,      # dollars for a delivered crate: PAY + PAY_STAR for each star
    "COLD_PAY": 3, "COLD_STAR": 2,   # the same in Winter Bucks (for each snowflake)
    "RUSH_FIRST": 45, "RUSH_EVERY": [100, 170],     # seconds until a rush order comes
    "RUSH_CRATES": [2, 4], "RUSH_TIME": 40, "RUSH_BLOCK": 0.55,     # seconds to do it: this and so much for every block of the way
    "RUSH_PAY": 2.0,                 # a rush order pays this many times its crates' price on top...
    "STREAK": 0.25, "STREAK_MOST": 4,               # ...and so much more for each one done in a row
    "RUSH_IGNORED": 3,               # after this many that nobody cared about, no more until somebody comes into the store
}
SAYS = {
    "in": ["Ooh, a gift shop!", "Look at all the toys!", "Can we go in? Please?", "Just looking!"],
    "exit": ["That was AMAZING! Ooh, a shop!", "Again! Again! ...ooh, toys!", "I want one of THOSE!", "My legs are wobbly. Ooh, shiny!", "Mum! Mum! Can I have one?"],
    "look": ["Hmm...", "So soft!", "Ooooh!", "This one!", "Which one?", "It squeaks!"],
    "buy": ["One of these, please!", "I'll take it!", "This is for my little sister.", "This is for my cat."],
    "hat": ["I love my new hat!", "Do I look good?", "Best hat EVER!"], "balloon": ["My balloon!", "Don't let go, don't let go..."],
    "plush": ["I will call him Bob.", "He's so squishy!"], "foam": ["Go park, go!", "Number one!"], "bag": ["Presents for everybody!", "I spent ALL my money!"],
    "toy": ["My very own {toy}!", "A {toy}! Just like the ride!"],
    "none": ["Maybe next time.", "Too many nice things!", "I spent it all on ice cream."],
    "fresh_food": ["Mmm, so FRESH!", "Fresh from the oven!", "This is the best one ever!"], "fresh_gift": ["Brand new! Just came in!", "Ooh, the new ones!"],
}

# ================================================================ the rides that can have a shop at their exit
# ride: (things module, toy, the shop's name, colour a, colour b, the sign, rows guests may use on their way out, the row of the side door)
RIDES = {
    "dolphin_lagoon": ("big", "dolphin", "Dolphin Gift Shop", "light_blue", "white", "Dolphin\nGifts", 2, 1),
    "wave_pool": ("pools", "whale", "Whale Gift Shop", "blue", "white", "Whale\nGifts", 1, 0),
    "loop_coaster": ("coasters", "crab", "Loopy Gift Shop", "red", "yellow", "Loopy\nGifts", 2, 1),
    "tall_coaster": ("coasters", "shark", "Shark Gift Shop", "gray", "light_blue", "Shark\nGifts", 2, 1),
    "pirate_ship": ("thrill", "parrot", "Pirate Gift Shop", "red", "black", "Pirate\nTreasures", 2, 1),
    "drop_tower": ("thrill", "puffer", "Puffed-Up Gift Shop", "orange", "white", "Puffed-Up\nGifts", 2, 1),
    "ice_world": ("more", "penguin", "Penguin Gift Shop", "light_blue", "white", "Penguin\nGifts", 3, 2),
    "giant_slides": ("tower", "duck", "Quackers' Gift Shop", "yellow", "orange", "Quackers'\nGifts", 1, 0),
    "volcano_slide": ("thrill", "dragon", "Lava Gift Shop", "red", "orange", "Hot Hot\nGifts", 1, 0),
    "spiral_slide": ("coasters", "seahorse", "Seahorse Gift Shop", "pink", "purple", "Seahorse\nGifts", 1, 0),
    "octopus_ride": ("thrill", "octopus", "Octopus Gift Shop", "purple", "pink", "Eight Arms\nGifts", 1, 0),
    "lightspeed": ("lightspeed", "rocket", "Lightspeed Gift Shop", "purple", "cyan", "Lightspeed\nGifts", 2, 1),
    "deep_sea": ("deepsea", "angler", "Deep Sea Gift Shop", "blue", "lime", "Deep Sea\nGifts", 2, 1),
    "sky_coaster": ("thrill", "cloud", "Cloud Nine Gift Shop", "light_blue", "white", "Cloud Nine\nGifts", 2, 1),
    "avalanche": ("winter_hills", "yeti", "Avalanche Gift Shop", "white", "light_blue", "Avalanche\nGifts", 2, 1),
}
SHOP_TOYS = ["turtle", "star"]                         # what every gift shop sells
TOY_RIDES = {v[1]: k for k, v in RIDES.items()}
SOFT = re.compile(r"air$|carpet|wall_sign$|lantern$|torch|petals|pressure|button")


def floor_map(t, rows=None):
    """The squares of a plan somebody can stand on at ground level: rows of '.' and '#', the front row first."""
    w, d = t["size"]
    cells = {}
    for q, x0, y0, z0, x1, y1, z1 in t["_blocks"]:
        for x in range(max(x0, 0), min(x1, w - 1) + 1):
            for y in range(max(y0, 0), min(y1, 2) + 1):
                for z in range(max(z0, 0), min(z1, d - 1) + 1):
                    cells[x, y, z] = q if isinstance(q, str) else q["id"]

    def free(x, z):
        return not re.search(r"water$|air$|lava$", cells.get((x, 0, z), "ground")) and all(SOFT.search(cells.get((x, y, z), "air")) for y in (1, 2))
    return ["".join("." if free(x, z) else "#" for x in range(w)) for z in range(rows or d)]


def reach(rows, start):
    """Squares that can be reached from one square -> {(x, z): steps}."""
    dist, q = {start: 0}, deque([start])
    while q:
        x, z = q.popleft()
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if n not in dist and 0 <= n[1] < len(rows) and 0 <= n[0] < len(rows[0]) and rows[n[1]][n[0]] == ".":
                dist[n] = dist[x, z] + 1
                q.append(n)
    return dist


def exits():
    """For each ride: its shop's looks and prices, the front rows guests may walk along, and on which sides it fits."""
    out = {}
    for key, (module, toy, name, a, b, words, rows, dz) in RIDES.items():
        ride = next(t for t in importlib.import_module(f"park.things.{module}").THINGS if t["key"] == key)
        w = ride["size"][0]
        m = floor_map(ride, rows)
        way = reach(m, (ride["enter"][0], 0))
        # (a part of the ride that hangs over that side would be cut off by the shop)
        over = {"l": any(q[1] < 0 for q in ride["_blocks"]), "r": any(q[4] >= w for q in ride["_blocks"])}
        sides = sorted((way[x, dz], s) for s, x in (("r", w - 1), ("l", 0)) if (x, dz) in way and not over[s])
        assert sides, f"{key}: no way out to a side"
        zone = ride.get("zone")
        price = max(400, int(round(ride["price"] * EXIT["price"] / 50.0)) * 50)
        out[key] = {"toy": toy, "kind": M.ALL_TOYS.index(toy), "name": name, "a": a, "b": b, "sign": words, "price": price, "stars": ride["stars"],
                    "ticket": max(3 * (1 if zone else PAY), round(ride["ticket"] * EXIT["ticket"])), "zone": zone, "rows": m, "door": dz, "sides": [s for _, s in sides],
                    "says": f"Everybody who gets off the {ride['name']} walks out through this shop."}
    return out


# ================================================================ building a shop
A, B, FLOOR_B = {"k": "paint", "id": mc("pink_concrete"), "n": "a"}, {"k": "paint", "id": mc("white_wool"), "n": "b"}, {"k": "paint", "id": mc("pink_wool"), "n": "aw"}
TOY = lambda d: dict(facing(M.toy_id("duck"), d), n="toy")


class Plan:
    """A shop's boxes, and where guests look at things."""

    def __init__(self, w, d, a=mc("pink_concrete"), aw=mc("pink_wool"), b=mc("white_wool"), top=3):
        self.w, self.d, self.a, self.aw, self.b, self.top = w, d, a, aw, b, top
        self.boxes, self.looks, self.tills, self.mobs = [], [], [], []

    def box(self, q, x0, y0, z0, x1=None, y1=None, z1=None):
        self.boxes.append((q, x0, y0, z0, x0 if x1 is None else x1, y0 if y1 is None else y1, z0 if z1 is None else z1))

    def house(self, wide=1, wall=WHITE, floor=QUARTZ, pots=True):
        """Floor, porch (z 0), walls (z 1 .. back) with big windows, a door `wide` squares each way from the middle, a striped roof."""
        w, d, top, mid = self.w, self.d, self.top, self.w // 2
        self.box(floor, 0, 0, 0, w - 1, 0, d - 1)
        for x in range(w):
            for z in range(d):
                if (x + z) % 2:
                    self.box(self.aw, x, 0, z)
        for y0, y1, q in ((1, 1, wall), (2, top - 1, GLASS), (top, top, self.a)):
            self.box(q, 0, y0, 1, w - 1, y1, 1), self.box(q if y0 != 2 else wall, 0, y0, d - 1, w - 1, y1, d - 1)
            self.box(q, 0, y0, 2, 0, y1, d - 2), self.box(q, w - 1, y0, 2, w - 1, y1, d - 2)
        for x, z in ((0, 1), (w - 1, 1), (0, d - 1), (w - 1, d - 1), (mid - wide - 1, 1), (mid + wide + 1, 1)):
            self.box(self.a, x, 1, z, x, top, z)
        self.box(AIR, mid - wide, 1, 1, mid + wide, 2, 1)
        for x in range(w):
            self.box(self.a if x % 2 == 0 else self.b, x, top + 1, 0, x, top + 1, d - 1)
        for z in (3, d - 3):
            self.box(lantern(True), mid, top, z)
        self.box(facing(SIGN_ID, "-z"), 0, 1, 0)
        if pots:
            self.box(mc("flowering_azalea"), w - 1, 1, 0)

    def shelf(self, q, x, z, front, on=None):
        """A shelf (or a stand) with something on top; the guest looks at it from the square in front."""
        self.box(facing(q, front), x, 1, z)
        if on:
            self.box(on, x, 2, z)
        dx, dz, yaw = {"+x": (1, 0, 90), "-x": (-1, 0, -90), "-z": (0, -1, 0), "+z": (0, 1, 180)}[front]
        self.looks.append([x + dx, z + dz, yaw])

    def till(self, x, z, queue, helper):
        self.box(facing(M.TILL, "-z"), x, 1, z)
        self.tills.append([[x, z - 1 - i] for i in range(queue)])
        self.mobs.append(staff(helper + .5, z + 1.5))

    def giant(self, kind, z=None):
        self.box(QUARTZ, self.w // 2, self.top + 2, z or self.d // 2)
        self.mobs.append({"id": M.GIANT, "at": (self.w / 2, self.top + 3, (z or self.d // 2) + .5), "yaw": 180, "props": {"park:kind": M.ALL_TOYS.index(kind)}})

    def shop(self, side=None):
        """-> the entry its brain needs; checks that every shelf and till can be reached from the doors."""
        rows = floor_map({"size": (self.w, self.d), "_blocks": self.boxes})
        front = [self.w // 2, 0]
        way = reach(rows, tuple(front))
        for x, z, *_ in self.looks + [q for t in self.tills for q in t] + ([side] if side else []):
            assert (x, z) in way, f"shop {self.w}x{self.d}: nobody can get to {x},{z}\n" + "\n".join(reversed(rows))
        return {"rows": rows, "front": front, "side": side, "looks": self.looks, "tills": self.tills}


def exit_shop(name_of_side):
    """The shop at a ride's exit, 7 x 9: the ride is at its x -1 (r: the shop is on the ride's right, seen in the plan's own squares)."""
    p = Plan(7, 9, A, FLOOR_B, B)
    p.house()
    p.box(AIR, 0, 1, 2, 0, 2, 2)                                                    # the door from the ride
    p.box(A, 0, 1, 3, 0, 3, 3)
    p.box(sign("+x", "EXIT\nthrough the\ngift shop!"), 1, 3, 2)
    p.box(dict(sign("-z", "Gift Shop"), n="sign"), 3, 3, 0)
    for z in (4, 5, 6):
        p.shelf(M.SHELF if z != 5 else M.MUGS, 1, z, "+x", TOY("+x"))
    p.shelf(M.SHELF, 5, 3, "-x", TOY("-x")), p.shelf(M.HAT_STAND, 5, 4, "-x")
    p.shelf(M.MUGS, 2, 7, "-z", TOY("-z"))
    p.box(mc("quartz_pillar"), 1, 1, 7, 1, 1, 7), p.box(TOY("-z"), 1, 2, 7)
    p.till(3, 6, 3, 4)
    p.box(QUARTZ, 4, 1, 6), p.box(TOY("-z"), 4, 2, 6), p.box(facing(M.BALLOONS, "-z"), 5, 1, 6)
    p.giant("duck")
    p.mobs[-1]["toy"] = 1
    if name_of_side == "l":                                                         # the same, the other way round
        flip = {"+x": "-x", "-x": "+x"}
        w = p.w
        p.boxes = [(dict(q, dir=flip.get(q["dir"], q["dir"])) if isinstance(q, dict) and "dir" in q else q, w - 1 - x1, y0, z0, w - 1 - x0, y1, z1) for q, x0, y0, z0, x1, y1, z1 in p.boxes]
        p.looks = [[w - 1 - x, z, -yaw] for x, z, yaw in p.looks]
        p.tills = [[[w - 1 - x, z] for x, z in t] for t in p.tills]
        for m in p.mobs:
            m["at"] = (w - m["at"][0], *m["at"][1:])
    return thing(f"exit_shop_{name_of_side}", "Exit Gift Shop", "start", 400, (7, 9), p.boxes, "Riders walk out through this shop.", icon=icon_exit(), brain="shop", high=9,
                 ticket=4, fun=EXIT["fun"], cap=EXIT["cap"], mobs=p.mobs, SHOP=p.shop([0 if name_of_side == "r" else 6, 2]), LATER=True, REFUND=True, NEEDS=["toys", "hats"],
                 ON_SIDE=name_of_side, pull=3)


def gift_shop(key, name, group, w, d, says, n, colours, toys, wide=1, top=3, zone=None, wall=WHITE, **more):
    a, b = colours
    p = Plan(w, d, mc(f"{a}_concrete"), mc(f"{a}_wool"), mc(f"{b}_wool"), top)
    p.house(wide, wall, pots=not zone)
    mid = w // 2
    p.box(sign("-z", f"{name}\nToys and hats!"), mid, 3, 0)
    on = [facing(M.toy_id(t), "+x") for t in toys]
    for i, z in enumerate(range(3, d - 2)):
        p.shelf((M.SHELF, M.MUGS)[i % 2], 1, z, "+x", dict(on[i % 2], dir="+x"))
        p.shelf((M.MUGS, M.SHELF)[i % 2], w - 2, z, "-x", dict(on[(i + 1) % 2], dir="-x"))
    for x in (2, w - 3):
        p.shelf(M.SHELF, x, d - 2, "-z", dict(on[x % 2], dir="-z"))
    for x, q in ((3, M.HAT_STAND), (w - 4, M.BALLOONS)):                            # stands in the middle of the floor
        p.shelf(q, x, 4, "-z")
    if d > 11:
        for x, q in ((3, M.BALLOONS), (w - 4, M.HAT_STAND)):
            p.shelf(q, x, 7, "-z")
        p.till(mid - 2, d - 3, 4, mid - 2), p.till(mid + 2, d - 3, 4, mid + 2)
        p.box(mc("quartz_pillar"), mid, 1, d - 3), p.box(dict(on[0], dir="-z"), mid, 2, d - 3)
    else:
        p.till(mid, d - 3, 4, mid)
        p.box(QUARTZ, mid - 1, 1, d - 3), p.box(QUARTZ, mid + 1, 1, d - 3), p.box(dict(on[1], dir="-z"), mid + 1, 2, d - 3)
    if zone:
        p.box(mc("snow"), 0, top + 2, 0, w - 1, top + 2, 0), p.box(mc("spruce_fence"), w - 1, 1, 0), p.box(lantern(), w - 1, 2, 0)
    p.giant(toys[0])
    up = {"up": {"key": "gift_shop2", "price": n["up"]}} if "up" in n else {}
    return thing(key, name, group, n.get("price", 0), (w, d), p.boxes, says, icon=ICONS[key](), brain="shop", high=top + 6, stars=n.get("stars", 0), ticket=n["ticket"], fun=n["fun"],
                 cap=n["cap"], mobs=p.mobs, SHOP=p.shop(), LATER=True, NEEDS=["toys", "hats"], zone=zone, **up, **more)


def cart():
    pole = mc("birch_fence")
    bx = [(facing(M.TILL, "-z"), 1, 1, 0, 1, 1, 0), (facing(M.HAT_STAND, "-z"), 0, 1, 0, 0, 1, 0), (facing(M.BALLOONS, "-z"), 2, 1, 0, 2, 1, 0),
          (pole, 0, 1, 1, 0, 2, 1), (pole, 2, 1, 1, 2, 2, 1), (facing(SIGN_ID, "-z"), 2, 1, 2, 2, 1, 2), (facing(M.SHELF, "+z"), 0, 1, 2, 0, 1, 2)]
    bx += [(mc(f"{c}_wool"), x, 3, 0, x, 3, 2) for x, c in enumerate(("pink", "white", "pink"))]
    return thing("gift_cart", "Souvenir Cart", "shops", CART["price"], (3, 3), bx, "Balloons and silly hats! Guests wear them all over the park.", icon=ICONS["gift_cart"](), brain="shop",
                 high=4, stars=CART["stars"], ticket=CART["ticket"], fun=CART["fun"], cap=CART["cap"], mobs=[staff(1.5, 1.5)], SHOP={"looks": [], "tills": []}, LATER=True, NEEDS=["toys", "hats"])


def supply_store():
    p = Plan(11, 10, mc("orange_concrete"), mc("light_gray_wool"), mc("gray_wool"))
    p.house(2, mc("light_gray_concrete"), mc("smooth_stone"), pots=False)
    p.box(sign("-z", "SUPPLY STORE\nTake a crate!"), 5, 3, 0)
    crates = {}
    for i, kind in enumerate(M.KINDS):
        x, z, out = (1, 3 + 2 * i, "+x") if i < 3 else (9, 3 + 2 * (i - 3), "-x")
        p.box(mc("barrel"), x, 1, z), p.box(M.crate_id(kind), x, 2, z)
        p.box(sign(out, M.KINDS[kind][0].replace("Crate of ", "") + "\nTap the crate"), x + (1 if i < 3 else -1), 1, z)
        crates[M.crate_id(kind)] = kind
        p.box(mc("barrel"), x, 1, z + 1)
    for x, z, h in ((2, 8, 1), (3, 8, 2), (8, 8, 2), (7, 8, 1)):
        p.box(mc("barrel"), x, 1, z, x, h, z)
    p.box(mc("smooth_stone"), 4, 1, 7, 6, 1, 7), p.box(facing(M.BOARD, "-z"), 5, 2, 7)
    p.box(mc("barrel"), 10, 1, 0), p.box(mc("barrel"), 9, 1, 0)
    p.mobs.append(staff(4.5, 8.5))
    rows = floor_map({"size": (11, 10), "_blocks": p.boxes})
    way = reach(rows, (5, 0))
    assert all((x, z) in way for x in (2, 8) for z in (3, 5, 7)), "\n".join(reversed(rows))
    return thing("supply_store", "Supply Store", "shops", STORE["price"], (11, 10), p.boxes, "Fetch crates of food and toys here and run them to your Cafeteria and gift shops. Every delivery pays, and guests pay double for "
                 "fresh things!", icon=ICONS["supply_store"](), brain="supply", high=5, stars=STORE["stars"], beauty=STORE["beauty"], mobs=p.mobs, ONLY="supply", CRATES=crates, STAFF_ONLY=True)


# ================================================================ kit pictures
PAL = {"P": "ff6fb5", "w": "fbfbf4", "g": "bfe8f4", "Q": "e8e2d6", "D": "7a5434", "Y": "ffd23f", "R": "e8463c", "B": "3f9be8", "o": "f28c28", "G": "9aa0a8", "W": "c99a5c", "d": "8f6636", "L": "9fd8f4", "S": "f4fbff"}


def _house_icon(a, b, top):
    return lambda: outline(grid(top + [f".{a}{b}{a}{b}{a}{b}{a}{b}{a}{b}{a}{b}{a}{b}.", f".{b}{a}{b}{a}{b}{a}{b}{a}{b}{a}{b}{a}{b}{a}.", ".Q............Q.".replace(".", "Q", 0), ".QggggDDDDggggQ.", ".QgYggDwwDggRgQ.", ".QggggDwwDggggQ.",
                                       ".QgBggDwwDggPgQ.", ".QQQQQDwwDQQQQQ.", ".QQQQQDwwDQQQQQ.", "................"], PAL))


def icon_cart():
    return outline(grid(["..RR........YY..", ".RRRR......YYYY.", ".RRRR......YYYY.", "..RR........YY..", "...w........w...", "PwPwPwPwPwPwPwPw", "wPwPwPwPwPwPwPwP", ".D............D.", ".D..BBB..YYY..D.", ".D.BBBBB.YYYo.D.",
                         ".DWWWWWWWWWWWWD.", "..PwPwPwPwPwPw..", "..PwPwPwPwPwPw..", "..WWWWWWWWWWWW..", "...DD......DD...", "...DD......DD..."], PAL))


def icon_store():
    return outline(grid(["................", ".oGoGoGoGoGoGoG.", ".GoGoGoGoGoGoGo.", ".GGGGGGGGGGGGGG.", ".G............G.", ".G.wwww..YYYY.G.", ".GWWWWWWWWWWWWG.", ".GWddddWWddddWG.", ".GWWWWWWWWWWWWG.", ".G.RRGG..PPBB.G.",
                         ".GWWWWWWWWWWWWG.", ".GWddddWWddddWG.", ".GWWWWWWWWWWWWG.", ".GGGGGGGGGGGGGG.", "................", "................"], PAL))


ICONS = {"gift_cart": icon_cart, "gift_shop": _house_icon("P", "w", ["................", "......oo........", ".....oooo.......", ".....oooo.......", "......oo........", "................"]),
         "gift_shop2": _house_icon("B", "Y", ["......LLLL......", ".....LLLLLL.....", "....LLLLLLLL....", "....LLLLLLLL....", ".....LLLLLL.....", "......LLLL......"]),
         "snow_shop": _house_icon("L", "S", ["................", "......SSS.......", ".....SBSBS......", ".....SSSSS......", "....SSSSSSS.....", "SSSSSSSSSSSSSSSS"]), "supply_store": icon_store}
icon_exit = _house_icon("R", "w", ["................", "......YY........", ".....YYYY.......", ".....YYYYoo.....", "....YYYYYY......", "................"])

THINGS = [
    cart(),
    gift_shop("gift_shop", "Gift Shop", "shops", 11, 10, "Toys, mugs, balloons and a shark hat for everybody!", SHOP, ("pink", "white"), ["star", "turtle"]),
    gift_shop("gift_shop2", "Gift Emporium", "start", 15, 13, "The biggest gift shop of them all, with two tills.", SHOP2, ("blue", "yellow"), ["turtle", "star"], wide=2, top=4),
    gift_shop("snow_shop", "Snowy Gift Shop", "shops", 11, 10, "Warm and cosy, and full of fluffy toys.", SNOW, ("light_blue", "white"), ["yeti", "penguin"], zone="winter", wall=mc("spruce_planks")),
    exit_shop("r"), exit_shop("l"), supply_store(),
]
build = M.build


def table_js():
    return ("// MADE BY tools/make_park.py from tools/park/things/shops.py - change it there, not here.\n"
            f"export const GO = {json.dumps(GO, indent=1)};\nexport const SUPPLY = {json.dumps(SUPPLY, indent=1)};\nexport const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const TOYS = {json.dumps([{'key': k, 'id': M.toy_id(k), 'name': v[0], 'ride': TOY_RIDES.get(k)} for k, v in M.TOYS.items()])};\n"
            f"export const SHOP_TOYS = {json.dumps(SHOP_TOYS)};\nexport const EXITS = {json.dumps(exits())};\n"
            f"export const KINDS = {json.dumps({k: {'name': v[0].replace('Crate of ', ''), 'item': M.box_id(k)} for k, v in M.KINDS.items()})};\n"
            f"export const IDS = {json.dumps({'shelf': M.SHELF, 'mugs': M.MUGS, 'hats': M.HAT_STAND, 'balloons': M.BALLOONS, 'board': M.BOARD, 'balloon': M.BALLOON, 'hat_shark': M.HAT_SHARK, 'hat_duck': M.HAT_DUCK})};\n"
            f"export const HATS = {json.dumps(people.HATS)};\nexport const CARRY = {json.dumps(people.CARRY)};\n")
