"""The winter park's numbers and words (ParkAddon/design/winter.md) -> scripts/winter_table.js. The rides, food, decorations
and the Lodge are in things/winter_*.py; the rules are in scripts/winter.js."""
import json

from . import people

WINTER = {
    "NAME": "Shiverpop Valley",
    "DESK": "park:lodge_desk",
    "ACTIVE": 92,           # the winter park runs while a player is this near the Lodge (or near the water park)
    "EDGE": 6,              # rows of slope round the snowy square
    "HALF": 44,             # the snowy square reaches this far each way from the Lodge's entrance
    "GRID": 48,             # winter guests can walk this far from it
    "FAR": 160,             # the Lodge must be this near the Check-In Station
    "START": 100,           # Winter Bucks a new winter park starts with
    "FLAKES": [1, 20, 50, 80, 115],     # winter points for 1 to 5 snowflakes
    "BEAUTY_MOST": 40,      # decorations count for this many points at most
    "MOST": [5, 9, 14, 19, 24],         # winter guests at once, for each snowflake
    "EVERY": [[7, 11], [6, 9], [5, 8], [4, 6], [3, 5]],     # seconds between two of them
    "GOES": [[2, 3], [2, 4], [3, 4], [3, 5], [4, 6]],       # rides a guest wants
    "TIP": 2,               # W$ a very happy guest leaves
    "MORE": 0.03,           # each snowflake brings the water park this much more guests
    "ALL": 110,             # guests in both parks together at most (winter always has room for LEAST)
    "LEAST": 8,
}
# the Lodge's levels: what getting in costs, how many guests at most, the price of getting it (lodge1: dollars, the others W$)
LODGE = [{"key": "lodge1", "fee": 3, "most": 8, "price": 2500, "stars": 4},
         {"key": "lodge2", "fee": 6, "most": 16, "price": 400},
         {"key": "lodge3", "fee": 10, "most": 24, "price": 2000}]
WORDS = ["Fast asleep in the snow", "A frosty little valley", "Cold noses, warm cocoa", "The talk of the penguins", "A real winter wonder", "Mittens is wide awake!"]
SAYS = {
    "come": ["Brrr-illiant!", "I can see my breath!", "I'm wearing four jumpers!", "Snow!"],
    "checkin": ["One snowy ticket, please!", "Is it warm in there?", "My nose is an ice cube!"],
    "wait": ["My toes have gone home.", "This queue is freezing!"],
    "hungry": ["Is there any cocoa?", "I want pancakes!", "I smell marshmallows!", "Noodles! I need noodles!"],
    "nothing": ["I want more snow rides!", "I've done it all already."],
    "lost": ["I can't get there. Too much snow!"],
    "tip": ["Best snow ever! Keep the change!", "Again! Again!"],
    "bye": ["Did that hill just snore?", "Snow went down my back!", "Can we keep the penguin?", "That snowman winked at me.", "I lost a mitten. So did he!",
            "Faster than a penguin!", "My cocoa has a moustache. No, I do!", "Is it bedtime? Say no!"],
}


def table_js(things):
    winter = [t for t in things if t.get("zone") == "winter"]
    keys = [t["key"] for t in winter]
    assert len(WINTER["FLAKES"]) == len(WINTER["MOST"]) == len(WINTER["EVERY"]) == len(WINTER["GOES"]) == len(WORDS) - 1
    if {"tube_hill", "curling", "cocoa_cabin"} <= set(keys):               # (only when every winter module is there)
        for n in range(1, 6):
            have = [t for t in winter if t["group"] != "start" and t["stars"] < n]
            top = sum(t["fun"] for t in have) + min(WINTER["BEAUTY_MOST"], sum(t["beauty"] for t in have))
            assert top >= WINTER["FLAKES"][n - 1] * 1.08, f"{n} snowflakes need {WINTER['FLAKES'][n - 1]} points; one of everything sold before gives {top}"
    return ("// MADE BY tools/make_park.py from tools/park/winter_gen.py - change it there, not here.\n"
            f"export const WINTER = {json.dumps(WINTER)};\nexport const LODGE = {json.dumps(LODGE)};\n"
            f"export const FLAKE_WORDS = {json.dumps(WORDS)};\nexport const WINTER_SAYS = {json.dumps(SAYS)};\n"
            f"export const WINTER_KIDS = {json.dumps(people.WINTER_KIDS)};\nexport const WINTER_GROWN_UPS = {json.dumps(people.WINTER_GROWN_UPS)};\n")
