"""The Fish Restaurant (a Shack Desk upgrade): the numbers and words the script uses -> scripts/restaurant_table.js,
plus (through restaurant_models.py) its blocks, items, the food you see on the stations and the customers.

Change things here, then run `python tools/make_ocean.py` and deploy:
    R          how the cooking games and the customers behave (times in seconds)
    DISHES     what customers order, what it pays and how often it is asked for
    SAYS       what customers say
The building itself is in tools/ocean/shack.py (RESTAURANT), its price in tools/ocean/upgrades.py.
The game: OceanAddon/behavior_pack/scripts/restaurant.js.  Design notes: OceanAddon/design/restaurant.md.
"""
import colorsys
import json

from . import shack, fish_art, restaurant_models as models
from .catches import CATCHES

UPGRADE = "restaurant"
FOOD_MOB = "ocean:kitchen_food"
CUSTOMER = "ocean:customer"

# ---- the kitchen
TOOLS = {"masher": "ocean:masher", "shredder": "ocean:shredder", "spatula": "ocean:spatula", "ladle": "ocean:ladle"}
TOOL_NAMES = {"masher": "Fish Masher", "shredder": "Fish Shredder", "spatula": "Spatula", "ladle": "Soup Ladle"}
FOODS = {"peeled_fish": "ocean:peeled_fish", "fish_patty": "ocean:fish_patty", "grilled_patty": "ocean:grilled_patty",
         "grilled_fish": "ocean:grilled_fish", "fish_sandwich": "ocean:fish_sandwich", "fish_soup": "ocean:fish_soup"}
# what the food is called in your bag: {fish} = the fish it was made from
FOOD_NAMES = {"peeled_fish": "Peeled {fish}", "fish_patty": "{fish} Patty", "grilled_patty": "Grilled {fish} Patty",
              "grilled_fish": "Grilled {fish}", "fish_sandwich": "{fish} Sandwich", "fish_soup": "{fish} Soup"}
STATIONS = {"rack": "ocean:kitchen_rack", "board": "ocean:cutting_board", "grill": "ocean:fish_grill",
            "bread": "ocean:sandwich_board", "pot": "ocean:soup_pot", "sign": "ocean:open_sign"}

# ---- what customers order
#   pay = (base + times x the fish's price at the Fish Crate) x the star bonus, + a tip for every heart of patience left
#   weight = how often it is ordered; food = the customer mob's ocean:food value (what you see them eat)
DISHES = [
    {"key": "sandwich", "item": FOODS["fish_sandwich"], "name": "Fish Sandwich", "base": 15, "times": 2.0, "weight": 5,
     "food": 1, "how": "Cutting Board: mash, then peel. Fish Grill: flip, take off. Sandwich Board: add the bread."},
    {"key": "grilled", "item": FOODS["grilled_fish"], "name": "Grilled Fish", "base": 8, "times": 1.5, "weight": 3,
     "food": 2, "how": "Cutting Board: peel (don't mash). Fish Grill: flip, take off."},
    {"key": "soup", "item": FOODS["fish_soup"], "name": "Fish Soup", "base": 10, "times": 1.5, "weight": 3,
     "food": 3, "how": "Cutting Board: peel (don't mash). Soup Pot: stir."},
]

R = {
    # customers
    "MOST": 3,              # customers in the restaurant at once (there are 8 chairs)
    "FIRST": 3,             # seconds after the sign is flipped to OPEN before the first one walks up
    "EVERY": [20, 40],      # seconds between customers
    "PATIENCE": 200,        # seconds a seated customer waits for their food (three hearts; one goes every third)
    "EAT": 6,               # seconds they eat
    "CHEER": 2.5,           # seconds they cheer (or sulk) before they get up
    "WALK": 3.0,            # blocks a second
    "NEAR": 40,             # a player must be this close to the restaurant, or ...
    "AWAY": 30,             # ... after this many seconds it closes by itself
    # pay
    "STARS": [0.55, 0.8],   # the average score of all the cooking steps: below the first = 1 star, below the second = 2
    "STAR_PAY": [0.8, 1.0, 1.25],
    "TIP": 0.1,             # of the pay, for each heart of patience the customer has left
    # mashing: a meter swings left and right; tap in the green
    "MASH_SWING": 1.6,      # seconds for the meter to go across and back
    "MASH_GREEN": 0.14,     # half the width of the green part (the meter is 1 wide)
    "MASH_OK": 0.32,        # half the width of green + yellow
    "MASH_STEP": [0.2, 0.26, 0.34],   # how much flatter one hit makes it: red, yellow, green (flat at 1)
    "MASH_SCORE": [0.3, 0.65, 1.0],
    # peeling: drag the crosshair across the fish, once for every strip
    "PEEL_STRIPS": 3,
    "PEEL_ENDS": 0.26,      # a stroke starts within this of one end of the board and ends within this of the other
    "PEEL_DEPTH": [0.1, 0.9],  # ... staying on the board (front to back)
    "PEEL_SLIP": 0.2,       # points lost for every time the crosshair slips off half-way
    # grilling
    "COOK": 6,              # seconds until a side is done
    "WINDOW": 5,            # seconds it stays just right; after that it burns
    "EARLY": 0.6,           # flipping before this much of COOK is refused ("not yet")
    "GRILL_SCORE": {"early": 0.6, "right": 1.0, "burnt": 0.25},
    # bread: the top bun slides left and right; tap to drop it
    "BUN_SWING": 1.8,       # seconds for the bun to go across and back
    # soup: move the crosshair round and round the pot
    "STIR_TURNS": 4,
    "STIR_FAST": 8,         # seconds: this fast or faster is a perfect stir ...
    "STIR_SLOW": 25,        # ... this slow is the lowest score (0.4)
    "REACH": 5,             # a cook further than this from a station is not cooking there
}

SAYS = {
    "order": ["{dish}, please!", "One {dish}!", "I'd love a {dish}!", "A {dish} for me, please!"],
    "thanks": ["Yum! Thank you!", "Delicious!", "Mmm, that smells good!", "Just what I wanted!"],
    "happy": ["Best {dish} ever!", "I'll tell all my friends!", "So tasty!"],
    "fine": ["That was nice.", "Thanks!", "Not bad!"],
    "poor": ["Hmm. A bit odd, but I was hungry.", "Well... thanks anyway."],
    "wrong": ["That's not what I ordered! I asked for a {dish}.", "Oh - I wanted a {dish}, please."],
    "gone": ["I can't wait any longer. Bye!", "Too slow... maybe next time."],
    "closed": ["Oh, you're closing? Bye then!"],
}

# ---- the colour of the fish on the board: the tint nearest to each catch's own picture
VANILLA_TINT = {"cod": 6, "salmon": 3, "pufferfish": 4, "tropical_fish": 2}


def _hue_dist(a, b):
    d = abs(a - b)
    return min(d, 1 - d)


def tint_of(row):
    if row["key"] in VANILLA_TINT:
        return VANILLA_TINT[row["key"]]
    try:
        img = fish_art.draw(row).convert("RGBA")
    except Exception:
        return 0
    px = [p for p in img.getdata() if p[3] > 200]
    # the colourful pixels say more than the outline and the white belly
    scored = sorted(px, key=lambda p: -(max(p[:3]) - min(p[:3])))[:max(8, len(px) // 3)]
    if not scored:
        return 0
    r, g, b = (sum(p[i] for p in scored) / len(scored) for i in range(3))
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    best, best_d = 0, 9.0
    for i, t in enumerate(models.TINTS):
        th, ts, tv = colorsys.rgb_to_hsv(*(c / 255 for c in t[:3]))
        # a grey fish goes to a grey tint, a colourful one to the nearest hue
        d = _hue_dist(h, th) * min(s, ts) * 3 + abs(s - ts) * 0.6 + abs(v - tv) * 0.3
        if d < best_d:
            best, best_d = i, d
    return best


def check():
    assert len(models.TINTS) == 8
    assert set(shack.STATIONS) == {v.split(":")[1] for k, v in STATIONS.items() if k != "sign"}, shack.STATIONS
    assert R["MOST"] <= len(shack.SEATS)
    assert all(d["item"] in FOODS.values() for d in DISHES)
    assert len({d["food"] for d in DISHES}) == len(DISHES)
    for k in ("stand", "walk", "sit", "eat", "happy", "sad"):
        assert k in models.POSES, k


def table_js():
    check()
    tints = {r["key"]: tint_of(r) for r in CATCHES}
    return ("// MADE BY tools/make_ocean.py from tools/ocean/restaurant_gen.py (and shack.py) - change it there, not here.\n"
            f"export const R = {json.dumps(R)};\n"
            f"export const DISHES = {json.dumps(DISHES, indent=1)};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const TOOLS = {json.dumps(TOOLS)};\n"
            f"export const TOOL_NAMES = {json.dumps(TOOL_NAMES)};\n"
            f"export const FOODS = {json.dumps(FOODS)};\n"
            f"export const FOOD_NAMES = {json.dumps(FOOD_NAMES)};\n"
            f"export const STATIONS = {json.dumps(STATIONS)};\n"
            f"export const PLAN = {json.dumps(shack.RESTAURANT_SPOTS)};\n"
            f"export const TOP = {models.TOP / 16};  // a station's work surface, blocks above the block's bottom\n"
            f"export const POT_TOP = {models.POT_TOP / 16};\n"
            f"export const TINT = {json.dumps(tints)};\n"
            f"export const LOOKS = {len(models.LOOKS)};\n"
            f"export const POSES = {json.dumps(models.POSES)};\n"
            f"export const FOOD_MOB = {json.dumps(FOOD_MOB)};\n"
            f"export const CUSTOMER = {json.dumps(CUSTOMER)};\n"
            f"export const UPGRADE = {json.dumps(UPGRADE)};\n")


def build(pack):
    models.build(pack)
    pack.text(pack.bp / "scripts/restaurant_table.js", table_js())
