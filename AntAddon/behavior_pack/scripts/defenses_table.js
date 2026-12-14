// MADE BY tools/make_ants.py from tools/ants/defenses.py - change it there, not here.
export const DOOR_KEY = "door"; // the two Ant Shop upgrades (their prices are in shop.py)
export const WALLS_KEY = "walls";
export const PAGE = "defenses";
export const DOORS = [
  {
    "key": "iron",
    "name": "Iron Door",
    "block": "ants:door_iron",
    "hp": 40,
    "zap": 0
  },
  {
    "key": "gold",
    "name": "Gold Door",
    "block": "ants:door_gold",
    "hp": 80,
    "zap": 0
  },
  {
    "key": "diamond",
    "name": "Diamond Door",
    "block": "ants:door_diamond",
    "hp": 140,
    "zap": 0
  },
  {
    "key": "laser",
    "name": "Laser Door",
    "block": "ants:door_laser",
    "hp": 200,
    "zap": 2
  }
];
export const WALLS = [
  {
    "key": "stone",
    "name": "Stone Walls",
    "block": "ants:wall_stone",
    "slow": 2,
    "solid": false
  },
  {
    "key": "iron",
    "name": "Iron Walls",
    "block": "ants:wall_iron",
    "slow": 3,
    "solid": false
  },
  {
    "key": "crystal",
    "name": "Crystal Walls",
    "block": "ants:wall_crystal",
    "slow": 5,
    "solid": true
  }
];
export const BITES = {
  "ants:ant": 2,
  "minecraft:spider": 2,
  "minecraft:cave_spider": 1,
  "ants:beetle": 5,
  "ants:antlion": 15,
  "ants:anteater": 15
};
export const BITE_OTHER = 2;
export const BITE_KING = 10;
// the three traps (scripts/traps.js)
export const STICKY_KEY = "sticky";
export const ACID_KEY = "acid";
export const PEBBLE_KEY = "pebbles";
export const STICKY = [
  {
    "key": "sap",
    "name": "Sticky Sap",
    "block": "ants:goo_sap",
    "slow": 2,
    "hold": 0,
    "rest": 0
  },
  {
    "key": "honey",
    "name": "Honey Glue",
    "block": "ants:goo_honey",
    "slow": 4,
    "hold": 0,
    "rest": 0
  },
  {
    "key": "silk",
    "name": "Spider Silk",
    "block": "ants:goo_silk",
    "slow": 4,
    "hold": 2,
    "rest": 6
  }
];
export const ACID = [
  {
    "key": "squirter",
    "name": "Acid Squirter",
    "block": "ants:acid_squirter",
    "turrets": 1,
    "range": 6,
    "damage": 2,
    "every": 3,
    "poison": 0,
    "splash": 0
  },
  {
    "key": "sprayer",
    "name": "Acid Sprayer",
    "block": "ants:acid_sprayer",
    "turrets": 2,
    "range": 8,
    "damage": 2,
    "every": 2.5,
    "poison": 3,
    "splash": 0
  },
  {
    "key": "cannon",
    "name": "Acid Cannon",
    "block": "ants:acid_cannon",
    "turrets": 2,
    "range": 10,
    "damage": 3,
    "every": 2,
    "poison": 3,
    "splash": 2
  }
];
export const PEBBLES = [
  {
    "key": "pebble",
    "name": "Pebble Drop",
    "block": "ants:pebble_pocket",
    "pockets": 1,
    "damage": 1,
    "stun": 1,
    "every": 4,
    "particle": "ants:pebble_pebble"
  },
  {
    "key": "rock",
    "name": "Rock Drop",
    "block": "ants:rock_pocket",
    "pockets": 2,
    "damage": 2,
    "stun": 1.5,
    "every": 3,
    "particle": "ants:pebble_rock"
  },
  {
    "key": "boulder",
    "name": "Boulder Drop",
    "block": "ants:boulder_pocket",
    "pockets": 2,
    "damage": 4,
    "stun": 2,
    "every": 3,
    "particle": "ants:pebble_boulder"
  }
];
export const ACID_PARTICLE = "ants:acid";
export const SPLASH_PARTICLE = "ants:acid_splash";
export const WIRE_KEY = "wire";
export const WIRE = [
  {
    "key": "barbed",
    "name": "Barbed Wire",
    "block": "ants:wire_barbed",
    "damage": 1,
    "every": 1,
    "slow": 1,
    "zap": 0,
    "zap_every": 0,
    "zap_throw": 0
  },
  {
    "key": "razor",
    "name": "Razor Wire",
    "block": "ants:wire_razor",
    "damage": 2,
    "every": 1,
    "slow": 2,
    "zap": 0,
    "zap_every": 0,
    "zap_throw": 0
  },
  {
    "key": "electric",
    "name": "Electric Wire",
    "block": "ants:wire_electric",
    "damage": 2,
    "every": 1,
    "slow": 2,
    "zap": 3,
    "zap_every": 3,
    "zap_throw": 3
  }
];
