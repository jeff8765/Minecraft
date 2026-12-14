"""Ant Points and the Ant Shop: THE one place for prices, tool numbers and point values.

Change a number here, run  python tools/make_ants.py  and put the add-on back in the game.
(The 32 tool items, their pictures and scripts/shop_table.js are all built from this file by
tools/ants/shop_gen.py.)

    CURRENCY        what the points are called everywhere
    SHARE_EARNINGS  True: when one player earns points, everybody online gets the same
    TIERS           word put in front of a tool's name at level 1, 2, 3 and 4
    TOOLS           the eight tools; each has four "levels" (level 1, 2, 3, 4)
    LOCKED_LEVEL    this level (4, Reinforced Crystal) can't be bought until the player has won the
                    Ultimate Bug Rumble; winning also makes every tool they own level 4 for free
    LOCKED_TEXT     what the shop says about it until then
    EARN            things that pay points again and again
    FIRSTS          prizes that pay once per player, the first time they do something
    UPGRADES        the "For the colony" page: things you buy for yourself or the whole colony
                    (and, at the end, the two rows of the "Defenses" page: the nest door and the nest walls)
"""

CURRENCY = "Ant Points"
SHARE_EARNINGS = True

TIERS = ["", "Amber ", "Crystal ", "Reinforced Crystal "]
LOCKED_LEVEL = 4
LOCKED_TEXT = "Win the Ultimate Bug Rumble to unlock"

# In every level:
#   price     Ant Points (0 = free). Level 4 is twice the crystal price: most players get it by winning the Rumble,
#             the price is for a tool they buy or level up afterwards.
#   cooldown  seconds before the tool can be used again (leave out = no waiting)
#   text      one short line shown on the item and in the shop (46 letters at most)
#   every other number is read by the script that makes the tool work (see each tool's note)
# On a tool:
#   tip / tip_text  when you can't afford it the shop says "Tip: <tip_text>", {n} = how many more
#                   of the EARN row called <tip> would pay for it
#   fan       one kind of ant is extra good with this tool: "times" multiplies a number, "add" adds to it
TOOLS = [
    # radius = how far the swipe reaches, max = messes per swipe, wash = (jobs code) how well it washes
    {"key": "mop", "name": "Ant Mop", "job": "cleaner",
     "text": "Swipe to mop up messes in the nest.",
     "tip": "mess_cleaned", "tip_text": "mop up {n} more messes",
     "fan": {"species": "carpenter", "stat": "max", "add": 1},
     "levels": [
         {"price": 0,   "radius": 1.5, "max": 1, "wash": 4, "text": "Mops up 1 mess per swipe."},
         {"price": 60,  "radius": 2.5, "max": 3, "wash": 6, "text": "Mops 3 messes per swipe."},
         {"price": 150, "radius": 4.0, "max": 6, "wash": 8, "text": "Mops a whole room at once!"},
         {"price": 300, "radius": 30,  "max": 50, "wash": 10, "text": "Mops the whole nest in one go!"},
     ]},
    # radius = how far it scoops dropped items from, bonus = food you bring counts this many times
    {"key": "basket", "name": "Food Basket", "job": "gatherer",
     "text": "Carries more food home.",
     "tip": "food_delivered", "tip_text": "bring the queen {n} more food",
     "levels": [
         {"price": 25,  "cooldown": 3, "radius": 3, "bonus": 1.25, "text": "Scoops up food near you. A bit more food."},
         {"price": 75,  "cooldown": 2, "radius": 5, "bonus": 1.5,  "text": "Scoops from 5 blocks. Food counts extra."},
         {"price": 180, "cooldown": 1, "radius": 8, "bonus": 2.0,  "text": "Scoops from 8 blocks. Food counts double!"},
         {"price": 360, "cooldown": 0.5, "radius": 12, "bonus": 3.0, "text": "Scoops from 12 blocks. Food counts triple!"},
     ]},
    # max = babies looked after in one go, feed_cost = food taken from the store per baby,
    # fast = babies it feeds grow twice as fast
    {"key": "dropper", "name": "Honey Dropper", "job": "nurse",
     "text": "Looks after lots of baby ants at once.",
     "tip": "larva_tended", "tip_text": "feed {n} more baby ants",
     "levels": [
         {"price": 25,  "cooldown": 8, "radius": 3, "max": 2, "feed_cost": 2, "fast": False, "text": "Looks after 2 babies at once."},
         {"price": 75,  "cooldown": 6, "radius": 4, "max": 4, "feed_cost": 1, "fast": False, "text": "4 babies. Uses less food."},
         {"price": 180, "cooldown": 4, "radius": 6, "max": 6, "feed_cost": 1, "fast": True,  "text": "All the babies. They grow fast!"},
         {"price": 360, "cooldown": 2, "radius": 10, "max": 8, "feed_cost": 0, "fast": True,  "text": "Feeds every baby for free. They grow fast!"},
     ]},
    # damage = extra bite damage, weak = seconds of Weakness on what you bite,
    # zap = every other enemy this close to it takes zap_damage too
    {"key": "stinger", "name": "Stinger Tip", "job": "guard",
     "text": "Hold it and your bite hurts more.",
     "tip": "enemy_ant", "tip_text": "win {n} more fights with wild ants",
     "fan": {"species": "bullet", "stat": "weak", "times": 2},
     "levels": [
         {"price": 30,  "damage": 2, "weak": 0, "zap": 0, "zap_damage": 0, "text": "Your bite hurts more."},
         {"price": 90,  "damage": 4, "weak": 5, "zap": 0, "zap_damage": 0, "text": "Bites harder. Enemies hit softer."},
         {"price": 220, "damage": 6, "weak": 8, "zap": 3, "zap_damage": 3, "text": "Bites hardest. Zaps enemies near it."},
         {"price": 440, "damage": 8, "weak": 12, "zap": 5, "zap_damage": 5, "text": "A mighty bite. A big zap all around it!"},
     ]},
    # range = how far the call reaches, seconds = how long they stay with you, everyone = not only guards,
    # speed / strength = effect level they get (0 = none)
    {"key": "scent", "name": "Alarm Scent", "job": "guard",
     "text": "Calls your ants to come and help you.",
     "tip": "enemy_monster", "tip_text": "beat {n} more monsters",
     "fan": {"species": "army", "stat": "range", "times": 2},
     "levels": [
         {"price": 40,  "cooldown": 20, "range": 16, "seconds": 15, "everyone": False, "speed": 0, "strength": 0, "text": "Calls your guards to you."},
         {"price": 100, "cooldown": 15, "range": 32, "seconds": 15, "everyone": False, "speed": 1, "strength": 0, "text": "Calls guards from far. They run fast."},
         {"price": 250, "cooldown": 10, "range": 48, "seconds": 20, "everyone": True,  "speed": 2, "strength": 1, "text": "Calls EVERY ant. Fast and strong!"},
         {"price": 500, "cooldown": 5,  "range": 64, "seconds": 30, "everyone": True,  "speed": 2, "strength": 2, "text": "Calls EVERY ant from far. Super strong!"},
     ]},
    # dig = how fast it digs: soft ground (shovel blocks), stone (pickaxe blocks; 0 = can't),
    # tier = the pickaxe kind it counts as. (Tested: the game ignores this for add-on tools. Any level
    # that can dig stone also gets iron and diamonds out of their ore; the levels differ only in speed.)
    {"key": "jaws", "name": "Digging Jaws", "job": "everyone",
     "text": "Dig tunnels much faster.",
     "tip": "food_delivered", "tip_text": "bring the queen {n} more food",
     "levels": [
         {"price": 30,  "dig": {"soft": 6,  "stone": 0, "tier": None},    "text": "Digs dirt and sand fast."},
         {"price": 90,  "dig": {"soft": 8,  "stone": 4, "tier": "stone"}, "text": "Digs faster. Bites through stone too."},
         {"price": 220, "dig": {"soft": 12, "stone": 8, "tier": "iron"},  "text": "Super fast. Chomps stone like butter!"},
         {"price": 440, "dig": {"soft": 16, "stone": 12, "tier": "diamond"}, "text": "Lightning fast, even through stone!"},
     ]},
    # up = how hard the puff of wind throws you up (0 = no puff), forward = how hard it throws you forward
    {"key": "leaf", "name": "Leaf Glider", "job": "exploring",
     "text": "Hold it to float down like a leaf.",
     "tip": "enemy_ant", "tip_text": "win {n} more fights with wild ants",
     "levels": [
         {"price": 40,  "up": 0, "forward": 0, "text": "Hold it to float down slowly."},
         {"price": 100, "cooldown": 8, "up": 0.9, "forward": 0.6, "text": "Float, and puff up into the air."},
         {"price": 250, "cooldown": 4, "up": 1.3, "forward": 0.6, "text": "Float, and puff up really high!"},
         {"price": 500, "cooldown": 2, "up": 1.6, "forward": 0.9, "text": "Float, and puff sky-high again and again!"},
     ]},
    # bring = ants following you this close come home with you (0 = just you)
    {"key": "home", "name": "Home Trail", "job": "getting home",
     "text": "Zips you straight home to your queen.",
     "tip": "food_delivered", "tip_text": "bring the queen {n} more food",
     "levels": [
         {"price": 50,  "cooldown": 120, "bring": 0,  "text": "Zip home to your queen."},
         {"price": 120, "cooldown": 45,  "bring": 6,  "text": "Zip home. Ants following you come too."},
         {"price": 300, "cooldown": 10,  "bring": 12, "text": "Zip home any time you like."},
         {"price": 600, "cooldown": 2,   "bring": 24, "text": "Zip home in a blink. Bring a whole army!"},
     ]},
]

# points      how many Ant Points one of these pays
# cooldown    seconds before the same player can be paid for it again
# per_minute  most points one player can get from it in a minute
# first       a FIRSTS prize that is paid along with it the first time
# text        the line on the "How do I get points?" screen (rows without one are not listed)
# toast       what the little pop-up says when there is no text
EARN = {
    "food_delivered":  {"points": 2,  "per_minute": 20, "first": "feed", "text": "Bring the queen food"},
    "mess_cleaned":    {"points": 5,  "first": "mop",  "text": "Mop up a mess"},
    "larva_tended":    {"points": 4,  "first": "baby", "text": "Feed a baby or help it hatch"},
    "job_done":        {"points": 10, "cooldown": 60,  "text": "Finish a nest job"},
    "ant_hatched":     {"points": 10, "text": "A new ant hatches"},
    "raid_won_1":      {"points": 30, "text": "Beat the raiders"},
    "raid_won_2":      {"points": 60,  "toast": "Beat the raiders"},
    "raid_won_3":      {"points": 100, "toast": "Beat the raiders"},
    "raid_won_4":      {"points": 150, "toast": "Beat the raiders"},
    "raid_won_5":      {"points": 250, "toast": "Beat the raiders"},
    "rumble_round":    {"points": 10,  "toast": "Bug Rumble round cleared"},
    "rumble_won":      {"points": 300, "text": "Win the Ultimate Bug Rumble"},
    "rival_won_1":     {"points": 40,  "first": "rival", "text": "Raid a rival colony"},
    "rival_won_2":     {"points": 70,  "first": "rival", "toast": "Raided a rival colony"},
    "rival_won_3":     {"points": 110, "first": "rival", "toast": "Raided a rival colony"},
    # beating the Rich Guy at the top of a Rich Guy's Mansion (scripts/mansion.js; the big prizes are in mansion.py)
    "mansion_won":     {"points": 100, "first": "mansion", "text": "Beat a Rich Guy in his mansion"},
    "ant_rescued":     {"points": 8,   "first": "rescue", "text": "Free a caged ant in a mansion"},
    # Santa's Workshop (scripts/santa.js; the toys, treats and prizes are in santa.py)
    "santa_won":       {"points": 80,  "first": "santa", "text": "Win the battle with Santa"},
    "toy_given":       {"points": 6,   "text": "Give the baby ants a toy"},
    "sack_opened":     {"points": 20,  "text": "Open Santa's Big Gift Sack"},
    "enemy_ant":       {"points": 5,  "first": "win", "text": "Win a fight with a wild ant"},
    "enemy_monster":   {"points": 4,  "first": "win", "text": "Beat a monster"},
    # a pest is a monster too small to count as one (a fly: scripts/flies.js); your ants swatting one pays this too
    "enemy_pest":      {"points": 1,  "per_minute": 10, "first": "win", "text": "Swat a fly"},
    "colony_win":      {"points": 2,  "text": "Your ants win a fight"},
    # once a minute: 1 point for every `per_ants` ants in your colony (at least 1, at most per_minute)
    "colony_helps":    {"points": 1,  "per_minute": 3, "per_ants": 4, "toast": "Your ants are hard at work"},
}

# points  how many Ant Points the prize pays (once per player)
# tip     shown as "Tip: <tip> for the first time (+5)." and in the list of prizes still to win
# say     the chat line when you win it (left out: "First time: <tip>!")
FIRSTS = {
    "welcome": {"points": 10, "say": "Welcome, little ant!"},
    "climb":   {"points": 5,  "tip": "climb a wall"},
    "power":   {"points": 5,  "tip": "use your ant power"},
    "dig":     {"points": 5,  "tip": "dig a block"},
    "nest":    {"points": 15, "tip": "start a colony"},
    "feed":    {"points": 10, "tip": "give the queen some food"},
    "job":     {"points": 10, "tip": "do a job in your nest"},
    "mop":     {"points": 5,  "tip": "mop up a mess"},
    "baby":    {"points": 5,  "tip": "feed a baby ant"},
    "win":     {"points": 10, "tip": "win a fight"},
    "rival":   {"points": 15, "tip": "raid a rival colony"},
    # (scripts/restaurants.js: the first thing you pinch at Billy Bob's Normal-Sized Shrimp; tools/ants/shrimp.py FIRST)
    "shrimp":  {"points": 10, "tip": "pinch a shrimp at Billy Bob's", "say": "You pinched a NORMAL-SIZED shrimp! To an ant it is ENORMOUS!"},
    "mansion": {"points": 25, "tip": "beat a Rich Guy in his mansion"},
    "rescue":  {"points": 15, "tip": "free a caged ant in a mansion"},
    # Santa's Workshop: the first battle won (the first time the baby ants get each kind of toy: TOY_FIRST_POINTS below)
    "santa":   {"points": 25, "tip": "win the battle with Santa"},
    "far_50":  {"points": 5,  "say": "You walked 50 blocks from your queen!",  "far": 50},
    "far_150": {"points": 10, "say": "You walked 150 blocks from your queen!", "far": 150},
    "far_300": {"points": 20, "say": "You walked 300 blocks from your queen! What an explorer!", "far": 300},
}
# One more prize for every kind of ant is added by shop_gen.py from species.py:
BE_POINTS = 3      # be_<kind>: the first time you become that kind of ant
SPOT_POINTS = 8    # spot_<kind>: the first time you get close to a wild ant of that kind
SPOT_RANGE = 10    # ...this many blocks
# ...and one for every toy of Santa's Workshop, added by santa_gen.py from santa.py:
TOY_FIRST_POINTS = 5   # toy_<key>: the first time the baby ants get that kind of toy

# The "For the colony" page. kind "self" = for the player who buys it, "colony" = for everyone in the nest.
# levels: price -> value (the number the scripts use; "text" says it in words)
# ready: False = not in the shop yet, because the code that would use it isn't built. Scripts read a colony
#        upgrade with colonyLevel(queen, key) / colonyValue(queen, key) from shop.js; set ready to True when they do.
UPGRADES = [
    {"key": "shell", "name": "Tough Shell", "kind": "self", "icon": "power_bullet",
     "text": "A harder shell. Things hurt you less.",
     "levels": [{"price": 150, "value": 1, "text": "Shell +1"}, {"price": 400, "value": 2, "text": "Shell +2"}]},
    {"key": "nest_size", "name": "Bigger Nest", "kind": "colony", "icon": "queen_egg",
     "text": "Room for more ants in your colony.",
     "levels": [{"price": 100, "value": 5, "text": "Room for 5 more ants"}, {"price": 250, "value": 10, "text": "Room for 10 more ants"},
                {"price": 500, "value": 15, "text": "Room for 15 more ants"}]},
    {"key": "jelly", "name": "Royal Jelly", "kind": "colony", "icon": "queen_egg",
     "text": "The queen lays eggs faster.",
     "levels": [{"price": 120, "value": 0.8, "text": "Eggs come a bit faster"}, {"price": 300, "value": 0.64, "text": "Eggs come faster"},
                {"price": 600, "value": 0.51, "text": "Eggs come twice as fast"}]},
    {"key": "pantry", "name": "Bigger Pantry", "kind": "colony", "icon": "queen_egg",
     "text": "The food store holds more food.",
     "levels": [{"price": 80, "value": 25, "text": "Holds 25 more food"}, {"price": 200, "value": 50, "text": "Holds 50 more food"},
                {"price": 400, "value": 75, "text": "Holds 75 more food"}]},
    # (raids.js reads the statue: 1 = a longer warning before a surprise raid, 2 = your ants bite harder in raids, 3 = and are tougher)
    {"key": "statue", "name": "Guard Statue", "kind": "colony", "icon": "job_guard",
     "text": "Helps your colony when raiders come.",
     "levels": [{"price": 100, "value": 1, "text": "Raiders are spotted sooner"}, {"price": 250, "value": 2, "text": "Your ants bite harder in raids"},
                {"price": 500, "value": 3, "text": "...and are tougher too"}]},
    # (drinks.js reads this one: your ants dig a Drink Room next to the food store, with a cooler to keep drinks in.
    #  The drinks themselves are in drinks.py.)
    {"key": "drink_room", "name": "Drink Room", "kind": "colony", "icon": "drink_cola",
     "text": "A new room in your nest with a Drink Cooler to keep your drinks in!",
     "levels": [{"price": 110, "value": 1, "text": "Keeps 64 drinks; villagers share theirs"}]},
    # (sleep.js reads these two: your ants dig a Resting Room next to the nursery, with leaf beds that fill your Zz bar;
    #  Comfy Beds is for the player who buys it: value = how many times faster you rest, in any bed. The beds' names
    #  are in sleep.py, how sleepy you get and how fast a plain bed works are in the SL block of scripts/sleep.js.)
    {"key": "rest_room", "name": "Resting Room", "kind": "colony", "icon": "rest_room",
     "text": "A cosy new room in your nest with soft leaf beds. Rest there to fill your Zz bar, day or night!",
     "levels": [{"price": 100, "value": 1, "text": "Leaf beds to rest on, any time"}]},
    {"key": "comfy_bed", "name": "Comfy Beds", "kind": "self", "icon": "comfy_bed",
     "text": "Softer beds! You rest faster, in every bed and in the Resting Room.",
     "levels": [{"price": 60, "value": 2, "text": "A soft pillow: you rest 2 times as fast"},
                {"price": 150, "value": 4, "text": "Pillow and blanket: you rest 4 times as fast"}]},
    # ---- DEFENSES (begin) ----------------------------------------------------------------------------------------
    # The two rows of the shop's "Defenses" page ("page": rows with one are left off "For the colony" and shown on
    # their own page; scripts/defenses.js draws it). Only the PRICES and the words are here: how strong each door and
    # wall is (and its name, which every level's text must start with) is in defenses.py. value = the level.
    {"key": "door", "name": "Nest Door", "kind": "colony", "icon": "door_iron", "page": "defenses",
     "text": "Your ants put a door at the bottom of the nest tunnel. It lets you and your ants through, but raiders "
             "have to break it down before they can reach the queen!",
     "levels": [{"price": 100, "value": 1, "text": "Iron Door: raiders have to chew through it"},
                {"price": 250, "value": 2, "text": "Gold Door: twice as strong"},
                {"price": 500, "value": 3, "text": "Diamond Door: really hard to break"},
                {"price": 900, "value": 4, "text": "Laser Door: the strongest, and it ZAPS raiders who touch it!"}]},
    {"key": "walls", "name": "Nest Walls", "kind": "colony", "icon": "wall_stone", "page": "defenses",
     "text": "Raiders who can't get down the tunnel dig through the nest's walls. Tougher walls round the queen's "
             "chamber slow them down.",
     "levels": [{"price": 80, "value": 1, "text": "Stone Walls: raiders dig in 2 times slower"},
                {"price": 200, "value": 2, "text": "Iron Walls: raiders dig in 3 times slower"},
                {"price": 450, "value": 3, "text": "Crystal Walls: nobody digs through! Raiders have to break the door"}]},
    # the three traps (how strong each level is: STICKY / ACID / PEBBLES in defenses.py; scripts/traps.js)
    {"key": "sticky", "name": "Sticky Traps", "kind": "colony", "icon": "goo_sap", "page": "defenses",
     "text": "Your ants spread sticky goo on every step of the nest tunnel. You and your ants walk right "
             "through it, but raiders get stuck!",
     "levels": [{"price": 90, "value": 1, "text": "Sticky Sap: raiders walk slower in the tunnel"},
                {"price": 220, "value": 2, "text": "Honey Glue: raiders crawl in the tunnel"},
                {"price": 450, "value": 3, "text": "Spider Silk: raiders crawl, and get stuck fast for a moment"}]},
    {"key": "acid", "name": "Acid Sprayers", "kind": "colony", "icon": "acid_squirter", "page": "defenses",
     "text": "Real wood ants spray acid at enemies! Acid tanks on the mound by your nest hole squirt at raiders "
             "and monsters that come near.",
     "levels": [{"price": 150, "value": 1, "text": "Acid Squirter: one tank, squirts raiders close by"},
                {"price": 350, "value": 2, "text": "Acid Sprayer: two tanks, further, and the acid stings"},
                {"price": 700, "value": 3, "text": "Acid Cannon: big tanks, far, and SPLASH everyone near"}]},
    {"key": "pebbles", "name": "Pebble Traps", "kind": "colony", "icon": "pebble_pocket", "page": "defenses",
     "text": "Pockets of stones in the tunnel ceiling in front of your door. Raiders under them get bonked "
             "and are too dizzy to chew the door!",
     "levels": [{"price": 100, "value": 1, "text": "Pebble Drop: little stones, a short bonk"},
                {"price": 250, "value": 2, "text": "Rock Drop: bigger stones, more pockets"},
                {"price": 500, "value": 3, "text": "Boulder Drop: BIG bonks, long dizzy spells"}]},
    {"key": "wire", "name": "Barbed Wire", "kind": "colony", "icon": "wire_barbed", "page": "defenses",
     "text": "A ring of wire round your nest hole. You and your ants step through it, but raiders get "
             "scratched and slowed down on their way in!",
     "levels": [{"price": 80, "value": 1, "text": "Barbed Wire: scratches and slows raiders"},
                {"price": 200, "value": 2, "text": "Razor Wire: sharper and stickier"},
                {"price": 400, "value": 3, "text": "Electric Wire: ZAPS raiders and throws them back!"}]},
    # ---- DEFENSES (end) ------------------------------------------------------------------------------------------
]
