"""The Aquarium (a Shack Desk upgrade): the numbers and words the script uses -> scripts/aquarium_table.js, plus
(through aquarium_models.py) the visitors, the creatures you see in the tanks (the sea creatures' own models) and the Aquarium Desk.

Change things here, then run `python tools/make_ocean.py` and deploy:
    A        visitors: how often they come, how many at once, what they pay, how long they look, how fast they walk
    LIKE     how much visitors like the aquarium (points) and STARS: how many points make one to five stars
    HOLDS    how many creatures each tank holds
    STYLE    how each kind of creature moves in its tank; SIZES how big creatures look there
    SAYS     what visitors say
    AQ_UPGRADES  the Aquarium Desk's own upgrades (Bigger Tanks, Sea Decorations, Gift Shop, Big Signs, and the new
             floors: Play Floor, Sky Gallery, Deep Sea Room) and their numbers
    FLOOR_BONUS  what every extra floor with something on show adds (points, pay, tanks looked at, visitors at once)
The building is in tools/ocean/shack.py (AQUARIUM, AQ_TANKS) and tools/ocean/aquarium_floors.py (the floors, their
tanks and the stairwell), the price in tools/ocean/upgrades.py.
The game: OceanAddon/behavior_pack/scripts/aquarium.js.  Design notes: OceanAddon/design/aquarium.md.
"""
import json

from . import shack, aquarium_models as models
from .catches import CATCHES, RARITY

UPGRADE = "aquarium"

# ---- visitors (times in seconds; one list entry for each number of stars, 1 to 5)
A = {
    "NEAR": 40,             # visitors come only while a player is this close to the aquarium...
    "AWAY": 20,             # ...and when nobody has been near for this long, the ones there go home
    "FIRST": 4,             # seconds after somebody comes near before the first visitor walks up
    "EVERY": [[70, 100], [55, 85], [45, 70], [35, 55], [30, 45]],   # time between visitors
    "MOST": [2, 3, 3, 4, 5],    # visitors in the aquarium at once
    "PAY": [3, 6, 10, 16, 25],  # Sand Dollars a visitor pays on the way out (more stars, more money)
    "KID_TIP": 2,           # ...and a kid who went down the slide pays this much more
    "KIDS": 0.4,            # how many of the visitors are kids
    "VIEWS": [2, 3],        # tanks a visitor looks into (fewer if there are fewer tanks with creatures)
    "VIEW": [4, 7],         # seconds at each tank
    "SLIDES": [1, 2],       # how many times a kid goes down the slide
    "WALK": 2.5,            # blocks a second
    "CLIMB": 1.6,           # seconds up the ladder
    "SLIDE": 1.2,           # seconds down the slide
    "LAND": 1.6,            # seconds on the mat, cheering
    "SHOW_NEAR": 64,        # the creatures in the tanks are kept up to date while a player is this close
    "WORKS": 0.6,           # a tank works while at least this much of its water is still there
}

# ---- how much visitors like it: points for what is on show (in tanks that work), and the slide
LIKE = {
    "KIND": 3,              # every different kind of creature
    "RARITY": {1: 1, 2: 2, 3: 4, 4: 7, 5: 12, 6: 18, 7: 22, 8: 26, 9: 30, 10: 35},   # every creature, by rarity
    "SAME": 0.5,            # ...but a second (third...) of the same kind counts only this much
    "TANK": 2,              # every tank with something in it
    "ALL_TANKS": 4,         # every tank has something in it
    "SLIDE": 4,             # the slide works (kids love it)
}
STARS = [1, 15, 35, 60, 100]    # points for 1, 2, 3, 4, 5 stars (an empty aquarium has none: nobody comes)
HOLDS = {"big": 8, "coral": 5, "window": 3,    # creatures each tank holds (tank keys: shack.AQUARIUM_SPOTS["tanks"])
         "rainbow": 5,                          # ...on the Play Floor (aquarium_floors.FLOOR_TANKS)
         "sky": 6, "reef": 5,                   # ...in the Sky Gallery
         "abyss": 5, "glow": 4}                 # ...in the Deep Sea Room

# ---- Aquarium upgrades (2026-12-11, the family: "add aquarium upgrades"), bought at the Aquarium Desk with the
#      shack's Sand Dollars. One price per level and a line saying what each level does (like upgrades.py).
#      "part": what gets built for it (shack.py PARTS), the same part for every level.
AQ_UPGRADES = [
    {"key": "tanks", "name": "Bigger Tanks", "icon": "textures/items/bucket_water", "prices": [600, 1200, 2500],
     "says": ["Every tank holds more: the Big Blue Tank 2 more, the Coral Tank and the Window Tank 1 more each.",
              "Even more room: 2 / 1 / 1 more again.", "The biggest tanks there are: 2 / 1 / 1 more again."]},
    {"key": "decor", "name": "Sea Decorations", "icon": "textures/items/kelp", "prices": [800], "part": "aq_decor",
     "says": ["Kelp, sea grass, more coral and lights in every tank. Visitors love it: the aquarium gets more stars!"]},
    {"key": "gift", "name": "Gift Shop", "icon": "textures/ocean/items/clownfish", "prices": [1000, 2000], "part": "aq_gift",
     "says": ["A little Gift Shop by the slide. On the way out, visitors stop and buy a toy fish: they pay more!",
              "Bigger toys, and they pay even more at the Gift Shop."]},
    {"key": "sign", "name": "Big Signs", "icon": "textures/items/sign", "prices": [700], "part": "aq_sign",
     "says": ["Big signs on the aquarium's wall by the deck: everybody hears about it, so visitors come more often "
              "and more of them at once."]},
    # The new floors (2026-12-12, the young designer: "add second and third floors as well as a basement"). Their
    # parts depend on what else is bought (the stairwell: aquarium_floors.py), so the script picks them ("floor").
    # "needs": bought first. "floor": the floor's key (aquarium_floors.FLOORS).
    {"key": "floor2", "name": "Play Floor", "icon": "textures/items/fireworks", "prices": [1800], "floor": "floor2",
     "says": ["A second floor upstairs, up real stairs: the Rainbow Tank and lots of room for kids to play. More tanks, "
              "and visitors pay more!"]},
    {"key": "floor3", "name": "Sky Gallery", "icon": "textures/items/feather", "prices": [3000], "floor": "floor3",
     "needs": "floor2",
     "says": ["A third floor on top, with glass walls and a glass roof full of sunshine: the Sky Tank and the Sunny "
              "Reef Tank."]},
    {"key": "basement", "name": "Deep Sea Room", "icon": "textures/items/nautilus", "prices": [2200], "floor": "basement",
     "says": ["A dark, glowing room UNDER the water, down the stairs: the Abyss Tank, the Glow Tank, and glass walls "
              "to look out at the real sea!"]},
]
# The Aquarium Café and its Bigger Menu (2026-12-18): their numbers and words are in cafe_gen.py
from .cafe_gen import UPGRADES as _CAFE_UPGRADES  # noqa: E402
AQ_UPGRADES += _CAFE_UPGRADES
MORE_ROOM = {"big": 2, "coral": 1, "window": 1}     # Bigger Tanks: more room in each tank, for every level
DECOR_POINTS = 8                                    # Sea Decorations: this many points more (when something is on show)
GIFT = [3, 6]                                       # Gift Shop: what a visitor spends there, by its level
GIFT_STOP = 2.5                                     # ...seconds they stand at the Gift Shop
SIGN = {"faster": 0.7, "more": 1}                   # Big Signs: time between visitors x0.7, one more at a time
MORE_ROOM.update({"rainbow": 1, "sky": 2, "reef": 1, "abyss": 1, "glow": 1})   # (Bigger Tanks makes the new floors' tanks bigger too)
# Every extra floor (Play Floor, Sky Gallery, Deep Sea Room) with something on show in it: this many more points,
# Sand Dollars from every visitor, tanks a visitor looks at, and visitors at once.
FLOOR_BONUS = {"points": 4, "pay": 2, "views": 1, "most": 1}
STAIRS_SPEED = 2.0                                  # blocks a second up and down the stairs
SEA_LOOK = 0.35                                     # share of visitors who go down just to look out at the real sea
#                                                     (with the Deep Sea Room; everybody who sees its tanks does)

# ---- how creatures move in a tank (by the kind of picture in catches.py `art`): swim to and fro turning round at the ends,
#      crawl along the bottom turning round, go sideways along the bottom (or hardly move), float up and down
STYLE = {
    "crawl": ["lobster", "horseshoe_crab", "sea_pig", "flounder", "sea_bunny", "hermit"],
    "side": ["crab", "starfish", "clam", "pearl_clam", "oyster", "scallop", "urchin", "sand_dollar", "purse", "eggs"],
    "float": ["jellyfish"],
}
SPEED = {"swim": 0.35, "crawl": 0.12, "side": 0.08, "float": 0.25}   # how fast (the to-and-fro clock, about 1 = quick)
STILL = ["clam", "pearl_clam", "oyster", "scallop", "urchin", "sand_dollar", "purse", "eggs"]   # these hardly move
# how big a creature looks in a tank (its model's longest side, in blocks), by its biggest size in cm
SIZES = [(8, 0.45), (25, 0.65), (60, 0.8), (150, 0.95), (400, 1.1), (10 ** 9, 1.3)]
MOST_TALL = 1.5        # ...but never taller than this (the water is 3 high)
MOST_ACROSS = 1.6      # ...or wider than this across the tank

SAYS = {
    "look": ["Ooh, a {name}!", "Look at the {name}!", "What a pretty {name}!", "I like the {name}.", "So that's a {name}!"],
    "wow": ["WOW! A {name}!", "A real {name}! Amazing!", "I've never seen a {name} before!", "Is that really a {name}?!"],
    "kid": ["Look, a {name}!", "A {name}! Hello, {name}!", "Can I keep the {name}?", "The {name} waved at me!"],
    "empty": ["Where are the fish?", "Hmm... this tank is empty."],
    "climb": ["Up I go!", "Slide time!", "Me first!"],
    "slide": ["Wheee!", "Weeeee!", "Yaaay!"],
    "land": ["Again! Again!", "That was fun!", "Best slide ever!"],
    "sea": ["Look at the real sea!", "It's like being in a submarine!", "The sea goes on for ever!",
            "Look, real sea out there!", "So deep and blue!"],
    "wild": ["Look! A real {name} out there in the sea!", "A wild {name} swimming past!", "Is that a real {name}?!"],
    "up": ["Let's go upstairs!", "Up the stairs!", "What's on the next floor?"],
    "down": ["Down to the deep sea!", "Down the stairs!", "Ooh, it's dark down here!"],
    "shop": ["I'll buy a toy {name}!", "A toy {name} for me, please!", "Look, a cuddly {name}!", "Can I have a {name} toy?"],
    "bye": {1: ["Hmm, only a few sea creatures.", "Nice, but a bit empty."],
            2: ["A nice little aquarium!", "That was nice. Thank you!"],
            3: ["What a lovely aquarium!", "I'll come back soon!"],
            4: ["Wow, so many sea creatures!", "I'm telling all my friends!"],
            5: ["The best aquarium in the whole world!", "AMAZING! Five stars!"]},
}
# what would make it better (the desk, the visitors and the sign's menu show the first ones that fit)
HINTS = {
    "start": "Put a creature in a tank: hold a fish (or anything you caught) and tap a tank's glass.",
    "dry": "The {tank} has lost its water! Tap the Aquarium Desk and choose Mend the aquarium.",
    "empty": "The {tank} is empty - visitors want to see something in every tank.",
    "slide": "The kids' slide is broken - kids love it! Mend it at the Aquarium Desk.",
    "kinds": "More kinds! Visitors love to see lots of different creatures.",
    "rare": "A Rare (blue) creature or better would make visitors gasp!",
    "legend": "A Legendary (gold) creature would be the star of the show!",
    "full": "Every tank is full. Swap a common creature for a rarer one, or buy Bigger Tanks at the Aquarium Desk.",
    "decor": "Sea Decorations (Aquarium Desk, Upgrades) would make visitors like it even more.",
    "full_floors": "Every tank is full. Build a new floor with more tanks (Aquarium Desk, Upgrades), or swap a common creature for a rarer one.",
    "floors": "A Play Floor upstairs or a Deep Sea Room under the water (Aquarium Desk, Upgrades): more tanks, more visitors, more money!",
    "stairs": "The stairs to the {tank} are broken - visitors can't get there! Mend the aquarium at the Aquarium Desk.",
    "floor_empty": "Put something in the tanks on the {tank} - visitors go there and pay more for it!",
    "top": "Visitors love it! Rarer and rarer creatures make it better still.",
}
STAR_WORDS = {0:"Nobody comes to look at empty tanks", 1: "A little bit nice", 2: "Nice", 3: "Lovely",
              4: "Wonderful", 5: "The best in the world!"}


def style_of(row):
    kind = models.VANILLA_ART[row["key"]][0] if "art" not in row else row["art"][0]
    for name, kinds in STYLE.items():
        if kind in kinds:
            return name, kind
    return "swim", kind


def fish_numbers():
    """For every catch: its model's number (ocean:kind), how it moves, how big it is shown (ocean:size: the model's
    scale) and, at that size, in blocks: its length the way it moves (len), across (wide) and its height (tall), so
    the script can keep it inside the water."""
    out = {}
    for i, (row, m) in enumerate(zip(CATCHES, models.tank_models())):
        style, kind = style_of(row)
        target = next(s for cm, s in SIZES if row["size"][1] <= cm)
        x0, x1, y0, y1, z0, z1 = m["box"]
        xs, ys, zs = max(x1 - x0, 1), max(y1 - y0, 1), max(z1 - z0, 1)
        # (a fish swims head first: along its z; a crab goes sideways and a jellyfish drifts: along its x)
        along, across = (xs, zs) if style in ("side", "float") else (zs, xs)
        scale = min(target * 16 / max(xs, zs), MOST_TALL * 16 / ys, MOST_ACROSS * 16 / across)
        out[row["key"]] = {"kind": i, "style": models.STYLES[style], "size": round(scale, 4),
                           "len": round(along * scale / 16, 3), "wide": round(across * scale / 16, 3),
                           "tall": round(ys * scale / 16, 3), "speed": 0.0 if kind in STILL else SPEED[style]}
    return out


def check():
    keys = [t["key"] for t in shack.AQUARIUM_SPOTS["tanks"]]
    assert set(HOLDS) == set(keys), (HOLDS, keys)
    assert STARS == sorted(STARS) and len(STARS) == 5 and STARS[0] > 0
    for k in ("EVERY", "MOST", "PAY"):
        assert len(A[k]) == 5, k
    assert all(a <= b for a, b in A["EVERY"])
    assert set(LIKE["RARITY"]) == set(RARITY)
    for k in ("stand", "walk", "look", "point", "climb", "slide", "happy"):
        assert k in models.POSES, k
    assert models.KIDS and models.GROWN_UPS
    for t in shack.AQUARIUM_SPOTS["tanks"]:
        x0, x1, z0, z1 = t["water"]
        assert HOLDS[t["key"]] <= (x1 - x0 + 1) * (z1 - z0 + 1) * 3, t["key"]
    assert set(SAYS["bye"]) == {1, 2, 3, 4, 5}
    for u in AQ_UPGRADES:
        assert len(u["prices"]) == len(u["says"]), u["key"]
        assert "part" not in u or u["part"] in shack.PARTS, u["key"]
    gift = next(u for u in AQ_UPGRADES if u["key"] == "gift")
    assert len(GIFT) == len(gift["prices"]) and set(MORE_ROOM) == set(HOLDS)
    keys = {u["key"] for u in AQ_UPGRADES}
    for u in AQ_UPGRADES:
        assert u.get("needs") in (None, *keys), u["key"]
        assert "floor" not in u or (u["floor"] in shack.AQUARIUM_SPOTS["floors"] and u["key"] == u["floor"]), u["key"]
    assert {t["floor"] for t in shack.AQUARIUM_SPOTS["tanks"]} <= set(shack.AQUARIUM_SPOTS["floors"])


def table_js():
    check()
    return ("// MADE BY tools/make_ocean.py from tools/ocean/aquarium_gen.py (and shack.py) - change it there, not here.\n"
            f"export const A = {json.dumps(A)};\n"
            f"export const LIKE = {json.dumps(LIKE)};\n"
            f"export const STARS = {json.dumps(STARS)};\n"
            f"export const HOLDS = {json.dumps(HOLDS)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const STAR_WORDS = {json.dumps(STAR_WORDS)};\n"
            f"export const HINTS = {json.dumps(HINTS, indent=1)};\n"
            f"export const PLAN = {json.dumps(shack.AQUARIUM_SPOTS)};\n"
            f"export const FISH = {json.dumps(fish_numbers())};\n"
            f"export const POSES = {json.dumps(models.POSES)};\n"
            f"export const KIDS = {json.dumps(models.KIDS)};\n"
            f"export const GROWN_UPS = {json.dumps(models.GROWN_UPS)};\n"
            f"export const VISITOR = {json.dumps(models.VISITOR_ID)};\n"
            f"export const TANK_FISH = {json.dumps(models.TANK_FISH_ID)};\n"
            f"export const DESK = {json.dumps(models.DESK_ID)};\n"
            f"export const UPGRADE = {json.dumps(UPGRADE)};\n"
            f"export const AQ_UPGRADES = {json.dumps(AQ_UPGRADES, indent=1)};\n"
            f"export const MORE_ROOM = {json.dumps(MORE_ROOM)};\n"
            f"export const DECOR_POINTS = {DECOR_POINTS};\n"
            f"export const GIFT = {json.dumps(GIFT)};\n"
            f"export const GIFT_STOP = {GIFT_STOP};\n"
            f"export const SIGN = {json.dumps(SIGN)};\n"
            f"export const FLOOR_BONUS = {json.dumps(FLOOR_BONUS)};\n"
            f"export const STAIRS_SPEED = {STAIRS_SPEED};\n"
            f"export const SEA_LOOK = {SEA_LOOK};\n")


def build(pack):
    models.build(pack)
    pack.text(pack.bp / "scripts/aquarium_table.js", table_js())
