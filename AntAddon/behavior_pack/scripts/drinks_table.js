// MADE BY tools/make_ants.py from tools/ants/drinks.py - change it there, not here.
export const DRINKS = [
  {
    "key": "cola",
    "item": "ants:cola",
    "name": "Cola",
    "food": 3,
    "weight": 3,
    "effect": "jump_boost",
    "level": 3,
    "seconds": 8,
    "say": "FIZZ! The bubbles make you jump super high!",
    "about": "fizzy: jump super high",
    "icon": "textures/ants/items/drink_cola",
    "madeFrom": []
  },
  {
    "key": "orange_juice",
    "item": "ants:orange_juice",
    "name": "Orange Juice",
    "food": 4,
    "weight": 3,
    "effect": "regeneration",
    "level": 2,
    "seconds": 5,
    "say": "Fresh! You feel much better.",
    "about": "heals you a little",
    "icon": "textures/ants/items/drink_orange_juice",
    "madeFrom": []
  },
  {
    "key": "apple_juice",
    "item": "ants:apple_juice",
    "name": "Apple Juice",
    "food": 4,
    "weight": 3,
    "effect": "haste",
    "level": 3,
    "seconds": 12,
    "say": "Apple power! You dig super fast.",
    "about": "dig faster",
    "icon": "textures/ants/items/drink_apple_juice",
    "madeFrom": []
  },
  {
    "key": "lemonade",
    "item": "ants:lemonade",
    "name": "Lemonade",
    "food": 6,
    "weight": 2,
    "effect": "speed",
    "level": 2,
    "seconds": 10,
    "say": "Sweet and SOUR! Your legs go zoom!",
    "about": "run fast",
    "icon": "textures/ants/items/drink_lemonade",
    "madeFrom": [
      "lemon",
      "sugar"
    ]
  },
  {
    "key": "berry_smoothie",
    "item": "ants:berry_smoothie",
    "name": "Berry Smoothie",
    "food": 5,
    "weight": 2,
    "effect": "absorption",
    "level": 1,
    "seconds": 30,
    "say": "Berry strong! Two extra hearts for a while.",
    "about": "two extra hearts",
    "icon": "textures/ants/items/drink_berry_smoothie",
    "madeFrom": []
  },
  {
    "key": "chocolate_milk",
    "item": "ants:chocolate_milk",
    "name": "Chocolate Milk",
    "food": 5,
    "weight": 2,
    "effect": "strength",
    "level": 1,
    "seconds": 12,
    "say": "Choco power! You bite harder.",
    "about": "bite harder",
    "icon": "textures/ants/items/drink_chocolate_milk",
    "madeFrom": []
  },
  {
    "key": "cranberry_juice",
    "item": "ants:cranberry_juice",
    "name": "Cranberry Juice",
    "food": 4,
    "weight": 2,
    "effect": "water_breathing",
    "level": 1,
    "seconds": 30,
    "say": "Bog power! You can breathe under water for a while.",
    "about": "breathe under water",
    "icon": "textures/ants/items/drink_cranberry_juice",
    "madeFrom": [
      "cranberry",
      "cranberry"
    ]
  },
  {
    "key": "soy_milk",
    "item": "ants:soy_milk",
    "name": "Soy Milk",
    "food": 4,
    "weight": 2,
    "effect": "night_vision",
    "level": 1,
    "seconds": 30,
    "say": "Smooth and creamy! You can see in the dark tunnels.",
    "about": "see in the dark",
    "icon": "textures/ants/items/drink_soy_milk",
    "madeFrom": []
  },
  {
    "key": "almond_milk",
    "item": "ants:almond_milk",
    "name": "Almond Milk",
    "food": 4,
    "weight": 2,
    "effect": "slow_falling",
    "level": 1,
    "seconds": 15,
    "say": "Light as a feather! You float down gently.",
    "about": "float down gently",
    "icon": "textures/ants/items/drink_almond_milk",
    "madeFrom": []
  },
  {
    "key": "clementine_juice",
    "item": "ants:clementine_juice",
    "name": "Clementine Juice",
    "food": 4,
    "weight": 2,
    "effect": "health_boost",
    "level": 1,
    "seconds": 30,
    "say": "Vitamin power! You get two extra hearts for a while.",
    "about": "two more hearts to fill",
    "icon": "textures/ants/items/drink_clementine_juice",
    "madeFrom": [
      "clementine"
    ]
  },
  {
    "key": "strawberry_juice",
    "item": "ants:strawberry_juice",
    "name": "Strawberry Juice",
    "food": 6,
    "weight": 2,
    "effect": "fire_resistance",
    "level": 1,
    "seconds": 20,
    "say": "Red hot! Fire and lava can't burn you for a while.",
    "about": "fire can't burn you",
    "icon": "textures/ants/items/drink_strawberry_juice",
    "madeFrom": [
      "strawberry",
      "strawberry"
    ]
  },
  {
    "key": "strawberry_milk",
    "item": "ants:strawberry_milk",
    "name": "Strawberry Milk",
    "food": 5,
    "weight": 2,
    "effect": "resistance",
    "level": 1,
    "seconds": 20,
    "say": "Pink and creamy! Strong bones: bites hurt less.",
    "about": "bites hurt less",
    "icon": "textures/ants/items/drink_strawberry_milk",
    "madeFrom": []
  }
];
export const COOLER = "ants:drink_cooler"; // the block in the Drink Room
export const COOLER_SHOWS = 4; // most drinks the block can show (its ants:drinks state)
export const DRINK_TAG = "ants:drink"; // every drink item has this tag
export const UPGRADE_KEY = "drink_room"; // the Ant Shop upgrade that unlocks drinks (shop.py)
