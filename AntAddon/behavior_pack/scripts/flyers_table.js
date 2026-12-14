// MADE BY tools/make_ants.py from tools/ants/flyers_gen.py - change it there, not here.
export const BEE = "ants:bee";
export const FLY = "ants:fly";
export const MOOD = {"calm": 0, "angry": 1, "resting": 2}; // the bee's minecraft:variant
export const FLOWERS = ["minecraft:dandelion", "minecraft:poppy", "minecraft:blue_orchid", "minecraft:allium", "minecraft:azure_bluet", "minecraft:red_tulip", "minecraft:orange_tulip", "minecraft:white_tulip", "minecraft:pink_tulip", "minecraft:oxeye_daisy", "minecraft:cornflower", "minecraft:lily_of_the_valley", "minecraft:sunflower", "minecraft:lilac", "minecraft:rose_bush", "minecraft:peony", "minecraft:torchflower", "minecraft:pink_petals", "minecraft:wildflowers", "minecraft:flowering_azalea", "minecraft:azalea_leaves_flowered"]; // what bees visit
export const HIVES = ["minecraft:bee_nest", "minecraft:beehive"];
export const SMELLY = {"ants:mess": "mess", "ants:rubbish_pile": "rubbish", "ants:food_pile": "pile", "ants:picnic": "picnic", "ants:picnic_plate": "picnic", "minecraft:composter": "composter", "ants:tray_hamburger": "tray", "ants:tray_hot_dog": "tray", "ants:tray_chicken_nuggets": "tray", "ants:tray_pizza_slice": "tray", "ants:tray_salad": "tray", "ants:tray_french_fries": "tray", "ants:tray_shrimp": "tray", "ants:tray_fried_shrimp": "tray", "ants:tray_shrimp_skewer": "tray", "ants:tray_popcorn_shrimp": "tray", "ants:tray_shrimp_burger": "tray", "ants:tray_shrimp_soup": "tray", "ants:tray_shrimp_fried_rice": "tray", "ants:tray_shrimp_platter": "tray"}; // block -> line of the SMELL table in flies.js
export const SMELLY_ITEMS = {"minecraft:rotten_flesh": "rotten"}; // lying on the ground
export const STING_MOVE = "animation.ants.bee.sting";
export const NIBBLE_MOVE = "animation.ants.fly.nibble";
export const BEE_REST = 6; // seconds a bee rests after a sting
export const HONEY_ITEM = "minecraft:honeycomb";
