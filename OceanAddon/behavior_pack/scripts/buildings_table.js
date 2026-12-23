// MADE BY tools/make_ocean.py from tools/ocean/buildings_gen.py (and building_plan.py) - change it there, not here.
export const BUILDINGS = {"cabin": {"name": "The Cabin", "icon": "textures/items/door_spruce", "needs": null, "part": "base"}, "lighthouse": {"name": "The Lighthouse", "icon": "textures/blocks/sea_lantern", "needs": "lighthouse", "part": "lighthouse"}, "restaurant": {"name": "The Fish Restaurant", "icon": "textures/ocean/items/fish_sandwich", "needs": "restaurant", "part": "restaurant"}};
export const B_UPGRADES = [
 {
  "key": "cabin_upstairs",
  "building": "cabin",
  "name": "Upstairs Bedroom",
  "icon": "textures/items/bed_red",
  "prices": [
   500
  ],
  "parts": [
   [
    "cabin_upstairs"
   ]
  ],
  "says": [
   "The cabin gets a whole second storey! Stairs inside, a bed for everyone, and a balcony looking out to sea. Sleep up there at night and everybody wakes up well rested: more luck all the next day."
  ]
 },
 {
  "key": "cabin_trophies",
  "building": "cabin",
  "name": "Trophy Wall",
  "icon": "textures/items/item_frame",
  "prices": [
   250
  ],
  "parts": [
   [
    "cabin_trophies"
   ]
  ],
  "says": [
   "Your best catches hang on the cabin wall: the rarest, the biggest, the tiniest and the newest rare one, each with a sign saying who caught it. Beat a trophy and win a prize!"
  ]
 },
 {
  "key": "cabin_stove",
  "building": "cabin",
  "name": "Cosy Stove",
  "icon": "textures/items/campfire",
  "prices": [
   150
  ],
  "parts": [
   [
    "cabin_stove",
    "@chimney"
   ]
  ],
  "says": [
   "A cosy stove with a smoking chimney. Tap it for a hot fish supper: a full tummy, and you can breathe and see underwater for 3 minutes. Great before a dive!"
  ]
 },
 {
  "key": "lh_lamp",
  "building": "lighthouse",
  "name": "Brighter Lamp",
  "icon": "textures/blocks/glowstone",
  "prices": [
   300,
   600,
   1200
  ],
  "parts": [
   [
    "lh_lamp_1"
   ],
   [
    "lh_lamp_2"
   ],
   [
    "lh_lamp_3"
   ]
  ],
  "says": [
   "More lights at the top of the Lighthouse, and at night a beam of light sweeps across the sea. Rare creatures bite even more at night!",
   "A glowing band round the lamp, a longer beam, and luckier nights.",
   "The whole top glows, the beam reaches far out to sea, and the nights are the luckiest of all!"
  ]
 },
 {
  "key": "lh_telescope",
  "building": "lighthouse",
  "name": "Telescope",
  "icon": "textures/items/spyglass",
  "prices": [
   400
  ],
  "parts": [
   [
    "lh_telescope"
   ]
  ],
  "says": [
   "A telescope at the top of the Lighthouse. Tap it to see what is biting by the dock right now, which sea creatures swim nearby, and where every super-rare creature lives!"
  ]
 },
 {
  "key": "lh_horn",
  "building": "lighthouse",
  "name": "Fog Horn",
  "icon": "textures/items/goat_horn",
  "prices": [
   300
  ],
  "parts": [
   [
    "lh_horn"
   ]
  ],
  "says": [
   "A Fog Horn by the Lighthouse door. Tap it: BWAAAMP! A shoal of sea creatures that live in your sea swims up to the end of the dock. Watch them, or catch them with the harpoon!"
  ]
 },
 {
  "key": "rs_tables",
  "building": "restaurant",
  "name": "More Tables",
  "icon": "textures/blocks/planks_spruce",
  "prices": [
   250,
   500
  ],
  "parts": [
   [
    "rs_tables_1"
   ],
   [
    "rs_tables_2"
   ]
  ],
  "says": [
   "Two more tables and four more chairs: one more customer at a time, and they come more often.",
   "Two more tables by the kitchen: one more customer again, and they come more often still."
  ]
 },
 {
  "key": "rs_music",
  "building": "restaurant",
  "name": "Music Corner",
  "icon": "textures/blocks/jukebox_top",
  "prices": [
   250
  ],
  "parts": [
   [
    "rs_music"
   ]
  ],
  "says": [
   "A jukebox in the corner plays a happy tune while the restaurant is open, and customers wait half as long again before they give up."
  ]
 },
 {
  "key": "rs_icecream",
  "building": "restaurant",
  "name": "Ice Cream Stand",
  "icon": "textures/items/cake",
  "prices": [
   350
  ],
  "parts": [
   [
    "rs_icecream"
   ]
  ],
  "says": [
   "An ice cream cart by the way out: every customer who liked their meal buys an ice cream on the way home. More Sand Dollars!"
  ]
 }
];
export const REST = {"luck": 1};
export const LAMP = {"luck": [1, 2, 3], "beam": [16, 24, 32], "turn": [5, 6, 7], "every": 3, "gap": 1.5, "start": 3, "dip": 0.06, "see": 160, "particle": "minecraft:endrod"};
export const TELE = {"rolls": 1500, "show": 6, "see": 48};
export const HORN = {"every": 90, "main": [4, 6], "extra": [2, 3], "top": 5, "most": 30};
export const STOVE = {"every": 60, "secs": 180, "near": 8};
export const TABLES = {"more": [0, 1, 2], "every": [1.0, 0.85, 0.7], "seats": [[[12, 25, "+x"], [14, 25, "-x"], [16, 25, "+x"], [18, 25, "-x"]], [[20, 18, "+z"], [20, 20, "-z"], [20, 22, "+z"], [20, 24, "-z"]]]};
export const MUSIC = {"patience": 1.5, "beat": 5, "near": 24, "sound": "note.harp", "tune": [12, 16, 19, 16, 17, 21, 19, null, 16, 19, 24, 21, 19, 17, 16, null, 14, 17, 21, 17, 16, 19, 16, 12, 14, 16, 17, 19, 16, 14, 12, null]};
export const ICE = {"share": 0.25, "least": 5, "says": ["Ice cream! Yum!", "A strawberry cone, please!", "Mmm, ice cream!", "Chocolate for me!"]};
export const TROPHY = {"prize": 15, "newest": 3, "long": 0.85, "high": 0.62, "lift": 0.14};
export const SPOT = {"upstairs": [-6, 6, 4, 7, 3, 13], "stove": [-5, 1, 12], "telescope": [-12, 14, 9], "horn": [-10, 1, 10], "cart": [12, 1, 16], "jukebox": [20, 1, 26], "lamp": [-12.5, 14.5, 8.5], "look": [0, -1, 34], "shoal": [-4, 2, 35, 41, -2], "trophies": [{"key": "rarest", "title": "Rarest Catch", "fish": [-4, 2, 4], "sign": [-4, 3, 4]}, {"key": "biggest", "title": "Biggest Catch", "fish": [-2, 2, 4], "sign": [-2, 3, 4]}, {"key": "tiniest", "title": "Tiniest Catch", "fish": [2, 2, 4], "sign": [2, 3, 4]}, {"key": "newest", "title": "Newest Rare One", "fish": [4, 2, 4], "sign": [4, 3, 4]}], "seats": [[[12, 25, "+x"], [14, 25, "-x"], [16, 25, "+x"], [18, 25, "-x"]], [[20, 18, "+z"], [20, 20, "-z"], [20, 22, "+z"], [20, 24, "-z"]]]};
export const WHERE_WORDS = {"sea": "the sea", "deep": "deep water", "night": "at night", "boat": "from a boat"};
export const HOW_WORDS = {"rod": "Fishing Rod", "net": "Fishing Net", "trap": "Crab Trap", "harpoon": "Harpoon"};
export const TROPHY_MOB = "ocean:trophy_fish";
export const TROPHY_FISH = {"cod": [0, "swim", 0.8, 0.3], "salmon": [1, "swim", 0.544, 0.102], "sardine": [2, "swim", 1.1334, 0.284], "anchovy": [3, "swim", 1.2953, 0.324], "mackerel": [4, "swim", 0.9066, 0.26], "tropical_fish": [5, "swim", 1.36, 0.398], "pufferfish": [6, "swim", 2.2666, 0.709], "arctic_char": [7, "swim", 0.8242, 0.361], "yellowfin_tuna": [8, "swim", 0.5037, 0.284], "bluefin_tuna": [9, "swim", 0.3886, 0.364], "butterflyfish": [10, "swim", 1.1019, 0.138], "bumblebee_goby": [11, "swim", 1.7, 0.213], "angelfish": [12, "swim", 0.4771, 0.149], "squid": [13, "swim", 0.3006, 0.225], "eel": [14, "swim", 0.4359, 0.06], "octopus": [15, "swim", 0.5, 0.35], "stingray": [16, "swim", 0.4035, 0.681], "swordfish": [17, "swim", 0.3091, 0.232], "reef_shark": [18, "swim", 0.3487, 0.393], "mako_shark": [19, "swim", 0.2956, 0.332], "anglerfish": [20, "swim", 1.0256, 0.49], "hammerhead": [21, "swim", 0.2666, 0.4], "great_white": [22, "swim", 0.2194, 0.452], "whale_shark": [23, "swim", 0.1916, 0.527], "giant_squid": [24, "swim", 0.2092, 0.196], "golden_marlin": [25, "swim", 0.2957, 0.222], "herring": [26, "swim", 1.0461, 0.274], "barracuda": [27, "swim", 0.5132, 0.225], "flounder": [28, "crawl", 0.657, 0.533], "red_snapper": [29, "swim", 0.8242, 0.371], "clownfish": [30, "swim", 1.5112, 0.396], "blue_tang": [31, "swim", 0.8718, 0.305], "lionfish": [32, "swim", 0.6439, 0.684], "moray_eel": [33, "swim", 0.3579, 0.072], "cuttlefish": [34, "swim", 0.8889, 0.451], "whitetip_reef_shark": [35, "swim", 0.3778, 0.354], "goliath_grouper": [36, "swim", 0.3532, 0.486], "mahi_mahi": [37, "swim", 0.5913, 0.281], "ocean_sunfish": [38, "swim", 0.2362, 0.162], "manta_ray": [39, "swim", 0.3886, 1.117], "sailfish": [40, "swim", 0.3238, 0.223], "coelacanth": [41, "swim", 0.381, 0.333], "shrimp": [42, "swim", 0.8248, 0.145], "starfish": [43, "side", 3.2012, 2.024], "hermit_crab": [44, "crawl", 0.8696, 0.332], "jellyfish": [45, "float", 0.735, 0.404], "sardine_school": [46, "swim", 0.6124, 0.603], "seahorse": [47, "swim", 0.8195, 0.123], "sand_dollar": [48, "side", 1.36, 0.85], "glow_jellyfish": [49, "float", 0.735, 0.404], "sea_bunny": [50, "crawl", 1.6001, 0.4], "fish_eggs": [51, "side", 1.6547, 0.672], "baby_fish": [52, "swim", 1.3878, 0.538], "clam": [53, "side", 1.6791, 0.68], "oyster": [54, "side", 1.4391, 0.664], "scallop": [55, "side", 1.5112, 0.765], "sea_urchin": [56, "side", 1.1597, 0.47], "horseshoe_crab": [57, "crawl", 0.7175, 0.381], "lions_mane": [58, "float", 0.453, 0.419], "pearl_clam": [59, "side", 1.679, 0.68], "crab": [60, "side", 1.065, 0.779], "lobster": [61, "crawl", 0.5714, 0.304], "pistol_shrimp": [62, "swim", 0.9477, 0.23], "snow_crab": [63, "side", 0.7692, 0.639], "king_crab": [64, "side", 0.6227, 0.638], "golden_lobster": [65, "crawl", 0.5715, 0.303], "blue_crab": [66, "side", 0.8871, 0.654], "nautilus": [67, "swim", 0.8718, 0.327], "baby_kraken": [68, "swim", 0.4985, 0.349], "sea_serpent": [69, "swim", 0.1472, 0.083], "glowing_mermaids_purse": [70, "side", 1.7019, 1.351], "spider_crab": [71, "side", 0.7143, 0.603], "japanese_spider_crab": [72, "side", 0.3361, 0.603], "comet_fish": [73, "swim", 0.5787, 0.191], "nebula_ray": [74, "swim", 0.3886, 1.117], "starlight_jellyfish": [75, "float", 0.735, 0.404], "barreleye": [76, "swim", 1.0, 0.562], "ghost_octopus": [77, "swim", 1.1905, 0.35], "sea_pig": [78, "crawl", 1.2151, 0.361], "moonfish": [79, "swim", 0.3543, 0.343], "sunrise_flyingfish": [80, "swim", 0.7561, 1.276], "constellation_starfish": [81, "side", 3.2012, 2.024], "leviathan": [82, "swim", 0.11, 0.326], "neptunes_crab": [83, "side", 0.5231, 0.638], "golden_sea_dragon": [84, "swim", 0.5375, 0.105], "sea_bass": [85, "swim", 0.8243, 0.36], "mussel": [86, "side", 1.6791, 0.68], "krill": [87, "swim", 1.0997, 0.144], "parrotfish": [88, "swim", 0.7084, 0.327], "triggerfish": [89, "swim", 0.8718, 0.305], "garden_eel": [90, "swim", 0.5913, 0.052], "flying_fish": [91, "swim", 0.7561, 1.276], "boxfish": [92, "swim", 1.2143, 0.623], "blue_spotted_ray": [93, "swim", 0.4035, 0.681], "mantis_shrimp": [94, "swim", 0.5498, 0.145], "tiger_shark": [95, "swim", 0.2473, 0.417], "blue_lobster": [96, "crawl", 0.5714, 0.304], "blue_ringed_octopus": [97, "swim", 1.1111, 0.35], "sawfish": [98, "swim", 0.2345, 0.308], "firefly_squid": [99, "swim", 0.9511, 0.196], "oarfish": [100, "swim", 0.2049, 0.044], "megamouth_shark": [101, "swim", 0.3483, 0.527], "blobfish": [102, "swim", 0.764, 0.534], "dumbo_octopus": [103, "swim", 1.0, 0.775], "immortal_jellyfish": [104, "float", 1.3367, 0.404], "hippocampus": [105, "swim", 0.2687, 0.105], "wishing_flounder": [106, "crawl", 0.657, 0.533], "ammonite": [107, "swim", 0.6975, 0.327], "galaxy_shark": [108, "swim", 0.2736, 0.527], "aurora_eel": [109, "swim", 0.3726, 0.061], "black_hole_angler": [110, "swim", 0.7326, 0.49], "vampire_squid": [111, "swim", 0.7124, 0.349], "yeti_crab": [112, "side", 0.7266, 0.638], "goblin_shark": [113, "swim", 0.259, 0.243], "sunburst_jellyfish": [114, "float", 0.6125, 0.404], "eclipse_ray": [115, "swim", 0.3886, 1.117], "moonlight_nautilus": [116, "swim", 0.8718, 0.327], "megalodon": [117, "swim", 0.1371, 0.452], "sea_queens_pearl": [118, "side", 0.6996, 0.68], "poseidons_marlin": [119, "swim", 0.2925, 0.219]};
