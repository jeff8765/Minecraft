"""The Water Park's people: the guests (park:guest) and the park's own staff (park:staff, who stand at the Check-In
Station and the food stands). They are the Fishing Shack's visitors (tools/ocean/restaurant_models.py: the same
bones, kids drawn smaller) under this add-on's own names, so both add-ons can be in one world, with LOOKS of their
own: most guests come in swimming things.

What they DO is in scripts/guests.js. This module writes their game files:
    LOOKS   who can turn up. NEW LOOKS GO AT THE END: a mob remembers its look by its number in this list.
            The first look is the park's helper (never a guest).
    POSES   name -> the number the script puts in the mob's park:pose
Poses are key-framed from Python (the same way as the Fishing Shack's), so a picture and the game use the same
numbers. Pictures: python tools/preview_park_people.py. NOT yet seen in the real game: splash, swim, the swimsuits.
"""
import json
import math

from ocean import restaurant_models as rm
from ocean import waterpark_models as om
from ocean import workers_gen as wg

from . import shops_models as SM
from .common import hexc, shade

KID_SIZE = rm.KID_SIZE
GUEST_ID = "park:guest"
STAFF_ID = "park:staff"
ROBBER_ID = "park:robber"
_OLD = {lk["key"]: lk for lk in rm.LOOKS}

# A look is one of the Fishing Shack's (by its key), or a swimmer:
#   swim     "trunks" (swimming shorts, bare chest), "suit" (a one-piece swimsuit) or "shirt" (a swim shirt and shorts)
#   top      the swimming things' colour;  trim: their second colour;  pattern: "plain" | "stripes" | "dots" | "waves"
#   skin, hair, wear (hats, glasses, hair: restaurant_models.WEAR), kid
#   flops    flip-flops of this colour (left out: bare feet)
def swimmer(key, swim, top, trim, pattern, skin, hair, wear=(), kid=False, **more):
    return dict(key=key, swim=swim, top=top, trim=trim, pattern=pattern, skin=skin, hair=hair, wear=list(wear), kid=kid,
                outfit="tank", bottom="shorts", legs=top, shoes=skin, **more)


# ...or somebody dressed for the winter park: coat (a puffy jacket, trim = its zip, cuffs and stripe), legs (snow trousers), hat (a
#   bobble hat with a band and a bobble) or muffs (ear muffs), scarf, mittens; skin, hair, wear, kid
WARM_WEAR = ("beanie", "earmuffs", "winter_scarf")


def warm(key, coat, trim, legs, hat, scarf, mittens, skin, hair, wear=(), kid=False, band="ffffff", muffs=None, **more):
    on = (["earmuffs"] if muffs else ["beanie"]) + ["winter_scarf"]
    return dict(key=key, role="winter", warm=True, top=coat, trim=trim, legs=legs, hat=hat, band=band, muffs=muffs or hat, scarf=scarf, mittens=mittens,
                skin=skin, hair=hair, wear=[*wear, *on], kid=kid, outfit="tee", star=trim, bottom="trousers", shoes="4a3a34", **more)


LOOKS = [
    _OLD["lifeguard"],                                                                              # 0: the park's helpers
    _OLD["kid_star"], _OLD["kid_bow"],
    swimmer("boy_blue", "trunks", "2f7fd0", "ffffff", "stripes", "f2cfae", "6b3e1f", kid=True),
    swimmer("girl_pink", "suit", "ff6fb5", "ffffff", "dots", "f1c6a0", "3a2516", ["pigtails", "bow"], kid=True, bow="ffd23f"),
    swimmer("boy_red", "trunks", "e8463c", "ffd23f", "waves", "8d5a3b", "1a120c", ["cap"], kid=True, hat="ffd23f"),
    swimmer("girl_green", "suit", "3fae4a", "ffd23f", "stripes", "c98c5d", "2a1d14", ["ponytail"], kid=True),
    swimmer("boy_shirt", "shirt", "ffd23f", "ff8a2a", "plain", "f2cfae", "c46a2a", kid=True, freckles=True),
    swimmer("girl_purple", "suit", "9a6ae0", "3fd0d4", "waves", "f3cdb0", "f0cc6a", ["hair_bun", "flower"], kid=True),
    _OLD["tourist_red"], _OLD["tourist_blue"], _OLD["grandma"], _OLD["grandpa"], _OLD["surfer"], _OLD["diver"],
    swimmer("dad_green", "trunks", "2f9a55", "ffe36e", "dots", "eec3a2", "6b3e1f", ["sunglasses"], flops="2f7fd0"),
    swimmer("mum_red", "suit", "e2463c", "ffffff", "dots", "f1c6a0", "3a2516", ["hat_sun"], hat="f1d48a", band="e2463c", flops="ffd23f"),
    swimmer("man_orange", "trunks", "ff8a2a", "ffffff", "stripes", "a8693f", "1a120c", ["moustache", "cap"], hat="2f7fd0", beard="1a120c"),
    swimmer("woman_teal", "suit", "23c2b4", "1f6fa8", "waves", "7b4a2c", "1d1410", ["ponytail", "flower"]),
    swimmer("man_shirt", "shirt", "3fa8e8", "ffffff", "stripes", "f0c4a4", "b8542a", ["glasses"], beard="b8542a", flops="e8463c"),
    # ---- not guests (role): the park's guards, robbers, and sneaks (crooks dressed up as guests, in a long coat)
    dict(key="guard", role="guard", what="a park guard", outfit="tee", top="2b4a8a", star="ffd23f", bottom="trousers",
         legs="1f2f55", shoes="1a1a1a", skin="d79a6c", hair="2a1d14", wear=["cap"], hat="2b4a8a"),
    dict(key="robber", role="robber", what="a robber", outfit="stripes", top="1e1e24", scarf="1e1e24", bottom="trousers",
         legs="26262c", shoes="111111", skin="f1c6a0", hair="3a2516", wear=["flat_cap"], hat="26262c", mask=True),
    dict(key="robber_b", role="robber", what="a robber", outfit="stripes", top="1e1e24", scarf="c62828", bottom="trousers",
         legs="26262c", shoes="111111", skin="a8693f", hair="1a120c", wear=["flat_cap", "moustache"], hat="26262c",
         beard="1a120c", mask=True),
    dict(key="sneak", role="sneak", what="somebody in a long coat", outfit="chef", top="c8b08a", tie="6b5a3a",
         bottom="trousers", legs="4a4032", shoes="2a2018", skin="eec3a2", hair="2b2420", wear=["flat_cap", "sunglasses"],
         hat="8a7a5a"),
    dict(key="sneak_b", role="sneak", what="somebody in a long coat", outfit="chef", top="8d9099", tie="3a3d45",
         bottom="trousers", legs="34363c", shoes="151518", skin="c98c5d", hair="1b1410", beard="1b1410",
         wear=["flat_cap", "sunglasses", "moustache"], hat="55585f"),
    # ---- the special robbers (kind: core_gen.py ROB_KINDS)
    dict(key="robber_fast", role="robber", kind="fast", what="Fast Legs", outfit="tank", top="e8463c", bottom="shorts", legs="ffd23f",
         shoes="fbfbf4", skin="c98c5d", hair="c42a20", wear=["visor"], hat="ffd23f", mask=True),
    dict(key="robber_stealer", role="robber", kind="stealer", what="a Stealer", outfit="vest", top="c99a1a", shirt="1e1e24", tie="3fae4a",
         bottom="trousers", legs="26262c", shoes="111111", skin="f1c6a0", hair="1a120c", beard="1a120c", wear=["tricorn", "beard"], hat="1f4a2a", mask=True),
    dict(key="robber_sneaky", role="robber", kind="sneaky", what="a Sneaky Robber", outfit="wetsuit", top="4a2a7a", stripe="8a5ad0",
         bottom="wetsuit", legs="3a2060", shoes="241440", skin="d0b0e0", hair="241440", wear=[], mask=True),
    # a robber nobody can see: every bit of the picture is see-through (scripts/security.js puts it on and off)
    dict(key="unseen", role="unseen", what="nobody", outfit="tee", top="000000", bottom="trousers", legs="000000", shoes="000000",
         skin="000000", hair="000000", wear=[]),
    # ---- the winter park's guests
    warm("snow_boy_red", "e8463c", "ffd23f", "2f5fa8", "3f9be8", "ffd23f", "3fae4a", "f2cfae", "6b3e1f", kid=True),
    warm("snow_girl_purple", "9a6ae0", "ffffff", "5a3f9a", "ff6fb5", "ffffff", "ff6fb5", "f1c6a0", "3a2516", ["pigtails"], kid=True),
    warm("snow_boy_green", "3fae4a", "ff8a2a", "26304a", "ff8a2a", "e8463c", "ffd23f", "8d5a3b", "1a120c", kid=True),
    warm("snow_girl_yellow", "ffd23f", "3fd0d4", "23909c", "ffffff", "3fd0d4", "e8463c", "c98c5d", "2a1d14", ["ponytail"], kid=True, muffs="ff6fb5"),
    warm("snow_dad", "2f7fd0", "ffffff", "3a3f4c", "e8463c", "ffffff", "26262c", "eec3a2", "6b3e1f", ["beard"], beard="6b3e1f"),
    warm("snow_mum", "ff8a5a", "fff2dc", "4a3a5a", "fff2dc", "b0405a", "fff2dc", "f1c6a0", "8a4a22", ["ponytail"], band="b0405a"),
    warm("snow_grandpa", "7a5a3a", "e0c89a", "4a4032", "3f7a4a", "e0c89a", "7a5a3a", "a8693f", "e8e8e8", ["moustache", "glasses"], beard="e8e8e8"),
    warm("snow_skier", "1fb8a8", "ff5fa8", "1c1c28", "26262c", "ff5fa8", "ff5fa8", "7b4a2c", "1d1410", ["sunglasses"], muffs="ffd23f"),
    # ---- twice as fast as Fast Legs (kind: core_gen.py ROB_KINDS): dark as a storm, with yellow lightning (bolt) down his shirt and legs
    dict(key="robber_thunder", role="robber", kind="thunder", what="Thunder Legs", outfit="wetsuit", top="1c2450", stripe="ffd23f", bolt="ffe23f",
         bottom="wetsuit", legs="1c2450", shoes="ffd23f", skin="c98c5d", hair="ffe23f", wear=["visor"], hat="ffd23f", mask=True),
    # ---- both take everything. size: how big he is drawn;  muscle: big arms and a big chest;  cape: a king's cape (his crown is a party hat's: park:hat)
    dict(key="robber_muscle", role="robber", kind="muscle", what="a Muscle Robber", outfit="tank", top="26262c", bottom="shorts", legs="c62828",
         shoes="111111", skin="e0a878", hair="1a120c", beard="1a120c", wear=["moustache"], mask=True, size=1.3, muscle=True),
    dict(key="robber_king", role="robber", kind="king", what="the Robber King", outfit="wetsuit", top="5a1f8a", stripe="ffd23f", bolt="ffd23f",
         bottom="wetsuit", legs="5a1f8a", shoes="ffd23f", skin="f1c6a0", hair="8a4a22", beard="8a4a22", wear=["beard"], mask=True, size=1.12, cape="c62828"),
]
BODY_BONES = {"muscle_chest": "muscle", "muscle_r": "muscle", "muscle_l": "muscle", "cape": "cape"}      # bone -> the word of the looks that show it
def size_of(look):
    return KID_SIZE if look.get("kid") else look.get("size", 1.0)
STAFF_LOOK = 0
KIDS = [i for i, lk in enumerate(LOOKS) if lk.get("kid") and not lk.get("role")]
GROWN_UPS = [i for i, lk in enumerate(LOOKS) if not lk.get("kid") and i != STAFF_LOOK and not lk.get("role")]
GUARD_LOOK = next(i for i, lk in enumerate(LOOKS) if lk["key"] == "guard")
ROBBERS = [i for i, lk in enumerate(LOOKS) if lk.get("role") == "robber" and "kind" not in lk]
KIND_LOOK = {lk["kind"]: i for i, lk in enumerate(LOOKS) if "kind" in lk}       # {"fast": its look, ...}
UNSEEN_LOOK = next(i for i, lk in enumerate(LOOKS) if lk["key"] == "unseen")
WINTER_KIDS = [i for i, lk in enumerate(LOOKS) if lk.get("role") == "winter" and lk.get("kid")]
WINTER_GROWN_UPS = [i for i, lk in enumerate(LOOKS) if lk.get("role") == "winter" and not lk.get("kid")]
SNEAKS = [i for i, lk in enumerate(LOOKS) if lk.get("role") == "sneak"]

POSES = {"stand": 0, "walk": 1, "look": 2, "point": 3, "climb": 4, "slide": 5, "happy": 6, "ride": 7,
         "sit": 8, "eat": 9, "splash": 10, "sad": 11, "swim": 12, "munch": 13, "sleep": 14}
# the animations each pose plays
STATE_ANIMS = {name: [name] for name in POSES}
STATE_ANIMS["sit"] = ["seated", "sit_idle"]
STATE_ANIMS["munch"] = ["seated", "munch"]      # eating at a table
SWIM_TILT = -76.0       # lying on the tummy, head first (the model's front is -z)
SWIM_UP = 5.0           # pixels the swimmer is lifted (the script puts the mob just under the water's top)
# the restaurant's cushion, plate, meals and bites. Name every one: hiding the plate does not hide the meals on it in the
# game (tools/check_hidden_parts.py), and all the guests walked about with a sandwich until 2026-12-21.
HIDDEN = ("booster", "dish", "dish_sandwich", "dish_fish", "dish_soup", "bite_sandwich", "bite_fish", "bite_soup")


# ---------------------------------------------------------------- party hats (scripts/party.js puts them on: park:hat)
# ("snow": a heap of snow on the head, for somebody who was hit by a snowball or came out of an avalanche)
# ("shark", "duck": souvenirs from a gift shop, scripts/brains/shops.js; players can wear the same ones: shops_models.py)
HATS = {"none": 0, "paper": 1, "crown": 2, "snow": 3, "shark": 4, "duck": 5}
# what a guest carries out of a gift shop (park:toy), each a bone of its own
CARRY = {"none": 0, "bag": 1, "balloon": 2, "plush": 3, "foam": 4}
CARRY_BONES = {"carry_bag": "bag", "carry_balloon": "balloon", "carry_plush": "plush", "carry_foam": "foam"}
# what is worn on top of the head comes off while there is a party hat on it
ON_TOP = ("hat_sun", "cap", "propeller", "flat_cap", "hat_sailor", "tricorn", "toque", "visor", "bow", "flower", "beanie")
_PAPER = ("ff5fa8", "ffd23f", "3f9be8", "3fae4a", "b07ae8", "ff8a2a")


def party_bones(bones):
    cone = [wg._cube((-r, 32 + i * 1.5, -r), (2 * r, 1.5, 2 * r), "party_paper") for i, r in enumerate((3, 2.25, 1.5, 0.75))]
    wg._bone(bones, "party_hat", "head", (0, 32, 0), cubes=cone + [wg._cube((-1, 38, -1), (2, 2, 2), "party_pom")])
    band = [wg._cube((-4.4, 31, -4.4), (8.8, 1.6, 8.8), "crown")]
    points = [wg._cube((x - .75, 32.6, z - .75), (1.5, 2, 1.5), "crown_gem" if x and z else "crown")
              for x in (-3.6, 0, 3.6) for z in (-3.6, 0, 3.6) if x or z]
    wg._bone(bones, "party_crown", "head", (0, 31, 0), cubes=band + points)
    heap = [wg._cube((-4.6, 31.4, -4.6), (9.2, 1.8, 9.2), "snow_heap"), wg._cube((-3.6, 33.2, -3.4), (7, 1.6, 7), "snow_heap"), wg._cube((-2, 34.8, -1.8), (4, 1.2, 4), "snow_heap"),
            wg._cube((-4.9, 29.6, 1), (1, 2, 2.4), "snow_heap"), wg._cube((3.9, 30, -2.6), (1, 1.6, 2), "snow_heap")]
    wg._bone(bones, "snow_heap", "head", (0, 31, 0), cubes=heap)
    # souvenirs from the gift shops
    for bone, parts in (("shark_hat", SM.SHARK_HAT), ("duck_hat", SM.DUCK_HAT)):
        wg._bone(bones, bone, "head", (0, 31, 0), cubes=[wg._cube(o, s, part) for o, s, part in parts])
    wg._bone(bones, "carry_bag", "arm_l", (5.5, 12, 0), cubes=[wg._cube((4, 4.6, -3), (3, 6, 6), "gift_bag"), wg._cube((5, 10.6, -1.6), (1, 2, .6), "gift_string"), wg._cube((5, 10.6, 1), (1, 2, .6), "gift_string")])
    wg._bone(bones, "carry_balloon", "body", (6, 13, 0), cubes=[wg._cube((6.4, 13, -.2), (.5, 20, .5), "gift_string"), wg._cube((3.6, 33, -3), (6, 7, 6), "gift_balloon")])
    wg._bone(bones, "carry_plush", "body", (0, 16, -4), cubes=[wg._cube((-2.5, 13.5, -6.4), (5, 4, 4), "duck"), wg._cube((-1.8, 17.5, -6.8), (3.6, 3.4, 3.6), "duck"), wg._cube((-1.2, 18, -8.2), (2.4, 1, 1.4), "beak"),
                                                                 wg._cube((-1.5, 19.4, -7.1), (.8, .9, .4), "hat_eye"), wg._cube((.7, 19.4, -7.1), (.8, .9, .4), "hat_eye")])
    wg._bone(bones, "carry_foam", "arm_r", (-5.5, 12, 0), cubes=[wg._cube((-8, 6.6, -1.6), (5, 5.6, 3.2), "gift_foam"), wg._cube((-6.6, 1.4, -1.5), (2, 5.2, 3), "gift_foam")])
    # what the winter park's guests wear
    wg._bone(bones, "beanie", "head", (0, 31, 0), cubes=[wg._cube((-4.5, 30, -4.5), (9, 2, 9), "beanie_band"), wg._cube((-4.2, 32, -4.2), (8.4, 2.2, 8.4), "beanie"),
                                                         wg._cube((-3, 34.2, -3), (6, 1.4, 6), "beanie"), wg._cube((-1.5, 35.6, -1.5), (3, 3, 3), "bobble")])
    wg._bone(bones, "earmuffs", "head", (0, 31, 0), cubes=[wg._cube((-5.6, 26, -1.8), (1.6, 3.8, 3.6), "muff"), wg._cube((4, 26, -1.8), (1.6, 3.8, 3.6), "muff"),
                                                           wg._cube((-4.8, 32, -0.6), (9.6, 0.8, 1.2), "muff_band"), wg._cube((-4.9, 29.6, -0.6), (0.8, 2.6, 1.2), "muff_band"),
                                                           wg._cube((4.1, 29.6, -0.6), (0.8, 2.6, 1.2), "muff_band")])
    wg._bone(bones, "winter_scarf", "body", (0, 23, 0), cubes=[wg._cube((-4.6, 22.2, -2.9), (9.2, 2.4, 5.8), "scarf_wrap"), wg._cube((1, 15.6, -3.2), (2.4, 7, 1), "scarf_end")])
    # the Muscle Robber's muscles, the Robber King's cape
    wg._bone(bones, "muscle_chest", "body", (0, 20, 0), cubes=[wg._cube((-4.8, 16, -3.6), (9.6, 7.4, 6.6), "big_chest")])
    wg._bone(bones, "muscle_r", "arm_r", (-6, 20, 0), cubes=[wg._cube((-9.4, 16.4, -3.2), (5.6, 7, 6.4), "big_arm")])
    wg._bone(bones, "muscle_l", "arm_l", (6, 20, 0), cubes=[wg._cube((3.8, 16.4, -3.2), (5.6, 7, 6.4), "big_arm")])
    wg._bone(bones, "cape", "body", (0, 23, 2.6), rotation=(6, 0, 0), cubes=[wg._cube((-5.4, 4.5, 2.6), (10.8, 18.6, 1), "cape"), wg._cube((-5.2, 22.2, -3), (10.4, 2, 6.4), "cape_fur")])
    return bones


def _party_paint(look, base):
    c = lambda k: hexc(look.get(k, "ffffff"))
    paper, dots = hexc(_PAPER[LOOKS.index(look) % 6]), hexc(_PAPER[(LOOKS.index(look) + 2) % 6])

    def colour(part, face, x, y, z):
        if part == "party_paper":
            return shade(dots if math.floor((y + x + z) / 1.5) % 3 == 0 else paper, wg.LIGHT[face])
        if part == "snow_heap":
            return shade(hexc("f6fbff"), wg.LIGHT[face] + (wg.speck(x, y, z, 9) - 0.5) * 8)
        if part in ("beanie_band", "beanie", "bobble", "muff", "muff_band", "scarf_wrap", "scarf_end"):
            k = {"beanie_band": c("band"), "beanie": c("hat"), "bobble": c("band"), "muff": c("muffs"), "muff_band": hexc("3a3f4c")}.get(part, c("scarf"))
            if part == "beanie" and face != "top" and 32.6 < y < 33.4 and math.floor(x + z) % 3 == 0:
                k = c("band")                                                    # little knitted dots
            if part == "scarf_end" and math.floor(y / 1.4) % 2 == 0 or part == "scarf_wrap" and face in ("front", "back") and math.floor(x / 1.6) % 3 == 0:
                k = shade(k, -26)
            return shade(k, wg.LIGHT[face] + (wg.speck(x, y, z, 5) - 0.5) * 7)
        if part in SM.HAT_COLOURS:
            return shade(hexc(SM.HAT_COLOURS[part]), wg.LIGHT[face])
        if part in ("gift_bag", "gift_foam", "gift_balloon", "gift_string"):
            k = {"gift_bag": hexc("ffffff") if math.floor(x + z) % 2 else hexc("ff6fb5"), "gift_foam": hexc("3f9be8"), "gift_balloon": dots}.get(part, hexc("f4f4ee"))
            return shade(k, wg.LIGHT[face])
        if part in ("big_chest", "big_arm"):
            return base("torso" if part == "big_chest" else "arm", face, x, y, z)
        if part in ("cape", "cape_fur"):
            fur = part == "cape_fur" or y < 6.6
            k = (hexc("26262c") if wg.speck(math.floor(x), math.floor(y), math.floor(z), 12) < .14 else hexc("fbfbf4")) if fur else c("cape")
            return shade(k, wg.LIGHT[face] + (wg.speck(x, y, z, 5) - 0.5) * 6)
        if part == "party_pom":
            return shade(hexc("ffffff"), wg.LIGHT[face])
        if part == "crown":
            return shade(hexc("ffcf2e"), wg.LIGHT[face])
        if part == "crown_gem":
            return shade(hexc("e8463c") if 33.2 < y < 34.4 else hexc("ffcf2e"), wg.LIGHT[face])
        return base(part, face, x, y, z)
    return colour


# ---------------------------------------------------------------- skins
def _warm_colour(look, base):
    """A puffy winter jacket, snow trousers, mittens and boots."""
    coat, trim, legs, mitts, boots = (hexc(look[k]) for k in ("top", "trim", "legs", "mittens", "shoes"))

    def lit(k, face, x, y, z, more=0):
        return shade(k, wg.LIGHT[face] + (wg.speck(x, y, z, 3) - 0.5) * 5 + more)

    def colour(part, face, x, y, z):
        seam = -18 if math.floor(y * 2) % 5 == 0 else 0                          # the jacket's quilting
        if part == "torso":
            if y < 13:
                return lit(trim, face, x, y, z)
            if face == "front" and abs(x) < 0.5:
                return lit(trim, face, x, y, z, -10 if math.floor(y * 2) % 2 else 0)
            if face == "front" and 14 < y < 16.4 and 1.4 < abs(x) < 3.4:
                return lit(coat, face, x, y, z, -30)                             # pockets
            return lit(trim if 18.4 < y < 19.6 and abs(x) > 0.5 else coat, face, x, y, z, seam)
        if part == "arm":
            if y < 14.6:
                return lit(mitts, face, x, y, z)
            return lit(trim if y < 15.6 else coat, face, x, y, z, 0 if y < 15.6 else seam)
        if part == "thigh":
            return lit(legs, face, x, y, z)
        if part == "shin":
            return lit(boots, face, x, y, z, 14 if 3 < y < 3.8 else 0) if y < 3.8 else lit(legs, face, x, y, z)
        return base(part, face, x, y, z)
    return colour


def look_colour(look):
    """-> colour(part, face, x, y, z) for one look (y in the standing model: feet 0, hips 12, shoulders 24)."""
    base = rm.look_colour(look)
    if look.get("mask"):
        plain = base

        def base(part, face, x, y, z):                      # a robber's mask: a black band round the head, eyes showing
            if part == "head" and 26.6 < y < 29.4 and face != "top" and face != "bottom":
                if not (face == "front" and 27 < y < 29 and 1 < abs(x) < 3):
                    return hexc("17171c")
            return plain(part, face, x, y, z)
    if look.get("bolt"):
        cloth, bolt = base, hexc(look["bolt"])

        def base(part, face, x, y, z):                      # lightning: a zigzag down the shirt, front and back, and down the legs
            if part == "torso" and face in ("front", "back") and 13 < y < 23:
                way = 1 if face == "front" else -1
                if abs(way * x - ((y - 18) * 0.5 - 0.9 if y > 18 else 1.2 - (18 - y) * 0.6)) < 1 or (17 < y < 19 and abs(x) < 2.2):
                    return shade(bolt, wg.LIGHT[face])
            if part in ("thigh", "shin") and face != "top" and 1.5 < y < 11.8 and (y + 1.3 * abs((x + z) % 4 - 2)) % 4 < 1.5:
                return shade(bolt, wg.LIGHT[face])
            return cloth(part, face, x, y, z)
    if look.get("warm"):
        return _warm_colour(look, base)
    swim = look.get("swim")
    if not swim:
        return base
    skin, a, b = hexc(look["skin"]), hexc(look["top"]), hexc(look["trim"])
    flops = hexc(look["flops"]) if "flops" in look else None

    def lit(k, face, x, y, z, salt=3, amount=5):
        return shade(k, wg.LIGHT[face] + (wg.speck(x, y, z, salt) - 0.5) * amount)

    def cloth(face, x, y, z):
        p = look["pattern"]
        k = a
        if p == "stripes" and int(math.floor(y)) % 2 == 0:
            k = b
        elif p == "dots" and wg.speck(math.floor(x * 0.6), math.floor(y * 0.6), math.floor(z * 0.6), 31) < 0.2:
            k = b
        elif p == "waves" and int(math.floor(y + 0.9 * math.sin((x + z) * 1.3))) % 3 == 0:
            k = b
        return lit(k, face, x, y, z, 4, 4)

    def colour(part, face, x, y, z):
        if part == "torso":
            if swim == "trunks":
                return cloth(face, x, y, z) if y < 13.4 else lit(skin, face, x, y, z)       # just the waistband
            if swim == "suit":
                if face in ("front", "back") and y > 21 and abs(x) < 2.4:
                    return lit(skin, face, x, y, z)                                          # the neckline
                if face == "back" and 16 < y <= 21 and abs(x) < 1.6:
                    return lit(skin, face, x, y, z)                                          # a low back
                return cloth(face, x, y, z)
            return cloth(face, x, y, z)                                                      # a swim shirt
        if part == "arm":
            if swim == "shirt" and y >= 19 and face != "bottom":
                return cloth(face, x, y, z)                                                  # short sleeves
            if swim == "suit" and y >= 22.5 and face != "bottom":
                return cloth(face, x, y, z)                                                  # shoulder straps
            return lit(skin, face, x, y, z)
        if part == "thigh":
            if swim == "suit":
                return cloth(face, x, y, z) if y > 10.6 else lit(skin, face, x, y, z)
            if y > 7.4:
                k = cloth(face, x, y, z)
                return shade(k, -22) if y < 8.2 else k                                       # the shorts' hem
            return lit(skin, face, x, y, z)
        if part == "shin":
            if flops and (y < 0.7 or (face == "top" and False)):
                return lit(flops, face, x, y, z, 6, 3)
            if flops and face == "front" and y < 1.6 and abs(abs(x) - 2) < 0.6:
                return lit(flops, face, x, y, z, 6, 3)                                       # the strap between the toes
            return lit(skin, face, x, y, z)
        return base(part, face, x, y, z)
    return colour


def model():
    """-> (bones, texture height, [one skin for each look])."""
    bones = party_bones(rm.customer_bones())
    height = wg.layout(bones)
    from PIL import Image
    skins = [wg.paint(bones, height, _party_paint(lk, look_colour(lk))) for lk in LOOKS]
    skins[UNSEEN_LOOK] = Image.new("RGBA", skins[0].size, (0, 0, 0, 0))
    return bones, height, skins


def hidden(look, hat="none", carry="none"):
    """The bones a look does not show."""
    hide = {w for w in rm.WEAR if w not in look["wear"] or (hat != "none" and w in ON_TOP)}
    hide |= {b for b, h in (("party_hat", "paper"), ("party_crown", "crown"), ("snow_heap", "snow"), ("shark_hat", "shark"), ("duck_hat", "duck")) if h != hat}
    hide |= {b for b, c in CARRY_BONES.items() if c != carry}
    hide |= {w for w in WARM_WEAR if w not in look["wear"] or (hat != "none" and w in ON_TOP)}
    hide |= {b for b, word in BODY_BONES.items() if not look.get(word)}
    if "cap" not in look["wear"]:
        hide.add("propeller")
    return hide | set(HIDDEN)


# ---------------------------------------------------------------- game files
def _rename(obj):
    """The Fishing Shack's names -> ours, all through a piece of game JSON."""
    s = json.dumps(obj)
    s = s.replace("ocean:", "park:").replace(".ocean.", ".park.").replace("textures/ocean/", "textures/park/")
    s = s.replace("ocean_", "park_").replace("park_guest", "guest").replace("park:guest_tapped", "park:tapped")
    return json.loads(s)


def anims():
    """Every animation of a guest: the Fishing Shack park guest's, the customer's sitting and sad, and ours."""
    out = om.guest_anims()
    base = rm.customer_anims()
    out["seated"] = base["seated"]
    out["sad"] = base["sad"]
    # sitting on a beach chair: leaning back, hands on the knees, looking about
    out["sit_idle"] = {"length": 6.0, "step": 0.1, "bones": {
        "body": {"rotation": (-10, 0, 0)},
        "arm_r": {"rotation": (-52, 0, 4)}, "arm_l": {"rotation": (-52, 0, -4)},
        "head": {"rotation": lambda t: (-4, 28 * math.sin(2 * math.pi * t / 6.0), 0)}}}

    # eating a treat standing up: one hand to the mouth, a nibble, down again
    def bite(t):
        u = max(0.0, math.sin(2 * math.pi * t / 2.4))
        return (-40 - 82 * u, -22 * u, 10 * u)
    out["eat"] = {"length": 2.4, "step": 0.1, "bones": {
        "arm_r": {"rotation": bite},
        "arm_l": {"rotation": (0, 0, -4)},
        "head": {"rotation": lambda t: (6 * max(0.0, math.sin(2 * math.pi * t / 2.4)), 0, 0)}}}

    # eating sitting down: one hand on the table, the other to the mouth, a nibble, a little nod
    def munch_arm(t):
        u = max(0.0, math.sin(2 * math.pi * t / 2.4))
        return (-58 - 62 * u, -24 * u, 8 * u)

    def munch_head(t):
        u = max(0.0, math.sin(2 * math.pi * t / 2.4))
        return (8 * u + 3 * math.sin(2 * math.pi * t / 0.4) * (1 if u > 0.8 else 0), 0, 0)
    out["munch"] = {"length": 2.4, "step": 0.1, "bones": {
        "arm_r": {"rotation": munch_arm},
        "arm_l": {"rotation": (-58, 0, -4)},
        "head": {"rotation": munch_head}}}

    # splashing: hopping on the spot, arms up and flapping, kicking the water
    hop = 0.6

    def splash_arm(sign):
        return lambda t: (-150 + 30 * math.sin(2 * math.pi * t / (hop / 2)), 0, -sign * (24 + 14 * math.sin(2 * math.pi * t / hop)))

    def splash_leg(sign):
        return lambda t: (-28 * max(0.0, sign * math.sin(2 * math.pi * t / (hop * 2))), 0, 0)
    out["splash"] = {"length": hop * 2, "step": 0.05, "bones": {
        "arm_r": {"rotation": splash_arm(1)}, "arm_l": {"rotation": splash_arm(-1)},
        "leg_r": {"rotation": splash_leg(1)}, "leg_l": {"rotation": splash_leg(-1)},
        "head": {"rotation": lambda t: (-10, 12 * math.sin(2 * math.pi * t / (hop * 2)), 0)},
        "size": {"position": lambda t: (0, 2.2 * abs(math.sin(2 * math.pi * t / hop)), 0)}}}

    # swimming: lying on the tummy, arms going round, legs kicking
    stroke = 1.2

    def swim_arm(phase):
        return lambda t: (-180 + 70 * math.sin(2 * math.pi * t / stroke + phase), 0, 0)

    def swim_leg(sign):
        return lambda t: (sign * 16 * math.sin(2 * math.pi * t / (stroke / 2)), 0, 0)
    # asleep on the back in a hotel bed (the mob stands at the bed's foot end)
    out["sleep"] = {"length": 4.0, "step": 0.1, "bones": {"seat": {"rotation": (-90, 0, 0)}, "head": {"rotation": (12, 0, 0)},
                                                          "body": {"position": lambda t: (0, 0, .25 * math.sin(2 * math.pi * t / 4))}}}
    out["swim"] = {"length": stroke, "step": 0.05, "bones": {
        "seat": {"rotation": (SWIM_TILT, 0, 0), "position": (0, SWIM_UP, 0)},
        "arm_r": {"rotation": swim_arm(0)}, "arm_l": {"rotation": swim_arm(math.pi)},
        "leg_r": {"rotation": swim_leg(1)}, "leg_l": {"rotation": swim_leg(-1)},
        "head": {"rotation": (-50, 0, 0)}}}
    return out


def controller(short):
    p = "q.property('park:pose')"
    states = {name: {"animations": STATE_ANIMS[name], "blend_transition": 0.2,
                     "transitions": [{other: f"{p} == {POSES[other]}"} for other in POSES if other != name]}
              for name in POSES}
    return {"format_version": "1.10.0", "animation_controllers": {f"controller.animation.park.{short}": {
        "initial_state": "stand", "states": states}}}


def _looks_with(test):
    ids = [i for i, lk in enumerate(LOOKS) if test(lk)]
    return " || ".join(f"q.property('park:look') == {i}" for i in ids) or "false"


def render_controller():
    show = [{"*": True}]
    for w in [*rm.WEAR, *WARM_WEAR]:
        cond = _looks_with(lambda lk, w=w: w in lk["wear"])
        if w == "propeller":
            cond = _looks_with(lambda lk: "propeller" in lk["wear"] and "cap" in lk["wear"])
        if w in ON_TOP and cond != "false":
            cond = f"({cond}) && q.property('park:hat') == 0"
        show.append({w: cond})
    show += [{"party_hat": f"q.property('park:hat') == {HATS['paper']}"}, {"party_crown": f"q.property('park:hat') == {HATS['crown']}"},
             {"snow_heap": f"q.property('park:hat') == {HATS['snow']}"}, {"shark_hat": f"q.property('park:hat') == {HATS['shark']}"},
             {"duck_hat": f"q.property('park:hat') == {HATS['duck']}"}]
    show += [{b: f"q.property('park:toy') == {CARRY[c]}"} for b, c in CARRY_BONES.items()]
    show += [{b: _looks_with(lambda lk, w=word: lk.get(w))} for b, word in BODY_BONES.items()]
    show += [{name: False} for name in HIDDEN]
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.park.guest": {
        "arrays": {"textures": {"Array.skins": [f"Texture.look{i}" for i in range(len(LOOKS))]}},
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": [f"Array.skins[math.clamp(q.property('park:look'), 0, {len(LOOKS) - 1})]"],
        "part_visibility": show}}}


def client(identifier, short):
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": identifier,
        "materials": {"default": "entity_alphatest"},
        "textures": {f"look{i}": f"textures/park/entity/guest_{i}" for i in range(len(LOOKS))},
        "geometry": {"default": "geometry.park.guest"},
        "render_controllers": ["controller.render.park.guest"],
        "animations": {**{name: f"animation.park.guest.{name}" for name in anims()},
                       "moves": f"controller.animation.park.{short}"},
        "scripts": {"pre_animation": [f"v.size = ({_looks_with(lambda lk: lk.get('kid'))}) ? {KID_SIZE} : 1.0;",
                                                *(f"v.size = q.property('park:look') == {i} ? {lk['size']} : v.size;" for i, lk in enumerate(LOOKS) if lk.get("size")), "v.lift = 0.0;"],
                    "animate": ["grow", "propeller", "moves"]}}}}


def behavior(identifier, family, tappable):
    b = _rename(om.guest_behavior())
    ent = b["minecraft:entity"]
    ent["description"]["identifier"] = identifier
    ent["description"]["properties"]["park:look"]["range"] = [0, len(LOOKS) - 1]
    ent["description"]["properties"]["park:pose"]["range"] = [0, max(POSES.values())]
    ent["description"]["properties"]["park:hat"] = {**ent["description"]["properties"]["park:look"], "range": [0, max(HATS.values())], "default": 0}
    ent["description"]["properties"]["park:toy"] = {**ent["description"]["properties"]["park:look"], "range": [0, max(CARRY.values())], "default": 0}
    comp = ent["components"]
    comp["minecraft:type_family"] = {"family": [family, "park_person", "mob"]}
    if tappable:
        it = comp["minecraft:interact"]["interactions"][0]
        it["on_interact"]["event"] = "park:tapped"
        it["interact_text"] = "action.park.catch" if identifier == ROBBER_ID else "action.park.talk"
        ent["events"] = {"park:tapped": {}}
    else:
        comp.pop("minecraft:interact", None)
        ent.pop("events", None)
        comp["minecraft:persistent"] = {}
    return b


def build(pack):
    bones, height, skins = model()
    pack.json(pack.rp / "models/entity/guest.geo.json", rm._geometry("geometry.park.guest", bones, wg.SKIN_W, height))
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    for i, img in enumerate(skins):
        img.save(folder / f"guest_{i}.png")
    pack.json(pack.rp / "render_controllers/guest.render_controllers.json", render_controller())
    pack.json(pack.rp / "animations/guest.animation.json", rm._anim_file("animation.park.guest.", anims()))
    for identifier, short, family, tappable, name in ((GUEST_ID, "guest", "park_guest", True, "Guest"),
                                                      (STAFF_ID, "staff", "park_staff", False, "Park Helper"),
                                                      (ROBBER_ID, "robber", "park_robber", True, "Robber")):
        pack.json(pack.bp / f"entities/{short}.json", behavior(identifier, family, tappable))
        pack.json(pack.rp / f"entity/{short}.entity.json", client(identifier, short))
        pack.json(pack.rp / f"animation_controllers/{short}.animation_controllers.json", controller(short))
        pack.lang(f"entity.{identifier}.name", name)
    pack.lang("action.park.talk", "Say hello")
    pack.lang("action.park.catch", "Catch!")


# ---------------------------------------------------------------- pictures
def pose_at(look, pose, t):
    """The bones' turns and moves for a look in a pose at time t (for pictures)."""
    specs = anims()
    size = size_of(look)
    vals = {"v.size": size, f"{rm.SIT_DROP} * v.size": rm.SIT_DROP * size, f"{rm.SIT_DROP} * v.size + v.lift": rm.SIT_DROP * size,
            "q.life_time * 540": t * 540}
    return rm._pose_at([specs["grow"], specs["propeller"]] + [specs[a] for a in STATE_ANIMS[pose]], t, vals)


def preview(folder):
    """Pictures of every look, front and back, and of the poses. -> the files written"""
    from PIL import Image
    bones, _, skins = model()
    floor = Image.new("RGBA", (256, 256), (236, 217, 160, 255))
    out = []
    pics = []
    for i, lk in enumerate(LOOKS):
        for yaw in (-25, 155):
            sc = rm.Scene(yaw=yaw, pitch=10, zoom=6.0, size=(170, 250), centre=(0.5, 0.84))
            sc.boxes([{"origin": (-10, -2, -10), "size": (20, 2, 20), "uv": [0, 0]}], floor)
            sc.model(bones, skins[i], pose_at(lk, "stand", 0.5), hidden(lk))
            pics.append(rm._label(sc.draw(), f"{i} {lk['key']}"))
    path = folder / "guests_looks.png"
    rm._sheet(pics, 10).save(path)
    out.append(path)
    pics = []
    for i in (3, 16):
        for pose, t in (("walk", 0.2), ("splash", 0.15), ("swim", 0.3), ("sit", 1.0), ("eat", 0.6), ("munch", 0.6), ("happy", 0.4), ("look", 1.0)):
            sc = rm.Scene(yaw=-55, pitch=12, zoom=6.0, size=(220, 260), centre=(0.5, 0.8))
            sc.boxes([{"origin": (-12, -2, -12), "size": (24, 2, 24), "uv": [0, 0]}], floor)
            sc.model(bones, skins[i], pose_at(LOOKS[i], pose, t), hidden(LOOKS[i]))
            pics.append(rm._label(sc.draw(), f"{LOOKS[i]['key']} {pose}"))
    path = folder / "guests_poses.png"
    rm._sheet(pics, 8).save(path)
    out.append(path)
    return out
