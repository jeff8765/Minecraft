"""What makes the Water Park's engine a Trampoline Park: its own words, stars, guests' clothes, jumping poses and entrances.

The engine (guests, dollars, stars, kits, the desk, robbers, parties) is the Water Park's: tools/park/ and
ParkAddon/behavior_pack/scripts/. install() changes the tables of the loaded `park` modules in memory, before they
write anything; nothing in tools/park/ or ParkAddon/ is changed.
"""
import copy
import math

from park import core_gen as C
from park import party, people
from park.common import grid, hexc, outline
from park.things import starter as ST

# ---------------------------------------------------------------- stars and words
STARS = [1, 12, 28, 48, 72, 96, 120, 144, 168, 194, 222, 250, 280, 310, 340, 370, 400, 430, 460, 490]
STAR_WORDS = ["Nothing to bounce on yet", "A tiny trampoline park", "A nice little trampoline park", "A fun trampoline park",
              "A great trampoline park", "A five star trampoline park!", "A super trampoline park", "A springy trampoline park",
              "A fantastic trampoline park", "A famous trampoline park", "TEN STARS! Everybody knows this park", "A giant trampoline park",
              "An amazing trampoline park", "A sky-high trampoline park", "A spectacular trampoline park", "A legendary trampoline park",
              "A magical trampoline park", "A world-famous trampoline park", "A record-breaking trampoline park",
              "Almost the best in the whole world...", "TWENTY STARS! The best trampoline park in the whole world!"]
SAYS = {
    "come": ["A trampoline park!", "Yay, let's bounce!", "I've got my grip socks on!", "I'm going to jump SO high!"],
    "ride": ["BOING!", "This is fun!", "Higher! Higher!", "Again! Again!", "I can fly!", "Look at me!"],
    "water": ["BOING!", "Boing boing!", "Wheee!", "I can touch the sky!"],
    "foam": ["POOF!", "It's so squishy!", "Where am I?", "I lost a sock in here!"],
    "flip": ["Did you see my flip?", "Woohoo!", "Ta-daa!", "I'm upside down!"],
    "stuck": ["I'm stuck!", "I'm a fly on the wall!", "Help, I can't get down! Hee hee!"],
    "dunk": ["SLAM DUNK!", "Two points!", "Nothing but net!"],
    "moon": ["One small step...", "So... slow...", "I'm an astronaut!", "Is the moon made of cheese?"],
    "top": ["I made it to the top!", "I can see my house!", "Ding ding ding!"],
    "count": ["3... 2... 1...", "Hold on to your socks!", "Blast off!"],
    "roo": ["Hop hop hop!", "Giddy up, kangaroo!", "Is there a baby in the pouch?"],
    "blob": ["Here he comes...", "Oh no oh no oh no!", "I'm ready, Bob!"],
    "disco": ["I love this song!", "Everything glows!", "Dance and bounce!"],
    "socks": ["Look at my new socks!", "So grippy!", "They have dots on!"],
    "throw": ["Catch!", "Take that!", "Incoming!"],
    "hit": ["You got me!", "Oof! Good throw!", "Bonk!"],
    "lava": ["The floor is LAVA!", "Hot hot hot! Oh... it's squishy.", "I'm lava-proof!", "Phew, it's only foam!"],
    "tune": ["I'm playing it with my FEET!", "Listen to this!", "La la la la la!"],
    "popcorn": ["Pop! Pop! POP!", "I'm a popcorn!", "It smells like butter!"],
    "cake": ["Make a wish!", "I'm standing on a cake!", "Can I eat the floor?"],
    "pingpong": ["Boing! Bonk! Boing!", "Which way is up?", "I'm a ping-pong ball!"],
    "climb": ["Don't look down...", "I'm a mountain goat!", "Almost there!", "Where does my foot go?"],
    "pinball": ["Ding ding ding!", "I'm the ball!", "TILT!", "High score!"],
    "cannon": ["Is this thing safe?", "Three... two...", "Mum, look at me!"],
    "gulp": ["It's dark in here...", "Hello? Hello? Hello?", "Something tickles!"],
    "ufo": ["Take me to your leader!", "I'm floating!", "Can I drive?", "They have cookies up here!"],
    "dodge": ["Missed me!", "Too slow!", "Can't catch me!"],
}
BYE = {1: ["It's a bit small, but bouncy.", "Not much to do yet."], 2: ["A nice little trampoline park!", "That was fun. Thank you!"],
       3: ["What a fun trampoline park!", "I'll come back soon!"], 4: ["So much to do! I love it!", "I'm telling all my friends!"],
       5: ["What a brilliant trampoline park!", "AMAZING! Five stars!"], 10: ["TEN stars! Wow, wow, wow!", "I want to come every day!"],
       15: ["I came from far away to see this park!", "It's like magic here!"],
       20: ["The best trampoline park in the whole world!", "TWENTY STARS! I'll never forget this day!"]}

GUIDE_KEEP = ("Dollars", "The Cafeteria", "The Parking Lot", "Happy guests", "Park upgrades", "Moving things", "Robbers!", "Birthday parties")
GUIDE_NEW = {
    "first": ("Your trampoline park", [
        "You run your own trampoline park! Guests come, pay to get in, and pay for every go.",
        "In a brand-new world the builders make you a big flat field first, so there is lots of room.",
        "You start with two kits: the §lNewbie Check-In Station§r and a §lMini Trampoline§r.",
        "Hold a kit and look at the ground: sparkles show where it will go. Green means it fits. Tap the ground "
        "to build it. Its entrance goes on the square you tap, and it is built away from you.",
        "Build the Check-In Station first. Then put the Mini Trampoline near it. Guests will come!"]),
    "bounce": ("Bouncing and flips", [
        "Step onto any trampoline and up you go! Every bounce is §lhigher§r than the one before. Hold §lsneak§r to stop.",
        "Press §ljump§r while you are in the air to do a §eFLIP§r! Press it again for a double flip, a triple flip...",
        "Walk forward for a front flip, backward for a backflip. Stand still and you never know what you get.",
        "Land your flips on a trampoline and guests who watch throw you a dollar for each. The park remembers its record!",
        "You can't get hurt on a trampoline, however high you go."]),
    "stars": ("Stars", [
        "Every ride, Cafeteria add-on and decoration gives your park points. More points, more stars, all the way up to §ltwenty§r!",
        "New stars bring new things to the shop. The Mega Bounce Arena needs all twenty.",
        "More stars bring more guests, and guests stay for more goes.",
        "A second copy of the same ride gives fewer points than a new kind of ride."]),
    "special": ("Special rides", [
        "§lFoam Pit§r: bounce, flip and dive in. Climb the steps at the far end to get out.",
        "§lSlam Dunk§r: bounce high enough under a hoop and you dunk the ball.",
        "§lSticky Wall§r: jump at the wall and you stick to it! Sneak to come off.",
        "§lDodgeball§r: tap the ball rack to get balls, then throw them. They work on guests anywhere in the park. Bonk!",
        "§lBig Blob§r: climb onto the far end of the blob and wait. Big Bob jumps, and YOU fly.",
        "§lKangaroo Hop§r: tap a kangaroo to ride it.",
        "§lRocket Bounce§r: stand on the launch pad: 3, 2, 1...",
        "§lBounce Tower§r and §lCloud Hop§r: bounce all the way up and ring the bell."]),
    "special2": ("More special rides", [
        "§lLava Foam Pit§r: the floor is lava! Bounce and dive in. It's only orange foam. Watch out for the volcano!",
        "§lRainbow Piano§r: every trampoline plays a note. Can you play a song with your feet?",
        "§lBoing Box§r: there is a trampoline on the ceiling as well. How many times can you go boing in a row?",
        "§lBoing Rock§r: bounce onto the climbing wall and walk against it to climb. Stand still and you slide down slowly; sneak lets go. "
        "Ring the bell at the top, then JUMP: the higher you fall from, the higher the big trampoline throws you!",
        "§lHuman Pinball§r: you are the ball! Bumpers give 100 points, the star gives 500. The park remembers the high score.",
        "§lCircus Cannon§r: walk up the stairs, hop into the barrel, and 3... 2... 1... BOOM!",
        "§lHungry Frog§r: bounce on his tongue until he swallows you. Don't worry, he doesn't like the taste.",
        "§lUFO Beam§r: step into the green light and float up. Jump down the hole at the back to get out."]),
    "socks": ("Bouncy Socks", [
        "Everybody needs grip socks! Buy a §lSock Shop§r and tap it for a pair of §dBouncy Socks§r of your own.",
        "Put them on your feet: you jump higher everywhere, you can do flips anywhere, and falling never hurts."]),
}

# the Water Park's words -> ours, in every file that is built (make_bounce.py; longest first)
WORDS = [
    ("WATER\\nPARK", "BOUNCE\\nPARK"), ("WATER PARK", "BOUNCE PARK"), ("Water Park", "Trampoline Park"), ("water park", "trampoline park"),
    ("water_park", "trampoline_park"), ("Baby Pool", "Mini Trampoline"), ("baby_pool", "mini_tramp"), ("kit_palm", "kit_flags"),
    ("kit_gift_shop", "kit_sock_shop"), ("Gift shops and supplies", "Grip socks"), ("Water things", "Trampoline things"),
    ("A pool party!", "A bouncy party!"), ("Who's coming swimming?", "Who's coming bouncing?"),
    ("I can see the slides!", "I can see the trampolines!"), ("They can't swim across or climb fences.", "They can't climb fences."),
    ("Last one in is a jellyfish!", "Last one up is a pancake!"),
]


# ---------------------------------------------------------------- guests: sporty clothes and bright grip socks
def sporty(key, outfit, top, extra, legs, socks, skin, hair, wear=(), kid=False, **more):
    return dict(key=key, outfit=outfit, top=top, star=extra, scarf=extra, stripe=extra, bottom="shorts", legs=legs, socks=socks, shoes=socks,
                skin=skin, hair=hair, wear=list(wear), kid=kid, **more)


def new_looks():
    """-> one look for each swimmer and each winter guest of the Water Park (kids for kids)."""
    kids = [
        sporty("k_orange", "tee", "ff8a2a", "ffffff", "26304a", "3fd0d4", "f2cfae", "6b3e1f"),
        sporty("k_pink", "tee", "ff6fb5", "ffd23f", "5a3f9a", "7be04a", "f1c6a0", "3a2516", ["pigtails", "bow"], bow="ffd23f"),
        sporty("k_lime", "tee", "7be04a", "2f5fa8", "2f5fa8", "ff6fb5", "8d5a3b", "1a120c", ["cap"], hat="ff8a2a"),
        sporty("k_purple", "stripes", "9a6ae0", "ffd23f", "26304a", "ffd23f", "c98c5d", "2a1d14", ["ponytail"]),
        sporty("k_yellow", "tee", "ffd23f", "e8463c", "e8463c", "3f9be8", "f2cfae", "c46a2a", freckles=True),
        sporty("k_teal", "tee", "23c2b4", "ffffff", "ff6fb5", "ff8a2a", "f3cdb0", "f0cc6a", ["hair_bun", "flower"]),
        sporty("k_red", "stripes", "e8463c", "ffffff", "3a3f4c", "7be04a", "7b4a2c", "1a120c"),
        sporty("k_sky", "tee", "6fc8ff", "ff6fb5", "ffffff", "9a6ae0", "f1c6a0", "8a4a22", ["ponytail"]),
        sporty("k_star", "tee", "26304a", "ffd23f", "ff8a2a", "ffd23f", "c98c5d", "1a120c"),
        sporty("k_mint", "tee", "9af0c8", "9a6ae0", "9a6ae0", "ff6fb5", "f2cfae", "3a2516", ["pigtails"]),
    ]
    bigs = [
        sporty("b_dad", "tee", "3f9be8", "ffffff", "26304a", "ff8a2a", "eec3a2", "6b3e1f", ["glasses"]),
        sporty("b_mum", "tank", "ff5a7a", "ffffff", "26262c", "7be04a", "f1c6a0", "3a2516", ["ponytail"]),
        sporty("b_coach", "stripes", "ff8a2a", "ffffff", "26304a", "3fd0d4", "a8693f", "1a120c", ["moustache", "visor"], hat="ffffff", beard="1a120c"),
        sporty("b_teal", "tank", "23c2b4", "ffffff", "5a3f9a", "ffd23f", "7b4a2c", "1d1410", ["ponytail"]),
        sporty("b_ginger", "tee", "7be04a", "26304a", "3a3f4c", "ff6fb5", "f0c4a4", "b8542a", ["beard"], beard="b8542a"),
        sporty("b_purple", "tank", "9a6ae0", "ffffff", "26262c", "ff8a2a", "c98c5d", "2a1d14", ["hair_bun"]),
        sporty("b_grandpa", "tee", "ffd23f", "e8463c", "4a4032", "3f9be8", "a8693f", "e8e8e8", ["moustache", "glasses"], beard="e8e8e8"),
        sporty("b_cool", "tee", "26262c", "ff6fb5", "ff6fb5", "7be04a", "7b4a2c", "1d1410", ["sunglasses", "cap"], hat="ff6fb5"),
        sporty("b_grandma", "tee", "b59ad6", "ffffff", "3b4f8a", "ffd23f", "f3cdb0", "d9d9de", ["hair_bun", "glasses"]),
    ]
    return kids, bigs


def dress_guests():
    kids, bigs = new_looks()
    for i, lk in enumerate(people.LOOKS):
        if i and (lk.get("swim") or lk.get("role") == "winter"):
            pool = kids if lk.get("kid") else bigs
            fresh = pool.pop(0) if pool else None
            if fresh:
                people.LOOKS[i] = dict(fresh, kid=bool(lk.get("kid")))
        elif lk["key"] == "diver":
            people.LOOKS[i] = dict(bigs.pop(), kid=False)
    bob = sporty("bob", "stripes", "e8463c", "ffffff", "26304a", "ffd23f", "eec3a2", "1a120c", ["moustache", "cap"], hat="ffd23f", beard="1a120c")
    people.LOOKS.append(dict(bob, role="bob"))
    people.KIDS[:] = [i for i, lk in enumerate(people.LOOKS) if lk.get("kid") and not lk.get("role")]
    people.GROWN_UPS[:] = [i for i, lk in enumerate(people.LOOKS) if not lk.get("kid") and i != people.STAFF_LOOK and not lk.get("role")]
    # the park's helpers wear the park's orange
    people.LOOKS[people.STAFF_LOOK] = sporty("helper", "tee", "ff8a2a", "ffffff", "26304a", "7be04a", "a8693f", "1a120c", ["visor"], hat="ffffff")


def bob_look():
    return next(i for i, lk in enumerate(people.LOOKS) if lk["key"] == "bob")


# ---------------------------------------------------------------- jumping poses
FLIP = 0.75                      # seconds one flip takes (15 ticks: scripts/bounce.js FLIP)
NEW_POSES = ["jump", "flip", "backflip", "star", "seat", "throw", "climb"]


def _spin(sign):
    """All the way round, about the middle of the body (the bone turns about the feet, so it is moved as well)."""
    mid = 14.0

    def rot(t):
        return (sign * 360.0 * t / FLIP, 0, 0)

    def pos(t):
        a = math.radians(sign * 360.0 * t / FLIP)
        return (0, mid - mid * math.cos(a), -mid * math.sin(a))
    return {"rotation": rot, "position": pos}


def jump_anims():
    tuck = {"arm_r": {"rotation": (-70, 0, 0)}, "arm_l": {"rotation": (-70, 0, 0)}, "leg_r": {"rotation": (-60, 0, 0)}, "leg_l": {"rotation": (-60, 0, 0)},
            "head": {"rotation": (14, 0, 0)}}

    def flap(sign):
        return lambda t: (-168, 0, -sign * (16 + 12 * math.sin(2 * math.pi * t / 0.5)))
    return {
        "jump": {"length": 0.5, "step": 0.05, "bones": {"arm_r": {"rotation": flap(1)}, "arm_l": {"rotation": flap(-1)}, "leg_r": {"rotation": (-14, 0, 5)},
                                                        "leg_l": {"rotation": (10, 0, -5)}, "head": {"rotation": (-12, 0, 0)}}},
        "flip": {"length": FLIP, "step": 0.05, "bones": {"seat": _spin(-1), **tuck}},
        "backflip": {"length": FLIP, "step": 0.05, "bones": {"seat": _spin(1), **tuck}},
        "star": {"length": 1.0, "step": 0.1, "bones": {"arm_r": {"rotation": lambda t: (0, 0, 118 + 4 * math.sin(2 * math.pi * t))},
                                                        "arm_l": {"rotation": lambda t: (0, 0, -118 - 4 * math.sin(2 * math.pi * t))},
                                                        "leg_r": {"rotation": (0, 0, 32)}, "leg_l": {"rotation": (0, 0, -32)}}},
        "seat": {"length": 1.0, "step": 0.1, "bones": {"leg_r": {"rotation": (-88, 6, 0)}, "leg_l": {"rotation": (-88, -6, 0)}, "arm_r": {"rotation": (30, 0, 10)},
                                                        "arm_l": {"rotation": (30, 0, -10)}, "head": {"rotation": lambda t: (-8, 10 * math.sin(2 * math.pi * t), 0)}}},
        "throw": {"length": 0.8, "step": 0.05, "bones": {"arm_r": {"rotation": lambda t: (-190 + 150 * min(1, t / 0.25) if t < 0.5 else -40 - 150 * (t - 0.5) / 0.3, 0, 0)},
                                                          "arm_l": {"rotation": (-40, 0, -10)}, "leg_r": {"rotation": (18, 0, 0)}, "leg_l": {"rotation": (-22, 0, 0)}}},
        "climb": {"length": 1.0, "step": 0.05, "bones": {"arm_r": {"rotation": lambda t: (-140 - 28 * math.sin(2 * math.pi * t), 0, 6)}, "arm_l": {"rotation": lambda t: (-140 + 28 * math.sin(2 * math.pi * t), 0, -6)},
                                                         "leg_r": {"rotation": lambda t: (-34 + 26 * math.sin(2 * math.pi * t), 0, 6)}, "leg_l": {"rotation": lambda t: (-34 - 26 * math.sin(2 * math.pi * t), 0, -6)},
                                                         "head": {"rotation": (-26, 0, 0)}}},
    }


def teach_poses():
    n = max(people.POSES.values())
    for i, name in enumerate(NEW_POSES):
        people.POSES[name] = n + 1 + i
        people.STATE_ANIMS[name] = [name]
    old = people.anims
    people.anims = lambda: {**old(), **jump_anims()}


# ---------------------------------------------------------------- the Check-In Stations, in the park's own colours
RECOLOUR = {"minecraft:light_blue_wool": "minecraft:orange_wool", "minecraft:cyan_wool": "minecraft:lime_wool",
            "minecraft:cyan_concrete": "minecraft:orange_concrete", "minecraft:cyan_terracotta": "minecraft:purple_concrete",
            "minecraft:light_blue_concrete": "minecraft:magenta_concrete"}
CHECKIN_SAYS = {
    "checkin4": "Guests hop into your park right under a rainbow! A big ticket office lets many more of them in at once.",
}


def checkins():
    out = []
    for t in (ST.CHECKIN_1, ST.CHECKIN_2, ST.CHECKIN_3, ST.CHECKIN_4, ST.CHECKIN_5):
        t = copy.copy(t)
        t["_blocks"] = [((RECOLOUR.get(b[0], b[0]) if isinstance(b[0], str) else b[0]), *b[1:]) for b in t["_blocks"]]
        t["says"] = CHECKIN_SAYS.get(t["key"], t["says"])
        out.append(t)
    return out


def pack_icon():
    from PIL import Image
    small = outline(grid([
        "................",
        "......ooo.......",
        ".....offfo......",
        ".y...offfo...y..",
        "..y...fff...y...",
        "...ooooooooo....",
        "......ooo.......",
        "......ooo.......",
        ".....bb.bb......",
        "....bb...bb.....",
        "....gg...gg.....",
        "................",
        ".BBBBBBBBBBBBBB.",
        ".BkkkkkkkkkkkkB.",
        ".P..P......P..P.",
        ".P..P......P..P."], {"o": "ff8a2a", "f": "f2cfae", "y": "ffd23f", "b": "26304a", "g": "7be04a", "B": "3f9be8", "k": "26262c", "P": "9aa4ab"}))
    img = Image.new("RGBA", (16, 16), hexc("c8b0ff"))
    img.alpha_composite(small)
    return img.resize((128, 128), Image.NEAREST)


# ---------------------------------------------------------------- checking and installing
def reach(things):
    """{stars: the points a park can have with one of everything sold before that star}"""
    out = {}
    for n in range(2, 21):
        have = [t for t in things if t["group"] != "start" and t["stars"] < n]
        extra = sum(a["fun"] for t in things for a in t.get("_sold", []) if a["stars"] < n)
        out[n] = extra + sum(t["fun"] for t in have) + min(C.BEAUTY_MOST, sum(t["beauty"] for t in have))
    return out


def check(things):
    keys = {t["key"]: t for t in things}
    for c in C.CHECKIN:
        assert c["key"] in keys, c["key"]
    assert STARS == sorted(STARS) and len(STARS) == 20 and len(STAR_WORDS) == 21
    if "mega_arena" in keys:
        for n, top in reach(things).items():
            assert top >= STARS[n - 1] * 1.08, f"{n} stars need {STARS[n - 1]} points; one of everything sold before gives {top}: {reach(things)}"
        for n in range(1, 21):
            sold = [t for t in things if t["group"] != "start"] + [a for t in things for a in t.get("_sold", [])]
            assert any(t["stars"] == n for t in sold), f"nothing new at {n} stars"
    first = keys["mini_tramp"]
    assert STARS[0] <= first["fun"] < STARS[1], "the Mini Trampoline alone should make one star"


def install():
    C.STARS[:] = STARS
    C.STAR_WORDS[:] = STAR_WORDS
    C.SAYS.update(SAYS)
    C.SAYS["bye"] = BYE
    old = {name: (name, lines) for name, lines in C.GUIDE}
    N = GUIDE_NEW
    C.GUIDE[:] = [N["first"], N["bounce"], old["Dollars"], N["stars"], N["special"], N["special2"], N["socks"], old["The Cafeteria"], old["The Parking Lot"],
                  old["Happy guests"], old["Park upgrades"], old["Moving things"], old["Robbers!"], old["Birthday parties"]]
    C.check = check
    C.pack_icon = pack_icon
    dress_guests()
    teach_poses()
    assert party  # (its words are changed by WORDS)
