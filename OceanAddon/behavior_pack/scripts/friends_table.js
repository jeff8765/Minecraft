// MADE BY tools/make_ocean.py from tools/ocean/friends_gen.py - change it there, not here.
export const FRIENDS = [
 {
  "key": "seal",
  "id": "ocean:seal",
  "name": "Seal",
  "kind": "beach",
  "food": [
   "minecraft:cod",
   "minecraft:cooked_cod",
   "minecraft:cooked_salmon",
   "minecraft:salmon",
   "minecraft:tropical_fish",
   "ocean:anchovy",
   "ocean:angelfish",
   "ocean:arctic_char",
   "ocean:barracuda",
   "ocean:blue_crab",
   "ocean:bluefin_tuna",
   "ocean:clam",
   "ocean:crab",
   "ocean:cuttlefish",
   "ocean:eel",
   "ocean:fish_eggs",
   "ocean:flounder",
   "ocean:goliath_grouper",
   "ocean:herring",
   "ocean:king_crab",
   "ocean:lobster",
   "ocean:mackerel",
   "ocean:mahi_mahi",
   "ocean:octopus",
   "ocean:oyster",
   "ocean:red_snapper",
   "ocean:sardine",
   "ocean:scallop",
   "ocean:shrimp",
   "ocean:snow_crab",
   "ocean:squid",
   "ocean:swordfish",
   "ocean:yellowfin_tuna"
  ],
  "eats": "fish",
  "favourite": [
   "minecraft:cod",
   "ocean:mackerel",
   "ocean:arctic_char"
  ],
  "call": [
   "mob.wolf.whine",
   0.6
  ],
  "fact": "Seals wiggle along on their tummies on land, but in the water they are fast swimmers - and some can hold their breath for over an hour!",
  "lives": "cool"
 },
 {
  "key": "sea_lion",
  "id": "ocean:sea_lion",
  "name": "Sea Lion",
  "kind": "beach",
  "food": [
   "minecraft:cod",
   "minecraft:cooked_cod",
   "minecraft:cooked_salmon",
   "minecraft:salmon",
   "minecraft:tropical_fish",
   "ocean:anchovy",
   "ocean:angelfish",
   "ocean:arctic_char",
   "ocean:barracuda",
   "ocean:blue_crab",
   "ocean:bluefin_tuna",
   "ocean:clam",
   "ocean:crab",
   "ocean:cuttlefish",
   "ocean:eel",
   "ocean:fish_eggs",
   "ocean:flounder",
   "ocean:goliath_grouper",
   "ocean:herring",
   "ocean:king_crab",
   "ocean:lobster",
   "ocean:mackerel",
   "ocean:mahi_mahi",
   "ocean:octopus",
   "ocean:oyster",
   "ocean:red_snapper",
   "ocean:sardine",
   "ocean:scallop",
   "ocean:shrimp",
   "ocean:snow_crab",
   "ocean:squid",
   "ocean:swordfish",
   "ocean:yellowfin_tuna"
  ],
  "eats": "fish",
  "favourite": [
   "ocean:sardine",
   "ocean:anchovy",
   "ocean:squid"
  ],
  "call": [
   "mob.wolf.bark",
   0.55
  ],
  "fact": "Sea lions can walk on land by turning their back flippers forward - and they bark like dogs!",
  "lives": "mild"
 },
 {
  "key": "dugong",
  "id": "ocean:dugong",
  "name": "Dugong",
  "kind": "water",
  "food": [
   "minecraft:seagrass",
   "minecraft:kelp",
   "minecraft:dried_kelp"
  ],
  "eats": "seagrass",
  "favourite": [
   "minecraft:seagrass"
  ],
  "call": [
   "mob.turtle.ambient",
   0.6
  ],
  "fact": "The dugong is a gentle sea cow that grazes on seagrass all day. Its closest cousin on land is the elephant!",
  "lives": "warm_shallow"
 },
 {
  "key": "seagull",
  "id": "ocean:seagull",
  "name": "Seagull",
  "kind": "bird",
  "food": [
   "minecraft:cod",
   "minecraft:cooked_cod",
   "minecraft:cooked_salmon",
   "minecraft:salmon",
   "minecraft:tropical_fish",
   "ocean:anchovy",
   "ocean:angelfish",
   "ocean:arctic_char",
   "ocean:barracuda",
   "ocean:blue_crab",
   "ocean:bluefin_tuna",
   "ocean:clam",
   "ocean:crab",
   "ocean:cuttlefish",
   "ocean:eel",
   "ocean:fish_eggs",
   "ocean:flounder",
   "ocean:goliath_grouper",
   "ocean:herring",
   "ocean:king_crab",
   "ocean:lobster",
   "ocean:mackerel",
   "ocean:mahi_mahi",
   "ocean:octopus",
   "ocean:oyster",
   "ocean:red_snapper",
   "ocean:sardine",
   "ocean:scallop",
   "ocean:shrimp",
   "ocean:snow_crab",
   "ocean:squid",
   "ocean:swordfish",
   "ocean:yellowfin_tuna"
  ],
  "eats": "fish",
  "favourite": [
   "ocean:sardine",
   "ocean:anchovy"
  ],
  "call": [
   "mob.parrot.idle",
   1.5
  ],
  "fact": "Gulls are clever: some drop shellfish onto rocks to crack them open. They can even drink salty sea water!",
  "lives": "coast"
 }
];
export const FRIEND_BY_ID = Object.fromEntries(FRIENDS.map((f) => [f.id, f]));
export const FRIEND_BONUS = 15;
export const SHACK_GULLS = {"most": 2, "range": 32, "every": 30};
