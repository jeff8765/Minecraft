"""Building Upgrades (Shack Desk -> Building Upgrades): cool upgrades for the cabin, the Lighthouse and the Fish
Restaurant -> scripts/buildings_table.js, plus four blocks (the Cosy Stove, the Telescope, the Fog Horn, the Ice Cream
Cart) and the mounted trophies on the Trophy Wall (ocean:trophy_fish).

Change things here, then run `python tools/make_ocean.py` and deploy:
    BUILDINGS     the buildings that have upgrades (the cabin always; the others once bought at the Shack Desk)
    B_UPGRADES    every upgrade: its price for each level, what it says, the plan parts each level builds
    REST, LAMP, TELE, HORN, STOVE, TABLES, MUSIC, ICE, TROPHY    what they do (times in seconds)
The parts themselves: tools/ocean/building_plan.py. The game: scripts/buildings.js. Notes: design/buildings.md.
"""
import json

from . import blocks, building_plan as plan, shack
from . import aquarium_gen, aquarium_models as am
from .catches import CATCHES
from .common import hexc, shade

TROPHY_MOB = "ocean:trophy_fish"

BUILDINGS = {
    "cabin": {"name": "The Cabin", "icon": "textures/items/door_spruce", "needs": None, "part": "base"},
    "lighthouse": {"name": "The Lighthouse", "icon": "textures/blocks/sea_lantern", "needs": "lighthouse", "part": "lighthouse"},
    "restaurant": {"name": "The Fish Restaurant", "icon": "textures/ocean/items/fish_sandwich", "needs": "restaurant",
                   "part": "restaurant"},
}

# parts: one list per level. "@chimney" = the stove's chimney: through the old roof, or through the Upstairs Bedroom's
B_UPGRADES = [
    {"key": "cabin_upstairs", "building": "cabin", "name": "Upstairs Bedroom", "icon": "textures/items/bed_red",
     "prices": [500], "parts": [["cabin_upstairs"]],
     "says": ["The cabin gets a whole second storey! Stairs inside, a bed for everyone, and a balcony looking out to "
              "sea. Sleep up there at night and everybody wakes up well rested: more luck all the next day."]},
    {"key": "cabin_trophies", "building": "cabin", "name": "Trophy Wall", "icon": "textures/items/item_frame",
     "prices": [250], "parts": [["cabin_trophies"]],
     "says": ["Your best catches hang on the cabin wall: the rarest, the biggest, the tiniest and the newest rare one, "
              "each with a sign saying who caught it. Beat a trophy and win a prize!"]},
    {"key": "cabin_stove", "building": "cabin", "name": "Cosy Stove", "icon": "textures/items/campfire",
     "prices": [150], "parts": [["cabin_stove", "@chimney"]],
     "says": ["A cosy stove with a smoking chimney. Tap it for a hot fish supper: a full tummy, and you can breathe "
              "and see underwater for 3 minutes. Great before a dive!"]},
    {"key": "lh_lamp", "building": "lighthouse", "name": "Brighter Lamp", "icon": "textures/blocks/glowstone",
     "prices": [300, 600, 1200], "parts": [["lh_lamp_1"], ["lh_lamp_2"], ["lh_lamp_3"]],
     "says": ["More lights at the top of the Lighthouse, and at night a beam of light sweeps across the sea. Rare "
              "creatures bite even more at night!",
              "A glowing band round the lamp, a longer beam, and luckier nights.",
              "The whole top glows, the beam reaches far out to sea, and the nights are the luckiest of all!"]},
    {"key": "lh_telescope", "building": "lighthouse", "name": "Telescope", "icon": "textures/items/spyglass",
     "prices": [400], "parts": [["lh_telescope"]],
     "says": ["A telescope at the top of the Lighthouse. Tap it to see what is biting by the dock right now, which "
              "sea creatures swim nearby, and where every super-rare creature lives!"]},
    {"key": "lh_horn", "building": "lighthouse", "name": "Fog Horn", "icon": "textures/items/goat_horn",
     "prices": [300], "parts": [["lh_horn"]],
     "says": ["A Fog Horn by the Lighthouse door. Tap it: BWAAAMP! A shoal of sea creatures that live in your sea "
              "swims up to the end of the dock. Watch them, or catch them with the harpoon!"]},
    {"key": "rs_tables", "building": "restaurant", "name": "More Tables", "icon": "textures/blocks/planks_spruce",
     "prices": [250, 500], "parts": [["rs_tables_1"], ["rs_tables_2"]],
     "says": ["Two more tables and four more chairs: one more customer at a time, and they come more often.",
              "Two more tables by the kitchen: one more customer again, and they come more often still."]},
    {"key": "rs_music", "building": "restaurant", "name": "Music Corner", "icon": "textures/blocks/jukebox_top",
     "prices": [250], "parts": [["rs_music"]],
     "says": ["A jukebox in the corner plays a happy tune while the restaurant is open, and customers wait half as "
              "long again before they give up."]},
    {"key": "rs_icecream", "building": "restaurant", "name": "Ice Cream Stand", "icon": "textures/items/cake",
     "prices": [350], "parts": [["rs_icecream"]],
     "says": ["An ice cream cart by the way out: every customer who liked their meal buys an ice cream on the way "
              "home. More Sand Dollars!"]},
]

REST = {"luck": 1}          # Upstairs Bedroom: luck for every catch by day after a night's sleep up there
LAMP = {
    "luck": [1, 2, 3],      # more luck at night, by level (on top of the Lighthouse's own +1: scripts/luck.js)
    "beam": [16, 24, 32],   # how far the beam reaches (blocks)
    "turn": [5, 6, 7],      # degrees it turns every step
    "every": 3,             # ticks between steps
    "gap": 1.5,             # blocks between the beam's sparkles
    "start": 3,             # the beam starts this far from the lamp's middle (outside the glass)
    "dip": 0.06,            # ...and slopes down a little toward the sea
    "see": 160,             # only while somebody is this close
    "particle": "minecraft:endrod",
}
TELE = {"rolls": 1500, "show": 6, "see": 48}    # Telescope: rolls to work out the chances, kinds shown, how far it sees
HORN = {
    "every": 90,            # seconds before the horn can call again
    "main": [4, 6],         # a shoal of this many of one common kind...
    "extra": [2, 3],        # ...and this many others (rarer ones more likely than when fishing)
    "top": 5,               # never rarer than Legendary
    "most": 30,             # not when this many sea creatures are near the dock already
}
STOVE = {"every": 60, "secs": 180, "near": 8}   # seconds before the next supper; how long it lasts; who gets one
TABLES = {"more": [0, 1, 2], "every": [1.0, 0.85, 0.7], "seats": plan.SPOTS_B["seats"]}
MUSIC = {
    "patience": 1.5,        # customers wait this many times as long
    "beat": 5,              # ticks a note
    "near": 24,             # only while somebody is this close to the jukebox
    "sound": "note.harp",
    # a jolly little tune of our own (note-block steps: 12 = the middle; null = a rest), round and round
    "tune": [12, 16, 19, 16, 17, 21, 19, None, 16, 19, 24, 21, 19, 17, 16, None,
             14, 17, 21, 17, 16, 19, 16, 12, 14, 16, 17, 19, 16, 14, 12, None],
}
ICE = {"share": 0.25, "least": 5, "says": ["Ice cream! Yum!", "A strawberry cone, please!", "Mmm, ice cream!",
                                           "Chocolate for me!"]}
TROPHY = {
    "prize": 15,            # Sand Dollars for a new Rarest / Biggest / Tiniest trophy
    "newest": 3,            # the Newest Rare One: a catch of this rarity or better
    "long": 0.85,           # a mounted creature is at most this long and this tall (blocks)...
    "high": 0.62,
    "lift": 0.14,           # ...hanging this far above the bottom of its square
}
WHERE_WORDS = {"sea": "the sea", "deep": "deep water", "warm": "a warm sea", "cold": "a cold sea", "night": "at night",
               "boat": "from a boat"}
HOW_WORDS = {"rod": "Fishing Rod", "net": "Fishing Net", "trap": "Crab Trap", "harpoon": "Harpoon"}


# ---------------------------------------------------------------- the mounted trophies
def trophy_fish():
    """For every catch: [its model's number (ocean:kind), how it is laid out (swim/crawl: head first along its z;
    side/float: along its x), its scale on the wall, how far it sticks out from the wall (blocks)]."""
    nums = aquarium_gen.fish_numbers()
    style_name = {v: k for k, v in am.STYLES.items()}
    out = {}
    for row in CATCHES:
        f = nums[row["key"]]
        k = min(TROPHY["long"] / max(f["len"], 0.01), TROPHY["high"] / max(f["tall"], 0.01))
        k = min(k, 4.0 / f["size"])                 # (ocean:size goes up to 4)
        out[row["key"]] = [f["kind"], style_name[f["style"]], round(f["size"] * k, 4), round(f["wide"] * k, 3)]
    return out


def trophy_client():
    """The trophy wears the aquarium creature's model (its geometry, skins and fit), but holds still: no swimming."""
    desc = dict(am.tank_fish_client(am.tank_models())["minecraft:client_entity"]["description"])
    anims = {"grow": desc["animations"]["grow"]}
    animate = ["grow"]
    for i in range(len(CATCHES)):
        anims[f"fit{i}"] = desc["animations"][f"fit{i}"]
        animate.append({f"fit{i}": f"q.property('ocean:kind') == {i}"})
    desc.update(identifier=TROPHY_MOB, animations=anims, scripts={"animate": animate})
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": desc}}


def trophy_behavior():
    b = am.tank_fish_behavior()
    ent = b["minecraft:entity"]
    ent["description"] = {**ent["description"], "identifier": TROPHY_MOB,
                          "properties": {k: v for k, v in ent["description"]["properties"].items() if k in ("ocean:kind", "ocean:size")}}
    ent["components"]["minecraft:type_family"] = {"family": ["ocean_trophy"]}
    return b


# ---------------------------------------------------------------- the blocks (model front = -z)
IRON = hexc("2e2f36")
FIRE = hexc("ff8a1e")
BRASS = hexc("c99a3c")
WOOD = hexc("8a6038")
RED = hexc("c8342c")
PINK = hexc("f49ac1")
WHITE = hexc("f6f2ea")


def _flat(c):
    return lambda face, x, y, w, h: c


def _stove(face, x, y, w, h):
    if face == "front" and 3 <= x <= w - 4 and 2 <= y <= h - 4:          # the fire behind the little window
        return hexc("ffd24a") if (x + y * 3) % 4 == 0 else FIRE if y > 3 else hexc("e0541a")
    if y in (0, h - 1) or x in (0, w - 1):
        return shade(IRON, 25)
    return IRON if (x + y) % 5 else shade(IRON, 10)


def _brass(face, x, y, w, h):
    if face in ("front", "back", "side_a", "side_b") and x in (0, w - 1):
        return shade(BRASS, -45)
    return BRASS if (x + y) % 6 else shade(BRASS, 35)


def _lens(face, x, y, w, h):
    if face == "front":
        return hexc("9fd8ff") if 0 < x < w - 1 and 0 < y < h - 1 else shade(BRASS, -30)
    return _brass(face, x, y, w, h)


def _horn(face, x, y, w, h):
    if face == "front":
        return hexc("1a1a1a") if 0 < x < w - 1 and 0 < y < h - 1 else BRASS   # the dark mouth, a brass rim
    return RED if (y // 2) % 3 else shade(RED, -35)


def _cart(face, x, y, w, h):
    if face in ("top", "bottom"):
        return WHITE
    return PINK if (x // 2) % 2 == 0 else WHITE                            # pink and white stripes


def _canopy(face, x, y, w, h):
    if face == "top":
        return PINK if ((x // 4) + (y // 4)) % 2 == 0 else WHITE
    return PINK if (x // 2) % 2 == 0 else WHITE


def stove_boxes():
    return [
        {"origin": (-6, 2, -6), "size": (12, 10, 12), "paint": _stove},
        *[{"origin": (x, 0, z), "size": (2, 2, 2), "paint": _flat(IRON)} for x in (-6, 4) for z in (-6, 4)],
        {"origin": (-7, 12, -7), "size": (14, 1, 14), "paint": _flat(shade(IRON, 15))},
        {"origin": (-2, 13, -2), "size": (4, 3, 4), "paint": _flat(shade(IRON, -8))},     # the pipe up into the bricks
        {"origin": (-3, 13, -6), "size": (6, 1, 4), "paint": _flat(hexc("6a6a70"))},      # a kettle-plate
    ]


def telescope_boxes():
    return [
        {"origin": (-1, 0, -1), "size": (2, 9, 2), "paint": blocks.wood(WOOD)},
        {"origin": (-4, 0, -4), "size": (8, 1, 8), "paint": blocks.wood(shade(WOOD, -20))},
        {"origin": (-2, 9, -2), "size": (4, 2, 4), "paint": _brass},
        {"origin": (-1.5, 11, -8), "size": (3, 3, 12), "paint": _brass},                  # the tube, looking out
        {"origin": (-2, 10.5, -8), "size": (4, 4, 2), "paint": _lens},                     # the big end with its glass
        {"origin": (-1, 11.5, 4), "size": (2, 2, 3), "paint": _flat(shade(BRASS, -50))},   # the eyepiece
    ]


def horn_boxes():
    return [
        {"origin": (-1.5, 0, -1.5), "size": (3, 8, 3), "paint": blocks.wood(WOOD)},
        {"origin": (-3, 0, -3), "size": (6, 1, 6), "paint": blocks.wood(shade(WOOD, -20))},
        {"origin": (-2, 8, -1), "size": (4, 4, 4), "paint": _horn},
        {"origin": (-3, 7, -4), "size": (6, 6, 3), "paint": _horn},
        {"origin": (-4.5, 5.5, -7), "size": (9, 9, 3), "paint": _horn},
        {"origin": (-1, 12, 1), "size": (2, 2, 2), "paint": _flat(BRASS)},               # the handle you press
    ]


def cart_boxes():
    return [
        {"origin": (-7, 3, -5), "size": (14, 8, 10), "paint": _cart},
        *[{"origin": (x, 0, -3), "size": (1, 5, 5), "paint": _flat(hexc("3a3a3a"))} for x in (-8, 7)],
        {"origin": (-0.5, 11, 2), "size": (1, 3, 1), "paint": _flat(WHITE)},
        {"origin": (-8, 14, -5), "size": (16, 2, 13), "paint": _canopy},
        {"origin": (-5, 11, -3), "size": (2, 2, 2), "paint": _flat(PINK)},                 # three scoops on cones
        {"origin": (-1, 11, -3), "size": (2, 2, 2), "paint": _flat(hexc("7a4a2a"))},
        {"origin": (3, 11, -3), "size": (2, 2, 2), "paint": _flat(hexc("a8e6c4"))},
    ]


# ---------------------------------------------------------------- checks
def check():
    keys = [u["key"] for u in B_UPGRADES]
    assert len(set(keys)) == len(keys)
    for u in B_UPGRADES:
        assert u["building"] in BUILDINGS, u["key"]
        assert len(u["prices"]) == len(u["says"]) == len(u["parts"]), u["key"]
        assert all(p > 0 for p in u["prices"]), u["key"]
        for parts in u["parts"]:
            for p in parts:
                assert p == "@chimney" or p in shack.PARTS, (u["key"], p)
    lamp = next(u for u in B_UPGRADES if u["key"] == "lh_lamp")
    for k in ("luck", "beam", "turn"):
        assert len(LAMP[k]) == len(lamp["prices"]), k
    tables = next(u for u in B_UPGRADES if u["key"] == "rs_tables")
    assert len(TABLES["more"]) == len(TABLES["every"]) == len(tables["prices"]) + 1 == len(TABLES["seats"]) + 1
    assert all(n is None or 0 <= n <= 24 for n in MUSIC["tune"])
    # the restaurant: every chair (the plan's and ours) can be walked to from the deck, faces a table, and nothing of
    # ours stands on a chair, a station or the way in
    full = {}
    for name, boxes in shack.PARTS.items():
        if name in getattr(shack, "SPARE", set()):
            continue
        for spec, x0, y0, z0, x1, y1, z1 in boxes:
            bid = spec if isinstance(spec, str) else spec[1]
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        full[(x, y, z)] = bid
    solid = lambda p: p in full and full[p] != "minecraft:air"
    soft = lambda p: not solid(p) or any(k in full[p] for k in ("carpet", "_sign", "_door"))
    walk = lambda x, z, y=1: solid((x, y - 1, z)) and soft((x, y, z)) and soft((x, y + 1, z))
    seen, todo = set(), [(8, shack.RZ0)]
    while todo:
        c = todo.pop()
        if c in seen or not walk(*c):
            continue
        seen.add(c)
        todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
    step = {"+x": (1, 0), "-x": (-1, 0), "+z": (0, 1), "-z": (0, -1)}
    for level in plan.MORE_SEATS:
        for x, z, look in level:
            assert full.get((x, 1, z)) == "minecraft:spruce_stairs", (x, z)
            dx, dz = step[look]
            assert full.get((x + dx, 1, z + dz)) == "minecraft:spruce_slab", f"the chair at {(x, z)} does not face a table"
            sides = [(x, z - 1), (x, z + 1), (x - dx, z)] if look.endswith("x") else [(x - 1, z), (x + 1, z), (x, z - dz)]
            assert any(sd in seen for sd in sides), f"nobody can walk to the chair at {(x, z)}"
    for x, z, look in shack.SEATS:
        assert (x, z - 1) in seen or (x, z + 1) in seen, f"nobody can walk to the chair at {(x, z)} any more"
    for name, (x, y, z) in shack.STATIONS.items():
        assert (x - 1, z) in seen, f"nobody can walk to the {name} any more"
    # the cabin's ground floor: every place the scripts use is still free, the doors and their ways in too
    for name, p in shack.SPOTS.items():
        if name == "fishing" or not (isinstance(p, (list, tuple)) and len(p) == 3):
            continue
        x, y, z = p
        assert not solid((x, y + 1, z)), f"something of ours stands over the spot {name}"
    for x, z in ((0, 4), (0, 12), (0, 2), (0, 14), (5, 8), (4, 11), (-10, shack.LH_Z), (-9, shack.LH_Z)):
        assert walk(x, z), f"the way at {(x, z)} is blocked"
    assert "chest" in full[(-4, 1, 12)] and "chest" in full[(-2, 1, 12)] and "_door" in full[(0, 1, 13)]
    # the way up: the stairs climb one a step, with room above each step and above the step before it, and come out
    # on the upstairs floor
    for i, x in enumerate((4, 3, 2, 1)):
        assert full[(x, 1 + i, 12)] == "minecraft:spruce_stairs", (x, 1 + i)
        assert not any(solid((x, y, 12)) for y in range(2 + i, 4 + i)), f"no room above the step at x {x}"
        assert i == 0 or not solid((x + 1, 3 + i, 12)), f"you bump your head going up to x {x}"
    assert walk(0, 12, 5) and walk(1, 11, 5) and walk(0, 14, 5), "upstairs: the top of the stairs or the balcony"
    # the Lighthouse's lamp room keeps room to step off the ladder
    assert walk(shack.LH_X1 - 2, shack.LH_Z, 14) and walk(shack.LH_X, shack.LH_Z0 + 1, 14), "the lamp room is blocked"


def table_js():
    check()
    return ("// MADE BY tools/make_ocean.py from tools/ocean/buildings_gen.py (and building_plan.py) - change it there, not here.\n"
            f"export const BUILDINGS = {json.dumps(BUILDINGS)};\n"
            f"export const B_UPGRADES = {json.dumps(B_UPGRADES, indent=1)};\n"
            f"export const REST = {json.dumps(REST)};\n"
            f"export const LAMP = {json.dumps(LAMP)};\n"
            f"export const TELE = {json.dumps(TELE)};\n"
            f"export const HORN = {json.dumps(HORN)};\n"
            f"export const STOVE = {json.dumps(STOVE)};\n"
            f"export const TABLES = {json.dumps(TABLES)};\n"
            f"export const MUSIC = {json.dumps(MUSIC)};\n"
            f"export const ICE = {json.dumps(ICE)};\n"
            f"export const TROPHY = {json.dumps(TROPHY)};\n"
            f"export const SPOT = {json.dumps(plan.SPOTS_B)};\n"
            f"export const WHERE_WORDS = {json.dumps(WHERE_WORDS)};\n"
            f"export const HOW_WORDS = {json.dumps(HOW_WORDS)};\n"
            f"export const TROPHY_MOB = {json.dumps(TROPHY_MOB)};\n"
            f"export const TROPHY_FISH = {json.dumps(trophy_fish())};\n")


def build(pack):
    blocks.add(pack, "ocean:cosy_stove", "Cosy Stove", stove_boxes(), turn=True, light=12, sound="metal")
    blocks.add(pack, "ocean:telescope", "Telescope", telescope_boxes(), turn=True)
    blocks.add(pack, "ocean:fog_horn", "Fog Horn", horn_boxes(), turn=True, sound="metal")
    blocks.add(pack, "ocean:ice_cream_cart", "Ice Cream Cart", cart_boxes(), turn=True)
    pack.json(pack.bp / "entities/trophy_fish.json", trophy_behavior())
    pack.json(pack.rp / "entity/trophy_fish.entity.json", trophy_client())
    pack.lang(f"entity.{TROPHY_MOB}.name", "Trophy")
    pack.text(pack.bp / "scripts/buildings_table.js", table_js())
