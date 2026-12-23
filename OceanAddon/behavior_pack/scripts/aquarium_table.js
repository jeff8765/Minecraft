// MADE BY tools/make_ocean.py from tools/ocean/aquarium_gen.py (and shack.py) - change it there, not here.
export const A = {"NEAR": 40, "AWAY": 20, "FIRST": 4, "EVERY": [[70, 100], [55, 85], [45, 70], [35, 55], [30, 45]], "MOST": [2, 3, 3, 4, 5], "PAY": [3, 6, 10, 16, 25], "KID_TIP": 2, "KIDS": 0.4, "VIEWS": [2, 3], "VIEW": [4, 7], "SLIDES": [1, 2], "WALK": 2.5, "CLIMB": 1.6, "SLIDE": 1.2, "LAND": 1.6, "SHOW_NEAR": 64, "WORKS": 0.6};
export const LIKE = {"KIND": 3, "RARITY": {"1": 1, "2": 2, "3": 4, "4": 7, "5": 12, "6": 18, "7": 22, "8": 26, "9": 30, "10": 35}, "SAME": 0.5, "TANK": 2, "ALL_TANKS": 4, "SLIDE": 4};
export const STARS = [1, 15, 35, 60, 100];
export const HOLDS = {"big": 8, "coral": 5, "window": 3, "rainbow": 5, "sky": 6, "reef": 5, "abyss": 5, "glow": 4};
export const SAYS = {
 "look": [
  "Ooh, a {name}!",
  "Look at the {name}!",
  "What a pretty {name}!",
  "I like the {name}.",
  "So that's a {name}!"
 ],
 "wow": [
  "WOW! A {name}!",
  "A real {name}! Amazing!",
  "I've never seen a {name} before!",
  "Is that really a {name}?!"
 ],
 "kid": [
  "Look, a {name}!",
  "A {name}! Hello, {name}!",
  "Can I keep the {name}?",
  "The {name} waved at me!"
 ],
 "empty": [
  "Where are the fish?",
  "Hmm... this tank is empty."
 ],
 "climb": [
  "Up I go!",
  "Slide time!",
  "Me first!"
 ],
 "slide": [
  "Wheee!",
  "Weeeee!",
  "Yaaay!"
 ],
 "land": [
  "Again! Again!",
  "That was fun!",
  "Best slide ever!"
 ],
 "sea": [
  "Look at the real sea!",
  "It's like being in a submarine!",
  "The sea goes on for ever!",
  "Look, real sea out there!",
  "So deep and blue!"
 ],
 "wild": [
  "Look! A real {name} out there in the sea!",
  "A wild {name} swimming past!",
  "Is that a real {name}?!"
 ],
 "up": [
  "Let's go upstairs!",
  "Up the stairs!",
  "What's on the next floor?"
 ],
 "down": [
  "Down to the deep sea!",
  "Down the stairs!",
  "Ooh, it's dark down here!"
 ],
 "shop": [
  "I'll buy a toy {name}!",
  "A toy {name} for me, please!",
  "Look, a cuddly {name}!",
  "Can I have a {name} toy?"
 ],
 "bye": {
  "1": [
   "Hmm, only a few sea creatures.",
   "Nice, but a bit empty."
  ],
  "2": [
   "A nice little aquarium!",
   "That was nice. Thank you!"
  ],
  "3": [
   "What a lovely aquarium!",
   "I'll come back soon!"
  ],
  "4": [
   "Wow, so many sea creatures!",
   "I'm telling all my friends!"
  ],
  "5": [
   "The best aquarium in the whole world!",
   "AMAZING! Five stars!"
  ]
 }
};
export const STAR_WORDS = {"0": "Nobody comes to look at empty tanks", "1": "A little bit nice", "2": "Nice", "3": "Lovely", "4": "Wonderful", "5": "The best in the world!"};
export const HINTS = {
 "start": "Put a creature in a tank: hold a fish (or anything you caught) and tap a tank's glass.",
 "dry": "The {tank} has lost its water! Tap the Aquarium Desk and choose Mend the aquarium.",
 "empty": "The {tank} is empty - visitors want to see something in every tank.",
 "slide": "The kids' slide is broken - kids love it! Mend it at the Aquarium Desk.",
 "kinds": "More kinds! Visitors love to see lots of different creatures.",
 "rare": "A Rare (blue) creature or better would make visitors gasp!",
 "legend": "A Legendary (gold) creature would be the star of the show!",
 "full": "Every tank is full. Swap a common creature for a rarer one, or buy Bigger Tanks at the Aquarium Desk.",
 "decor": "Sea Decorations (Aquarium Desk, Upgrades) would make visitors like it even more.",
 "full_floors": "Every tank is full. Build a new floor with more tanks (Aquarium Desk, Upgrades), or swap a common creature for a rarer one.",
 "floors": "A Play Floor upstairs or a Deep Sea Room under the water (Aquarium Desk, Upgrades): more tanks, more visitors, more money!",
 "stairs": "The stairs to the {tank} are broken - visitors can't get there! Mend the aquarium at the Aquarium Desk.",
 "floor_empty": "Put something in the tanks on the {tank} - visitors go there and pay more for it!",
 "top": "Visitors love it! Rarer and rarer creatures make it better still."
};
export const PLAN = {"box": [-22, -10, 13, 23], "door": [-10, 15], "inside": [-11, 15], "deck": [-8, 15], "desk": [-11, 1, 14], "sign": [-9, 3, 15], "mid": [-16, 18], "tanks": [{"key": "big", "name": "Big Blue Tank", "water": [-21, -20, 14, 22], "spots": [[-18, 16, "-x"], [-18, 18, "-x"], [-18, 20, "-x"]], "floor": "ground", "y": 1}, {"key": "coral", "name": "Coral Tank", "water": [-17, -13, 14, 14], "spots": [[-17, 16, "-z"], [-15, 16, "-z"], [-13, 16, "-z"]], "floor": "ground", "y": 1}, {"key": "window", "name": "Window Tank", "water": [-16, -14, 18, 18], "spots": [[-16, 16, "+z"], [-14, 16, "+z"], [-16, 20, "-z"], [-14, 20, "-z"]], "floor": "ground", "y": 1}, {"key": "rainbow", "name": "Rainbow Tank", "floor": "floor2", "y": 7, "water": [-21, -20, 20, 22], "spots": [[-18, 20, "-x"], [-18, 21, "-x"], [-18, 22, "-x"]]}, {"key": "sky", "name": "Sky Tank", "floor": "floor3", "y": 13, "water": [-21, -20, 14, 18], "spots": [[-18, 15, "-x"], [-18, 17, "-x"]]}, {"key": "reef", "name": "Sunny Reef Tank", "floor": "floor3", "y": 13, "water": [-17, -13, 22, 22], "spots": [[-17, 20, "+z"], [-15, 20, "+z"], [-13, 20, "+z"]]}, {"key": "abyss", "name": "Abyss Tank", "floor": "basement", "y": -5, "water": [-18, -13, 14, 14], "spots": [[-17, 16, "-z"], [-14, 16, "-z"]]}, {"key": "glow", "name": "Glow Tank", "floor": "basement", "y": -5, "water": [-17, -14, 19, 19], "spots": [[-16, 17, "+z"], [-14, 17, "+z"], [-16, 21, "-z"], [-14, 21, "-z"]]}], "slide": {"foot": [-11, 20], "up": 3.0, "top": [-10.5, 3.0, 21.5], "start": [-12.0, 3.0, 22.0], "bend": [-15.0, 1.5, 22.0], "end": [-16.0, 1.0, 22.0], "land": [-16.5, 1.0, 22.0], "out": [-17, 21], "solid": [[-12, 2, 21], [-11, 2, 22], [-13, 2, 21], [-14, 1, 22], [-15, 1, 21]], "room": [[-11, 3, 21], [-11, 4, 21], [-12, 3, 22], [-12, 4, 22]], "ladder": [[-11, 1, 20], [-11, 2, 20]]}, "gift": {"block": [-12, 1, 20], "stand": [-12, 19, "+z"]}, "floors": {"basement": {"name": "Deep Sea Room", "y": -5}, "ground": {"name": "Ground Floor", "y": 1}, "floor2": {"name": "Play Floor", "y": 7}, "floor3": {"name": "Sky Gallery", "y": 13}}, "floor_order": ["basement", "ground", "floor2", "floor3"], "stairs": {"door": [-10, 18], "inside": [-11, 18], "up_at": [-8, 18], "down_at": [-9, 18], "up": [[-7.5, 1, 18.5], [-7.5, 2, 19.5], [-7.5, 3, 20.5], [-7.5, 4, 21.5], [-7.5, 4, 22.5], [-8.5, 4, 22.5], [-8.5, 5, 21.5], [-8.5, 6, 20.5], [-8.5, 7, 19.5], [-8.5, 7, 18.5]], "parts": {"basement": "aq_stairs_down", "ground": "aq_stairs_up1", "floor2": "aq_stairs_up2"}, "leads_to": {"basement": "basement", "ground": "floor2", "floor2": "floor3"}, "blocks": [[-8, 1, 19], [-8, 2, 20], [-8, 3, 21], [-9, 4, 21], [-9, 5, 20], [-9, 6, 19]]}, "sea_windows": [[-21, 15, "-x"], [-21, 18, "-x"], [-21, 21, "-x"], [-16, 22, "+z"], [-12, 22, "+z"]], "window_strip": [-25, -23, 13, 23, -5, -1], "floor_parts": ["aq_stairs_0", "aq_stairs_down", "aq_basement", "aq_stairs_up1", "aq_floor2", "aq_stairs_up2", "aq_floor3"], "sign_old": [[-9, 4, 17], [-9, 4, 19], [-9, 4, 21]], "sign_new": [[-9, 4, 14], [-9, 4, 15], [-9, 4, 16]]};
export const FISH = {"cod": {"kind": 0, "style": 0, "size": 0.7529, "len": 0.8, "wide": 0.282, "tall": 0.282, "speed": 0.35}, "salmon": {"kind": 1, "style": 0, "size": 0.608, "len": 0.95, "wide": 0.114, "tall": 0.266, "speed": 0.35}, "sardine": {"kind": 2, "style": 0, "size": 0.8667, "len": 0.65, "wide": 0.217, "tall": 0.26, "speed": 0.35}, "anchovy": {"kind": 3, "style": 0, "size": 0.9905, "len": 0.65, "wide": 0.248, "tall": 0.263, "speed": 0.35}, "mackerel": {"kind": 4, "style": 0, "size": 0.8533, "len": 0.8, "wide": 0.245, "tall": 0.308, "speed": 0.35}, "tropical_fish": {"kind": 5, "style": 0, "size": 1.04, "len": 0.65, "wide": 0.304, "tall": 0.455, "speed": 0.35}, "pufferfish": {"kind": 6, "style": 0, "size": 2.1333, "len": 0.8, "wide": 0.667, "tall": 0.4, "speed": 0.35}, "arctic_char": {"kind": 7, "style": 0, "size": 0.9212, "len": 0.95, "wide": 0.403, "tall": 0.416, "speed": 0.35}, "yellowfin_tuna": {"kind": 8, "style": 0, "size": 0.6519, "len": 1.1, "wide": 0.367, "tall": 0.489, "speed": 0.35}, "bluefin_tuna": {"kind": 9, "style": 0, "size": 0.5029, "len": 1.1, "wide": 0.471, "tall": 0.534, "speed": 0.35}, "butterflyfish": {"kind": 10, "style": 0, "size": 0.9455, "len": 0.65, "wide": 0.118, "tall": 0.532, "speed": 0.35}, "bumblebee_goby": {"kind": 11, "style": 0, "size": 0.9, "len": 0.45, "wide": 0.113, "tall": 0.191, "speed": 0.35}, "angelfish": {"kind": 12, "style": 0, "size": 0.8649, "len": 0.8, "wide": 0.27, "tall": 1.124, "speed": 0.35}, "squid": {"kind": 13, "style": 0, "size": 0.7273, "len": 0.545, "wide": 0.545, "tall": 1.5, "speed": 0.35}, "eel": {"kind": 14, "style": 0, "size": 0.4872, "len": 0.95, "wide": 0.067, "tall": 0.106, "speed": 0.35}, "octopus": {"kind": 15, "style": 0, "size": 0.6471, "len": 1.1, "wide": 0.453, "tall": 0.518, "speed": 0.35}, "stingray": {"kind": 16, "style": 0, "size": 0.451, "len": 0.95, "wide": 0.761, "tall": 0.087, "speed": 0.35}, "swordfish": {"kind": 17, "style": 0, "size": 0.4, "len": 1.1, "wide": 0.3, "tall": 0.401, "speed": 0.35}, "reef_shark": {"kind": 18, "style": 0, "size": 0.4513, "len": 1.1, "wide": 0.508, "tall": 0.423, "speed": 0.35}, "mako_shark": {"kind": 19, "style": 0, "size": 0.3826, "len": 1.1, "wide": 0.43, "tall": 0.359, "speed": 0.35}, "anglerfish": {"kind": 20, "style": 0, "size": 1.1463, "len": 0.95, "wide": 0.548, "tall": 0.609, "speed": 0.35}, "hammerhead": {"kind": 21, "style": 0, "size": 0.4078, "len": 1.3, "wide": 0.612, "tall": 0.528, "speed": 0.35}, "great_white": {"kind": 22, "style": 0, "size": 0.3355, "len": 1.3, "wide": 0.692, "tall": 0.545, "speed": 0.35}, "whale_shark": {"kind": 23, "style": 0, "size": 0.293, "len": 1.3, "wide": 0.806, "tall": 0.494, "speed": 0.35}, "giant_squid": {"kind": 24, "style": 0, "size": 0.32, "len": 1.3, "wide": 0.3, "tall": 0.16, "speed": 0.35}, "golden_marlin": {"kind": 25, "style": 0, "size": 0.4522, "len": 1.3, "wide": 0.339, "tall": 0.492, "speed": 0.35}, "herring": {"kind": 26, "style": 0, "size": 0.9846, "len": 0.8, "wide": 0.258, "tall": 0.314, "speed": 0.35}, "barracuda": {"kind": 27, "style": 0, "size": 0.5736, "len": 0.95, "wide": 0.251, "tall": 0.22, "speed": 0.35}, "flounder": {"kind": 28, "style": 1, "size": 0.6184, "len": 0.8, "wide": 0.502, "tall": 0.104, "speed": 0.12}, "red_snapper": {"kind": 29, "style": 0, "size": 0.9212, "len": 0.95, "wide": 0.415, "tall": 0.544, "speed": 0.35}, "clownfish": {"kind": 30, "style": 0, "size": 1.1556, "len": 0.65, "wide": 0.303, "tall": 0.361, "speed": 0.35}, "blue_tang": {"kind": 31, "style": 0, "size": 0.8205, "len": 0.8, "wide": 0.287, "tall": 0.482, "speed": 0.35}, "lionfish": {"kind": 32, "style": 0, "size": 0.7529, "len": 0.734, "wide": 0.8, "tall": 0.725, "speed": 0.35}, "moray_eel": {"kind": 33, "style": 0, "size": 0.4632, "len": 1.1, "wide": 0.093, "tall": 0.151, "speed": 0.35}, "cuttlefish": {"kind": 34, "style": 0, "size": 0.8366, "len": 0.8, "wide": 0.424, "tall": 0.165, "speed": 0.35}, "whitetip_reef_shark": {"kind": 35, "style": 0, "size": 0.4889, "len": 1.1, "wide": 0.458, "tall": 0.397, "speed": 0.35}, "goliath_grouper": {"kind": 36, "style": 0, "size": 0.4571, "len": 1.1, "wide": 0.629, "tall": 0.529, "speed": 0.35}, "mahi_mahi": {"kind": 37, "style": 0, "size": 0.6609, "len": 0.95, "wide": 0.314, "tall": 0.479, "speed": 0.35}, "ocean_sunfish": {"kind": 38, "style": 0, "size": 0.5714, "len": 0.796, "wide": 0.393, "tall": 1.5, "speed": 0.35}, "manta_ray": {"kind": 39, "style": 0, "size": 0.4522, "len": 0.989, "wide": 1.3, "tall": 0.153, "speed": 0.35}, "sailfish": {"kind": 40, "style": 0, "size": 0.419, "len": 1.1, "wide": 0.288, "tall": 0.551, "speed": 0.35}, "coelacanth": {"kind": 41, "style": 0, "size": 0.493, "len": 1.1, "wide": 0.431, "tall": 0.468, "speed": 0.35}, "shrimp": {"kind": 42, "style": 0, "size": 0.6307, "len": 0.65, "wide": 0.111, "tall": 0.121, "speed": 0.35}, "starfish": {"kind": 43, "style": 2, "size": 1.2654, "len": 0.336, "wide": 0.8, "tall": 0.141, "speed": 0.08}, "hermit_crab": {"kind": 44, "style": 1, "size": 0.665, "len": 0.65, "wide": 0.254, "tall": 0.308, "speed": 0.12}, "jellyfish": {"kind": 45, "style": 3, "size": 1.4545, "len": 0.8, "wide": 0.8, "tall": 1.227, "speed": 0.25}, "sardine_school": {"kind": 46, "style": 0, "size": 0.9366, "len": 1.3, "wide": 0.922, "tall": 0.476, "speed": 0.35}, "seahorse": {"kind": 47, "style": 0, "size": 1.4857, "len": 0.65, "wide": 0.223, "tall": 1.124, "speed": 0.35}, "sand_dollar": {"kind": 48, "style": 2, "size": 1.04, "len": 0.65, "wide": 0.65, "tall": 0.065, "speed": 0.0}, "glow_jellyfish": {"kind": 49, "style": 3, "size": 1.4545, "len": 0.8, "wide": 0.8, "tall": 1.227, "speed": 0.25}, "sea_bunny": {"kind": 50, "style": 1, "size": 0.8471, "len": 0.45, "wide": 0.212, "tall": 0.307, "speed": 0.12}, "fish_eggs": {"kind": 51, "style": 2, "size": 1.0435, "len": 0.45, "wide": 0.424, "tall": 0.391, "speed": 0.0}, "baby_fish": {"kind": 52, "style": 0, "size": 0.7347, "len": 0.45, "wide": 0.285, "tall": 0.23, "speed": 0.35}, "clam": {"kind": 53, "style": 2, "size": 1.284, "len": 0.65, "wide": 0.52, "tall": 0.404, "speed": 0.0}, "oyster": {"kind": 54, "style": 2, "size": 1.1005, "len": 0.65, "wide": 0.508, "tall": 0.229, "speed": 0.0}, "scallop": {"kind": 55, "style": 2, "size": 1.1556, "len": 0.65, "wide": 0.585, "tall": 0.209, "speed": 0.0}, "sea_urchin": {"kind": 56, "style": 2, "size": 1.6049, "len": 0.65, "wide": 0.65, "tall": 0.858, "speed": 0.0}, "horseshoe_crab": {"kind": 57, "style": 1, "size": 0.6753, "len": 0.8, "wide": 0.359, "tall": 0.118, "speed": 0.12}, "lions_mane": {"kind": 58, "style": 3, "size": 1.0959, "len": 1.014, "wide": 1.014, "tall": 1.5, "speed": 0.25}, "pearl_clam": {"kind": 59, "style": 2, "size": 1.5802, "len": 0.8, "wide": 0.64, "tall": 0.507, "speed": 0.0}, "crab": {"kind": 60, "style": 2, "size": 0.8144, "len": 0.65, "wide": 0.596, "tall": 0.298, "speed": 0.08}, "lobster": {"kind": 61, "style": 1, "size": 0.5378, "len": 0.8, "wide": 0.286, "tall": 0.097, "speed": 0.12}, "pistol_shrimp": {"kind": 62, "style": 0, "size": 0.5017, "len": 0.45, "wide": 0.122, "tall": 0.083, "speed": 0.35}, "snow_crab": {"kind": 63, "style": 2, "size": 0.724, "len": 0.8, "wide": 0.601, "tall": 0.366, "speed": 0.08}, "king_crab": {"kind": 64, "style": 2, "size": 0.8059, "len": 1.1, "wide": 0.826, "tall": 0.503, "speed": 0.08}, "golden_lobster": {"kind": 65, "style": 1, "size": 0.6387, "len": 0.95, "wide": 0.339, "tall": 0.115, "speed": 0.12}, "blue_crab": {"kind": 66, "style": 2, "size": 0.6784, "len": 0.65, "wide": 0.5, "tall": 0.248, "speed": 0.08}, "nautilus": {"kind": 67, "style": 0, "size": 0.6667, "len": 0.65, "wide": 0.25, "tall": 0.417, "speed": 0.35}, "baby_kraken": {"kind": 68, "style": 0, "size": 1.206, "len": 0.837, "wide": 0.844, "tall": 1.5, "speed": 0.35}, "sea_serpent": {"kind": 69, "style": 0, "size": 0.2251, "len": 1.3, "wide": 0.127, "tall": 0.201, "speed": 0.35}, "glowing_mermaids_purse": {"kind": 70, "style": 2, "size": 0.8189, "len": 0.409, "wide": 0.65, "tall": 0.154, "speed": 0.0}, "spider_crab": {"kind": 71, "style": 2, "size": 0.7983, "len": 0.95, "wide": 0.674, "tall": 0.535, "speed": 0.08}, "japanese_spider_crab": {"kind": 72, "style": 2, "size": 0.435, "len": 1.1, "wide": 0.78, "tall": 0.619, "speed": 0.08}, "comet_fish": {"kind": 73, "style": 0, "size": 0.5447, "len": 0.8, "wide": 0.18, "tall": 0.214, "speed": 0.35}, "nebula_ray": {"kind": 74, "style": 0, "size": 0.4522, "len": 0.989, "wide": 1.3, "tall": 0.153, "speed": 0.35}, "starlight_jellyfish": {"kind": 75, "style": 3, "size": 1.4545, "len": 0.8, "wide": 0.8, "tall": 1.227, "speed": 0.25}, "barreleye": {"kind": 76, "style": 0, "size": 0.7647, "len": 0.65, "wide": 0.43, "tall": 0.435, "speed": 0.35}, "ghost_octopus": {"kind": 77, "style": 0, "size": 0.9104, "len": 0.65, "wide": 0.268, "tall": 0.306, "speed": 0.35}, "sea_pig": {"kind": 78, "style": 1, "size": 0.9603, "len": 0.65, "wide": 0.285, "tall": 0.49, "speed": 0.12}, "moonfish": {"kind": 79, "style": 0, "size": 0.8571, "len": 1.061, "wide": 0.83, "tall": 1.5, "speed": 0.35}, "sunrise_flyingfish": {"kind": 80, "style": 0, "size": 0.4741, "len": 0.533, "wide": 0.8, "tall": 0.171, "speed": 0.35}, "constellation_starfish": {"kind": 81, "style": 2, "size": 1.2654, "len": 0.336, "wide": 0.8, "tall": 0.141, "speed": 0.08}, "leviathan": {"kind": 82, "style": 0, "size": 0.1682, "len": 1.3, "wide": 0.499, "tall": 0.343, "speed": 0.35}, "neptunes_crab": {"kind": 83, "style": 2, "size": 0.6769, "len": 1.1, "wide": 0.826, "tall": 0.635, "speed": 0.08}, "golden_sea_dragon": {"kind": 84, "style": 0, "size": 1.1063, "len": 0.8, "wide": 0.216, "tall": 1.276, "speed": 0.35}, "sea_bass": {"kind": 85, "style": 0, "size": 0.7758, "len": 0.8, "wide": 0.339, "tall": 0.397, "speed": 0.35}, "mussel": {"kind": 86, "style": 2, "size": 1.284, "len": 0.65, "wide": 0.52, "tall": 0.404, "speed": 0.0}, "krill": {"kind": 87, "style": 0, "size": 0.5822, "len": 0.45, "wide": 0.076, "tall": 0.083, "speed": 0.35}, "parrotfish": {"kind": 88, "style": 0, "size": 0.7917, "len": 0.95, "wide": 0.366, "tall": 0.456, "speed": 0.35}, "triggerfish": {"kind": 89, "style": 0, "size": 0.8205, "len": 0.8, "wide": 0.287, "tall": 0.482, "speed": 0.35}, "garden_eel": {"kind": 90, "style": 0, "size": 0.5565, "len": 0.8, "wide": 0.049, "tall": 0.091, "speed": 0.35}, "flying_fish": {"kind": 91, "style": 0, "size": 0.4741, "len": 0.533, "wide": 0.8, "tall": 0.171, "speed": 0.35}, "boxfish": {"kind": 92, "style": 0, "size": 1.1429, "len": 0.8, "wide": 0.586, "tall": 0.514, "speed": 0.35}, "blue_spotted_ray": {"kind": 93, "style": 0, "size": 0.451, "len": 0.95, "wide": 0.761, "tall": 0.087, "speed": 0.35}, "mantis_shrimp": {"kind": 94, "style": 0, "size": 0.5175, "len": 0.8, "wide": 0.136, "tall": 0.148, "speed": 0.35}, "tiger_shark": {"kind": 95, "style": 0, "size": 0.3782, "len": 1.3, "wide": 0.638, "tall": 0.52, "speed": 0.35}, "blue_lobster": {"kind": 96, "style": 1, "size": 0.5378, "len": 0.8, "wide": 0.286, "tall": 0.097, "speed": 0.12}, "blue_ringed_octopus": {"kind": 97, "style": 0, "size": 0.8497, "len": 0.65, "wide": 0.268, "tall": 0.306, "speed": 0.35}, "sawfish": {"kind": 98, "style": 0, "size": 0.3586, "len": 1.3, "wide": 0.471, "tall": 0.291, "speed": 0.35}, "firefly_squid": {"kind": 99, "style": 0, "size": 0.5035, "len": 0.45, "wide": 0.104, "tall": 0.055, "speed": 0.35}, "oarfish": {"kind": 100, "style": 0, "size": 0.3133, "len": 1.3, "wide": 0.068, "tall": 0.233, "speed": 0.35}, "megamouth_shark": {"kind": 101, "style": 0, "size": 0.5327, "len": 1.3, "wide": 0.806, "tall": 0.494, "speed": 0.35}, "blobfish": {"kind": 102, "style": 0, "size": 0.7191, "len": 0.8, "wide": 0.503, "tall": 0.283, "speed": 0.35}, "dumbo_octopus": {"kind": 103, "style": 0, "size": 0.9412, "len": 0.8, "wide": 0.729, "tall": 0.382, "speed": 0.35}, "immortal_jellyfish": {"kind": 104, "style": 3, "size": 1.4876, "len": 0.45, "wide": 0.45, "tall": 0.69, "speed": 0.25}, "hippocampus": {"kind": 105, "style": 0, "size": 0.6501, "len": 0.94, "wide": 0.254, "tall": 1.5, "speed": 0.35}, "wishing_flounder": {"kind": 106, "style": 1, "size": 0.6184, "len": 0.8, "wide": 0.502, "tall": 0.104, "speed": 0.12}, "ammonite": {"kind": 107, "style": 0, "size": 0.9026, "len": 1.1, "wide": 0.423, "tall": 0.705, "speed": 0.35}, "galaxy_shark": {"kind": 108, "style": 0, "size": 0.4185, "len": 1.3, "wide": 0.806, "tall": 0.494, "speed": 0.35}, "aurora_eel": {"kind": 109, "style": 0, "size": 0.4164, "len": 0.95, "wide": 0.068, "tall": 0.107, "speed": 0.35}, "black_hole_angler": {"kind": 110, "style": 0, "size": 0.8188, "len": 0.95, "wide": 0.548, "tall": 0.609, "speed": 0.35}, "vampire_squid": {"kind": 111, "style": 0, "size": 1.6327, "len": 0.793, "wide": 0.8, "tall": 1.421, "speed": 0.35}, "yeti_crab": {"kind": 112, "style": 2, "size": 0.5556, "len": 0.65, "wide": 0.488, "tall": 0.297, "speed": 0.08}, "goblin_shark": {"kind": 113, "style": 0, "size": 0.3352, "len": 1.1, "wide": 0.314, "tall": 0.272, "speed": 0.35}, "sunburst_jellyfish": {"kind": 114, "style": 3, "size": 1.2121, "len": 0.8, "wide": 0.8, "tall": 1.227, "speed": 0.25}, "eclipse_ray": {"kind": 115, "style": 0, "size": 0.4522, "len": 0.989, "wide": 1.3, "tall": 0.153, "speed": 0.35}, "moonlight_nautilus": {"kind": 116, "style": 0, "size": 0.6667, "len": 0.65, "wide": 0.25, "tall": 0.417, "speed": 0.35}, "megalodon": {"kind": 117, "style": 0, "size": 0.2097, "len": 1.3, "wide": 0.692, "tall": 0.545, "speed": 0.35}, "sea_queens_pearl": {"kind": 118, "style": 2, "size": 0.7819, "len": 0.95, "wide": 0.76, "tall": 0.602, "speed": 0.0}, "poseidons_marlin": {"kind": 119, "style": 0, "size": 0.4473, "len": 1.3, "wide": 0.335, "tall": 0.486, "speed": 0.35}};
export const POSES = {"stand": 0, "walk": 1, "look": 2, "point": 3, "climb": 4, "slide": 5, "happy": 6};
export const KIDS = [8, 10];
export const GROWN_UPS = [0, 1, 2, 3, 4, 5, 6, 7, 9, 11];
export const VISITOR = "ocean:visitor";
export const TANK_FISH = "ocean:tank_fish";
export const DESK = "ocean:aquarium_desk";
export const UPGRADE = "aquarium";
export const AQ_UPGRADES = [
 {
  "key": "tanks",
  "name": "Bigger Tanks",
  "icon": "textures/items/bucket_water",
  "prices": [
   600,
   1200,
   2500
  ],
  "says": [
   "Every tank holds more: the Big Blue Tank 2 more, the Coral Tank and the Window Tank 1 more each.",
   "Even more room: 2 / 1 / 1 more again.",
   "The biggest tanks there are: 2 / 1 / 1 more again."
  ]
 },
 {
  "key": "decor",
  "name": "Sea Decorations",
  "icon": "textures/items/kelp",
  "prices": [
   800
  ],
  "part": "aq_decor",
  "says": [
   "Kelp, sea grass, more coral and lights in every tank. Visitors love it: the aquarium gets more stars!"
  ]
 },
 {
  "key": "gift",
  "name": "Gift Shop",
  "icon": "textures/ocean/items/clownfish",
  "prices": [
   1000,
   2000
  ],
  "part": "aq_gift",
  "says": [
   "A little Gift Shop by the slide. On the way out, visitors stop and buy a toy fish: they pay more!",
   "Bigger toys, and they pay even more at the Gift Shop."
  ]
 },
 {
  "key": "sign",
  "name": "Big Signs",
  "icon": "textures/items/sign",
  "prices": [
   700
  ],
  "part": "aq_sign",
  "says": [
   "Big signs on the aquarium's wall by the deck: everybody hears about it, so visitors come more often and more of them at once."
  ]
 },
 {
  "key": "floor2",
  "name": "Play Floor",
  "icon": "textures/items/fireworks",
  "prices": [
   1800
  ],
  "floor": "floor2",
  "says": [
   "A second floor upstairs, up real stairs: the Rainbow Tank and lots of room for kids to play. More tanks, and visitors pay more!"
  ]
 },
 {
  "key": "floor3",
  "name": "Sky Gallery",
  "icon": "textures/items/feather",
  "prices": [
   3000
  ],
  "floor": "floor3",
  "needs": "floor2",
  "says": [
   "A third floor on top, with glass walls and a glass roof full of sunshine: the Sky Tank and the Sunny Reef Tank."
  ]
 },
 {
  "key": "basement",
  "name": "Deep Sea Room",
  "icon": "textures/items/nautilus",
  "prices": [
   2200
  ],
  "floor": "basement",
  "says": [
   "A dark, glowing room UNDER the water, down the stairs: the Abyss Tank, the Glow Tank, and glass walls to look out at the real sea!"
  ]
 },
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
export const MORE_ROOM = {"big": 2, "coral": 1, "window": 1, "rainbow": 1, "sky": 2, "reef": 1, "abyss": 1, "glow": 1};
export const DECOR_POINTS = 8;
export const GIFT = [3, 6];
export const GIFT_STOP = 2.5;
export const SIGN = {"faster": 0.7, "more": 1};
export const FLOOR_BONUS = {"points": 4, "pay": 2, "views": 1, "most": 1};
export const STAIRS_SPEED = 2.0;
export const SEA_LOOK = 0.35;
