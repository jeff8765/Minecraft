"""The numbers of the Hamster Habitat: money, hamsters, robbers, safety things. (rooms and tubes: rooms.py, food: foods.py)

Prices are dollars. `pay` is what a room or tube brings in every PAY_EVERY seconds. `need` = how many rooms and tubes (together) the
habitat must have before the shop sells it.
"""
RULES = {
    "PAY_EVERY": 5,             # seconds between pay-days
    "START_MONEY": 100,
    "SAME_ROOM": 1.5,           # every further room of a kind you already have costs this many times more
    "REACH": 4,                 # rooms each way from the first one
    "LEVELS": 8,                # floors
    "MOST_ROOMS": 300,
    "BEDS": 2,                  # hamsters a room has space for (a room can say its own number)
    "MOST_HAMSTERS": 100,               # (however many beds there are; all of them are saved as one text of at most 32000 letters)
    "LAND": 80, "LAND_NEW": 6000,   # (land.js: the flat field in a brand-new world)
    # ---- looking after hamsters: every number is 0..100; what they lose every 5 seconds while somebody is near
    "HUNGER": 0.9, "DIRT": 0.6, "BORED": 0.5,
    "HUNGRY": 40, "DIRTY": 35, "HAPPY": 50,
    "PET_JOY": 6, "PET_REST": 5,        # stroking: joy, and seconds before it helps again
    "FAV_JOY": 25, "FAV_TIP": 15,       # the favorite food
    "BALANCED_JOY": 20, "BALANCED_TIP": 40,     # something from every food group
    "BOWL": 8,                          # portions in a full bowl
    "FILL_PRICE": 1,                    # dollars a portion for "Fill every bowl"
    "WASH": 100, "WASH_TIP": 5,
    "TUBE_WASH": 85,                    # a hamster less clean than this is washed by a tube that washes
    "WALK": 2.4,                        # blocks a second
    "GROW": 180,                        # seconds until a garden patch, a nut branch or a cheese maker is ready again
    "FAR": 100,                         # blocks from the habitat at which it rests (nobody gets hungry)
    # ---- robbers
    "RAID": [240, 420],                 # seconds between raids
    "FIRST_RAID": 150,                  # seconds from the second hamster to the first robber
    "RAID_FROM": [30, 38],              # blocks in front of the door
    "GRAB": 2.0, "BONK_REST": 8,        # seconds to pick a hamster up; ticks between two hits by one player
    "RESCUE": 0.4, "RESCUE_LEAST": 20, "RESCUE_WAIT": 20,   # getting a stolen hamster back: part of its price, seconds
}

HAMSTERS = [    # bonus: how much more money the whole habitat makes while this hamster is happy
    dict(key="golden", name="Golden Hamster", price=40, bonus=.05, main="d9964a", belly="fff1dc", pattern="belly", what="The classic: soft, golden and always hungry."),
    dict(key="cream", name="Cream Hamster", price=50, bonus=.05, main="f0d9ae", belly="fffaf0", pattern="belly", what="The color of vanilla ice cream."),
    dict(key="gray", name="Dwarf Hamster", price=80, bonus=.05, main="8d9099", belly="f4f4f4", pattern="stripe", mark="4a4d55", what="Gray, with a dark stripe down the back."),
    dict(key="cinnamon", name="Cinnamon Hamster", price=120, bonus=.06, main="b8592a", belly="ffe2c4", pattern="belly", what="Smells a bit like cookies."),
    dict(key="panda", name="Panda Hamster", price=200, bonus=.07, main="fbfbf6", belly="ffffff", pattern="panda", mark="26262c", what="A tiny panda. Does not eat bamboo."),
    dict(key="snowball", name="Snowball Hamster", price=300, bonus=.07, main="f6faff", belly="ffffff", pattern="plain", what="White all over. Do not throw!"),
    dict(key="spotty", name="Spotty Hamster", price=450, bonus=.08, main="fff6e6", belly="ffffff", pattern="spots", mark="8a4a22", what="No two spots are the same."),
    dict(key="fluffy", name="Teddy Bear Hamster", price=700, bonus=.09, main="c98a52", belly="f6dcb8", pattern="fluffy", mark="e6b47c", what="Extra long, extra soft fur."),
    dict(key="midnight", name="Midnight Hamster", price=1000, bonus=.1, main="2a2a3a", belly="4a4a66", pattern="stars", mark="ffe88a", what="Dark as the night, with little stars in the fur."),
    dict(key="strawberry", name="Strawberry Hamster", price=1500, bonus=.12, main="ff6f8a", belly="ffe0e6", pattern="seeds", mark="ffe88a", what="Pink, with strawberry seeds."),
    dict(key="blueberry", name="Blueberry Hamster", price=2200, bonus=.14, main="4f7fe0", belly="dcecff", pattern="belly", what="Must have eaten a LOT of blueberries."),
    dict(key="rainbow", name="Rainbow Hamster", price=4000, bonus=.18, main="ff5a5a", belly="ffffff", pattern="rainbow", what="Every color at once!"),
    dict(key="royal", name="Solid Gold Hamster", price=8000, bonus=.25, main="ffc82a", belly="ffe98a", pattern="gold", what="The rarest hamster in the world. Very shiny."),
]
GUARDS = [      # hamsters that fight robbers; they live next to the door
    dict(key="knight", name="Sir Nibbles", price=600, need=6, hit=1, rest=1.6, speed=5.5, reach=14, main="d9964a", belly="fff1dc", pattern="belly",
         what="A brave knight hamster. He guards the door and bonks robbers on the toes."),
    dict(key="ninja", name="Ninja Nutmeg", price=1800, need=16, hit=2, rest=1.2, speed=8, reach=20, main="3a3a48", belly="d8d8e0", pattern="belly",
         what="A ninja hamster: twice as fast, twice as strong. Hi-YA!"),
]
# ---- anomalies: something that looks like one of your hamsters and isn't. Each has ONE thing that gives it away: its color, its name, or a thing it carries
ODD = dict(HAMS=3, PARTS=6,             # so many hamsters, and rooms and tubes, before the first one comes
           FIRST=60, REST=[90, 180],    # seconds until the first one, and between two
           STAY=480,                    # seconds until one that nobody finds slips away again
           EACH=20, MOST=4,             # one more at a time for every 20 rooms and tubes; four at most
           COST=.1,                     # so much less the habitat earns for each one that is hiding in it
           DAYS=12, LEAST=50, NEW=2,    # the reward: what the habitat earns in 12 pay-days, 50 dollars at least; twice as much for a kind that is new in the book
           WRONG=10, WAIT=3)            # a real hamster you call an anomaly loses so much joy; seconds before you can guess again
ANOMALIES = [   # tell color: painted like a hamster of HAMSTERS (like), but wrong. filter: gray, negative, missing, static.  tell name: odd.js glitches it.  tell item: a bone in mobs.py
    dict(key="odd_green", tell="color", like="golden", name="Green Hamster", main="86d62c", belly="eaffc4", pattern="belly", what="A Golden Hamster, but GREEN. It smells like slime."),
    dict(key="odd_panda", tell="color", like="panda", name="Purple Panda", main="fbfbf6", belly="ffffff", pattern="panda", mark="8f3fd6", what="Pandas are black and white. Everybody knows that. Except this one."),
    dict(key="odd_rainbow", tell="color", like="rainbow", name="Gray Rainbow", main="ff5a5a", belly="ffffff", pattern="rainbow", filter="gray", what="A rainbow with all of its colors switched off, like an old movie."),
    dict(key="odd_eyes", tell="color", like="cinnamon", name="White Eyes", main="b8592a", belly="ffe2c4", pattern="belly", eyes="ffffff", what="A Cinnamon Hamster, but its eyes are all white. It never blinks."),
    dict(key="odd_negative", tell="color", like="golden", name="Inside-Out Colors", main="d9964a", belly="fff1dc", pattern="belly", filter="negative", what="Every color is the opposite of what it should be."),
    dict(key="odd_static", tell="color", like="snowball", name="TV Static", main="f6faff", belly="ffffff", pattern="plain", filter="static", what="Kssshhhhh. This hamster has no signal."),
    dict(key="odd_missing", tell="color", like="cream", name="Missing Texture", main="f0d9ae", belly="fffaf0", pattern="belly", filter="missing", what="Pink and black squares. Somebody forgot to paint it!"),
    dict(key="scramble", tell="name", name="Scrambled Name", what="The letters of its name never stand still."),
    dict(key="numbers", tell="name", name="Number Name", what="It tried to write a hamster name, but put numbers in it. N1bb135!"),
    dict(key="backward", tell="name", name="Backward Name", what="Its name is the wrong way round: selbbiN."),
    dict(key="error", tell="name", name="Error 404", what="Hamster not found."),
    dict(key="serial", tell="name", name="Hamster Number", what="Real hamsters have names, not numbers."),
    dict(key="shout", tell="name", name="Stuck Name", what="Its name got stuck: NibNibNibNib."),
    dict(key="sword", tell="item", name="Diamond Sword", what="Why does a hamster need a diamond sword?!"),
    dict(key="tnt", tell="item", name="Block of TNT", what="It carries TNT on its back. Good thing you caught it!"),
    dict(key="fish", tell="item", name="Whole Fish", what="Hamsters don't eat fish. Cats eat fish..."),
    dict(key="cone", tell="item", name="Traffic Cone", what="There is a road somewhere that misses its cone."),
    dict(key="bag", tell="item", name="Money Bag", what="A bag full of dollars. YOUR dollars!"),
    dict(key="glasses", tell="item", name="3D Glasses", what="It said it only came for the movie."),
]
ODD_ITEMS = [a["key"] for a in ANOMALIES if a["tell"] == "item"]      # property hamster:item = 1, 2...
NAMES = ["Nibbles", "Peanut", "Biscuit", "Pumpkin", "Whiskers", "Cheeks", "Waffles", "Pickles", "Muffin", "Button", "Popcorn", "Noodle", "Squeaky", "Hazel",
         "Marble", "Pebbles", "Cookie", "Sprout", "Ziggy", "Fuzzball", "Maple", "Doodle", "Tater Tot", "Pudding", "Bubbles", "Mochi", "Acorn", "Cupcake",
         "Turbo", "Snickers", "Churro", "Pretzel", "Gizmo", "Olive", "Clover", "Taco", "Bean", "Jellybean", "Scooter", "Captain Fluff",
         "Dumpling", "Snowflake", "Sesame", "Truffle", "Crumpet", "Bagel", "Toffee", "Caramel", "Sprinkles", "Domino", "Rascal", "Twinkle", "Skittles",
         "Pippin", "Walnut", "Cashew", "Almond", "Chestnut", "Butterscotch", "Marshmallow", "Nugget", "Pancake", "Tumbleweed", "Peaches", "Mango", "Kiwi",
         "Coconut", "Cocoa", "Ginger", "Nutmeg", "Pepper", "Radish", "Turnip", "Teddy", "Fidget", "Zoomer", "Rocket", "Comet", "Cosmo", "Jupiter",
         "Pixel", "Bingo", "Bongo", "Banjo", "Ziti", "Ravioli", "Meatball", "Nacho", "Tofu", "Wasabi", "Bramble", "Thistle", "Daisy", "Poppy", "Willow",
         "Snuggles", "Wiggles", "Giggles", "Sneezy", "Bumble", "Fudge", "Brownie", "Macaroon"]

PHONE = dict(PRICE=250, JOY=10, REST=[12, 22], READ=5)      # REST: seconds between two chats; READ: how long a text stays on the screen
# What hamsters text each other: when -> [(what one writes, what the other may answer)].
# {me} {you}: their names, {room}: the room the writer is in, {food}: the writer's favorite food, {toy}: a toy in the Grand Playroom, {robber}
TEXTS = {
    "any": [("Hi {you}! What are you doing?", ["Just squeaking around in the {room}.", "Nothing. Nap time soon!", "Looking for snacks. As always."]), ("I'm in the {room}! Come over!", ["On my way!", "Race you there!", "Two more minutes..."]),
            ("Guess what I dreamed about?", ["{food}?", "A tube that never ends?", "Me? Hee hee!"]), ("Do you have any {food}?", ["I ate it. Sorry!", "It's hidden in my cheeks.", "Only if you share!"]), ("Knock knock!", ["Who's there?", "Is it cheese?"]),
            ("You are my best friend, {you}.", ["Awww! You're mine too!", "Best friends furever!"]), ("How do I turn this thing off?", ["Try nibbling it.", "No! Don't nibble it!"]), ("LOL", ["What's so funny?", "Hee hee hee!"]),
            ("My cheeks are SO full right now.", ["Send a picture!", "How many nuts?", "New record?"]), ("Our human is the best!", ["Yes! So many snacks!", "And so many tubes!"]), ("Who wants to go bowling?", ["Me! Me! Me!", "I still have sore paws.", "I will beat you, {me}!"]), ("Race you on the go-karts?", ["You will only see my tail!", "Vroom vroom!", "Not after lunch."]), ("I can FLY! Well, almost.", ["Do you have your cape?", "That was a jump, {me}."]),
            ("Movie night?", ["Only if there's popcorn.", "Not the scary one with the cat!"])],
    "hungry": [("So hungry... is there food anywhere?", ["Look in the kitchen!", "Ask our human!", "I'm hungry too now."]), ("My tummy says GRRRR.", ["I heard that from here!", "Eat something, {me}!"])],
    "dirty": [("I think I stepped in something.", ["Ew! Bath time!", "I can smell it from the {room}."]), ("Do I smell funny?", ["Yes.", "Umm... a little?", "Go take a bath, {me}!"])],
    "robber": [("ROBBER! ROBBER! Hide!!", ["Eeeek! Where?", "Where is our human?!", "I'm under the bed."]), ("There's a {robber} here! HELP!", ["Stay calm! And RUN!", "Bonk him!", "Don't let him see you!"])],
    "night": [("Are you still awake?", ["Hamsters are ALWAYS awake at night.", "Now I am.", "Zzzzzz..."]), ("Good night, {you}!", ["Sweet dreams!", "Night night, {me}!"])],
    "odd": [("Is it me, or is somebody new here?", ["I thought that was YOU.", "Something is odd. Look closely!"]), ("One of us is not a hamster...", ["Well, it's not me!", "Is that why it looks so strange?"]), ("Somebody just stared at me. So strange!", ["Tell our human!", "In the {room}? I saw it, too!"])],
    "toy": [("I'm going on the {toy} again!", ["Again?! Wait for me!", "That's 12 times today."]), ("Meet me at the {toy}!", ["YES!", "Last one there is a rotten nut!"]), ("The {toy} is the best thing ever.", ["I got dizzy.", "I want to go again!"])],
    "happy": [("Best. Day. Ever.", ["Every day is the best day here!", "Squeak yeah!"]), ("I just had {food}. Yummm!", ["No fair!", "Save some for me!"])],
}
# What the paw signs say: what is done there (ride_ + the pose: a ride). JOY: what hamsters in the room get every pay-day while you play with them
PLAY = dict(JOY=3, run="Run in the Wheel", bath="Take a Bath", swim="Swim", dig="Dig", dance="Dance", sit="Sit Down", sleep="Take a Nap", float="Float", eat="Nibble a Snack", happy="Hop and Cheer", scared="Get Spooked", bonk="Practice Hi-YA!",
            bounce="Bounce", play="Play a Game", bowl="Go Bowling", ride_sit="Take a Ride", ride_fly="Fly", ride_float="Float Around", ride_happy="Wheee! Slide", ride_drive="Drive a Go-Kart", ride_run="Run a Lap", ride_eat="Ride and Snack",
            ride_board="Ride a Board", ride_carried="Zip Line", ride_walk="Climb", ride_swim="Swim a Lap")
SPIRAL = 2              # a spiral tube costs and earns this many times what a straight one does
CALL = dict(MOST=6, GANG=3)              # calling robbers from the menu: how many can be about at once, how many come in a gang
ROBBERS = [     # hp: bonks he can take; walk / run: blocks a second (you walk 4.3 and sprint 5.6); w: how often
    dict(key="robber", name="Robber", looks=["robber", "robber_b"], hp=3, walk=2.6, run=3.2, reward=25, need=0, w=10),
    dict(key="fast", name="Fast Legs", looks=["robber_fast"], hp=2, walk=4.0, run=4.8, reward=50, need=8, w=6, tip="Fast Legs is quick! Honey Mats slow him down."),
    dict(key="sneaky", name="Sneaky Robber", looks=["robber_sneaky"], hp=3, walk=2.6, run=3.2, reward=60, need=14, w=6, unseen=True,
         tip="A Sneaky Robber is invisible until a Security Camera sees him, or until somebody bonks him."),
    dict(key="muscle", name="Muscle Robber", looks=["robber_muscle"], hp=8, walk=2.0, run=2.5, reward=90, need=20, w=4, tip="A Muscle Robber is slow, but it takes eight bonks to stop him!"),
    dict(key="king", name="Robber King", looks=["robber_king"], hp=10, walk=3.4, run=4.2, reward=300, need=28, w=3, tip="The Robber King! He is fast AND strong. You will need all your security."),
]
SAY = {
    "hungry": ["My tummy is rumbling!", "Is it snack time?", "So... hungry...", "Feed me, please!"],
    "dirty": ["I smell funny.", "I need a bath!", "Ew, sticky paws!"],
    "happy": ["Squeak!", "Best home ever!", "Wheee!", "I love it here!", "Squeak squeak!"],
    "friend": ["Yay, play with me!", "Come on, race you!", "You are fun!", "My best friend is here!", "Squeak! Two of us!"],
    "pet": ["Hee hee!", "That tickles!", "More, please!", "Aww!"],
    "yum": ["Yum!", "Crunch crunch!", "Into my cheeks!", "Delicious!"],
    "bath": ["Rub-a-dub-dub!", "Bubbles!", "So clean!"],
    "help": ["HELP!", "Squeeeak!", "Put me DOWN!", "Save me!"],
    "robber": ["Heh heh heh...", "Here, hamster hamster!", "So fluffy!", "You're coming with me!"],
    "ouch": ["Ouch!", "Hey!", "My toe!", "Stop that!"],
    "caught": ["You got me!", "I just wanted a pet...", "Rats! I mean, hamsters!"],
    "odd": ["You f§kou§r§fnd me!", "Sq§kuea§r§fk?", "Hamster.exe has stopped.", "I am a n0rmal hamster!"],
    "real": ["Hey! I'm real!", "I'm ME!", "How rude!"],
    "stuck": ["Eww, sticky!", "My shoes!", "What IS this?"],
}
# ---- safety: blocks you place yourself (block), things you hold (item), and things bought once (once)
SAFETY = [
    dict(key="alarm", kind="block", name="Squeaky Alarm", price=80, need=0, reach=60, most=1, what="Squeaks as soon as a robber comes near your home. Without it you only find out when he is at the door!"),
    dict(key="glass", kind="item", name="Magnifying Glass", price=50, need=0, what="Finds anomalies: hold it, and it says where something is odd. Then tap the hamster that isn't a real one! Look for a strange color, a glitched name, or a thing no hamster should have."),
    dict(key="hammer", kind="item", name="Squeaky Hammer", price=100, need=0, hit=2, what="Hit robbers with it: it bonks twice as hard as your hand."),
    dict(key="honey_mat", kind="block", name="Honey Mat", price=60, need=2, stick=4, rest=20, most=12, what="Put it where robbers walk, for example in front of the door. They get stuck for 4 seconds!"),
    dict(key="decoy", kind="block", name="Toy Hamster", price=90, need=4, most=6, what="A robber can't tell it from a real hamster. He steals the toy, and your hamsters are safe! It works one time."),
    dict(key="camera", kind="block", name="Security Camera", price=220, need=5, reach=24, most=6, what="Shows you which room the robbers are in, and sees Sneaky Robbers who are invisible."),
    dict(key="blaster", kind="item", name="Seed Blaster", price=350, need=6, hit=1, reach=24, rest=.6, what="Shoots sunflower seeds at robbers from far away. It never runs out!"),
    dict(key="cannon", kind="block", name="Seed Cannon", price=500, need=10, hit=1, reach=12, rest=3, most=4, what="Shoots every robber who comes within 12 blocks, all by itself. You can have four."),
]
DOORS = [       # the lock on the front door: a robber needs this long to open it
    dict(name="Strong Lock", price=250, need=3, seconds=8, block="minecraft:iron_block"),
    dict(name="Super Lock", price=900, need=12, seconds=15, block="minecraft:emerald_block"),
    dict(name="Mega Lock", price=2500, need=22, seconds=25, block="minecraft:diamond_block"),
]
POSES = ["stand", "walk", "run", "eat", "sleep", "bath", "dance", "dig", "swim", "sit", "float", "happy", "scared", "carried", "bonk", "text", "drive", "board", "fly"]
MAN_POSES = ["stand", "walk", "point", "sad", "carry"]
