// MADE BY tools/make_ocean.py from tools/ocean/farm_gen.py - change it there, not here.
export const CROPS = [
 {
  "key": "seaweed",
  "name": "Seaweed",
  "item": "ocean:seaweed",
  "cutting": "ocean:seaweed_cutting",
  "cuttingName": "Seaweed Cutting",
  "block": "ocean:crop_seaweed",
  "where": [],
  "likes": null,
  "grow": 5,
  "crop": [
   2,
   4
  ],
  "price": 1,
  "stand": 1,
  "fact": "Seaweed has no roots: it holds on to rocks with a 'holdfast', like a little hand. Some kinds have air bubbles that make them float up towards the sunlight."
 },
 {
  "key": "sea_lettuce",
  "name": "Sea Lettuce",
  "item": "ocean:sea_lettuce",
  "cutting": "ocean:sea_lettuce_cutting",
  "cuttingName": "Sea Lettuce Cutting",
  "block": "ocean:crop_sea_lettuce",
  "where": [],
  "likes": null,
  "grow": 6,
  "crop": [
   2,
   3
  ],
  "price": 2,
  "stand": 1,
  "fact": "Sea lettuce is so thin you can see the light through it - each leaf is only two cells thick!"
 },
 {
  "key": "sea_grapes",
  "name": "Sea Grapes",
  "item": "ocean:sea_grapes",
  "cutting": "ocean:sea_grapes_cutting",
  "cuttingName": "Sea Grapes Cutting",
  "block": "ocean:crop_sea_grapes",
  "where": [],
  "likes": "warm",
  "grow": 8,
  "crop": [
   2,
   3
  ],
  "price": 3,
  "stand": 1,
  "fact": "Sea grapes are a seaweed covered in tiny green bubbles that pop in your mouth. People call them 'green caviar'."
 },
 {
  "key": "nori",
  "name": "Nori",
  "item": "ocean:nori",
  "cutting": "ocean:nori_cutting",
  "cuttingName": "Nori Cutting",
  "block": "ocean:crop_nori",
  "where": [],
  "likes": "cold",
  "grow": 8,
  "crop": [
   1,
   3
  ],
  "price": 3,
  "stand": 1,
  "fact": "Nori grows as a thin red-purple seaweed. It is dried into the dark green sheets that are wrapped round sushi."
 },
 {
  "key": "giant_kelp",
  "name": "Giant Kelp",
  "item": "ocean:giant_kelp",
  "cutting": "ocean:giant_kelp_cutting",
  "cuttingName": "Giant Kelp Cutting",
  "block": "ocean:crop_giant_kelp",
  "where": [
   "tall"
  ],
  "likes": "cold",
  "grow": 12,
  "crop": [
   3,
   5
  ],
  "price": 2,
  "stand": 1,
  "fact": "Giant kelp can grow half a metre in a single day - it is one of the fastest-growing living things on Earth!"
 },
 {
  "key": "wakame",
  "name": "Wakame",
  "item": "ocean:wakame",
  "cutting": "ocean:wakame_cutting",
  "cuttingName": "Wakame Cutting",
  "block": "ocean:crop_wakame",
  "where": [
   "cold"
  ],
  "likes": null,
  "grow": 10,
  "crop": [
   2,
   3
  ],
  "price": 4,
  "stand": 2,
  "fact": "Wakame is the soft, silky seaweed in miso soup. People in Japan and Korea have eaten it for more than a thousand years."
 },
 {
  "key": "dulse",
  "name": "Dulse",
  "item": "ocean:dulse",
  "cutting": "ocean:dulse_cutting",
  "cuttingName": "Dulse Cutting",
  "block": "ocean:crop_dulse",
  "where": [
   "deep"
  ],
  "likes": null,
  "grow": 10,
  "crop": [
   2,
   3
  ],
  "price": 4,
  "stand": 2,
  "fact": "Red seaweeds like dulse can grow deeper than green ones, because red catches the blue light that reaches deep down. Fried dulse tastes a bit like bacon!"
 },
 {
  "key": "mermaids_wineglass",
  "name": "Mermaid's Wineglass",
  "item": "ocean:mermaids_wineglass",
  "cutting": "ocean:mermaids_wineglass_cutting",
  "cuttingName": "Mermaid's Wineglass Cutting",
  "block": "ocean:crop_mermaids_wineglass",
  "where": [
   "warm"
  ],
  "likes": null,
  "grow": 12,
  "crop": [
   1,
   2
  ],
  "price": 6,
  "stand": 2,
  "fact": "Each mermaid's wineglass is just ONE giant cell, shaped like a tiny umbrella - one of the biggest single cells in the world."
 },
 {
  "key": "sea_beans",
  "name": "Sea Beans",
  "item": "ocean:sea_beans",
  "cutting": "ocean:sea_beans_cutting",
  "cuttingName": "Sea Bean Sprout",
  "block": "ocean:crop_sea_beans",
  "where": [
   "shore"
  ],
  "likes": null,
  "grow": 9,
  "crop": [
   2,
   4
  ],
  "price": 3,
  "stand": 2,
  "fact": "Sea beans (samphire) grow on salty beaches and marshes. They taste salty, and people call them 'sea asparagus'."
 }
];
export const KELP = {"key": "kelp", "name": "Kelp", "item": "minecraft:kelp", "price": 1, "per": 4, "fact": "Sea otters wrap themselves in kelp when they sleep, so they don't drift away!", "where": ["wild"], "vanilla": true};
export const GARDEN = [{"plants": 0, "speed": 1.0}, {"plants": 8, "speed": 1.0}, {"plants": 16, "speed": 1.0}, {"plants": 24, "speed": 1.25}];
export const FARM = {"cuttings": 4, "deep": 6, "tall": 4, "likes": 1.5, "new_bonus": 5, "check": [40, 60]};
export const WILD = {"chance": 0.04, "depth": [4, 22], "bumpy": 2, "shack": 40, "ripe": 0.7, "regrow": [4, 6], "remember": 100, "seas": {"warm": ["mermaids_wineglass", "sea_grapes", "sea_lettuce"], "cold": ["wakame", "nori", "giant_kelp"], "any": ["seaweed", "sea_lettuce", "sea_grapes", "nori", "giant_kelp", "dulse"]}};
export const STAGES = [0.0, 0.25, 0.6, 1.0];
export const STAGE_NAMES = ["a new cutting", "young", "growing", "ripe"];
export const STALK = "ocean:giant_kelp_stalk";
// everything the Fish Crate buys from the garden (the crops and the game's kelp), by item
export const CROP_BY_ITEM = Object.fromEntries([...CROPS, KELP].map((c) => [c.item, c]));
export const CROP_BY_KEY = Object.fromEntries([...CROPS, KELP].map((c) => [c.key, c]));
export const CROP_BY_BLOCK = Object.fromEntries(CROPS.map((c) => [c.block, c]));
export const CROP_BY_CUTTING = Object.fromEntries(CROPS.map((c) => [c.cutting, c]));
