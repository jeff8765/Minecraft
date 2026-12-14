// MADE BY tools/make_ocean.py from tools/ocean/boss_gen.py - change it there, not here.
export const FIGHT = {
 "harpoon": 10,
 "tired_times": 2,
 "range": 56,
 "leave_after": 25,
 "longest": 900,
 "toss_far": 26,
 "toss_health": 10,
 "toss_heals": 0.1,
 "arm_hits": 2,
 "breath": 6
};
export const BOSSES = {
 "crab": {
  "key": "crab",
  "id": "ocean:boss_crab",
  "model": "boss_crab",
  "name": "Big Pinch",
  "what": "the giant crab",
  "health": 140,
  "box": [
   3.2,
   2.2
  ],
  "prize": 300,
  "needs": null,
  "call": {
   "item": "ocean:crab_rattle",
   "name": "Crab Rattle",
   "price": 150
  },
  "trophy": {
   "item": "ocean:big_pinch_claw",
   "name": "Big Pinch's Claw"
  },
  "where": "in shallow sea water - somewhere you can nearly stand",
  "depth": [
   1,
   9
  ],
  "ahead": 9,
  "tip": "Swim up when it rears up to slam. When it is tired, hit it!",
  "acts": [
   "idle",
   "walk",
   "pinch_windup",
   "pinch",
   "slam_windup",
   "slam",
   "tired",
   "spit",
   "spin"
  ],
  "speed": 0.13,
  "fast": 0.19,
  "leash": 36,
  "rest": 1.4,
  "fast_rest": 0.8,
  "pinch": {
   "reach": 4.6,
   "windup": 0.8,
   "hit": 0.4,
   "damage": 4,
   "push": 1.0
  },
  "slam": {
   "reach": 6.0,
   "windup": 1.5,
   "hit": 0.5,
   "damage": 6,
   "push": 1.6,
   "high": 2.6,
   "tired": 4.0
  },
  "spit": {
   "from": 7.5,
   "bubbles": 3,
   "every": 0.5,
   "speed": 0.5,
   "damage": 3,
   "reach": 1.3,
   "life": 3.5
  },
  "spin": {
   "windup": 1.0,
   "time": 3.5,
   "speed": 0.4,
   "damage": 5,
   "reach": 2.7,
   "push": 1.4,
   "tired": 5.0
  }
 },
 "shark": {
  "key": "shark",
  "id": "ocean:boss_shark",
  "model": "boss_shark",
  "name": "Old Gnasher",
  "what": "the giant shark",
  "health": 220,
  "box": [
   2.6,
   2.2
  ],
  "prize": 800,
  "needs": "crab",
  "call": {
   "item": "ocean:shark_lure",
   "name": "Giant Shark Lure",
   "price": 400
  },
  "trophy": {
   "item": "ocean:gnasher_tooth",
   "name": "Old Gnasher's Tooth"
  },
  "where": "out at sea, over water at least 7 deep",
  "depth": [
   7,
   null
  ],
  "ahead": 14,
  "tip": "Swim sideways when it shakes - it charges in a straight line. After its charges it is tired!",
  "acts": [
   "swim",
   "windup",
   "charge",
   "tired",
   "swipe",
   "whirl"
  ],
  "long": 9.0,
  "circle": {
   "far": 11,
   "speed": 0.36,
   "time": [
    3.0,
    5.0
   ],
   "fast_time": [
    1.8,
    3.0
   ]
  },
  "charge": {
   "windup": 1.2,
   "speed": 0.95,
   "far": 26,
   "damage": 7,
   "reach": 2.3,
   "push": 1.5,
   "count": 3,
   "tired": 5.0
  },
  "swipe": {
   "reach": 4.2,
   "windup": 0.35,
   "time": 0.6,
   "damage": 4,
   "push": 1.4,
   "rest": 4.0
  },
  "whirl": {
   "time": 3.0,
   "far": 6,
   "speed": 0.5,
   "pull_from": 14,
   "pull": 0.35
  }
 },
 "kraken": {
  "key": "kraken",
  "id": "ocean:boss_kraken",
  "model": "boss_kraken",
  "name": "The Kraken",
  "what": "the monster of the deep",
  "health": 320,
  "box": [
   3.6,
   5.0
  ],
  "prize": 2000,
  "needs": "shark",
  "call": {
   "item": "ocean:kraken_horn",
   "name": "Kraken Horn",
   "price": 900
  },
  "trophy": {
   "item": "ocean:kraken_eye",
   "name": "Kraken's Eye Pearl"
  },
  "where": "over deep water, at least 12 deep",
  "depth": [
   12,
   null
  ],
  "ahead": 13,
  "tip": "Beat its arms first: then it is dizzy and you can hit it!",
  "acts": [
   "idle",
   "rise",
   "roar",
   "ink",
   "dizzy"
  ],
  "under": 5.0,
  "rise": 2.0,
  "roar": 1.2,
  "arms": 4,
  "more_arms": 6,
  "arm_hurts": 8,
  "dizzy": 8.0,
  "fast_dizzy": 7.0,
  "ink": {
   "time": 1.0,
   "reach": 20,
   "blind": 4.0
  }
 },
 "puffer": {
  "key": "puffer",
  "id": "ocean:boss_puffer",
  "model": "boss_puffer",
  "name": "Prickles",
  "what": "the giant pufferfish",
  "health": 380,
  "box": [
   3.0,
   3.0
  ],
  "prize": 3000,
  "needs": "kraken",
  "call": {
   "item": "ocean:bubble_whistle",
   "name": "Bubble Whistle",
   "price": 1400
  },
  "trophy": {
   "item": "ocean:prickles_spike",
   "name": "Prickles' Spike"
  },
  "where": "out at sea, over water at least 8 deep",
  "depth": [
   8,
   null
  ],
  "ahead": 12,
  "tip": "Swim up or down when it puffs up - its spikes fly out flat. When it lets its air out, hit it!",
  "acts": [
   "swim",
   "aim",
   "shoot",
   "puff",
   "burst",
   "bounce",
   "tired"
  ],
  "keep": 8.0,
  "mid": 1.5,
  "puffed_mid": 2.05,
  "mouth": [
   1.5,
   1.1
  ],
  "speed": 0.17,
  "fast": 0.23,
  "rest": 1.5,
  "fast_rest": 0.8,
  "shoot": {
   "windup": 0.9,
   "time": 0.4,
   "spikes": 5,
   "more": 7,
   "fan": 48,
   "speed": 0.55,
   "damage": 4,
   "reach": 1.0,
   "life": 3.0,
   "volleys": 1,
   "more_volleys": 2,
   "between": 0.5,
   "before_puff": 2
  },
  "puff": {
   "windup": 1.3
  },
  "burst": {
   "time": 0.5,
   "at": 0.15,
   "spikes": 14,
   "speed": 0.45,
   "damage": 5,
   "reach": 1.1,
   "life": 3.2,
   "tilt": 32,
   "second": 0.9
  },
  "bounce": {
   "time": 4.0,
   "speed": 0.26,
   "fast": 0.31,
   "damage": 6,
   "reach": 2.9,
   "push": 1.6,
   "slow": 3.0,
   "again": 1.0
  },
  "tired": 4.5,
  "fast_tired": 3.5
 },
 "ship": {
  "key": "ship",
  "id": "ocean:boss_ship",
  "model": "boss_ship",
  "name": "The Foggy Dutchman",
  "what": "the ghost ship",
  "health": 460,
  "box": [
   4.0,
   5.0
  ],
  "prize": 5000,
  "needs": "puffer",
  "call": {
   "item": "ocean:ghost_lantern",
   "name": "Ghost Lantern",
   "price": 2400
  },
  "trophy": {
   "item": "ocean:ghost_wheel",
   "name": "Ghost Captain's Wheel"
  },
  "where": "out at sea, over water at least 10 deep",
  "depth": [
   10,
   null
  ],
  "ahead": 18,
  "tip": "Keep away from the rings on the water - that is where its cannonballs land. When it sinks, watch the bubbles and get away from them: it bursts up there. Then it is stuck - hit it!",
  "acts": [
   "sail",
   "aim",
   "fire",
   "sink",
   "under",
   "rise",
   "tired"
  ],
  "draft": 1.5,
  "long": 13.0,
  "hull": {
   "r": 2.5,
   "low": -0.5,
   "high": 7.5
  },
  "muzzles": {
   "out": 2.95,
   "high": 3.0,
   "along": [
    1.5,
    -0.25,
    -2.0
   ]
  },
  "circle": {
   "far": 15,
   "speed": 0.3,
   "fast": 0.36
  },
  "broadside": {
   "every": [
    3.5,
    5.0
   ],
   "fast_every": [
    2.2,
    3.2
   ],
   "windup": 1.0,
   "time": 0.5,
   "balls": 3,
   "more": 5,
   "spread": 5.5,
   "fly": 1.5,
   "arc": 7.0,
   "damage": 6,
   "reach": 2.6,
   "push": 1.2,
   "deep": 3.5,
   "before_dive": 2
  },
  "dive": {
   "sink": 1.5,
   "follow": 1.6,
   "lock": 1.0,
   "rise": 1.2,
   "hit_at": 0.45,
   "damage": 8,
   "reach": 4.6,
   "push": 1.8,
   "deep": 7.0,
   "tired": 5.0,
   "fast_tired": 4.0,
   "twice_lock": 0.8
  },
  "wisps": {
   "count": 3,
   "every": 13.0,
   "speed": 0.13,
   "damage": 4,
   "reach": 1.2,
   "life": 10.0,
   "push": 0.8
  }
 },
 "serpent": {
  "key": "serpent",
  "id": "ocean:boss_serpent",
  "model": "boss_serpent",
  "name": "Stormcoil",
  "what": "the sea serpent",
  "health": 520,
  "box": [
   2.4,
   2.4
  ],
  "prize": 9000,
  "needs": "ship",
  "dark": true,
  "call": {
   "item": "ocean:storm_conch",
   "name": "Storm Conch",
   "price": 4000
  },
  "trophy": {
   "item": "ocean:stormcoil_scale",
   "name": "Stormcoil's Scale"
  },
  "where": "over the deep sea, at least 14 deep",
  "depth": [
   14,
   null
  ],
  "ahead": 16,
  "tip": "Aim for its head! Swim sideways when it lunges, and up or down out of its ring when it coils round you - then it ties itself in a knot.",
  "acts": [
   "swim",
   "windup",
   "lunge",
   "tired",
   "roar",
   "coil"
  ],
  "pieces": 10,
  "neck": 1.875,
  "gap": 1.5,
  "tail_gap": 1.5,
  "body_hit": 7,
  "head_hit": {
   "r": 1.5,
   "snout": 1.8
  },
  "weave": {
   "far": 12,
   "speed": 0.36,
   "fast": 0.42,
   "wave": 2.0,
   "time": [
    2.5,
    4.0
   ],
   "fast_time": [
    2.0,
    3.0
   ]
  },
  "lunge": {
   "windup": 1.1,
   "speed": 1.0,
   "far": 20,
   "damage": 7,
   "reach": 2.0,
   "push": 1.6,
   "count": 3,
   "more": 4,
   "between": [
    1.0,
    1.5
   ],
   "fast_between": [
    0.8,
    1.1
   ],
   "tired": 5.0
  },
  "coil": {
   "far": 5.0,
   "speed": 0.62,
   "time": 3.2,
   "fast_time": 2.8,
   "damage": 8,
   "reach": 5.0,
   "high": 2.0,
   "push": 0.6,
   "caught_tired": 3.0,
   "knot_tired": 6.0
  },
  "storm": {
   "time": 4.0,
   "every": 1.0,
   "delay": 1.5,
   "damage": 6,
   "reach": 2.6,
   "deep": 3.5,
   "push": 1.0
  }
 }
};
export const ORDER = ["crab", "shark", "kraken", "puffer", "ship", "serpent"];
export const ARM = {
 "id": "ocean:kraken_arm",
 "model": "kraken_arm",
 "name": "Kraken Arm",
 "box": [
  1.2,
  7.0
 ],
 "acts": [
  "sway",
  "rise",
  "windup",
  "slam",
  "recover",
  "sink"
 ],
 "under": 4.0,
 "near": [
  3.5,
  6.0
 ],
 "rise": 1.0,
 "windup": 1.0,
 "slam": 0.4,
 "hit_at": 0.2,
 "recover": 0.8,
 "sink": 1.0,
 "reach": 7.0,
 "long": 7.0,
 "wide": 1.6,
 "damage": 5,
 "push": 1.3,
 "every": [
  3.0,
  4.5
 ],
 "first": [
  1.5,
  3.0
 ],
 "bored": 9.0
};
export const PARTS = {
 "serpent_body": {
  "id": "ocean:serpent_body",
  "model": "serpent_body",
  "name": "Stormcoil",
  "box": [
   1.8,
   1.8
  ],
  "acts": [
   "swim",
   "tired"
  ]
 },
 "serpent_tail": {
  "id": "ocean:serpent_tail",
  "model": "serpent_tail",
  "name": "Stormcoil",
  "box": [
   1.6,
   1.6
  ],
  "acts": [
   "swim",
   "tired"
  ]
 },
 "shot": {
  "id": "ocean:boss_shot",
  "model": "boss_shot",
  "name": "Spike",
  "box": [
   0.2,
   0.2
  ],
  "acts": [
   "spike",
   "ball"
  ]
 },
 "wisp": {
  "id": "ocean:boss_wisp",
  "model": "boss_wisp",
  "name": "Ghost Wisp",
  "box": [
   0.9,
   0.9
  ],
  "acts": [
   "float",
   "pop"
  ]
 }
};
export const BOSS_BY_ID = Object.fromEntries(Object.values(BOSSES).map((b) => [b.id, b]));
export const BOSS_BY_CALL = Object.fromEntries(Object.values(BOSSES).map((b) => [b.call.item, b]));
