// MADE BY tools/make_park.py from tools/park/core_gen.py - change it there, not here.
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
export const UPGRADES = [{"key": "ads", "name": "Posters and Flyers", "steps": [0.12, 0.24, 0.36, 0.48, 0.6], "price": [300, 900, 2600, 7000, 16000], "stars": [1, 4, 8, 12, 16], "does": "Guests come {n}% more often.", "says": "Put up posters all over town, so everybody hears about your park!", "icon": "textures/park/items/up_ads"}, {"key": "room", "name": "Wider Paths", "steps": [2, 4, 6, 9, 12], "price": [500, 1500, 4000, 9000, 20000], "stars": [2, 5, 9, 13, 17], "does": "{n} more guests fit in the park.", "says": "More elbow room for everybody, so more guests can be in the park at once.", "icon": "textures/park/items/up_room"}, {"key": "rides", "name": "Golden Tickets", "steps": [0.1, 0.2, 0.3, 0.4, 0.5], "price": [600, 1800, 5000, 12000, 26000], "stars": [2, 5, 9, 13, 17], "does": "Guests pay {n}% more for every go on a ride, and in the shops.", "says": "Shiny golden tickets! Guests are happy to pay a little more for every ride.", "icon": "textures/park/items/up_rides"}, {"key": "entry", "name": "VIP Wristbands", "steps": [0.15, 0.3, 0.45, 0.6, 0.75], "price": [400, 1200, 3500, 8000, 18000], "stars": [2, 5, 9, 13, 17], "does": "Guests pay {n}% more to get in.", "says": "Every guest gets a sparkly wristband at the Check-In Station and feels like a star.", "icon": "textures/park/items/up_entry"}, {"key": "food", "name": "Secret Recipes", "steps": [0.15, 0.3, 0.45, 0.6, 0.75], "price": [400, 1100, 3000, 7000, 15000], "stars": [3, 6, 10, 14, 18], "does": "Guests pay {n}% more for food and drinks.", "says": "The cooks found Grandma's secret cookbook. Everything tastes even better!", "icon": "textures/park/items/up_food"}, {"key": "stay", "name": "Loyalty Cards", "steps": [1, 2, 3], "price": [900, 4500, 15000], "stars": [3, 8, 14], "does": "Every guest does {n} more things before going home.", "says": "A stamp for every ride! Guests want to fill their cards, so they stay longer.", "icon": "textures/park/items/up_stay"}, {"key": "mood", "name": "Friendly Helpers", "steps": [0.5, 1, 1.5], "price": [500, 2500, 9000], "stars": [3, 7, 12], "does": "Tips are {n}% bigger, and guests wait {n}% longer in a line before they give up.", "says": "Your helpers learn jokes, magic tricks and everybody's name.", "icon": "textures/park/items/up_mood"}, {"key": "party", "name": "Party Planner", "steps": [0.2, 0.35, 0.5], "price": [800, 3500, 11000], "stars": [3, 7, 12], "does": "Birthday parties come {n}% sooner, and their presents are {n}% bigger.", "says": "Somebody who plans parties all day long. Cake, balloons, hats... all done!", "icon": "textures/park/items/up_party"}, {"key": "safe", "name": "Steel Safe", "steps": [0.2, 0.4, 0.6], "price": [600, 3000, 10000], "stars": [2, 6, 11], "does": "Robbers get {n}% less of your dollars.", "says": "A strong safe under the Check-In Desk. Robbers can only carry off what lies on top.", "icon": "textures/park/items/up_safe"}];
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
export const STARS = [1, 14, 34, 62, 100, 130, 160, 190, 222, 255, 290, 325, 362, 400, 440, 480, 520, 560, 600, 640];
export const STAR_WORDS = ["Nothing to do yet", "A tiny water park", "A nice little water park", "A fun water park", "A great water park", "A five star water park!", "A super water park", "A splashtastic water park", "A fantastic water park", "A famous water park", "TEN STARS! Everybody knows this park", "A giant water park", "An amazing water park", "A dazzling water park", "A spectacular water park", "A legendary water park", "A magical water park", "A world-famous water park", "A record-breaking water park", "Almost the best in the whole world...", "TWENTY STARS! The best water park in the whole world!"];
export const SAME = [1.0, 0.5, 0.25];
export const BEAUTY_MOST = 120;
export const SAYS = {
 "come": [
  "A water park!",
  "Yay, the water park!",
  "I've got my swimsuit on!",
  "Let's go swimming!"
 ],
 "checkin": [
  "One ticket, please!",
  "Hello!",
  "Here you go!"
 ],
 "ride": [
  "Wheee!",
  "This is fun!",
  "SPLASH!",
  "Again! Again!",
  "Hee hee!",
  "So much fun!"
 ],
 "water": [
  "SPLASH!",
  "The water's lovely!",
  "I'm all wet!",
  "Splashy splashy!",
  "Ooh, cold!"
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
   "It's a bit small, but fun.",
   "Not much to do yet."
  ],
  "2": [
   "A nice little water park!",
   "That was fun. Thank you!"
  ],
  "3": [
   "What a fun water park!",
   "I'll come back soon!"
  ],
  "4": [
   "So much to do! I love it!",
   "I'm telling all my friends!"
  ],
  "5": [
   "What a brilliant water park!",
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
   "The best water park in the whole world!",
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
 ]
};
export const GUIDE = [
 [
  "Your water park",
  [
   "You run your own water park! Guests come, pay to get in, and pay for every ride.",
   "In a brand-new world the builders make you a big flat field first, so there is lots of room.",
   "You start with two kits: the \u00a7lNewbie Check-In Station\u00a7r and a \u00a7lBaby Pool\u00a7r.",
   "Hold a kit and look at the ground: sparkles show where it will go. Green means it fits. Tap the ground to build it. Its entrance goes on the square you tap, and it is built away from you.",
   "Build the Check-In Station first. Then put the Baby Pool near it. Guests will come!"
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
   "New stars bring new things to the shop. The Rainbow Castle needs all twenty",
   "More stars bring more guests, and guests stay for more rides.",
   "A second copy of the same ride gives fewer points than a new kind of ride."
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
  "Gift shops",
  [
   "Guests love to buy things! Start with a \u00a7lSouvenir Cart\u00a7r, then a \u00a7lGift Shop\u00a7r (make it better and it is a Gift Emporium).",
   "They wear their shark hats and carry their balloons all over the park.",
   "\u00a7lExit through the gift shop!\u00a7r Fifteen rides can have a shop built right onto their side: tap the ride's sign, or look on the page Gift shops and supplies. Everybody who gets off walks out through it. It needs 7 x 9 free blocks beside the ride.",
   "Every ride's shop has a toy of its own. Tap a shelf to take one home. Can you find all of them? There is a big prize!",
   "Tap a toy you have put down: it squeaks. Hold a balloon and you float."
  ]
 ],
 [
  "The Supply Store",
  [
   "Don't just wait for dollars: go and fetch them! Buy a \u00a7lSupply Store\u00a7r and walk in.",
   "Tap crates to take them, up to six. Flour, cheese, potatoes and fruit are for the \u00a7lCafeteria\u00a7r. Toys and hats are for the \u00a7lgift shops\u00a7r. Then run into the shop with them: they are unpacked by themselves.",
   "Every crate pays at once, and guests pay \u00a7ldouble\u00a7r while there is something fresh.",
   "\u00a76RUSH ORDER!\u00a7r Now and then a shop needs crates in a hurry. Bring them before the time is up for a big bonus. Do a few in a row and the bonus grows.",
   "The board in the store shows what every shop has left."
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
   "Leave room between things so guests can walk. They can't swim across or climb fences."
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
  "The winter park",
  [
   "With four stars you can build a \u00a7lwinter park\u00a7r of your own: Shiverpop Valley! Look for the page Winter park at the Check-In Desk.",
   "It needs a big place beside your water park, 89 by 89 blocks. The builders make it flat, cover it with snow and build the Winter Lodge.",
   "Winter guests pay with \u00a7bWinter Bucks\u00a7r, not dollars. You use them at the \u00a7lLodge's desk\u00a7r to buy winter rides, food and decorations. Dollars and Winter Bucks can't be swapped.",
   "Winter things give \u00a7bsnowflakes\u00a7r, up to five. More snowflakes: more guests, and new things to buy.",
   "Look for the snoring hill beside the Lodge. Somebody very big is asleep there, and every snowflake wakes him up a little more!",
   "There are snowballs at the Lodge. And if you see a snowman that was not there before... don't turn your back on it!"
  ]
 ],
 [
  "The hotel",
  [
   "The \u00a7lSplash Hotel\u00a7r has little rooms where guests sleep. They wake up wanting more rides!",
   "Take the bubble lift up: it goes slowly past every floor, so walk out where you like. Sneak to sink. The other lift floats you down.",
   "Your own suite is on the top floor. Sleep in its bed and you wake up there from then on. Tap the duck telephone for room service.",
   "Make messy beds for a tip, ring the bell, and take a pillow from the pile for a pillow fight.",
   "Tap the hotel's sign to make it taller. It needs no more ground. The best one has a pool on the roof!"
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
 ],
 [
  "Your turn!",
  [
   "The rides are for you too!",
   "Step onto the top of a slide to slide down. Tap a rubber ring to float round the Lazy River.",
   "Tap a dolphin to ride it, and tap the bottom gondola to ride the Ferris Wheel. Sneak to get off.",
   "Tap a boat at a water coaster's station to ride it. Tap a seahorse or a whale to sit on it. Jump on the Trampoline!",
   "Climb the Diving Pool's ladder and jump off the board. Tap a counter at the Cafeteria for a treat."
  ]
 ]
];
export const IDS = {"desk": "park:checkin_desk", "sign": "park:ride_sign", "sprinkler": "park:sprinkler", "guide": "park:guide", "taser": "park:taser", "guest": "park:guest", "staff": "park:staff", "robber": "park:robber"};
export const PARTICLES = {"spray": "park:spray", "fountain": "park:fountain", "pour": "park:pour", "splash": "park:splash"};
export const POSES = {"stand": 0, "walk": 1, "look": 2, "point": 3, "climb": 4, "slide": 5, "happy": 6, "ride": 7, "sit": 8, "eat": 9, "splash": 10, "sad": 11, "swim": 12, "munch": 13, "sleep": 14};
export const KIDS = [1, 2, 3, 4, 5, 6, 7, 8];
export const GROWN_UPS = [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19];
export const STAFF_LOOK = 0;
export const GUARD_LOOK = 20;
export const ROBBER_LOOKS = [21, 22];
export const KIND_LOOK = {"fast": 25, "stealer": 26, "sneaky": 27, "thunder": 37, "muscle": 38, "king": 39};
export const UNSEEN_LOOK = 28;
export const SNEAK_LOOKS = [23, 24];
