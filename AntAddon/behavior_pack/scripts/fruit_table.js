// MADE BY tools/make_ants.py from tools/ants/fruit.py - change it there, not here.
export const FRUITS = [
  {
    "key": "strawberry",
    "item": "ants:strawberry",
    "plant": "ants:strawberry_plant",
    "name": "Strawberry",
    "many": "strawberries",
    "plantName": "Strawberry Plant",
    "food": 3,
    "pick": [
      2,
      3
    ],
    "sour": false
  },
  {
    "key": "blueberries",
    "item": "ants:blueberries",
    "plant": "ants:blueberry_bush",
    "name": "Blueberries",
    "many": "blueberries",
    "plantName": "Blueberry Bush",
    "food": 2,
    "pick": [
      3,
      5
    ],
    "sour": false
  },
  {
    "key": "lemon",
    "item": "ants:lemon",
    "plant": "ants:lemon_tree",
    "name": "Lemon",
    "many": "lemons",
    "plantName": "Lemon Tree",
    "food": 4,
    "pick": [
      1,
      2
    ],
    "sour": true
  },
  {
    "key": "cranberry",
    "item": "ants:cranberry",
    "plant": "ants:cranberry_bush",
    "name": "Cranberry",
    "many": "cranberries",
    "plantName": "Cranberry Bush",
    "food": 2,
    "pick": [
      3,
      5
    ],
    "sour": false
  },
  {
    "key": "clementine",
    "item": "ants:clementine",
    "plant": "ants:clementine_tree",
    "name": "Clementine",
    "many": "clementines",
    "plantName": "Clementine Tree",
    "food": 4,
    "pick": [
      1,
      2
    ],
    "sour": false
  },
  {
    "key": "apricot",
    "item": "ants:apricot",
    "plant": "ants:apricot_tree",
    "name": "Apricot",
    "many": "apricots",
    "plantName": "Apricot Tree",
    "food": 3,
    "pick": [
      2,
      3
    ],
    "sour": false
  },
  {
    "key": "guava",
    "item": "ants:guava",
    "plant": "ants:guava_tree",
    "name": "Guava",
    "many": "guavas",
    "plantName": "Guava Tree",
    "food": 4,
    "pick": [
      1,
      2
    ],
    "sour": false
  },
  {
    "key": "mango",
    "item": "ants:mango",
    "plant": "ants:mango_tree",
    "name": "Mango",
    "many": "mangoes",
    "plantName": "Mango Tree",
    "food": 5,
    "pick": [
      1,
      2
    ],
    "sour": false
  },
  {
    "key": "banana",
    "item": "ants:banana",
    "plant": "ants:banana_plant",
    "name": "Banana",
    "many": "bananas",
    "plantName": "Banana Plant",
    "food": 4,
    "pick": [
      2,
      3
    ],
    "sour": false
  },
  {
    "key": "honeydew",
    "item": "ants:honeydew",
    "plant": "ants:honeydew_vine",
    "name": "Honeydew",
    "many": "honeydews",
    "plantName": "Honeydew Vine",
    "food": 6,
    "pick": [
      1,
      1
    ],
    "sour": false
  },
  {
    "key": "watermelon",
    "item": "ants:watermelon",
    "plant": "ants:watermelon_vine",
    "name": "Watermelon",
    "many": "watermelons",
    "plantName": "Watermelon Vine",
    "food": 7,
    "pick": [
      1,
      1
    ],
    "sour": false
  }
];
export const SOIL = ["minecraft:grass_block", "minecraft:dirt", "minecraft:podzol", "minecraft:farmland", "minecraft:moss_block", "minecraft:dirt_with_roots", "minecraft:mud"];
export const GROW_CHECK = 15.0; // seconds between a plant's growth checks (fruit_gen.py)
