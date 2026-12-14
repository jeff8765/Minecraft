// MADE BY tools/make_ants.py from tools/ants/pranks.py - change it there, not here.
export const PRANK_CURRENCY = "Prankster Points";
export const PRANK_TOOLS = [
  {
    "key": "snatcher",
    "name": "Snack Snatcher",
    "price": 0,
    "cooldown": 1,
    "points": 0,
    "reach": 4,
    "text": "Snatch a snack from BEHIND a villager.",
    "about": "A grabby hand on a stick. Creep up behind a villager, point at it and use the snatcher: you grab its snack! If the villager is looking at you, it catches you and keeps its snack. (Without the snatcher: sneak behind a villager and tap it with an empty hand.)",
    "id": "ants:prank_snatcher",
    "icon": "textures/ants/items/prank_snatcher",
    "category": "ants_prank_snatcher"
  },
  {
    "key": "cushion",
    "name": "Whoopee Cushion",
    "price": 5,
    "cooldown": 2,
    "points": 2,
    "most": 2,
    "radius": 0.9,
    "seconds": 300,
    "jump": 0.5,
    "text": "Put it down. Villagers who step on it: TOOT!",
    "about": "Use it on the ground where villagers walk. When one steps on it: TOOT! The villager jumps in surprise. It works again and again for 5 minutes (you can have 2 out at once).",
    "id": "ants:prank_cushion",
    "icon": "textures/ants/items/prank_cushion",
    "category": "ants_prank_cushion"
  },
  {
    "key": "popper",
    "name": "Confetti Popper",
    "price": 12,
    "cooldown": 4,
    "points": 1,
    "radius": 6,
    "jump": 0.45,
    "text": "BANG! Confetti! Villagers near you jump.",
    "about": "Pull the string: BANG! A shower of confetti, and every villager within 6 blocks jumps.",
    "id": "ants:prank_popper",
    "icon": "textures/ants/items/prank_popper",
    "category": "ants_prank_popper"
  },
  {
    "key": "sneeze",
    "name": "Sneezing Powder",
    "price": 20,
    "cooldown": 5,
    "points": 3,
    "reach": 5,
    "jump": 0.25,
    "text": "Puff at a villager: ACHOO! It drops a snack.",
    "about": "Point at a villager and puff. ACHOO! It sneezes so hard it drops a snack. Pick it up!",
    "id": "ants:prank_sneeze",
    "icon": "textures/ants/items/prank_sneeze",
    "category": "ants_prank_sneeze"
  },
  {
    "key": "spider",
    "name": "Fake Spider",
    "price": 30,
    "cooldown": 3,
    "points": 3,
    "most": 1,
    "radius": 3,
    "seconds": 60,
    "run": 0.9,
    "text": "Put it down. Villagers yell EEK! and run away.",
    "about": "A rubber spider. Put it on the ground: every villager that comes within 3 blocks yells EEK! and runs away. It is only rubber, so it never bites. It stays for a minute.",
    "id": "ants:prank_spider",
    "icon": "textures/ants/items/prank_spider",
    "category": "ants_prank_spider"
  },
  {
    "key": "stink",
    "name": "Stink Bomb",
    "price": 45,
    "cooldown": 8,
    "points": 2,
    "radius": 5,
    "seconds": 6,
    "run": 0.8,
    "text": "A green stink cloud. Villagers run away!",
    "about": "Throw it a few blocks in front of you: a big green cloud of stink! Villagers hold their noses and run away from it until it clears (6 seconds).",
    "id": "ants:prank_stink",
    "icon": "textures/ants/items/prank_stink",
    "category": "ants_prank_stink"
  }
];
export const PRANK_TOOL_BY_KEY = Object.fromEntries(PRANK_TOOLS.map((t) => [t.key, t]));
export const SNACKS = [
  {
    "drop": true,
    "id": "minecraft:cookie",
    "name": "cookie",
    "weight": 10
  },
  {
    "drop": true,
    "id": "minecraft:apple",
    "name": "apple",
    "weight": 10
  },
  {
    "drop": false,
    "id": "minecraft:bread",
    "name": "bread",
    "weight": 8
  },
  {
    "drop": true,
    "id": "minecraft:melon_slice",
    "name": "melon",
    "weight": 6
  },
  {
    "drop": true,
    "id": "minecraft:sweet_berries",
    "name": "berries",
    "weight": 6
  },
  {
    "drop": true,
    "id": "minecraft:baked_potato",
    "name": "potato",
    "weight": 5
  },
  {
    "drop": false,
    "id": "minecraft:carrot",
    "name": "carrot",
    "weight": 4
  },
  {
    "drop": true,
    "id": "minecraft:pumpkin_pie",
    "name": "pie",
    "weight": 2
  },
  {
    "drop": true,
    "id": "minecraft:cake",
    "name": "cake",
    "weight": 1
  },
  {
    "drop": true,
    "id": "ants:strawberry",
    "name": "strawberry",
    "weight": 3
  },
  {
    "drop": true,
    "id": "ants:toast",
    "name": "toast",
    "weight": 3
  },
  {
    "drop": true,
    "id": "ants:bacon",
    "name": "bacon",
    "weight": 2
  },
  {
    "drop": true,
    "id": "ants:sausage",
    "name": "sausage",
    "weight": 2
  }
];
export const CUSHION = "ants:whoopee_cushion";
export const SPIDER = "ants:fake_spider";
