"""The Water Park's core: the numbers and words the scripts use (-> scripts/park_table.js), the blocks every park
has (the Check-In Desk, the ride sign, the sprinkler head), the kit items, the Park Guide and the water particles.

Change things here, then run `python tools/make_park.py` and deploy:
    PARK       money at the start, how near things must be, how guests come and what they do
    CHECKIN    the Check-In Station's levels: the entry fee, how many guests at once, the price of the next level
    STARS      park points needed for 1..20 stars;  SAYS: what guests say;  GUIDE: the Park Guide's pages
The things you can buy are in tools/park/things/*.py (how they are written: tools/park/plan.py).
The game: ParkAddon/behavior_pack/scripts/.  Design notes: ParkAddon/design/water_park.md.
"""
import json

from ocean import waterpark_gen as og
from ocean import waterpark_models as om

from . import blocks, people, upgrade_icons
from .common import grid, hexc, outline, shade
from .plan import PAY

MONEY = "$"
DESK_ID = "park:checkin_desk"
SIGN_ID = "park:ride_sign"
SPRINKLER_ID = "park:sprinkler"
GUIDE_ID = "park:guide"
TASER_ID = "park:taser"
PARTICLES = {"spray": "park:spray", "fountain": "park:fountain", "pour": "park:pour", "splash": "park:splash"}

PARK = {
    "START_MONEY": 250,     # dollars a new park starts with
    "RADIUS": 72,           # everything must be built this near the Check-In Station (blocks)
    "GRID": 80,             # guests can walk this far from it
    "ACTIVE": 104,          # the park runs while a player is this near
    "LAND": 80,             # a new world gets a flat field this many blocks each way (scripts/land.js)...
    "LAND_NEW": 12000,      # ...if it is younger than this many ticks when the first player comes
    "GAP": 1,               # squares that must stay free between two things (so guests can walk between them)
    "BUMPY": 3,             # the ground under a new thing may be this much higher or lower than where you tap
    "BUILD_PER_TICK": 6,    # boxes of a plan placed each tick
    "WALK": 2.6,            # guests walk this many blocks a second
    "GLIDE": 2.2,           # ...and move this fast inside a ride
    # ---- one entry for each number of stars, 1 to 20 (as long as STARS)
    "EVERY": [[6, 10], [5, 9], [5, 8], [4, 7], [3, 5], [3, 4.8], [2.9, 4.6], [2.8, 4.4], [2.7, 4.2], [2.6, 4],
              [2.5, 3.8], [2.4, 3.6], [2.3, 3.4], [2.2, 3.2], [2.1, 3.1], [2, 3], [1.9, 2.9], [1.8, 2.8], [1.7, 2.6], [1.5, 2.4]],  # seconds between guests
    "MOST": [5, 8, 12, 17, 24, 26, 28, 30, 32, 34, 36, 38, 40, 41, 42, 44, 45, 46, 47, 48],  # guests in the park at once
    "GOES": [[2, 3], [2, 4], [3, 5], [3, 6], [4, 7], [4, 7], [4, 7], [4, 8], [4, 8], [5, 8],
             [5, 8], [5, 8], [5, 9], [5, 9], [5, 9], [6, 9], [6, 9], [6, 10], [6, 10], [7, 10]],  # things a guest does before going home
    "FIRST": 4,             # seconds after somebody comes near before the first guest walks up
    "KIDS": 0.5,            # how many guests are kids
    "PATIENCE": 14,         # seconds a guest waits at a full ride before giving up
    "PULL": [12, 0.45],      # how much a thing pulls guests: the first number for every ride, and so much for each point of its fun
                             # (asked for 2026-12-23: more guests on the cheap rides; before, a ride with ten times the fun pulled ten times as much)
    "CHEAP_FUN": 10, "CHEAP_FREE": 0.5,      # a go on a ride with at most this much fun is often one extra (it does not use up one of a guest's goes)
    "HUNGRY": 0.35,         # chance a guest is hungry after a go
    "AGAIN": 0.3,           # how much less a guest wants a ride they have been on already
    "MOOD": {"start": 60, "wait": -10, "nothing": -12, "hungry": -8, "repeat": 0.5, "tip": 85, "sad": 30},
    "TIP": 2 * PAY,         # dollars a very happy guest leaves at the Check-In Station on the way out
    "SAY": 2.6,             # seconds a guest's words stay over their head
    "SAY_CHANCE": 0.6,      # how often a guest says something on a ride
    "FROM": [9, 15],        # guests appear this many steps' walk from the Check-In Station
}

# Robbers, sneaks and defenses (scripts/security.js). The defenses themselves are things: things/security.py.
SAFE = {
    "ROB_STARS": 2,          # robbers start to come when the park has this many stars...
    "ROB_MONEY": 150,        # ...and at least this many dollars in the desk
    "ROB_FIRST": 150,        # seconds a park that was never raided is left in peace (once it has the stars)
    "ROB_EVERY": [200, 320], # seconds between raids
    "ROB_MOST": [0, 1, 1, 2, 3],   # robbers in a raid, for 1 to 5 stars (and never more than that)
    "ROB_WALK": 1.8,         # blocks a second sneaking in (guests walk 2.6): time to catch them
    "ROB_RUN": 3.3,          # ...and running away (a player sprints 5.6)
    "ROB_SCARED": 2.3,       # ...and with a guard or a dog after him: his knees shake
    "ROB_FROM": [24, 34],    # they appear this many steps' walk from the Check-In Desk
    "ROB_GRAB": 2.5,         # seconds a robber fiddles with the desk before the dollars are gone
    # the kinds of robbers. stars: they come from this many on; w: how often (the others' w beside it); share: what part of the
    # dollars he takes; walk, run, scared: his speeds (left out: the ones above); unseen: nobody can see him for the
    # first number of seconds out of every so many
    "ROB_KINDS": {
        "robber": {"name": "Robber", "stars": 0, "w": 3},
        "fast": {"name": "Fast Legs", "stars": 3, "w": 2, "walk": 3.0, "run": 4.8, "scared": 3.4,
                 "tip": "Fast Legs runs almost as fast as you. Sprint!"},
        "sneaky": {"name": "Sneaky Robber", "stars": 4, "w": 2, "unseen": [5, 7],
                   "tip": "A Sneaky Robber is invisible for 5 seconds, then you see him for 2. Look for his puffs of dust!"},
        "stealer": {"name": "Stealer", "stars": 5, "w": 2, "share": 0.75,
                    "tip": "A Stealer takes THREE QUARTERS of your dollars. Don't let him get away!"},
        # Thunder Legs goes twice as fast as Fast Legs: he has Fast Legs' speeds (filled in below), and `steps` times a tick
        # he takes the step the others take once. needs: he only comes to a park that has bought this. bold: no guard makes
        # him freeze with fright.
        "thunder": {"name": "Thunder Legs", "stars": 0, "w": 2, "needs": "taser", "steps": 2, "bold": True, "reward": 20 * PAY,
                    "tip": "Thunder Legs is TWICE as fast as Fast Legs. Nobody can outrun him: zap him with your Taser!"},
        # (asked for 2026-12-29) both take ALL the dollars. The Muscle Robber is slow, so a player can run him down; the Robber King has Thunder
        # Legs' speeds, so he too only comes to a park with a Taser. one: there is never more than one of him, not even in the gang
        "muscle": {"name": "Muscle Robber", "stars": 7, "w": 1.5, "share": 1.0, "walk": 1.5, "run": 2.7, "scared": 2.0, "reward": 20 * PAY,
                   "tip": "A Muscle Robber carries off the whole money box: ALL your dollars! But he is slow. Run after him!"},
        "king": {"name": "Robber King", "stars": 10, "w": 0.8, "needs": "taser", "steps": 2, "bold": True, "one": True, "share": 1.0, "reward": 60 * PAY,
                 "tip": "The Robber King is as fast as Thunder Legs AND takes ALL your dollars. Zap him with your Taser before he gets away! There is a big reward."},
    },
    # the Taser: bought once for the whole park at the Check-In Desk (page Gate, parking, safety); a lost one is replaced for free.
    # reach: blocks; rest: seconds between zaps; wide: it still hits somebody this far beside the line you look along (blocks,
    # and so much more for each block he is away); thunder: seconds after buying it until the first Thunder Legs comes
    "TASER": {"price": 900, "stars": 3, "reach": 16, "rest": 1.5, "wide": [1.1, 0.2], "thunder": 12},
    "GANG_STARS": 6,         # from this many stars a raid is sometimes the Robber Gang...
    "GANG_CHANCE": 0.12,     # ...this often...
    "GANG_EACH": 2,          # ...with this many of each kind (eight robbers; with a Taser two Thunder Legs too; the Muscle Robbers and the one king once the park has their stars)
    "ROB_SHARE": 0.5,        # the part of the park's dollars a robber takes (the family's rule: half)
    "ROB_ONCE": 90,          # seconds the desk cannot be robbed again (three robbers in a raid take half, not 7/8;
                             # a Stealer among them: three quarters in all)
    "REWARD": 10 * PAY,      # dollars for catching a robber or a sneak yourself
    "CHASE": 6.5,            # blocks a second a guard or dog runs after a robber
    "SNEAK_STARS": 3,        # sneaks start to come with the guests when the park has this many stars
    "SNEAK_CHANCE": 0.07,    # this share of guests are sneaks (one in the park at a time)
    "SNEAK_LOOK": [14, 22],  # seconds a sneak hangs about before doing it (your chance to spot and tap them)
    "SNEAK_ITEMS": ["sword", "axe", "stink"],
    "XRAY_REWARD": 15 * PAY, # dollars when the X-ray Machine catches a sneak
    "STINK": 45,             # seconds no new guest comes after a stink bomb
    "STINK_NEAR": 14,        # guests this near a stink bomb run home
    "STINK_MOOD": -40,
}
for _k in ("thunder", "king"):
    SAFE["ROB_KINDS"][_k].update({k: SAFE["ROB_KINDS"]["fast"][k] for k in ("walk", "run", "scared")})

# The Check-In Station's levels (its plans are in things/starter.py: checkin1 .. checkin5).
CHECKIN = [
    {"key": "checkin1", "fee": 2 * PAY, "most": 8, "price": 0},
    {"key": "checkin2", "fee": 4 * PAY, "most": 16, "price": 300},
    {"key": "checkin3", "fee": 6 * PAY, "most": 24, "price": 1500},
    {"key": "checkin4", "fee": 9 * PAY, "most": 36, "price": 9000},
    {"key": "checkin5", "fee": 13 * PAY, "most": 48, "price": 25000},
]
# Park upgrades (the desk's page of that name; scripts/upgrades.js): they need no ground, and work from the moment they are bought. For the
# water park only: the winter park has a purse of its own. what each does, key by key:
#   ads    how many more guests come (0.1 = 10%)            room   how many more guests fit in the park
#   rides  how much more a go on a ride pays (shops too)    entry  how much more getting in pays       food   how much more food pays
#   stay   how many more goes a guest wants                 mood   how much bigger tips are, and how much longer guests wait in a line
#   party  how much sooner birthday parties come, and how much bigger their presents are
#   safe   how much less a robber can take
# steps: what it is at each level;  price, stars: what the level costs and needs;  does: "{n}" becomes the step (a part of 1: in %)
UPGRADES = [
    {"key": "ads", "name": "Posters and Flyers", "steps": [.12, .24, .36, .48, .6], "price": [300, 900, 2600, 7000, 16000], "stars": [1, 4, 8, 12, 16],
     "does": "Guests come {n}% more often.", "says": "Put up posters all over town, so everybody hears about your park!"},
    {"key": "room", "name": "Wider Paths", "steps": [2, 4, 6, 9, 12], "price": [500, 1500, 4000, 9000, 20000], "stars": [2, 5, 9, 13, 17],
     "does": "{n} more guests fit in the park.", "says": "More elbow room for everybody, so more guests can be in the park at once."},
    {"key": "rides", "name": "Golden Tickets", "steps": [.1, .2, .3, .4, .5], "price": [600, 1800, 5000, 12000, 26000], "stars": [2, 5, 9, 13, 17],
     "does": "Guests pay {n}% more for every go on a ride, and in the shops.", "says": "Shiny golden tickets! Guests are happy to pay a little more for every ride."},
    {"key": "entry", "name": "VIP Wristbands", "steps": [.15, .3, .45, .6, .75], "price": [400, 1200, 3500, 8000, 18000], "stars": [2, 5, 9, 13, 17],
     "does": "Guests pay {n}% more to get in.", "says": "Every guest gets a sparkly wristband at the Check-In Station and feels like a star."},
    {"key": "food", "name": "Secret Recipes", "steps": [.15, .3, .45, .6, .75], "price": [400, 1100, 3000, 7000, 15000], "stars": [3, 6, 10, 14, 18],
     "does": "Guests pay {n}% more for food and drinks.", "says": "The cooks found Grandma's secret cookbook. Everything tastes even better!"},
    {"key": "stay", "name": "Loyalty Cards", "steps": [1, 2, 3], "price": [900, 4500, 15000], "stars": [3, 8, 14],
     "does": "Every guest does {n} more things before going home.", "says": "A stamp for every ride! Guests want to fill their cards, so they stay longer."},
    {"key": "mood", "name": "Friendly Helpers", "steps": [.5, 1, 1.5], "price": [500, 2500, 9000], "stars": [3, 7, 12],
     "does": "Tips are {n}% bigger, and guests wait {n}% longer in a line before they give up.", "says": "Your helpers learn jokes, magic tricks and everybody's name."},
    {"key": "party", "name": "Party Planner", "steps": [.2, .35, .5], "price": [800, 3500, 11000], "stars": [3, 7, 12],
     "does": "Birthday parties come {n}% sooner, and their presents are {n}% bigger.", "says": "Somebody who plans parties all day long. Cake, balloons, hats... all done!"},
    {"key": "safe", "name": "Steel Safe", "steps": [.2, .4, .6], "price": [600, 3000, 10000], "stars": [2, 6, 11],
     "does": "Robbers get {n}% less of your dollars.", "says": "A strong safe under the Check-In Desk. Robbers can only carry off what lies on top."},
]
for _u in UPGRADES:
    _u["icon"] = "textures/park/items/up_" + _u["key"]          # (pictures: upgrade_icons.py)
# park points needed for 1 .. 20 stars (each star can be reached with what the shop sells before it: check())
STARS = [1, 14, 34, 62, 100, 130, 160, 190, 222, 255, 290, 325, 362, 400, 440, 480, 520, 560, 600, 640]
STAR_WORDS = ["Nothing to do yet", "A tiny water park", "A nice little water park", "A fun water park",
              "A great water park", "A five star water park!", "A super water park", "A splashtastic water park",
              "A fantastic water park", "A famous water park", "TEN STARS! Everybody knows this park", "A giant water park",
              "An amazing water park", "A dazzling water park", "A spectacular water park", "A legendary water park",
              "A magical water park", "A world-famous water park", "A record-breaking water park",
              "Almost the best in the whole world...", "TWENTY STARS! The best water park in the whole world!"]
SAME = [1.0, 0.5, 0.25]              # points for the 1st, 2nd and every later copy of the same thing
BEAUTY_MOST = 120                    # decorations can add this many points at most

SAYS = {
    "come": ["A water park!", "Yay, the water park!", "I've got my swimsuit on!", "Let's go swimming!"],
    "checkin": ["One ticket, please!", "Hello!", "Here you go!"],
    "ride": ["Wheee!", "This is fun!", "SPLASH!", "Again! Again!", "Hee hee!", "So much fun!"],
    "water": ["SPLASH!", "The water's lovely!", "I'm all wet!", "Splashy splashy!", "Ooh, cold!"],
    "food": ["Yum!", "Delicious!", "Mmm!", "Just what I wanted!"],
    "rest": ["Aaah, that's nice.", "A little rest.", "What a lovely day."],
    "wait": ["What a long line!", "I'm tired of waiting.", "Too many people!"],
    "hungry": ["I'm hungry!", "Is there anything to eat here?", "I wish I had a snack."],
    "nothing": ["There's nothing else to do.", "I've done everything already.", "Is that all?"],
    "lost": ["How do I get there?", "I can't find the way!"],
    "bye": {1: ["It's a bit small, but fun.", "Not much to do yet."],
            2: ["A nice little water park!", "That was fun. Thank you!"],
            3: ["What a fun water park!", "I'll come back soon!"],
            4: ["So much to do! I love it!", "I'm telling all my friends!"],
            5: ["What a brilliant water park!", "AMAZING! Five stars!"],
            10: ["TEN stars! Wow, wow, wow!", "I want to come every day!"],
            15: ["I came from far away to see this park!", "It's like magic here!"],
            20: ["The best water park in the whole world!", "TWENTY STARS! I'll never forget this day!"]},
    "tip": ["Here's a little extra. Thank you!", "Keep the change!"],
    "robber": ["Hee hee hee!", "Nobody will see me...", "All those lovely dollars!"],
    "robber_caught": ["I give up!", "Rats! Caught!", "Okay, okay, you got me!"],
    "robber_runs": ["Uh-oh!", "Run for it!", "Yikes!"],
    "eek": ["Eek! A robber!", "Help! A robber!", "Look out!"],
    "sneak": ["Hm hm hm...", "Nothing to see here.", "Just looking around.", "La la la..."],
    "stink": ["Pee-yew!", "It STINKS!", "My nose!", "Yuck! Let's go home!"],
}

GUIDE = [
    ("Your water park", [
        "You run your own water park! Guests come, pay to get in, and pay for every ride.",
        "In a brand-new world the builders make you a big flat field first, so there is lots of room.",
        "You start with two kits: the §lNewbie Check-In Station§r and a §lBaby Pool§r.",
        "Hold a kit and look at the ground: sparkles show where it will go. Green means it fits. Tap the ground "
        "to build it. Its entrance goes on the square you tap, and it is built away from you.",
        "Build the Check-In Station first. Then put the Baby Pool near it. Guests will come!"]),
    ("Dollars", [
        "Every guest pays at the Check-In Station, then again at each ride and at the Cafeteria.",
        "Tap the Check-In Desk to see your dollars and to buy new things. A new thing comes as a kit: build it "
        "wherever you like, near the Check-In Station.",
        "Better Check-In Stations cost more to enter and let more guests in at once. They are bigger too, so "
        "leave some room on both sides of your Check-In Station."]),
    ("Stars", [
        "Every ride, Cafeteria add-on and decoration gives your park points. More points, more stars, all the way up to "
        "§ltwenty§r!",
        "New stars bring new things to the shop. The Rainbow Castle needs all twenty",
        "More stars bring more guests, and guests stay for more rides.",
        "A second copy of the same ride gives fewer points than a new kind of ride."]),
    ("The Cafeteria", [
        "All the food and drinks are in one place: the §lCafeteria§r. It starts with pizza, fries and soda.",
        "Buy §ladd-ons§r for it: a Lemonade Bar, an Ice Cream Bar, a Hot Dog Stand, a Popcorn Bar, a Snack Shack with chips and "
        "cotton candy, a Dessert Bar with a chocolate fountain, a Smoothie Bar and a Donut Bar!",
        "They are in the shop under Food. Or tap a Cafeteria's sign and pick Add-ons.",
        "Each add-on is built onto a side of the Cafeteria with its own table. It needs 3 or 4 free blocks there, so leave "
        "plenty of room on both sides.",
        "Is something in the way? The page tells you what. The builders can pack it all up first: you get the kits back and build "
        "the things again somewhere else.",
        "Tap any counter for a treat yourself."]),
    ("Gift shops", [
        "Guests love to buy things! Start with a §lSouvenir Cart§r, then a §lGift Shop§r (make it better and it is a Gift Emporium).",
        "They wear their shark hats and carry their balloons all over the park.",
        "§lExit through the gift shop!§r Fifteen rides can have a shop built right onto their side: tap the ride's sign, or look on the "
        "page Gift shops and supplies. Everybody who gets off walks out through it. It needs 7 x 9 free blocks beside the ride.",
        "Every ride's shop has a toy of its own. Tap a shelf to take one home. Can you find all of them? There is a big prize!",
        "Tap a toy you have put down: it squeaks. Hold a balloon and you float."]),
    ("The Supply Store", [
        "Don't just wait for dollars: go and fetch them! Buy a §lSupply Store§r and walk in.",
        "Tap crates to take them, up to six. Flour, cheese, potatoes and fruit are for the §lCafeteria§r. Toys and hats are for the "
        "§lgift shops§r. Then run into the shop with them: they are unpacked by themselves.",
        "Every crate pays at once, and guests pay §ldouble§r while there is something fresh.",
        "§6RUSH ORDER!§r Now and then a shop needs crates in a hurry. Bring them before the time is up for a big bonus. Do a few in a row "
        "and the bonus grows.",
        "The board in the store shows what every shop has left."]),
    ("The Parking Lot", [
        "Is your park full? A §lParking Lot§r makes room for more guests. You buy it in the shop under Gate, parking, safety "
        "when your park has two stars.",
        "Families come by car, park, and drive home again when they are done. Tap a car to make it beep!",
        "It has better levels: a §lBig Parking Lot§r for eight cars, then one for twelve cars and a §lbus§r. They need "
        "more room at the back and the sides, up to 26 by 21 blocks.",
        "Don't stand in the road: the cars stop and beep at you."]),
    ("Happy guests", [
        "Tap a guest to hear what they think.",
        "Guests get grumpy when a ride is full for too long, when they are hungry and there is no food, and when "
        "they have done everything already.",
        "Happy guests leave a tip, and tell their friends: more guests come to a happy park!",
        "Leave room between things so guests can walk. They can't swim across or climb fences."]),
    ("Park upgrades", [
        "Tap the Check-In Desk and pick §lPark upgrades§r. They make your whole park better, and they don't need any ground!",
        "§lPosters and Flyers§r bring more guests, §lWider Paths§r make room for them, and §lLoyalty Cards§r make them stay longer.",
        "§lGolden Tickets§r, §lVIP Wristbands§r and §lSecret Recipes§r: more dollars for every ride, for getting in and for food.",
        "§lFriendly Helpers§r get bigger tips, a §lParty Planner§r brings more birthday parties, and in a §lSteel Safe§r your dollars are safer from robbers.",
        "Each has better levels. More stars let you buy the next one.",
        "The §lParty Room§r is on that page too: a giant present for giant birthday parties!"]),
    ("Moving things", [
        "Tap a ride's sign (or find it under My Park at the Check-In Desk) to see how it is doing.",
        "Pack It Up takes it down and gives you its kit back, so you can build it somewhere else.",
        "Mend builds its blocks again if something got broken.",
        "Some things can be made better: the Cafeteria, the Park Gate and the Parking Lot. Pick §lMake it better§r there. They "
        "get bigger, so leave room round them. If something is in the way, the builders can pack it up for you first."]),
    ("Robbers!", [
        "When your park has two stars, robbers start to sneak up on it. They want the dollars in the Check-In Desk!",
        "§lTap a robber to catch him.§r If he reaches the desk he takes HALF your dollars and runs. Catch him "
        "before he gets away and you get them back.",
        "A Guard Dog, a Security Guard or a Watch Tower catches robbers who come near it. You buy them in the "
        "shop under Gate, parking, safety. Put them close to your Check-In Station.",
        "§lFast Legs§r runs nearly as fast as you. A §lStealer§r takes three quarters of your dollars, not half. A §lSneaky Robber§r "
        "is invisible for five seconds out of every seven: look for his puffs of dust. Guards can't see him either, until he shows up.",
        "In a park with seven stars watch out for the §lMuscle Robber§r: he takes ALL your dollars! But he is big and slow, so you can catch up with him.",
        "And sometimes the whole §lRobber Gang§r comes: two of each kind!",
        "With three stars you can buy a §lTaser§r (page Gate, parking, safety). Hold it, look at a robber and use it: BZZZT, caught from far away!",
        "But watch out: once you have a Taser, §e§lThunder Legs§r comes too. He is twice as fast as Fast Legs! Zap him while he is busy at the desk.",
        "With ten stars and a Taser the §6§lRobber King§r comes: as fast as Thunder Legs, and he takes ALL your dollars. Whoever catches him gets a big reward!",
        "A §lSteel Safe§r (page Park upgrades) keeps part of your dollars safe from every robber.",
        "In a bigger park, sneaks in long coats and sunglasses walk in with the guests. One hides a sword, an "
        "axe or a stink bomb! Tap a sneak to catch him. An §lX-ray Machine§r catches every one of them at the "
        "Check-In Station.",
        "A Park Gate is where guests walk in. A grander gate brings more guests."]),
    ("The winter park", [
        "With four stars you can build a §lwinter park§r of your own: Shiverpop Valley! Look for the page Winter park at the Check-In Desk.",
        "It needs a big place beside your water park, 89 by 89 blocks. The builders make it flat, cover it with snow and build the Winter Lodge.",
        "Winter guests pay with §bWinter Bucks§r, not dollars. You use them at the §lLodge's desk§r to buy winter rides, food and decorations. "
        "Dollars and Winter Bucks can't be swapped.",
        "Winter things give §bsnowflakes§r, up to five. More snowflakes: more guests, and new things to buy.",
        "Look for the snoring hill beside the Lodge. Somebody very big is asleep there, and every snowflake wakes him up a little more!",
        "There are snowballs at the Lodge. And if you see a snowman that was not there before... don't turn your back on it!"]),
    ("The hotel", [
        "The §lSplash Hotel§r has little rooms where guests sleep. They wake up wanting more rides!",
        "Take the bubble lift up: it goes slowly past every floor, so walk out where you like. Sneak to sink. The other lift floats you down.",
        "Your own suite is on the top floor. Sleep in its bed and you wake up there from then on. Tap the duck telephone for room service.",
        "Make messy beds for a tip, ring the bell, and take a pillow from the pile for a pillow fight.",
        "Tap the hotel's sign to make it taller. It needs no more ground. The best one has a pool on the roof!"]),
    ("Birthday parties", [
        "Every few minutes a birthday child comes to your park with friends and grown-ups. Look for the gold crown!",
        "They gather round a big cake near the Check-In Station, sing and blow out the candles. Then the family gives "
        "your park a present in dollars, and everybody goes off to play.",
        "§lTap the cake§r when the candles are out to have a slice yourself.",
        "They need a free, level place of 5 by 5 blocks near the Check-In Station, so leave a little lawn there.",
        "With a §lParty Room§r ($2000, on the page Park upgrades) the parties are held inside, and they are MUCH bigger. After the cake comes the "
        "§lpi\u00f1ata§r: help the birthday child hit it, and catch the sweets!"]),
    ("Your turn!", [
        "The rides are for you too!",
        "Step onto the top of a slide to slide down. Tap a rubber ring to float round the Lazy River.",
        "Tap a dolphin to ride it, and tap the bottom gondola to ride the Ferris Wheel. Sneak to get off.",
        "Tap a boat at a water coaster's station to ride it. Tap a seahorse or a whale to sit on it. Jump on "
        "the Trampoline!",
        "Climb the Diving Pool's ladder and jump off the board. Tap a counter at the Cafeteria for a treat."]),
]


# ---------------------------------------------------------------- pictures
def kit_crate():
    """The plain kit: a wooden crate with a blue band."""
    return outline(grid([
        "................",
        "................",
        "..WWWWWWWWWWWW..",
        "..WwwwwwwwwwwW..",
        "..WwWWWWWWWWwW..",
        "..BBBBBBBBBBBB..",
        "..BbbbbbbbbbbB..",
        "..BBBBBBBBBBBB..",
        "..WwWWWWWWWWwW..",
        "..WwwwwwwwwwwW..",
        "..WwWWWWWWWWwW..",
        "..WwwwwwwwwwwW..",
        "..WWWWWWWWWWWW..",
        "................",
        "................",
        "................",
    ], {"W": "b88a52", "w": "d8ae74", "B": "2f7fd0", "b": "6fc8ff"}))


def guide_icon():
    return outline(grid([
        "................",
        "...BBBBBBBBBB...",
        "..BbBBBBBBBBBW..",
        "..BbBBBwwBBBBW..",
        "..BbBBwBBwBBBW..",
        "..BbBBBBBwBBBW..",
        "..BbBBBBwBBBBW..",
        "..BbBBBwBBBBBW..",
        "..BbBBBBBBBBBW..",
        "..BbBBBwBBBBBW..",
        "..BbBBBBBBBBBW..",
        "..BbBBBBBBBBBW..",
        "..BWWWWWWWWWWW..",
        "...BBBBBBBBBB...",
        "................",
        "................",
    ], {"B": "2f9fd8", "b": "1f6fa8", "w": "ffffff", "W": "f2ead8"}))


def taser_icon():
    """A chunky yellow toy taser with a blue spark at its tip."""
    return outline(grid([
        "................",
        ".............L..",
        "...........L.LL.",
        "............LWL.",
        "..........KKWLL.",
        ".........YYK.L..",
        "........YYYYKL..",
        ".......YYBYY....",
        "......YYBBY.....",
        ".....YYYBY......",
        "....KKYYY.......",
        "...KKKKY........",
        "..KKKKRK........",
        "..KKKK..........",
        "...KK...........",
        "................",
    ], {"Y": "ffd23f", "B": "26262c", "K": "3a3f4c", "R": "e8463c", "L": "6fd8ff", "W": "ffffff"}))


# ---------------------------------------------------------------- blocks
def _flat(c):
    return lambda face, x, y, w, h: c


def _check_board(face, x, y, w, h):
    """The Check-In Desk's board: a white board with a green tick."""
    white, green, edge = hexc("fbfbf4"), hexc("3fae4a"), hexc("2f7fd0")
    if x in (0, w - 1) or y in (0, h - 1):
        return edge
    if face in ("front", "back"):
        tick = {(2, 4), (3, 5), (4, 4), (5, 3), (6, 2)} if face == "front" else {(6, 4), (5, 5), (4, 4), (3, 3), (2, 2)}
        if (x, y) in tick or (x, y - 1) in tick:
            return green
    return white


def desk_boxes():
    counter = om._counter
    return [
        {"origin": (-7, 0, -6), "size": (14, 11, 12), "paint": counter},
        {"origin": (-8, 11, -7), "size": (16, 2, 14), "paint": blocks.wood(hexc("e8d6b0"))},
        {"origin": (-7, 13, -1), "size": (9, 8, 1), "paint": _check_board},
        {"origin": (-3, 13, 0), "size": (1, 2, 2), "paint": _flat(hexc("9aa4ab"))},
        {"origin": (3, 13, -3), "size": (4, 4, 4), "paint": om._ball},
    ]


def _sign_board(face, x, y, w, h):
    """A ride's sign: a blue board with a white wave and a yellow star."""
    blue, white, yellow = hexc("2f7fd0"), hexc("fbfbf4"), hexc("ffd23f")
    if x in (0, w - 1) or y in (0, h - 1):
        return white
    if face in ("front", "back"):
        if y == 5 and x % 4 in (1, 2) or y == 6 and x % 4 in (0, 3):
            return white
        if (x, y) in {(5, 2), (4, 3), (5, 3), (6, 3), (5, 4)}:
            return yellow
    return blue


def sign_boxes():
    post = blocks.wood(hexc("c9a46a"), plank=0)
    return [
        {"origin": (-1, 0, -1), "size": (2, 9, 2), "paint": post},
        {"origin": (-5.5, 7, -1.5), "size": (11, 8, 1), "paint": _sign_board},
    ]


def build_blocks(pack):
    tap = {"minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5}}
    blocks.add(pack, DESK_ID, "Check-In Desk", desk_boxes(), turn=True, light=4, components=tap, category="none")
    blocks.add(pack, SIGN_ID, "Ride Sign", sign_boxes(), turn=True, collision=False, components=tap, category="none",
               selection={"origin": [-5.5, 0, -2], "size": [11, 15, 4]})
    blocks.add(pack, SPRINKLER_ID, "Sprinkler", om.nozzle_boxes(), collision=False, category="none", sound="metal",
               selection={"origin": [-3, 0, -3], "size": [6, 2, 6]}, components=tap)


# ---------------------------------------------------------------- particles (the Fishing Shack water park's drops)
def build_particles(pack):
    folder = pack.rp / "textures/park/particle"
    folder.mkdir(parents=True, exist_ok=True)
    om.drop_texture().save(folder / "drop.png")
    for key, body in og.particles().items():
        short = key.split(":")[1].replace("park_", "")
        text = json.dumps(body).replace(key, f"park:{short}").replace("textures/ocean/particle/park_drop", "textures/park/particle/drop")
        pack.json(pack.rp / f"particles/{short}.json", json.loads(text))
        assert f"park:{short}" in PARTICLES.values(), short


# ---------------------------------------------------------------- items
def build_items(pack, things):
    crate = kit_crate()
    for t in things:
        icon = t.get("_icon") or crate
        pack.item(f"park:kit_{t['key']}", f"{t['name']} Kit", icon=pack.icon(f"kit_{t['key']}", icon), stack=16,
                  components={"minecraft:glint": False, "minecraft:hand_equipped": False})
    for u in UPGRADES:
        pack.icon(f"up_{u['key']}", upgrade_icons.ICONS[u["key"]]())
    pack.item(GUIDE_ID, "Park Guide", icon=guide_icon(), stack=1)
    pack.item(TASER_ID, "Taser", icon=taser_icon(), stack=1, components={
        "minecraft:hand_equipped": True, "minecraft:cooldown": {"category": "park_taser", "duration": float(SAFE["TASER"]["rest"])}})
    pack.lang("park.kit.how", "Hold it, look at the ground and tap to build")


# ---------------------------------------------------------------- the tables for the scripts
def check(things):
    keys = [t["key"] for t in things]
    for c in CHECKIN:
        assert c["key"] in keys, c["key"]
    for u in UPGRADES:
        assert len(u["steps"]) == len(u["price"]) == len(u["stars"]) and u["steps"] == sorted(u["steps"]) and len(u["name"]) <= 26, u["key"]
    for k in ("EVERY", "MOST", "GOES"):
        assert len(PARK[k]) == len(STARS), k
    assert STARS == sorted(STARS) and len(STARS) == 20 and len(STAR_WORDS) == 21
    # (only when every module is there: a private copy has some of the things)
    if {"little_slide", "wave_pool", "ferris_wheel", "carousel", "tall_coaster", "cafeteria1", "sky_coaster",
            "rainbow_castle"} <= set(keys):
        for n in range(2, 21):
            have = [t for t in things if t["group"] != "start" and t["stars"] < n and not t.get("zone")]
            extra = sum(a["fun"] for t in things for a in t.get("_sold", []) if a["stars"] < n)       # the Cafeteria's add-ons
            top = extra + sum(t["fun"] for t in have) + min(BEAUTY_MOST, sum(t["beauty"] for t in have))
            assert top >= STARS[n - 1] * 1.08, f"{n} stars need {STARS[n - 1]} points; one of everything sold before gives {top}"
    assert PARK["GRID"] >= PARK["RADIUS"] + 6
    start = [t for t in things if t["key"] == "baby_pool"]
    assert start and STARS[0] <= start[0]["fun"] < STARS[1], "the Baby Pool alone should make one star"


def park_table_js(things):
    check(things)
    return ("// MADE BY tools/make_park.py from tools/park/core_gen.py - change it there, not here.\n"
            f"export const PARK = {json.dumps(PARK, indent=1)};\n"
            f"export const CHECKIN = {json.dumps(CHECKIN)};\n"
            f"export const UPGRADES = {json.dumps(UPGRADES)};\n"
            f"export const SAFE = {json.dumps(SAFE, indent=1)};\n"
            f"export const STARS = {json.dumps(STARS)};\n"
            f"export const STAR_WORDS = {json.dumps(STAR_WORDS)};\n"
            f"export const SAME = {json.dumps(SAME)};\n"
            f"export const BEAUTY_MOST = {BEAUTY_MOST};\n"
            f"export const SAYS = {json.dumps(SAYS, indent=1)};\n"
            f"export const GUIDE = {json.dumps(GUIDE, indent=1)};\n"
            f"export const IDS = {json.dumps({'desk': DESK_ID, 'sign': SIGN_ID, 'sprinkler': SPRINKLER_ID, 'guide': GUIDE_ID, 'taser': TASER_ID, 'guest': people.GUEST_ID, 'staff': people.STAFF_ID, 'robber': people.ROBBER_ID})};\n"
            f"export const PARTICLES = {json.dumps(PARTICLES)};\n"
            f"export const POSES = {json.dumps(people.POSES)};\n"
            f"export const KIDS = {json.dumps(people.KIDS)};\n"
            f"export const GROWN_UPS = {json.dumps(people.GROWN_UPS)};\n"
            f"export const STAFF_LOOK = {people.STAFF_LOOK};\n"
            f"export const GUARD_LOOK = {people.GUARD_LOOK};\n"
            f"export const ROBBER_LOOKS = {json.dumps(people.ROBBERS)};\n"
            f"export const KIND_LOOK = {json.dumps(people.KIND_LOOK)};\n"
            f"export const UNSEEN_LOOK = {people.UNSEEN_LOOK};\n"
            f"export const SNEAK_LOOKS = {json.dumps(people.SNEAKS)};\n")


def things_table_js(table):
    return ("// MADE BY tools/make_park.py from tools/park/things/*.py - change them there, not here.\n"
            "// Every thing you can buy. Its plan: blocks = [kind (an index into SPECS), x0, y0, z0, x1, y1, z1], in the\n"
            "// thing's own squares (x across, y up from the ground, z front to back). See tools/park/plan.py.\n"
            f"export const SPECS = {json.dumps(table.specs)};\n"
            "export const THINGS = [\n" + ",\n".join(json.dumps(t) for t in table.things) + "\n];\n"
            "export const THING = Object.fromEntries(THINGS.map((t) => [t.key, t]));\n")


def pack_icon():
    """The picture of the add-on in the game's pack list: a pool with a slide, big pixels."""
    from PIL import Image
    small = outline(grid([
        "................",
        ".YY.............",
        ".YYRR...........",
        ".P..RRR.........",
        ".P....RRR.......",
        ".P......RRR.....",
        ".P........RRw...",
        ".P.QQQQQQQQQwwQ.",
        ".PQbbbbbbbbwwbQ.",
        ".QbbwbbbbbbbbbQ.",
        ".QbbbbbbwbbbbbQ.",
        ".QbbbwbbbbbbwbQ.",
        ".QQbbbbbbbbbbQQ.",
        "..QQQQQQQQQQQQ..",
        "................",
        "................",
    ], {"Y": "ffd23f", "R": "e8463c", "P": "c9a46a", "Q": "f4f1e6", "b": "3fa8e8", "w": "ffffff"}))
    img = Image.new("RGBA", (16, 16), hexc("9fe0f4"))
    img.alpha_composite(small)
    return img.resize((128, 128), Image.NEAREST)


def build(pack, table, things):
    keys = {t["key"]: t for t in things}
    for t in things:                                     # a better level (`up`) must be a thing that is not sold
        if "up" in t:
            nxt = keys.get(t["up"]["key"])
            assert nxt and nxt["group"] == "start" and t["up"]["price"] > 0, f"{t['key']}: bad up {t['up']}"
            assert nxt["enter"][1] == t["enter"][1] == -1, f"{t['key']}: levels must have their entrance in front"
    pack.json(pack.bp / blocks.EMPTY_LOOT, {"pools": []})
    for root in (pack.bp, pack.rp):
        root.mkdir(parents=True, exist_ok=True)
        pack_icon().save(root / "pack_icon.png")
    build_blocks(pack)
    build_particles(pack)
    build_items(pack, things)
    people.build(pack)
    pack.text(pack.bp / "scripts/park_table.js", park_table_js(things))
    pack.text(pack.bp / "scripts/things_table.js", things_table_js(table))
