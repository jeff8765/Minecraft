// MADE BY tools/make_ocean.py from tools/ocean/restaurant_gen.py (and shack.py) - change it there, not here.
export const R = {"MOST": 3, "FIRST": 3, "EVERY": [20, 40], "PATIENCE": 200, "EAT": 6, "CHEER": 2.5, "WALK": 3.0, "NEAR": 40, "AWAY": 30, "STARS": [0.55, 0.8], "STAR_PAY": [0.8, 1.0, 1.25], "TIP": 0.1, "MASH_SWING": 1.6, "MASH_GREEN": 0.14, "MASH_OK": 0.32, "MASH_STEP": [0.2, 0.26, 0.34], "MASH_SCORE": [0.3, 0.65, 1.0], "PEEL_STRIPS": 3, "PEEL_ENDS": 0.26, "PEEL_DEPTH": [0.1, 0.9], "PEEL_SLIP": 0.2, "COOK": 6, "WINDOW": 5, "EARLY": 0.6, "GRILL_SCORE": {"early": 0.6, "right": 1.0, "burnt": 0.25}, "BUN_SWING": 1.8, "STIR_TURNS": 4, "STIR_FAST": 8, "STIR_SLOW": 25, "REACH": 5};
export const DISHES = [
 {
  "key": "sandwich",
  "item": "ocean:fish_sandwich",
  "name": "Fish Sandwich",
  "base": 15,
  "times": 2.0,
  "weight": 5,
  "food": 1,
  "how": "Cutting Board: mash, then peel. Fish Grill: flip, take off. Sandwich Board: add the bread."
 },
 {
  "key": "grilled",
  "item": "ocean:grilled_fish",
  "name": "Grilled Fish",
  "base": 8,
  "times": 1.5,
  "weight": 3,
  "food": 2,
  "how": "Cutting Board: peel (don't mash). Fish Grill: flip, take off."
 },
 {
  "key": "soup",
  "item": "ocean:fish_soup",
  "name": "Fish Soup",
  "base": 10,
  "times": 1.5,
  "weight": 3,
  "food": 3,
  "how": "Cutting Board: peel (don't mash). Soup Pot: stir."
 }
];
export const SAYS = {
 "order": [
  "{dish}, please!",
  "One {dish}!",
  "I'd love a {dish}!",
  "A {dish} for me, please!"
 ],
 "thanks": [
  "Yum! Thank you!",
  "Delicious!",
  "Mmm, that smells good!",
  "Just what I wanted!"
 ],
 "happy": [
  "Best {dish} ever!",
  "I'll tell all my friends!",
  "So tasty!"
 ],
 "fine": [
  "That was nice.",
  "Thanks!",
  "Not bad!"
 ],
 "poor": [
  "Hmm. A bit odd, but I was hungry.",
  "Well... thanks anyway."
 ],
 "wrong": [
  "That's not what I ordered! I asked for a {dish}.",
  "Oh - I wanted a {dish}, please."
 ],
 "gone": [
  "I can't wait any longer. Bye!",
  "Too slow... maybe next time."
 ],
 "closed": [
  "Oh, you're closing? Bye then!"
 ]
};
export const TOOLS = {"masher": "ocean:masher", "shredder": "ocean:shredder", "spatula": "ocean:spatula", "ladle": "ocean:ladle"};
export const TOOL_NAMES = {"masher": "Fish Masher", "shredder": "Fish Shredder", "spatula": "Spatula", "ladle": "Soup Ladle"};
export const FOODS = {"peeled_fish": "ocean:peeled_fish", "fish_patty": "ocean:fish_patty", "grilled_patty": "ocean:grilled_patty", "grilled_fish": "ocean:grilled_fish", "fish_sandwich": "ocean:fish_sandwich", "fish_soup": "ocean:fish_soup"};
export const FOOD_NAMES = {"peeled_fish": "Peeled {fish}", "fish_patty": "{fish} Patty", "grilled_patty": "Grilled {fish} Patty", "grilled_fish": "Grilled {fish}", "fish_sandwich": "{fish} Sandwich", "fish_soup": "{fish} Soup"};
export const STATIONS = {"rack": "ocean:kitchen_rack", "board": "ocean:cutting_board", "grill": "ocean:fish_grill", "bread": "ocean:sandwich_board", "pot": "ocean:soup_pot", "sign": "ocean:open_sign"};
export const PLAN = {"seats": [[12, 18, "+x"], [14, 18, "-x"], [16, 18, "+x"], [18, 18, "-x"], [12, 22, "+x"], [14, 22, "-x"], [16, 22, "+x"], [18, 22, "-x"]], "stations": {"kitchen_rack": [22, 1, 17], "cutting_board": [22, 1, 19], "fish_grill": [22, 1, 21], "sandwich_board": [22, 1, 23], "soup_pot": [22, 1, 25]}, "sign": [10, 1, 17], "door": [10, 1, 15], "cook": [21, 1, 21], "box": [10, 22, 15, 27]};
export const TOP = 0.8125;  // a station's work surface, blocks above the block's bottom
export const POT_TOP = 0.75;
export const TINT = {"cod": 6, "salmon": 3, "sardine": 0, "anchovy": 0, "mackerel": 5, "tropical_fish": 2, "pufferfish": 4, "arctic_char": 3, "yellowfin_tuna": 4, "bluefin_tuna": 0, "butterflyfish": 4, "bumblebee_goby": 4, "angelfish": 2, "squid": 7, "eel": 6, "octopus": 3, "stingray": 6, "swordfish": 0, "reef_shark": 1, "mako_shark": 0, "anglerfish": 0, "hammerhead": 0, "great_white": 0, "whale_shark": 0, "giant_squid": 3, "golden_marlin": 4, "herring": 0, "barracuda": 0, "flounder": 6, "red_snapper": 3, "clownfish": 2, "blue_tang": 0, "lionfish": 3, "moray_eel": 5, "cuttlefish": 6, "whitetip_reef_shark": 1, "goliath_grouper": 6, "mahi_mahi": 6, "ocean_sunfish": 0, "manta_ray": 0, "sailfish": 0, "coelacanth": 0, "shrimp": 3, "starfish": 2, "hermit_crab": 3, "jellyfish": 0, "sardine_school": 0, "seahorse": 4, "sand_dollar": 6, "glow_jellyfish": 0, "sea_bunny": 1, "fish_eggs": 2, "baby_fish": 1, "clam": 6, "oyster": 1, "scallop": 2, "sea_urchin": 7, "horseshoe_crab": 6, "lions_mane": 2, "pearl_clam": 6, "crab": 3, "lobster": 3, "pistol_shrimp": 2, "snow_crab": 6, "king_crab": 3, "golden_lobster": 4, "blue_crab": 0, "nautilus": 2, "baby_kraken": 7, "sea_serpent": 0, "glowing_mermaids_purse": 5, "spider_crab": 2, "japanese_spider_crab": 2, "comet_fish": 0, "nebula_ray": 0, "starlight_jellyfish": 0, "barreleye": 0, "ghost_octopus": 7, "sea_pig": 7, "moonfish": 7, "sunrise_flyingfish": 2, "constellation_starfish": 0, "leviathan": 1, "neptunes_crab": 7, "golden_sea_dragon": 4, "sea_bass": 0, "mussel": 0, "krill": 3, "parrotfish": 1, "triggerfish": 6, "garden_eel": 1, "flying_fish": 0, "boxfish": 4, "blue_spotted_ray": 6, "mantis_shrimp": 3, "tiger_shark": 1, "blue_lobster": 0, "blue_ringed_octopus": 0, "sawfish": 6, "firefly_squid": 7, "oarfish": 7, "megamouth_shark": 1, "blobfish": 7, "dumbo_octopus": 3, "immortal_jellyfish": 1, "hippocampus": 0, "wishing_flounder": 4, "ammonite": 7, "galaxy_shark": 0, "aurora_eel": 0, "black_hole_angler": 0, "vampire_squid": 7, "yeti_crab": 1, "goblin_shark": 7, "sunburst_jellyfish": 2, "eclipse_ray": 6, "moonlight_nautilus": 0, "megalodon": 1, "sea_queens_pearl": 7, "poseidons_marlin": 4};
export const LOOKS = 12;
export const POSES = {"stand": 0, "walk": 1, "sit": 2, "eat": 3, "happy": 4, "sad": 5};
export const FOOD_MOB = "ocean:kitchen_food";
export const CUSTOMER = "ocean:customer";
export const UPGRADE = "restaurant";
