// MADE BY tools/make_ocean.py from tools/ocean/cafe_gen.py (and cafe_plan.py) - change it there, not here.
export const CAFE = {"BUY": 0.75, "KID_BUY": 0.9, "CLOSED_LOOK": 0.35, "ORDER": 2.0, "EAT": 3.5, "LOOK": 2.0, "QUEUE": 8, "STEP_MOST": 60, "TAP_EVERY": 60, "NEAR": 40, "LOOK_EVERY": 1};
export const MENU = [
 {
  "key": "cookie",
  "item": "ocean:cafe_cookie",
  "name": "Fish Cookie",
  "short": "Fish Cookie",
  "price": 5,
  "kid": 3,
  "adult": 2,
  "level": 0,
  "food": [
   3,
   0.4
  ]
 },
 {
  "key": "ice_cream",
  "item": "ocean:cafe_ice_cream",
  "name": "Sea Ice Cream",
  "short": "Ice Cream",
  "price": 6,
  "kid": 4,
  "adult": 2,
  "level": 0,
  "food": [
   3,
   0.3
  ]
 },
 {
  "key": "lemonade",
  "item": "ocean:cafe_lemonade",
  "name": "Sea-Foam Lemonade",
  "short": "Lemonade",
  "price": 7,
  "kid": 2,
  "adult": 3,
  "level": 0,
  "food": [
   2,
   0.6
  ],
  "drink": true
 },
 {
  "key": "jelly",
  "item": "ocean:cafe_jelly",
  "name": "Jellyfish Jelly",
  "short": "Jelly",
  "price": 10,
  "kid": 3,
  "adult": 2,
  "level": 1,
  "food": [
   4,
   0.4
  ]
 },
 {
  "key": "pancake",
  "item": "ocean:cafe_pancake",
  "name": "Octopus Pancake",
  "short": "Pancake",
  "price": 12,
  "kid": 2,
  "adult": 3,
  "level": 1,
  "food": [
   6,
   0.6
  ]
 }
];
export const CAFE_UPGRADES = [
 {
  "key": "cafe",
  "name": "Aquarium Caf\u00e9",
  "icon": "textures/ocean/items/cafe_ice_cream",
  "prices": [
   1300
  ],
  "part": "aq_cafe",
  "says": [
   "A little caf\u00e9 next to the aquarium, with a window into the Big Blue Tank! Visitors buy cookies, ice cream and lemonade there - but only while somebody works behind the counter. Send a hired worker to the caf\u00e9: Aquarium Desk, Aquarium Caf\u00e9 (or tap the worker)."
  ]
 },
 {
  "key": "cafe_menu",
  "name": "Bigger Menu",
  "icon": "textures/ocean/items/cafe_pancake",
  "prices": [
   600
  ],
  "needs": "cafe",
  "says": [
   "Two new treats at the Aquarium Caf\u00e9: Jellyfish Jelly and Octopus Pancakes! They cost more, so visitors who buy them pay more."
  ]
 }
];
export const SAYS = {
 "order": [
  "One {item}, please!",
  "Can I have a {item}?",
  "A {item} for me, please!",
  "Ooh, a {item}!"
 ],
 "order_kid": [
  "A {item}! A {item}! Please?",
  "I want a {item}!",
  "{item}, please! Yay!"
 ],
 "yum": [
  "Mmm! Yummy {item}!",
  "This {item} is delicious!",
  "Best {item} ever!",
  "Yum! A {item} with a view!"
 ],
 "yum_kid": [
  "YUM!",
  "Mmm, {item}!",
  "Look, the fish want my {item}!",
  "So good!"
 ],
 "closed": [
  "Aw, the caf\u00e9 is closed!",
  "Closed? Oh no...",
  "No treats today?",
  "Nobody is working at the caf\u00e9..."
 ],
 "full": [
  "So busy! Maybe next time.",
  "What a long line! Never mind."
 ],
 "wait": [
  "I'll wait my turn.",
  "Ooh, it's busy!"
 ],
 "hello": [
  "What would you like?",
  "Hello! Treats for everyone!",
  "Coming right up!"
 ]
};
export const HINTS = {"closed": "The Aquarium Caf\u00e9 is closed: send a hired worker there (Aquarium Desk, Aquarium Caf\u00e9).", "no_crew": "The Aquarium Caf\u00e9 needs a worker: hire one (Shack Desk or the caf\u00e9's page), then send them there.", "coming": "{name} is on the way to open the Aquarium Caf\u00e9.", "menu": "Buy the Bigger Menu (Aquarium Upgrades): two more treats, and they cost more."};
export const JOB = {"name": "Aquarium Caf\u00e9", "status": "serving treats at the Aquarium Caf\u00e9", "walking": "walking to the Aquarium Caf\u00e9", "go": "Work at the Aquarium Caf\u00e9\n\u00a78sell treats to visitors", "back": "Come back to the dock\n\u00a78from the Aquarium Caf\u00e9", "icon": "textures/ocean/items/cafe_ice_cream", "sent": "\u00a7b{name}\u00a7r ties on an apron and heads for the \u00a7lAquarium Caf\u00e9\u00a7r: \"Who wants ice cream?\"", "swap": "\u00a7b{old}\u00a7r hands the apron to \u00a7b{name}\u00a7r and goes back to fishing.", "none": "\u00a7eThe aquarium has no caf\u00e9 yet.\u00a7r Buy the \u00a7lAquarium Caf\u00e9\u00a7r at the Aquarium Desk (Aquarium Upgrades) first."};
export const SPOT = {"part": "aq_cafe", "box": [-22, -17, 6, 12], "gap": [-9, 1, 12], "door": [-17, 12], "inside": [-18, 12], "queue": [-18, 10], "stand": [-20, 7, "+z"], "counters": [[-21, 8], [-20, 8], [-19, 8]], "customers": [[-20, 9, "-z"], [-21, 9, "-z"], [-19, 9, "-z"]], "snacks": [[-20, 12, "+z"], [-21, 12, "+z"], [-19, 12, "+z"]], "shutter": [[-21, 2, 8], [-21, 3, 8], [-20, 2, 8], [-20, 3, 8], [-19, 2, 8], [-19, 3, 8]], "shutter_blocks": ["minecraft:pink_wool", "minecraft:white_wool", "minecraft:pink_wool"], "board": [-21, 1, 11, "+x"], "outside": [-16, 3, 12, "+x"], "menu": [[-21, 3, 7], [-20, 3, 7], [-19, 3, 7]], "walkway": [-16, -10, 12], "deck": [-8, 12]};
export const IDS = {"counter": "ocean:cafe_counter", "board": "ocean:cafe_sign", "step": "cafe", "place": "cafe"};
