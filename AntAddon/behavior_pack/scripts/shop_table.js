// MADE BY tools/make_ants.py from tools/ants/shop.py - change it there, not here.
export const CURRENCY = "Ant Points";
export const SHARE_EARNINGS = true;
export const SPOT_RANGE = 10;
export const TOP_LEVEL = 4;
export const LOCKED_LEVEL = 4;
export const LOCKED_TEXT = "Win the Ultimate Bug Rumble to unlock";
export const TOOLS = [
  {
    "key": "mop",
    "name": "Ant Mop",
    "job": "cleaner",
    "text": "Swipe to mop up messes in the nest.",
    "tip": "mess_cleaned",
    "tip_text": "mop up {n} more messes",
    "fan": {
      "species": "carpenter",
      "stat": "max",
      "add": 1
    },
    "levels": [
      {
        "id": "ants:mop_1",
        "level": 1,
        "name": "Ant Mop",
        "icon": "textures/ants/items/mop_1",
        "price": 0,
        "radius": 1.5,
        "max": 1,
        "wash": 4,
        "text": "Mops up 1 mess per swipe."
      },
      {
        "id": "ants:mop_2",
        "level": 2,
        "name": "Amber Ant Mop",
        "icon": "textures/ants/items/mop_2",
        "price": 60,
        "radius": 2.5,
        "max": 3,
        "wash": 6,
        "text": "Mops 3 messes per swipe."
      },
      {
        "id": "ants:mop_3",
        "level": 3,
        "name": "Crystal Ant Mop",
        "icon": "textures/ants/items/mop_3",
        "price": 150,
        "radius": 4.0,
        "max": 6,
        "wash": 8,
        "text": "Mops a whole room at once!"
      },
      {
        "id": "ants:mop_4",
        "level": 4,
        "name": "Reinforced Crystal Ant Mop",
        "icon": "textures/ants/items/mop_4",
        "price": 300,
        "radius": 30,
        "max": 50,
        "wash": 10,
        "text": "Mops the whole nest in one go!"
      }
    ]
  },
  {
    "key": "basket",
    "name": "Food Basket",
    "job": "gatherer",
    "text": "Carries more food home.",
    "tip": "food_delivered",
    "tip_text": "bring the queen {n} more food",
    "levels": [
      {
        "id": "ants:basket_1",
        "level": 1,
        "name": "Food Basket",
        "icon": "textures/ants/items/basket_1",
        "price": 25,
        "cooldown": 3,
        "radius": 3,
        "bonus": 1.25,
        "text": "Scoops up food near you. A bit more food.",
        "category": "ants_tool_basket"
      },
      {
        "id": "ants:basket_2",
        "level": 2,
        "name": "Amber Food Basket",
        "icon": "textures/ants/items/basket_2",
        "price": 75,
        "cooldown": 2,
        "radius": 5,
        "bonus": 1.5,
        "text": "Scoops from 5 blocks. Food counts extra.",
        "category": "ants_tool_basket"
      },
      {
        "id": "ants:basket_3",
        "level": 3,
        "name": "Crystal Food Basket",
        "icon": "textures/ants/items/basket_3",
        "price": 180,
        "cooldown": 1,
        "radius": 8,
        "bonus": 2.0,
        "text": "Scoops from 8 blocks. Food counts double!",
        "category": "ants_tool_basket"
      },
      {
        "id": "ants:basket_4",
        "level": 4,
        "name": "Reinforced Crystal Food Basket",
        "icon": "textures/ants/items/basket_4",
        "price": 360,
        "cooldown": 0.5,
        "radius": 12,
        "bonus": 3.0,
        "text": "Scoops from 12 blocks. Food counts triple!",
        "category": "ants_tool_basket"
      }
    ]
  },
  {
    "key": "dropper",
    "name": "Honey Dropper",
    "job": "nurse",
    "text": "Looks after lots of baby ants at once.",
    "tip": "larva_tended",
    "tip_text": "feed {n} more baby ants",
    "levels": [
      {
        "id": "ants:dropper_1",
        "level": 1,
        "name": "Honey Dropper",
        "icon": "textures/ants/items/dropper_1",
        "price": 25,
        "cooldown": 8,
        "radius": 3,
        "max": 2,
        "feed_cost": 2,
        "fast": false,
        "text": "Looks after 2 babies at once.",
        "category": "ants_tool_dropper"
      },
      {
        "id": "ants:dropper_2",
        "level": 2,
        "name": "Amber Honey Dropper",
        "icon": "textures/ants/items/dropper_2",
        "price": 75,
        "cooldown": 6,
        "radius": 4,
        "max": 4,
        "feed_cost": 1,
        "fast": false,
        "text": "4 babies. Uses less food.",
        "category": "ants_tool_dropper"
      },
      {
        "id": "ants:dropper_3",
        "level": 3,
        "name": "Crystal Honey Dropper",
        "icon": "textures/ants/items/dropper_3",
        "price": 180,
        "cooldown": 4,
        "radius": 6,
        "max": 6,
        "feed_cost": 1,
        "fast": true,
        "text": "All the babies. They grow fast!",
        "category": "ants_tool_dropper"
      },
      {
        "id": "ants:dropper_4",
        "level": 4,
        "name": "Reinforced Crystal Honey Dropper",
        "icon": "textures/ants/items/dropper_4",
        "price": 360,
        "cooldown": 2,
        "radius": 10,
        "max": 8,
        "feed_cost": 0,
        "fast": true,
        "text": "Feeds every baby for free. They grow fast!",
        "category": "ants_tool_dropper"
      }
    ]
  },
  {
    "key": "stinger",
    "name": "Stinger Tip",
    "job": "guard",
    "text": "Hold it and your bite hurts more.",
    "tip": "enemy_ant",
    "tip_text": "win {n} more fights with wild ants",
    "fan": {
      "species": "bullet",
      "stat": "weak",
      "times": 2
    },
    "levels": [
      {
        "id": "ants:stinger_1",
        "level": 1,
        "name": "Stinger Tip",
        "icon": "textures/ants/items/stinger_1",
        "price": 30,
        "damage": 2,
        "weak": 0,
        "zap": 0,
        "zap_damage": 0,
        "text": "Your bite hurts more."
      },
      {
        "id": "ants:stinger_2",
        "level": 2,
        "name": "Amber Stinger Tip",
        "icon": "textures/ants/items/stinger_2",
        "price": 90,
        "damage": 4,
        "weak": 5,
        "zap": 0,
        "zap_damage": 0,
        "text": "Bites harder. Enemies hit softer."
      },
      {
        "id": "ants:stinger_3",
        "level": 3,
        "name": "Crystal Stinger Tip",
        "icon": "textures/ants/items/stinger_3",
        "price": 220,
        "damage": 6,
        "weak": 8,
        "zap": 3,
        "zap_damage": 3,
        "text": "Bites hardest. Zaps enemies near it."
      },
      {
        "id": "ants:stinger_4",
        "level": 4,
        "name": "Reinforced Crystal Stinger Tip",
        "icon": "textures/ants/items/stinger_4",
        "price": 440,
        "damage": 8,
        "weak": 12,
        "zap": 5,
        "zap_damage": 5,
        "text": "A mighty bite. A big zap all around it!"
      }
    ]
  },
  {
    "key": "scent",
    "name": "Alarm Scent",
    "job": "guard",
    "text": "Calls your ants to come and help you.",
    "tip": "enemy_monster",
    "tip_text": "beat {n} more monsters",
    "fan": {
      "species": "army",
      "stat": "range",
      "times": 2
    },
    "levels": [
      {
        "id": "ants:scent_1",
        "level": 1,
        "name": "Alarm Scent",
        "icon": "textures/ants/items/scent_1",
        "price": 40,
        "cooldown": 20,
        "range": 16,
        "seconds": 15,
        "everyone": false,
        "speed": 0,
        "strength": 0,
        "text": "Calls your guards to you.",
        "category": "ants_tool_scent"
      },
      {
        "id": "ants:scent_2",
        "level": 2,
        "name": "Amber Alarm Scent",
        "icon": "textures/ants/items/scent_2",
        "price": 100,
        "cooldown": 15,
        "range": 32,
        "seconds": 15,
        "everyone": false,
        "speed": 1,
        "strength": 0,
        "text": "Calls guards from far. They run fast.",
        "category": "ants_tool_scent"
      },
      {
        "id": "ants:scent_3",
        "level": 3,
        "name": "Crystal Alarm Scent",
        "icon": "textures/ants/items/scent_3",
        "price": 250,
        "cooldown": 10,
        "range": 48,
        "seconds": 20,
        "everyone": true,
        "speed": 2,
        "strength": 1,
        "text": "Calls EVERY ant. Fast and strong!",
        "category": "ants_tool_scent"
      },
      {
        "id": "ants:scent_4",
        "level": 4,
        "name": "Reinforced Crystal Alarm Scent",
        "icon": "textures/ants/items/scent_4",
        "price": 500,
        "cooldown": 5,
        "range": 64,
        "seconds": 30,
        "everyone": true,
        "speed": 2,
        "strength": 2,
        "text": "Calls EVERY ant from far. Super strong!",
        "category": "ants_tool_scent"
      }
    ]
  },
  {
    "key": "jaws",
    "name": "Digging Jaws",
    "job": "everyone",
    "text": "Dig tunnels much faster.",
    "tip": "food_delivered",
    "tip_text": "bring the queen {n} more food",
    "levels": [
      {
        "id": "ants:jaws_1",
        "level": 1,
        "name": "Digging Jaws",
        "icon": "textures/ants/items/jaws_1",
        "price": 30,
        "text": "Digs dirt and sand fast."
      },
      {
        "id": "ants:jaws_2",
        "level": 2,
        "name": "Amber Digging Jaws",
        "icon": "textures/ants/items/jaws_2",
        "price": 90,
        "text": "Digs faster. Bites through stone too."
      },
      {
        "id": "ants:jaws_3",
        "level": 3,
        "name": "Crystal Digging Jaws",
        "icon": "textures/ants/items/jaws_3",
        "price": 220,
        "text": "Super fast. Chomps stone like butter!"
      },
      {
        "id": "ants:jaws_4",
        "level": 4,
        "name": "Reinforced Crystal Digging Jaws",
        "icon": "textures/ants/items/jaws_4",
        "price": 440,
        "text": "Lightning fast, even through stone!"
      }
    ]
  },
  {
    "key": "leaf",
    "name": "Leaf Glider",
    "job": "exploring",
    "text": "Hold it to float down like a leaf.",
    "tip": "enemy_ant",
    "tip_text": "win {n} more fights with wild ants",
    "levels": [
      {
        "id": "ants:leaf_1",
        "level": 1,
        "name": "Leaf Glider",
        "icon": "textures/ants/items/leaf_1",
        "price": 40,
        "up": 0,
        "forward": 0,
        "text": "Hold it to float down slowly."
      },
      {
        "id": "ants:leaf_2",
        "level": 2,
        "name": "Amber Leaf Glider",
        "icon": "textures/ants/items/leaf_2",
        "price": 100,
        "cooldown": 8,
        "up": 0.9,
        "forward": 0.6,
        "text": "Float, and puff up into the air.",
        "category": "ants_tool_leaf"
      },
      {
        "id": "ants:leaf_3",
        "level": 3,
        "name": "Crystal Leaf Glider",
        "icon": "textures/ants/items/leaf_3",
        "price": 250,
        "cooldown": 4,
        "up": 1.3,
        "forward": 0.6,
        "text": "Float, and puff up really high!",
        "category": "ants_tool_leaf"
      },
      {
        "id": "ants:leaf_4",
        "level": 4,
        "name": "Reinforced Crystal Leaf Glider",
        "icon": "textures/ants/items/leaf_4",
        "price": 500,
        "cooldown": 2,
        "up": 1.6,
        "forward": 0.9,
        "text": "Float, and puff sky-high again and again!",
        "category": "ants_tool_leaf"
      }
    ]
  },
  {
    "key": "home",
    "name": "Home Trail",
    "job": "getting home",
    "text": "Zips you straight home to your queen.",
    "tip": "food_delivered",
    "tip_text": "bring the queen {n} more food",
    "levels": [
      {
        "id": "ants:home_1",
        "level": 1,
        "name": "Home Trail",
        "icon": "textures/ants/items/home_1",
        "price": 50,
        "cooldown": 120,
        "bring": 0,
        "text": "Zip home to your queen.",
        "category": "ants_tool_home"
      },
      {
        "id": "ants:home_2",
        "level": 2,
        "name": "Amber Home Trail",
        "icon": "textures/ants/items/home_2",
        "price": 120,
        "cooldown": 45,
        "bring": 6,
        "text": "Zip home. Ants following you come too.",
        "category": "ants_tool_home"
      },
      {
        "id": "ants:home_3",
        "level": 3,
        "name": "Crystal Home Trail",
        "icon": "textures/ants/items/home_3",
        "price": 300,
        "cooldown": 10,
        "bring": 12,
        "text": "Zip home any time you like.",
        "category": "ants_tool_home"
      },
      {
        "id": "ants:home_4",
        "level": 4,
        "name": "Reinforced Crystal Home Trail",
        "icon": "textures/ants/items/home_4",
        "price": 600,
        "cooldown": 2,
        "bring": 24,
        "text": "Zip home in a blink. Bring a whole army!",
        "category": "ants_tool_home"
      }
    ]
  }
];
export const TOOL_BY_KEY = Object.fromEntries(TOOLS.map((t) => [t.key, t]));
export const EARN = {
  "food_delivered": {
    "points": 2,
    "per_minute": 20,
    "first": "feed",
    "text": "Bring the queen food"
  },
  "mess_cleaned": {
    "points": 5,
    "first": "mop",
    "text": "Mop up a mess"
  },
  "larva_tended": {
    "points": 4,
    "first": "baby",
    "text": "Feed a baby or help it hatch"
  },
  "job_done": {
    "points": 10,
    "cooldown": 60,
    "text": "Finish a nest job"
  },
  "ant_hatched": {
    "points": 10,
    "text": "A new ant hatches"
  },
  "raid_won_1": {
    "points": 30,
    "text": "Beat the raiders"
  },
  "raid_won_2": {
    "points": 60,
    "toast": "Beat the raiders"
  },
  "raid_won_3": {
    "points": 100,
    "toast": "Beat the raiders"
  },
  "raid_won_4": {
    "points": 150,
    "toast": "Beat the raiders"
  },
  "raid_won_5": {
    "points": 250,
    "toast": "Beat the raiders"
  },
  "rumble_round": {
    "points": 10,
    "toast": "Bug Rumble round cleared"
  },
  "rumble_won": {
    "points": 300,
    "text": "Win the Ultimate Bug Rumble"
  },
  "rival_won_1": {
    "points": 40,
    "first": "rival",
    "text": "Raid a rival colony"
  },
  "rival_won_2": {
    "points": 70,
    "first": "rival",
    "toast": "Raided a rival colony"
  },
  "rival_won_3": {
    "points": 110,
    "first": "rival",
    "toast": "Raided a rival colony"
  },
  "mansion_won": {
    "points": 100,
    "first": "mansion",
    "text": "Beat a Rich Guy in his mansion"
  },
  "ant_rescued": {
    "points": 8,
    "first": "rescue",
    "text": "Free a caged ant in a mansion"
  },
  "santa_won": {
    "points": 80,
    "first": "santa",
    "text": "Win the battle with Santa"
  },
  "toy_given": {
    "points": 6,
    "text": "Give the baby ants a toy"
  },
  "sack_opened": {
    "points": 20,
    "text": "Open Santa's Big Gift Sack"
  },
  "enemy_ant": {
    "points": 5,
    "first": "win",
    "text": "Win a fight with a wild ant"
  },
  "enemy_monster": {
    "points": 4,
    "first": "win",
    "text": "Beat a monster"
  },
  "enemy_pest": {
    "points": 1,
    "per_minute": 10,
    "first": "win",
    "text": "Swat a fly"
  },
  "colony_win": {
    "points": 2,
    "text": "Your ants win a fight"
  },
  "colony_helps": {
    "points": 1,
    "per_minute": 3,
    "per_ants": 4,
    "toast": "Your ants are hard at work"
  }
};
export const FIRSTS = {
  "welcome": {
    "points": 10,
    "say": "Welcome, little ant!"
  },
  "climb": {
    "points": 5,
    "tip": "climb a wall"
  },
  "power": {
    "points": 5,
    "tip": "use your ant power"
  },
  "dig": {
    "points": 5,
    "tip": "dig a block"
  },
  "nest": {
    "points": 15,
    "tip": "start a colony"
  },
  "feed": {
    "points": 10,
    "tip": "give the queen some food"
  },
  "job": {
    "points": 10,
    "tip": "do a job in your nest"
  },
  "mop": {
    "points": 5,
    "tip": "mop up a mess"
  },
  "baby": {
    "points": 5,
    "tip": "feed a baby ant"
  },
  "win": {
    "points": 10,
    "tip": "win a fight"
  },
  "rival": {
    "points": 15,
    "tip": "raid a rival colony"
  },
  "shrimp": {
    "points": 10,
    "tip": "pinch a shrimp at Billy Bob's",
    "say": "You pinched a NORMAL-SIZED shrimp! To an ant it is ENORMOUS!"
  },
  "mansion": {
    "points": 25,
    "tip": "beat a Rich Guy in his mansion"
  },
  "rescue": {
    "points": 15,
    "tip": "free a caged ant in a mansion"
  },
  "santa": {
    "points": 25,
    "tip": "win the battle with Santa"
  },
  "far_50": {
    "points": 5,
    "say": "You walked 50 blocks from your queen!",
    "far": 50
  },
  "far_150": {
    "points": 10,
    "say": "You walked 150 blocks from your queen!",
    "far": 150
  },
  "far_300": {
    "points": 20,
    "say": "You walked 300 blocks from your queen! What an explorer!",
    "far": 300
  },
  "toy_soldier": {
    "points": 5,
    "say": "The baby ants got their first Toy Soldier!"
  },
  "toy_teddy": {
    "points": 5,
    "say": "The baby ants got their first Teddy Bear!"
  },
  "toy_train": {
    "points": 5,
    "say": "The baby ants got their first Toy Train!"
  },
  "toy_yoyo": {
    "points": 5,
    "say": "The baby ants got their first Yo-Yo!"
  },
  "toy_top": {
    "points": 5,
    "say": "The baby ants got their first Spinning Top!"
  },
  "toy_duck": {
    "points": 5,
    "say": "The baby ants got their first Rubber Duck!"
  },
  "be_ghost": {
    "points": 3,
    "say": "Your first time as a Ghost Ant!"
  },
  "be_bulldog": {
    "points": 3,
    "say": "Your first time as a Bulldog Ant!"
  },
  "be_green": {
    "points": 3,
    "say": "Your first time as a Green Ant!"
  },
  "be_army": {
    "points": 3,
    "say": "Your first time as an Army Ant!"
  },
  "be_weaver": {
    "points": 3,
    "say": "Your first time as a Weaver Ant!"
  },
  "be_dinosaur": {
    "points": 3,
    "say": "Your first time as a Dinosaur Ant!"
  },
  "be_trapjaw": {
    "points": 3,
    "say": "Your first time as a Trap-Jaw Ant!"
  },
  "be_bullet": {
    "points": 3,
    "say": "Your first time as a Bullet Ant!"
  },
  "be_carpenter": {
    "points": 3,
    "say": "Your first time as a Carpenter Ant!"
  },
  "be_honeypot": {
    "points": 3,
    "say": "Your first time as a Honeypot Ant!"
  },
  "spot_ghost": {
    "points": 8,
    "say": "You spotted a wild Ghost Ant!",
    "fact": "Real ghost ants have see-through legs and tummies, so they seem to vanish!"
  },
  "spot_bulldog": {
    "points": 8,
    "say": "You spotted a wild Bulldog Ant!",
    "fact": "Bulldog ants have huge eyes and can jump at things that bother them."
  },
  "spot_green": {
    "points": 8,
    "say": "You spotted a wild Green Ant!",
    "fact": "Green-head ants shine like metal: green, blue and purple all at once."
  },
  "spot_army": {
    "points": 8,
    "say": "You spotted a wild Army Ant!",
    "fact": "Army ants never build a nest. They march, and make a living tent out of their own bodies."
  },
  "spot_weaver": {
    "points": 8,
    "say": "You spotted a wild Weaver Ant!",
    "fact": "Weaver ants pull leaves together and glue them with silk to build nests in the trees."
  },
  "spot_dinosaur": {
    "points": 8,
    "say": "You spotted a wild Dinosaur Ant!",
    "fact": "Dinosaur ants are living fossils. They hunt alone on cold nights with their big eyes."
  },
  "spot_trapjaw": {
    "points": 8,
    "say": "You spotted a wild Trap-Jaw Ant!",
    "fact": "A trap-jaw ant's jaws snap shut faster than almost anything else in the animal world."
  },
  "spot_bullet": {
    "points": 8,
    "say": "You spotted a wild Bullet Ant!",
    "fact": "People say a bullet ant sting hurts more than any other insect sting on Earth."
  },
  "spot_carpenter": {
    "points": 8,
    "say": "You spotted a wild Carpenter Ant!",
    "fact": "Carpenter ants carve smooth tunnels and rooms inside old wood to live in."
  },
  "spot_honeypot": {
    "points": 8,
    "say": "You spotted a wild Honeypot Ant!",
    "fact": "Honeypot ants fill up with nectar until they are round as a grape, then feed the whole colony."
  }
};
export const UPGRADES = [
  {
    "key": "shell",
    "name": "Tough Shell",
    "kind": "self",
    "icon": "textures/ants/items/power_bullet",
    "text": "A harder shell. Things hurt you less.",
    "levels": [
      {
        "price": 150,
        "value": 1,
        "text": "Shell +1"
      },
      {
        "price": 400,
        "value": 2,
        "text": "Shell +2"
      }
    ]
  },
  {
    "key": "nest_size",
    "name": "Bigger Nest",
    "kind": "colony",
    "icon": "textures/ants/items/queen_egg",
    "text": "Room for more ants in your colony.",
    "levels": [
      {
        "price": 100,
        "value": 5,
        "text": "Room for 5 more ants"
      },
      {
        "price": 250,
        "value": 10,
        "text": "Room for 10 more ants"
      },
      {
        "price": 500,
        "value": 15,
        "text": "Room for 15 more ants"
      }
    ]
  },
  {
    "key": "jelly",
    "name": "Royal Jelly",
    "kind": "colony",
    "icon": "textures/ants/items/queen_egg",
    "text": "The queen lays eggs faster.",
    "levels": [
      {
        "price": 120,
        "value": 0.8,
        "text": "Eggs come a bit faster"
      },
      {
        "price": 300,
        "value": 0.64,
        "text": "Eggs come faster"
      },
      {
        "price": 600,
        "value": 0.51,
        "text": "Eggs come twice as fast"
      }
    ]
  },
  {
    "key": "pantry",
    "name": "Bigger Pantry",
    "kind": "colony",
    "icon": "textures/ants/items/queen_egg",
    "text": "The food store holds more food.",
    "levels": [
      {
        "price": 80,
        "value": 25,
        "text": "Holds 25 more food"
      },
      {
        "price": 200,
        "value": 50,
        "text": "Holds 50 more food"
      },
      {
        "price": 400,
        "value": 75,
        "text": "Holds 75 more food"
      }
    ]
  },
  {
    "key": "statue",
    "name": "Guard Statue",
    "kind": "colony",
    "icon": "textures/ants/items/job_guard",
    "text": "Helps your colony when raiders come.",
    "levels": [
      {
        "price": 100,
        "value": 1,
        "text": "Raiders are spotted sooner"
      },
      {
        "price": 250,
        "value": 2,
        "text": "Your ants bite harder in raids"
      },
      {
        "price": 500,
        "value": 3,
        "text": "...and are tougher too"
      }
    ]
  },
  {
    "key": "drink_room",
    "name": "Drink Room",
    "kind": "colony",
    "icon": "textures/ants/items/drink_cola",
    "text": "A new room in your nest with a Drink Cooler to keep your drinks in!",
    "levels": [
      {
        "price": 110,
        "value": 1,
        "text": "Keeps 64 drinks; villagers share theirs"
      }
    ]
  },
  {
    "key": "rest_room",
    "name": "Resting Room",
    "kind": "colony",
    "icon": "textures/ants/items/rest_room",
    "text": "A cosy new room in your nest with soft leaf beds. Rest there to fill your Zz bar, day or night!",
    "levels": [
      {
        "price": 100,
        "value": 1,
        "text": "Leaf beds to rest on, any time"
      }
    ]
  },
  {
    "key": "comfy_bed",
    "name": "Comfy Beds",
    "kind": "self",
    "icon": "textures/ants/items/comfy_bed",
    "text": "Softer beds! You rest faster, in every bed and in the Resting Room.",
    "levels": [
      {
        "price": 60,
        "value": 2,
        "text": "A soft pillow: you rest 2 times as fast"
      },
      {
        "price": 150,
        "value": 4,
        "text": "Pillow and blanket: you rest 4 times as fast"
      }
    ]
  },
  {
    "key": "door",
    "name": "Nest Door",
    "kind": "colony",
    "icon": "textures/ants/items/door_iron",
    "page": "defenses",
    "text": "Your ants put a door at the bottom of the nest tunnel. It lets you and your ants through, but raiders have to break it down before they can reach the queen!",
    "levels": [
      {
        "price": 100,
        "value": 1,
        "text": "Iron Door: raiders have to chew through it"
      },
      {
        "price": 250,
        "value": 2,
        "text": "Gold Door: twice as strong"
      },
      {
        "price": 500,
        "value": 3,
        "text": "Diamond Door: really hard to break"
      },
      {
        "price": 900,
        "value": 4,
        "text": "Laser Door: the strongest, and it ZAPS raiders who touch it!"
      }
    ]
  },
  {
    "key": "walls",
    "name": "Nest Walls",
    "kind": "colony",
    "icon": "textures/ants/items/wall_stone",
    "page": "defenses",
    "text": "Raiders who can't get down the tunnel dig through the nest's walls. Tougher walls round the queen's chamber slow them down.",
    "levels": [
      {
        "price": 80,
        "value": 1,
        "text": "Stone Walls: raiders dig in 2 times slower"
      },
      {
        "price": 200,
        "value": 2,
        "text": "Iron Walls: raiders dig in 3 times slower"
      },
      {
        "price": 450,
        "value": 3,
        "text": "Crystal Walls: nobody digs through! Raiders have to break the door"
      }
    ]
  },
  {
    "key": "sticky",
    "name": "Sticky Traps",
    "kind": "colony",
    "icon": "textures/ants/items/goo_sap",
    "page": "defenses",
    "text": "Your ants spread sticky goo on every step of the nest tunnel. You and your ants walk right through it, but raiders get stuck!",
    "levels": [
      {
        "price": 90,
        "value": 1,
        "text": "Sticky Sap: raiders walk slower in the tunnel"
      },
      {
        "price": 220,
        "value": 2,
        "text": "Honey Glue: raiders crawl in the tunnel"
      },
      {
        "price": 450,
        "value": 3,
        "text": "Spider Silk: raiders crawl, and get stuck fast for a moment"
      }
    ]
  },
  {
    "key": "acid",
    "name": "Acid Sprayers",
    "kind": "colony",
    "icon": "textures/ants/items/acid_squirter",
    "page": "defenses",
    "text": "Real wood ants spray acid at enemies! Acid tanks on the mound by your nest hole squirt at raiders and monsters that come near.",
    "levels": [
      {
        "price": 150,
        "value": 1,
        "text": "Acid Squirter: one tank, squirts raiders close by"
      },
      {
        "price": 350,
        "value": 2,
        "text": "Acid Sprayer: two tanks, further, and the acid stings"
      },
      {
        "price": 700,
        "value": 3,
        "text": "Acid Cannon: big tanks, far, and SPLASH everyone near"
      }
    ]
  },
  {
    "key": "pebbles",
    "name": "Pebble Traps",
    "kind": "colony",
    "icon": "textures/ants/items/pebble_pocket",
    "page": "defenses",
    "text": "Pockets of stones in the tunnel ceiling in front of your door. Raiders under them get bonked and are too dizzy to chew the door!",
    "levels": [
      {
        "price": 100,
        "value": 1,
        "text": "Pebble Drop: little stones, a short bonk"
      },
      {
        "price": 250,
        "value": 2,
        "text": "Rock Drop: bigger stones, more pockets"
      },
      {
        "price": 500,
        "value": 3,
        "text": "Boulder Drop: BIG bonks, long dizzy spells"
      }
    ]
  },
  {
    "key": "wire",
    "name": "Barbed Wire",
    "kind": "colony",
    "icon": "textures/ants/items/wire_barbed",
    "page": "defenses",
    "text": "A ring of wire round your nest hole. You and your ants step through it, but raiders get scratched and slowed down on their way in!",
    "levels": [
      {
        "price": 80,
        "value": 1,
        "text": "Barbed Wire: scratches and slows raiders"
      },
      {
        "price": 200,
        "value": 2,
        "text": "Razor Wire: sharper and stickier"
      },
      {
        "price": 400,
        "value": 3,
        "text": "Electric Wire: ZAPS raiders and throws them back!"
      }
    ]
  }
];
export const UPGRADE_BY_KEY = Object.fromEntries(UPGRADES.map((u) => [u.key, u]));
