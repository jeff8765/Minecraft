// MADE BY tools/make_ocean.py from tools/ocean/upgrades.py - change it there, not here.
export const UPGRADES = [
 {
  "key": "net",
  "name": "Fishing Net",
  "icon": "textures/ocean/items/fishing_net",
  "prices": [
   40
  ],
  "says": [
   "The Tool Stand gets a Fishing Net. Throw it into the sea to scoop up shrimp, starfish, seahorses and more!"
  ]
 },
 {
  "key": "rod",
  "name": "Better Rod",
  "icon": "textures/items/fishing_rod_uncast",
  "prices": [
   60,
   250,
   800
  ],
  "says": [
   "Rods from the Tool Stand get Lure I and Luck of the Sea I: faster bites, rarer fish.",
   "Lure II and Luck of the Sea II.",
   "Lure III and Luck of the Sea III: the best rod there is!"
  ]
 },
 {
  "key": "traps",
  "name": "Crab Traps",
  "icon": "textures/ocean/items/crab_trap",
  "prices": [
   75,
   300,
   800
  ],
  "says": [
   "The Tool Stand gives you 3 Crab Traps. Put them in the water and come back later for crabs and lobsters.",
   "6 Crab Traps, and they fill up faster.",
   "10 Crab Traps, and they fill up even faster."
  ]
 },
 {
  "key": "harpoon",
  "name": "Harpoon",
  "icon": "textures/ocean/items/harpoon",
  "prices": [
   120
  ],
  "says": [
   "The Tool Stand gets a Harpoon. Use it to shoot - even underwater! A tuna, shark or sardine school you hit is your catch."
  ]
 },
 {
  "key": "dive",
  "name": "Diving Gear",
  "icon": "textures/ocean/items/diving_helmet",
  "prices": [
   200
  ],
  "says": [
   "The Tool Stand gets Diving Gear: a Diving Helmet (breathe and see underwater), Flippers (swim fast) and a Wetsuit (safe from bumps)."
  ]
 },
 {
  "key": "crew_boat",
  "name": "Crew Boat",
  "icon": "textures/ocean/items/crew_boat",
  "prices": [
   300
  ],
  "says": [
   "A blue rowing boat for your workers, tied up by the end of the dock. Tap a worker and send them out to sea in it: out there they catch the big ones that never come near the dock!"
  ]
 },
 {
  "key": "restaurant",
  "name": "Fish Restaurant",
  "icon": "textures/ocean/items/fish_sandwich",
  "prices": [
   400
  ],
  "says": [
   "A restaurant on its own deck next to the shack! Take the cooking tools from the Kitchen Rack, flip the sign to OPEN, and cook what your customers order: mash, peel, grill and stir. They pay well!"
  ]
 },
 {
  "key": "garden",
  "name": "Sea Garden",
  "icon": "textures/ocean/items/sea_grapes",
  "prices": [
   150,
   500,
   1200
  ],
  "says": [
   "The Tool Stand gets a Seed Box: cuttings of Seaweed, Sea Lettuce, Sea Grapes, Nori and Giant Kelp. Plant them on the sea floor (up to 8 plants), watch them grow, tap them to pick them!",
   "Room for 16 sea plants, and the Seed Box gets the special ones: Wakame (cold seas), Dulse (deep water), Mermaid's Wineglass (warm seas) and Sea Beans (on the beach, by the water).",
   "Room for 24 sea plants, and they all grow faster."
  ]
 },
 {
  "key": "luck",
  "name": "Lucky Charm",
  "icon": "textures/items/rabbit_foot",
  "prices": [
   250,
   600,
   1200,
   2500,
   5000
  ],
  "says": [
   "A lucky charm hangs in the shack: rarer fish and sea creatures turn up more often for everyone - on rods, in nets and crab traps, for your workers, and swimming in the sea. The rarer the tier, the more it helps!",
   "Even luckier! Rare, Epic and Legendary creatures come more often still - and the Mythical ones and better most of all.",
   "Luckier again: the super-rare tiers (Mythical and better) now come more than twice as often as with no charm.",
   "So lucky! A Legendary comes nearly twice as often as with no charm, the super-rare tiers more than three times.",
   "The luckiest shack on the sea: a Legendary twice as often as with no charm, the super-rare tiers four times or more - and the Godly ones gain the most of all!"
  ]
 },
 {
  "key": "market",
  "name": "Market Stall",
  "icon": "textures/items/emerald",
  "prices": [
   400,
   1200
  ],
  "says": [
   "Fish and sea plants sell for 25% more at the Fish Crate.",
   "Fish and sea plants sell for 50% more."
  ]
 },
 {
  "key": "lighthouse",
  "name": "Lighthouse",
  "icon": "textures/blocks/sea_lantern",
  "prices": [
   2000
  ],
  "says": [
   "Build a tall lighthouse next to the shack! Your workers catch 50% more, and rare fish bite more at night."
  ]
 },
 {
  "key": "aquarium",
  "name": "Aquarium",
  "icon": "textures/ocean/items/clownfish",
  "prices": [
   2500
  ],
  "says": [
   "An aquarium next to the shack, with three big glass tanks and a slide for kids! Put the fish and sea creatures you catch in the tanks, and visitors come to look - the more they like it, the more they pay."
  ]
 }
];
export const HIRE = {"price": 50, "more_each": 25, "kit": 30, "most": 6};
export const MARKET = [1.0, 1.25, 1.5];
export const UPGRADE = Object.fromEntries(UPGRADES.map((u) => [u.key, u]));
