// MADE BY tools/make_bounce.py from tools/park/core_gen.py - change it there, not here.
export const PARK = {
 "START_MONEY": 250,
 "RADIUS": 72,
 "GRID": 80,
 "ACTIVE": 104,
 "LAND": 80,
 "LAND_NEW": 12000,
 "GAP": 1,
 "BUMPY": 3,
 "BUILD_PER_TICK": 6,
 "WALK": 2.6,
 "GLIDE": 2.2,
 "EVERY": [
  [
   6,
   10
  ],
  [
   5,
   9
  ],
  [
   5,
   8
  ],
  [
   4,
   7
  ],
  [
   3,
   5
  ],
  [
   3,
   4.8
  ],
  [
   2.9,
   4.6
  ],
  [
   2.8,
   4.4
  ],
  [
   2.7,
   4.2
  ],
  [
   2.6,
   4
  ],
  [
   2.5,
   3.8
  ],
  [
   2.4,
   3.6
  ],
  [
   2.3,
   3.4
  ],
  [
   2.2,
   3.2
  ],
  [
   2.1,
   3.1
  ],
  [
   2,
   3
  ],
  [
   1.9,
   2.9
  ],
  [
   1.8,
   2.8
  ],
  [
   1.7,
   2.6
  ],
  [
   1.5,
   2.4
  ]
 ],
 "MOST": [
  5,
  8,
  12,
  17,
  24,
  26,
  28,
  30,
  32,
  34,
  36,
  38,
  40,
  41,
  42,
  44,
  45,
  46,
  47,
  48
 ],
 "GOES": [
  [
   2,
   3
  ],
  [
   2,
   4
  ],
  [
   3,
   5
  ],
  [
   3,
   6
  ],
  [
   4,
   7
  ],
  [
   4,
   7
  ],
  [
   4,
   7
  ],
  [
   4,
   8
  ],
  [
   4,
   8
  ],
  [
   5,
   8
  ],
  [
   5,
   8
  ],
  [
   5,
   8
  ],
  [
   5,
   9
  ],
  [
   5,
   9
  ],
  [
   5,
   9
  ],
  [
   6,
   9
  ],
  [
   6,
   9
  ],
  [
   6,
   10
  ],
  [
   6,
   10
  ],
  [
   7,
   10
  ]
 ],
 "FIRST": 4,
 "KIDS": 0.5,
 "PATIENCE": 14,
 "PULL": [
  12,
  0.45
 ],
 "CHEAP_FUN": 10,
 "CHEAP_FREE": 0.5,
 "HUNGRY": 0.35,
 "AGAIN": 0.3,
 "MOOD": {
  "start": 60,
  "wait": -10,
  "nothing": -12,
  "hungry": -8,
  "repeat": 0.5,
  "tip": 85,
  "sad": 30
 },
 "TIP": 6,
 "SAY": 2.6,
 "SAY_CHANCE": 0.6,
 "FROM": [
  9,
  15
 ]
};
export const CHECKIN = [{"key": "checkin1", "fee": 6, "most": 8, "price": 0}, {"key": "checkin2", "fee": 12, "most": 16, "price": 300}, {"key": "checkin3", "fee": 18, "most": 24, "price": 1500}, {"key": "checkin4", "fee": 27, "most": 36, "price": 9000}, {"key": "checkin5", "fee": 39, "most": 48, "price": 25000}];
export const UPGRADES = [{"key": "ads", "name": "Posters and Flyers", "steps": [0.12, 0.24, 0.36, 0.48, 0.6], "price": [300, 900, 2600, 7000, 16000], "stars": [1, 4, 8, 12, 16], "does": "Guests come {n}% more often.", "says": "Put up posters all over town, so everybody hears about your park!", "icon": "textures/bounce/items/up_ads"}, {"key": "room", "name": "Wider Paths", "steps": [2, 4, 6, 9, 12], "price": [500, 1500, 4000, 9000, 20000], "stars": [2, 5, 9, 13, 17], "does": "{n} more guests fit in the park.", "says": "More elbow room for everybody, so more guests can be in the park at once.", "icon": "textures/bounce/items/up_room"}, {"key": "rides", "name": "Golden Tickets", "steps": [0.1, 0.2, 0.3, 0.4, 0.5], "price": [600, 1800, 5000, 12000, 26000], "stars": [2, 5, 9, 13, 17], "does": "Guests pay {n}% more for every go on a ride, and in the shops.", "says": "Shiny golden tickets! Guests are happy to pay a little more for every ride.", "icon": "textures/bounce/items/up_rides"}, {"key": "entry", "name": "VIP Wristbands", "steps": [0.15, 0.3, 0.45, 0.6, 0.75], "price": [400, 1200, 3500, 8000, 18000], "stars": [2, 5, 9, 13, 17], "does": "Guests pay {n}% more to get in.", "says": "Every guest gets a sparkly wristband at the Check-In Station and feels like a star.", "icon": "textures/bounce/items/up_entry"}, {"key": "food", "name": "Secret Recipes", "steps": [0.15, 0.3, 0.45, 0.6, 0.75], "price": [400, 1100, 3000, 7000, 15000], "stars": [3, 6, 10, 14, 18], "does": "Guests pay {n}% more for food and drinks.", "says": "The cooks found Grandma's secret cookbook. Everything tastes even better!", "icon": "textures/bounce/items/up_food"}, {"key": "stay", "name": "Loyalty Cards", "steps": [1, 2, 3], "price": [900, 4500, 15000], "stars": [3, 8, 14], "does": "Every guest does {n} more things before going home.", "says": "A stamp for every ride! Guests want to fill their cards, so they stay longer.", "icon": "textures/bounce/items/up_stay"}, {"key": "mood", "name": "Friendly Helpers", "steps": [0.5, 1, 1.5], "price": [500, 2500, 9000], "stars": [3, 7, 12], "does": "Tips are {n}% bigger, and guests wait {n}% longer in a line before they give up.", "says": "Your helpers learn jokes, magic tricks and everybody's name.", "icon": "textures/bounce/items/up_mood"}, {"key": "party", "name": "Party Planner", "steps": [0.2, 0.35, 0.5], "price": [800, 3500, 11000], "stars": [3, 7, 12], "does": "Birthday parties come {n}% sooner, and their presents are {n}% bigger.", "says": "Somebody who plans parties all day long. Cake, balloons, hats... all done!", "icon": "textures/bounce/items/up_party"}, {"key": "safe", "name": "Steel Safe", "steps": [0.2, 0.4, 0.6], "price": [600, 3000, 10000], "stars": [2, 6, 11], "does": "Robbers get {n}% less of your dollars.", "says": "A strong safe under the Check-In Desk. Robbers can only carry off what lies on top.", "icon": "textures/bounce/items/up_safe"}];
export const SAFE = {
 "ROB_STARS": 2,
 "ROB_MONEY": 150,
 "ROB_FIRST": 150,
 "ROB_EVERY": [
  200,
  320
 ],
 "ROB_MOST": [
  0,
  1,
  1,
  2,
  3
 ],
 "ROB_WALK": 1.8,
 "ROB_RUN": 3.3,
 "ROB_SCARED": 2.3,
 "ROB_FROM": [
  24,
  34
 ],
 "ROB_GRAB": 2.5,
 "ROB_KINDS": {
  "robber": {
   "name": "Robber",
   "stars": 0,
   "w": 3
  },
  "fast": {
   "name": "Fast Legs",
   "stars": 3,
   "w": 2,
   "walk": 3.0,
   "run": 4.8,
   "scared": 3.4,
   "tip": "Fast Legs runs almost as fast as you. Sprint!"
  },
  "sneaky": {
   "name": "Sneaky Robber",
   "stars": 4,
   "w": 2,
   "unseen": [
    5,
    7
   ],
   "tip": "A Sneaky Robber is invisible for 5 seconds, then you see him for 2. Look for his puffs of dust!"
  },
  "stealer": {
   "name": "Stealer",
   "stars": 5,
   "w": 2,
   "share": 0.75,
   "tip": "A Stealer takes THREE QUARTERS of your dollars. Don't let him get away!"
  },
  "thunder": {
   "name": "Thunder Legs",
   "stars": 0,
   "w": 2,
   "needs": "taser",
   "steps": 2,
   "bold": true,
   "reward": 60,
   "tip": "Thunder Legs is TWICE as fast as Fast Legs. Nobody can outrun him: zap him with your Taser!",
   "walk": 3.0,
   "run": 4.8,
   "scared": 3.4
  },
  "muscle": {
   "name": "Muscle Robber",
   "stars": 7,
   "w": 1.5,
   "share": 1.0,
   "walk": 1.5,
   "run": 2.7,
   "scared": 2.0,
   "reward": 60,
   "tip": "A Muscle Robber carries off the whole money box: ALL your dollars! But he is slow. Run after him!"
  },
  "king": {
   "name": "Robber King",
   "stars": 10,
   "w": 0.8,
   "needs": "taser",
   "steps": 2,
   "bold": true,
   "one": true,
   "share": 1.0,
   "reward": 180,
   "tip": "The Robber King is as fast as Thunder Legs AND takes ALL your dollars. Zap him with your Taser before he gets away! There is a big reward.",
   "walk": 3.0,
   "run": 4.8,
   "scared": 3.4
  }
 },
 "TASER": {
  "price": 900,
  "stars": 3,
  "reach": 16,
  "rest": 1.5,
  "wide": [
   1.1,
   0.2
  ],
  "thunder": 12
 },
 "GANG_STARS": 6,
 "GANG_CHANCE": 0.12,
 "GANG_EACH": 2,
 "ROB_SHARE": 0.5,
 "ROB_ONCE": 90,
 "REWARD": 30,
 "CHASE": 6.5,
 "SNEAK_STARS": 3,
 "SNEAK_CHANCE": 0.07,
 "SNEAK_LOOK": [
  14,
  22
 ],
 "SNEAK_ITEMS": [
  "sword",
  "axe",
  "stink"
 ],
 "XRAY_REWARD": 45,
 "STINK": 45,
 "STINK_NEAR": 14,
 "STINK_MOOD": -40
};
export const STARS = [1, 12, 28, 48, 72, 96, 120, 144, 168, 194, 222, 250, 280, 310, 340, 370, 400, 430, 460, 490];
export const STAR_WORDS = ["Nothing to bounce on yet", "A tiny trampoline park", "A nice little trampoline park", "A fun trampoline park", "A great trampoline park", "A five star trampoline park!", "A super trampoline park", "A springy trampoline park", "A fantastic trampoline park", "A famous trampoline park", "TEN STARS! Everybody knows this park", "A giant trampoline park", "An amazing trampoline park", "A sky-high trampoline park", "A spectacular trampoline park", "A legendary trampoline park", "A magical trampoline park", "A world-famous trampoline park", "A record-breaking trampoline park", "Almost the best in the whole world...", "TWENTY STARS! The best trampoline park in the whole world!"];
export const SAME = [1.0, 0.5, 0.25];
export const BEAUTY_MOST = 120;
export const SAYS = {
 "come": [
  "A trampoline park!",
  "Yay, let's bounce!",
  "I've got my grip socks on!",
  "I'm going to jump SO high!"
 ],
 "checkin": [
  "One ticket, please!",
  "Hello!",
  "Here you go!"
 ],
 "ride": [
  "BOING!",
  "This is fun!",
  "Higher! Higher!",
  "Again! Again!",
  "I can fly!",
  "Look at me!"
 ],
 "water": [
  "BOING!",
  "Boing boing!",
  "Wheee!",
  "I can touch the sky!"
 ],
 "food": [
  "Yum!",
  "Delicious!",
  "Mmm!",
  "Just what I wanted!"
 ],
 "rest": [
  "Aaah, that's nice.",
  "A little rest.",
  "What a lovely day."
 ],
 "wait": [
  "What a long line!",
  "I'm tired of waiting.",
  "Too many people!"
 ],
 "hungry": [
  "I'm hungry!",
  "Is there anything to eat here?",
  "I wish I had a snack."
 ],
 "nothing": [
  "There's nothing else to do.",
  "I've done everything already.",
  "Is that all?"
 ],
 "lost": [
  "How do I get there?",
  "I can't find the way!"
 ],
 "bye": {
  "1": [
   "It's a bit small, but bouncy.",
   "Not much to do yet."
  ],
  "2": [
   "A nice little trampoline park!",
   "That was fun. Thank you!"
  ],
  "3": [
   "What a fun trampoline park!",
   "I'll come back soon!"
  ],
  "4": [
   "So much to do! I love it!",
   "I'm telling all my friends!"
  ],
  "5": [
   "What a brilliant trampoline park!",
   "AMAZING! Five stars!"
  ],
  "10": [
   "TEN stars! Wow, wow, wow!",
   "I want to come every day!"
  ],
  "15": [
   "I came from far away to see this park!",
   "It's like magic here!"
  ],
  "20": [
   "The best trampoline park in the whole world!",
   "TWENTY STARS! I'll never forget this day!"
  ]
 },
 "tip": [
  "Here's a little extra. Thank you!",
  "Keep the change!"
 ],
 "robber": [
  "Hee hee hee!",
  "Nobody will see me...",
  "All those lovely dollars!"
 ],
 "robber_caught": [
  "I give up!",
  "Rats! Caught!",
  "Okay, okay, you got me!"
 ],
 "robber_runs": [
  "Uh-oh!",
  "Run for it!",
  "Yikes!"
 ],
 "eek": [
  "Eek! A robber!",
  "Help! A robber!",
  "Look out!"
 ],
 "sneak": [
  "Hm hm hm...",
  "Nothing to see here.",
  "Just looking around.",
  "La la la..."
 ],
 "stink": [
  "Pee-yew!",
  "It STINKS!",
  "My nose!",
  "Yuck! Let's go home!"
 ],
 "foam": [
  "POOF!",
  "It's so squishy!",
  "Where am I?",
  "I lost a sock in here!"
 ],
 "flip": [
  "Did you see my flip?",
  "Woohoo!",
  "Ta-daa!",
  "I'm upside down!"
 ],
 "stuck": [
  "I'm stuck!",
  "I'm a fly on the wall!",
  "Help, I can't get down! Hee hee!"
 ],
 "dunk": [
  "SLAM DUNK!",
  "Two points!",
  "Nothing but net!"
 ],
 "moon": [
  "One small step...",
  "So... slow...",
  "I'm an astronaut!",
  "Is the moon made of cheese?"
 ],
 "top": [
  "I made it to the top!",
  "I can see my house!",
  "Ding ding ding!"
 ],
 "count": [
  "3... 2... 1...",
  "Hold on to your socks!",
  "Blast off!"
 ],
 "roo": [
  "Hop hop hop!",
  "Giddy up, kangaroo!",
  "Is there a baby in the pouch?"
 ],
 "blob": [
  "Here he comes...",
  "Oh no oh no oh no!",
  "I'm ready, Bob!"
 ],
 "disco": [
  "I love this song!",
  "Everything glows!",
  "Dance and bounce!"
 ],
 "socks": [
  "Look at my new socks!",
  "So grippy!",
  "They have dots on!"
 ],
 "throw": [
  "Catch!",
  "Take that!",
  "Incoming!"
 ],
 "hit": [
  "You got me!",
  "Oof! Good throw!",
  "Bonk!"
 ],
 "lava": [
  "The floor is LAVA!",
  "Hot hot hot! Oh... it's squishy.",
  "I'm lava-proof!",
  "Phew, it's only foam!"
 ],
 "tune": [
  "I'm playing it with my FEET!",
  "Listen to this!",
  "La la la la la!"
 ],
 "popcorn": [
  "Pop! Pop! POP!",
  "I'm a popcorn!",
  "It smells like butter!"
 ],
 "cake": [
  "Make a wish!",
  "I'm standing on a cake!",
  "Can I eat the floor?"
 ],
 "pingpong": [
  "Boing! Bonk! Boing!",
  "Which way is up?",
  "I'm a ping-pong ball!"
 ],
 "climb": [
  "Don't look down...",
  "I'm a mountain goat!",
  "Almost there!",
  "Where does my foot go?"
 ],
 "pinball": [
  "Ding ding ding!",
  "I'm the ball!",
  "TILT!",
  "High score!"
 ],
 "cannon": [
  "Is this thing safe?",
  "Three... two...",
  "Mum, look at me!"
 ],
 "gulp": [
  "It's dark in here...",
  "Hello? Hello? Hello?",
  "Something tickles!"
 ],
 "ufo": [
  "Take me to your leader!",
  "I'm floating!",
  "Can I drive?",
  "They have cookies up here!"
 ],
 "dodge": [
  "Missed me!",
  "Too slow!",
  "Can't catch me!"
 ]
};
export const GUIDE = [
 [
  "Your trampoline park",
  [
   "You run your own trampoline park! Guests come, pay to get in, and pay for every go.",
   "In a brand-new world the builders make you a big flat field first, so there is lots of room.",
   "You start with two kits: the \u00a7lNewbie Check-In Station\u00a7r and a \u00a7lMini Trampoline\u00a7r.",
   "Hold a kit and look at the ground: sparkles show where it will go. Green means it fits. Tap the ground to build it. Its entrance goes on the square you tap, and it is built away from you.",
   "Build the Check-In Station first. Then put the Mini Trampoline near it. Guests will come!"
  ]
 ],
 [
  "Bouncing and flips",
  [
   "Step onto any trampoline and up you go! Every bounce is \u00a7lhigher\u00a7r than the one before. Hold \u00a7lsneak\u00a7r to stop.",
   "Press \u00a7ljump\u00a7r while you are in the air to do a \u00a7eFLIP\u00a7r! Press it again for a double flip, a triple flip...",
   "Walk forward for a front flip, backward for a backflip. Stand still and you never know what you get.",
   "Land your flips on a trampoline and guests who watch throw you a dollar for each. The park remembers its record!",
   "You can't get hurt on a trampoline, however high you go."
  ]
 ],
 [
  "Dollars",
  [
   "Every guest pays at the Check-In Station, then again at each ride and at the Cafeteria.",
   "Tap the Check-In Desk to see your dollars and to buy new things. A new thing comes as a kit: build it wherever you like, near the Check-In Station.",
   "Better Check-In Stations cost more to enter and let more guests in at once. They are bigger too, so leave some room on both sides of your Check-In Station."
  ]
 ],
 [
  "Stars",
  [
   "Every ride, Cafeteria add-on and decoration gives your park points. More points, more stars, all the way up to \u00a7ltwenty\u00a7r!",
   "New stars bring new things to the shop. The Mega Bounce Arena needs all twenty.",
   "More stars bring more guests, and guests stay for more goes.",
   "A second copy of the same ride gives fewer points than a new kind of ride."
  ]
 ],
 [
  "Special rides",
  [
   "\u00a7lFoam Pit\u00a7r: bounce, flip and dive in. Climb the steps at the far end to get out.",
   "\u00a7lSlam Dunk\u00a7r: bounce high enough under a hoop and you dunk the ball.",
   "\u00a7lSticky Wall\u00a7r: jump at the wall and you stick to it! Sneak to come off.",
   "\u00a7lDodgeball\u00a7r: tap the ball rack to get balls, then throw them. They work on guests anywhere in the park. Bonk!",
   "\u00a7lBig Blob\u00a7r: climb onto the far end of the blob and wait. Big Bob jumps, and YOU fly.",
   "\u00a7lKangaroo Hop\u00a7r: tap a kangaroo to ride it.",
   "\u00a7lRocket Bounce\u00a7r: stand on the launch pad: 3, 2, 1...",
   "\u00a7lBounce Tower\u00a7r and \u00a7lCloud Hop\u00a7r: bounce all the way up and ring the bell."
  ]
 ],
 [
  "More special rides",
  [
   "\u00a7lLava Foam Pit\u00a7r: the floor is lava! Bounce and dive in. It's only orange foam. Watch out for the volcano!",
   "\u00a7lRainbow Piano\u00a7r: every trampoline plays a note. Can you play a song with your feet?",
   "\u00a7lBoing Box\u00a7r: there is a trampoline on the ceiling as well. How many times can you go boing in a row?",
   "\u00a7lBoing Rock\u00a7r: bounce onto the climbing wall and walk against it to climb. Stand still and you slide down slowly; sneak lets go. Ring the bell at the top, then JUMP: the higher you fall from, the higher the big trampoline throws you!",
   "\u00a7lHuman Pinball\u00a7r: you are the ball! Bumpers give 100 points, the star gives 500. The park remembers the high score.",
   "\u00a7lCircus Cannon\u00a7r: walk up the stairs, hop into the barrel, and 3... 2... 1... BOOM!",
   "\u00a7lHungry Frog\u00a7r: bounce on his tongue until he swallows you. Don't worry, he doesn't like the taste.",
   "\u00a7lUFO Beam\u00a7r: step into the green light and float up. Jump down the hole at the back to get out."
  ]
 ],
 [
  "Bouncy Socks",
  [
   "Everybody needs grip socks! Buy a \u00a7lSock Shop\u00a7r and tap it for a pair of \u00a7dBouncy Socks\u00a7r of your own.",
   "Put them on your feet: you jump higher everywhere, you can do flips anywhere, and falling never hurts."
  ]
 ],
 [
  "The Cafeteria",
  [
   "All the food and drinks are in one place: the \u00a7lCafeteria\u00a7r. It starts with pizza, fries and soda.",
   "Buy \u00a7ladd-ons\u00a7r for it: a Lemonade Bar, an Ice Cream Bar, a Hot Dog Stand, a Popcorn Bar, a Snack Shack with chips and cotton candy, a Dessert Bar with a chocolate fountain, a Smoothie Bar and a Donut Bar!",
   "They are in the shop under Food. Or tap a Cafeteria's sign and pick Add-ons.",
   "Each add-on is built onto a side of the Cafeteria with its own table. It needs 3 or 4 free blocks there, so leave plenty of room on both sides.",
   "Is something in the way? The page tells you what. The builders can pack it all up first: you get the kits back and build the things again somewhere else.",
   "Tap any counter for a treat yourself."
  ]
 ],
 [
  "The Parking Lot",
  [
   "Is your park full? A \u00a7lParking Lot\u00a7r makes room for more guests. You buy it in the shop under Gate, parking, safety when your park has two stars.",
   "Families come by car, park, and drive home again when they are done. Tap a car to make it beep!",
   "It has better levels: a \u00a7lBig Parking Lot\u00a7r for eight cars, then one for twelve cars and a \u00a7lbus\u00a7r. They need more room at the back and the sides, up to 26 by 21 blocks.",
   "Don't stand in the road: the cars stop and beep at you."
  ]
 ],
 [
  "Happy guests",
  [
   "Tap a guest to hear what they think.",
   "Guests get grumpy when a ride is full for too long, when they are hungry and there is no food, and when they have done everything already.",
   "Happy guests leave a tip, and tell their friends: more guests come to a happy park!",
   "Leave room between things so guests can walk. They can't climb fences."
  ]
 ],
 [
  "Park upgrades",
  [
   "Tap the Check-In Desk and pick \u00a7lPark upgrades\u00a7r. They make your whole park better, and they don't need any ground!",
   "\u00a7lPosters and Flyers\u00a7r bring more guests, \u00a7lWider Paths\u00a7r make room for them, and \u00a7lLoyalty Cards\u00a7r make them stay longer.",
   "\u00a7lGolden Tickets\u00a7r, \u00a7lVIP Wristbands\u00a7r and \u00a7lSecret Recipes\u00a7r: more dollars for every ride, for getting in and for food.",
   "\u00a7lFriendly Helpers\u00a7r get bigger tips, a \u00a7lParty Planner\u00a7r brings more birthday parties, and in a \u00a7lSteel Safe\u00a7r your dollars are safer from robbers.",
   "Each has better levels. More stars let you buy the next one.",
   "The \u00a7lParty Room\u00a7r is on that page too: a giant present for giant birthday parties!"
  ]
 ],
 [
  "Moving things",
  [
   "Tap a ride's sign (or find it under My Park at the Check-In Desk) to see how it is doing.",
   "Pack It Up takes it down and gives you its kit back, so you can build it somewhere else.",
   "Mend builds its blocks again if something got broken.",
   "Some things can be made better: the Cafeteria, the Park Gate and the Parking Lot. Pick \u00a7lMake it better\u00a7r there. They get bigger, so leave room round them. If something is in the way, the builders can pack it up for you first."
  ]
 ],
 [
  "Robbers!",
  [
   "When your park has two stars, robbers start to sneak up on it. They want the dollars in the Check-In Desk!",
   "\u00a7lTap a robber to catch him.\u00a7r If he reaches the desk he takes HALF your dollars and runs. Catch him before he gets away and you get them back.",
   "A Guard Dog, a Security Guard or a Watch Tower catches robbers who come near it. You buy them in the shop under Gate, parking, safety. Put them close to your Check-In Station.",
   "\u00a7lFast Legs\u00a7r runs nearly as fast as you. A \u00a7lStealer\u00a7r takes three quarters of your dollars, not half. A \u00a7lSneaky Robber\u00a7r is invisible for five seconds out of every seven: look for his puffs of dust. Guards can't see him either, until he shows up.",
   "In a park with seven stars watch out for the \u00a7lMuscle Robber\u00a7r: he takes ALL your dollars! But he is big and slow, so you can catch up with him.",
   "And sometimes the whole \u00a7lRobber Gang\u00a7r comes: two of each kind!",
   "With three stars you can buy a \u00a7lTaser\u00a7r (page Gate, parking, safety). Hold it, look at a robber and use it: BZZZT, caught from far away!",
   "But watch out: once you have a Taser, \u00a7e\u00a7lThunder Legs\u00a7r comes too. He is twice as fast as Fast Legs! Zap him while he is busy at the desk.",
   "With ten stars and a Taser the \u00a76\u00a7lRobber King\u00a7r comes: as fast as Thunder Legs, and he takes ALL your dollars. Whoever catches him gets a big reward!",
   "A \u00a7lSteel Safe\u00a7r (page Park upgrades) keeps part of your dollars safe from every robber.",
   "In a bigger park, sneaks in long coats and sunglasses walk in with the guests. One hides a sword, an axe or a stink bomb! Tap a sneak to catch him. An \u00a7lX-ray Machine\u00a7r catches every one of them at the Check-In Station.",
   "A Park Gate is where guests walk in. A grander gate brings more guests."
  ]
 ],
 [
  "Birthday parties",
  [
   "Every few minutes a birthday child comes to your park with friends and grown-ups. Look for the gold crown!",
   "They gather round a big cake near the Check-In Station, sing and blow out the candles. Then the family gives your park a present in dollars, and everybody goes off to play.",
   "\u00a7lTap the cake\u00a7r when the candles are out to have a slice yourself.",
   "They need a free, level place of 5 by 5 blocks near the Check-In Station, so leave a little lawn there.",
   "With a \u00a7lParty Room\u00a7r ($2000, on the page Park upgrades) the parties are held inside, and they are MUCH bigger. After the cake comes the \u00a7lpi\u00f1ata\u00a7r: help the birthday child hit it, and catch the sweets!"
  ]
 ]
];
export const IDS = {"desk": "bounce:checkin_desk", "sign": "bounce:ride_sign", "sprinkler": "bounce:sprinkler", "guide": "bounce:guide", "taser": "bounce:taser", "guest": "bounce:guest", "staff": "bounce:staff", "robber": "bounce:robber"};
export const PARTICLES = {"spray": "bounce:spray", "fountain": "bounce:fountain", "pour": "bounce:pour", "splash": "bounce:splash"};
export const POSES = {"stand": 0, "walk": 1, "look": 2, "point": 3, "climb": 21, "slide": 5, "happy": 6, "ride": 7, "sit": 8, "eat": 9, "splash": 10, "sad": 11, "swim": 12, "munch": 13, "sleep": 14, "jump": 15, "flip": 16, "backflip": 17, "star": 18, "seat": 19, "throw": 20};
export const KIDS = [1, 2, 3, 4, 5, 6, 7, 8, 29, 30, 31, 32];
export const GROWN_UPS = [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 33, 34, 35];
export const STAFF_LOOK = 0;
export const GUARD_LOOK = 20;
export const ROBBER_LOOKS = [21, 22];
export const KIND_LOOK = {"fast": 25, "stealer": 26, "sneaky": 27, "thunder": 37, "muscle": 38, "king": 39};
export const UNSEEN_LOOK = 28;
export const SNEAK_LOOKS = [23, 24];
