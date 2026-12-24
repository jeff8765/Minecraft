// MADE BY tools/make_park.py from tools/park/things/shops.py - change it there, not here.
export const GO = {
 "WALK": 3.0,
 "LOOK": [
  36,
  76
 ],
 "TILL": 26,
 "SECOND": 0.45,
 "BUYS": 0.8,
 "BUYS_EXIT": 0.9,
 "TREAT_REST": 20,
 "ALL_TOYS": 1500
};
export const SUPPLY = {
 "UNITS": 8,
 "MOST": 16,
 "FRESH": 2,
 "CARRY": 6,
 "PAY": 24,
 "PAY_STAR": 6,
 "COLD_PAY": 3,
 "COLD_STAR": 2,
 "RUSH_FIRST": 45,
 "RUSH_EVERY": [
  100,
  170
 ],
 "RUSH_CRATES": [
  2,
  4
 ],
 "RUSH_TIME": 40,
 "RUSH_BLOCK": 0.55,
 "RUSH_PAY": 2.0,
 "STREAK": 0.25,
 "STREAK_MOST": 4,
 "RUSH_IGNORED": 3
};
export const SAYS = {
 "in": [
  "Ooh, a gift shop!",
  "Look at all the toys!",
  "Can we go in? Please?",
  "Just looking!"
 ],
 "exit": [
  "That was AMAZING! Ooh, a shop!",
  "Again! Again! ...ooh, toys!",
  "I want one of THOSE!",
  "My legs are wobbly. Ooh, shiny!",
  "Mum! Mum! Can I have one?"
 ],
 "look": [
  "Hmm...",
  "So soft!",
  "Ooooh!",
  "This one!",
  "Which one?",
  "It squeaks!"
 ],
 "buy": [
  "One of these, please!",
  "I'll take it!",
  "This is for my little sister.",
  "This is for my cat."
 ],
 "hat": [
  "I love my new hat!",
  "Do I look good?",
  "Best hat EVER!"
 ],
 "balloon": [
  "My balloon!",
  "Don't let go, don't let go..."
 ],
 "plush": [
  "I will call him Bob.",
  "He's so squishy!"
 ],
 "foam": [
  "Go park, go!",
  "Number one!"
 ],
 "bag": [
  "Presents for everybody!",
  "I spent ALL my money!"
 ],
 "toy": [
  "My very own {toy}!",
  "A {toy}! Just like the ride!"
 ],
 "none": [
  "Maybe next time.",
  "Too many nice things!",
  "I spent it all on ice cream."
 ],
 "fresh_food": [
  "Mmm, so FRESH!",
  "Fresh from the oven!",
  "This is the best one ever!"
 ],
 "fresh_gift": [
  "Brand new! Just came in!",
  "Ooh, the new ones!"
 ]
};
export const TOYS = [{"key": "dolphin", "id": "park:toy_dolphin", "name": "Dolphin Toy", "ride": "dolphin_lagoon"}, {"key": "whale", "id": "park:toy_whale", "name": "Whale Toy", "ride": "wave_pool"}, {"key": "crab", "id": "park:toy_crab", "name": "Crab Toy", "ride": "loop_coaster"}, {"key": "shark", "id": "park:toy_shark", "name": "Shark Toy", "ride": "tall_coaster"}, {"key": "parrot", "id": "park:toy_parrot", "name": "Parrot Toy", "ride": "pirate_ship"}, {"key": "puffer", "id": "park:toy_puffer", "name": "Pufferfish Toy", "ride": "drop_tower"}, {"key": "penguin", "id": "park:toy_penguin", "name": "Penguin Toy", "ride": "ice_world"}, {"key": "duck", "id": "park:toy_duck", "name": "Quackers Toy", "ride": "giant_slides"}, {"key": "dragon", "id": "park:toy_dragon", "name": "Lava Dragon Toy", "ride": "volcano_slide"}, {"key": "seahorse", "id": "park:toy_seahorse", "name": "Seahorse Toy", "ride": "spiral_slide"}, {"key": "octopus", "id": "park:toy_octopus", "name": "Octopus Toy", "ride": "octopus_ride"}, {"key": "rocket", "id": "park:toy_rocket", "name": "Rocket Toy", "ride": "lightspeed"}, {"key": "angler", "id": "park:toy_angler", "name": "Anglerfish Toy", "ride": "deep_sea"}, {"key": "cloud", "id": "park:toy_cloud", "name": "Happy Cloud Toy", "ride": "sky_coaster"}, {"key": "yeti", "id": "park:toy_yeti", "name": "Little Mittens Toy", "ride": "avalanche"}, {"key": "turtle", "id": "park:toy_turtle", "name": "Turtle Toy", "ride": null}, {"key": "star", "id": "park:toy_star", "name": "Starfish Toy", "ride": null}];
export const SHOP_TOYS = ["turtle", "star"];
export const EXITS = {"dolphin_lagoon": {"toy": "dolphin", "kind": 0, "name": "Dolphin Gift Shop", "a": "light_blue", "b": "white", "sign": "Dolphin\nGifts", "price": 400, "stars": 3, "ticket": 9, "zone": null, "rows": ["#...................#", "....................."], "door": 1, "sides": ["l", "r"], "says": "Everybody who gets off the Dolphin Lagoon walks out through this shop."}, "wave_pool": {"toy": "whale", "kind": 1, "name": "Whale Gift Shop", "a": "blue", "b": "white", "sign": "Whale\nGifts", "price": 400, "stars": 3, "ticket": 9, "zone": null, "rows": ["#............"], "door": 0, "sides": ["r"], "says": "Everybody who gets off the Wave Pool walks out through this shop."}, "loop_coaster": {"toy": "crab", "kind": 2, "name": "Loopy Gift Shop", "a": "red", "b": "yellow", "sign": "Loopy\nGifts", "price": 500, "stars": 3, "ticket": 9, "zone": null, "rows": ["#..............", "..............."], "door": 1, "sides": ["r", "l"], "says": "Everybody who gets off the Loop Coaster walks out through this shop."}, "tall_coaster": {"toy": "shark", "kind": 3, "name": "Shark Gift Shop", "a": "gray", "b": "light_blue", "sign": "Shark\nGifts", "price": 800, "stars": 4, "ticket": 9, "zone": null, "rows": ["....#....#................#", "..........................."], "door": 1, "sides": ["l", "r"], "says": "Everybody who gets off the Tall Water Coaster walks out through this shop."}, "pirate_ship": {"toy": "parrot", "kind": 4, "name": "Pirate Gift Shop", "a": "red", "b": "black", "sign": "Pirate\nTreasures", "price": 900, "stars": 5, "ticket": 9, "zone": null, "rows": ["##.................#.", "....................."], "door": 1, "sides": ["l", "r"], "says": "Everybody who gets off the Swinging Pirate Ship walks out through this shop."}, "drop_tower": {"toy": "puffer", "kind": 5, "name": "Puffed-Up Gift Shop", "a": "orange", "b": "white", "sign": "Puffed-Up\nGifts", "price": 1400, "stars": 8, "ticket": 10, "zone": null, "rows": ["#...........#", "............."], "door": 1, "sides": ["l", "r"], "says": "Everybody who gets off the Splash Drop Tower walks out through this shop."}, "ice_world": {"toy": "penguin", "kind": 6, "name": "Penguin Gift Shop", "a": "light_blue", "b": "white", "sign": "Penguin\nGifts", "price": 1600, "stars": 9, "ticket": 10, "zone": null, "rows": [".......##...#..#.....", "..................#..", "....................."], "door": 2, "sides": ["l", "r"], "says": "Everybody who gets off the Penguin Ice World walks out through this shop."}, "giant_slides": {"toy": "duck", "kind": 7, "name": "Quackers' Gift Shop", "a": "yellow", "b": "orange", "sign": "Quackers'\nGifts", "price": 2400, "stars": 10, "ticket": 11, "zone": null, "rows": [".............#................."], "door": 0, "sides": ["r"], "says": "Everybody who gets off the Giant Slide Tower walks out through this shop."}, "volcano_slide": {"toy": "dragon", "kind": 8, "name": "Lava Gift Shop", "a": "red", "b": "orange", "sign": "Hot Hot\nGifts", "price": 2000, "stars": 11, "ticket": 11, "zone": null, "rows": ["#........................."], "door": 0, "sides": ["r"], "says": "Everybody who gets off the Volcano Slide walks out through this shop."}, "spiral_slide": {"toy": "seahorse", "kind": 9, "name": "Seahorse Gift Shop", "a": "pink", "b": "purple", "sign": "Seahorse\nGifts", "price": 400, "stars": 2, "ticket": 9, "zone": null, "rows": ["#........."], "door": 0, "sides": ["r"], "says": "Everybody who gets off the Spiral Slide walks out through this shop."}, "octopus_ride": {"toy": "octopus", "kind": 10, "name": "Octopus Gift Shop", "a": "purple", "b": "pink", "sign": "Eight Arms\nGifts", "price": 2800, "stars": 14, "ticket": 12, "zone": null, "rows": ["#.................."], "door": 0, "sides": ["r"], "says": "Everybody who gets off the Spinning Octopus walks out through this shop."}, "lightspeed": {"toy": "rocket", "kind": 11, "name": "Lightspeed Gift Shop", "a": "purple", "b": "cyan", "sign": "Lightspeed\nGifts", "price": 3200, "stars": 15, "ticket": 14, "zone": null, "rows": ["...................#........#.......#", "........##########..................."], "door": 1, "sides": ["r", "l"], "says": "Everybody who gets off the Lightspeed Water Coaster walks out through this shop."}, "deep_sea": {"toy": "angler", "kind": 12, "name": "Deep Sea Gift Shop", "a": "blue", "b": "lime", "sign": "Deep Sea\nGifts", "price": 3800, "stars": 17, "ticket": 16, "zone": null, "rows": ["......................#.....#........#", "...............######................."], "door": 1, "sides": ["r", "l"], "says": "Everybody who gets off the Deep Sea Coaster walks out through this shop."}, "sky_coaster": {"toy": "cloud", "kind": 13, "name": "Cloud Nine Gift Shop", "a": "light_blue", "b": "white", "sign": "Cloud Nine\nGifts", "price": 4400, "stars": 18, "ticket": 17, "zone": null, "rows": [".....#......#.................#", "..............................."], "door": 1, "sides": ["l", "r"], "says": "Everybody who gets off the Sky Coaster walks out through this shop."}, "avalanche": {"toy": "yeti", "kind": 14, "name": "Avalanche Gift Shop", "a": "white", "b": "light_blue", "sign": "Avalanche\nGifts", "price": 1200, "stars": 5, "ticket": 6, "zone": "winter", "rows": [".....#.......##.#....#.....#.....#....", "......................................"], "door": 1, "sides": ["l", "r"], "says": "Everybody who gets off the Avalanche Express walks out through this shop."}};
export const KINDS = {"flour": {"name": "Flour", "item": "park:supply_flour"}, "cheese": {"name": "Cheese", "item": "park:supply_cheese"}, "potatoes": {"name": "Potatoes", "item": "park:supply_potatoes"}, "fruit": {"name": "Fruit", "item": "park:supply_fruit"}, "toys": {"name": "Toys", "item": "park:supply_toys"}, "hats": {"name": "Hats", "item": "park:supply_hats"}};
export const IDS = {"shelf": "park:gift_shelf", "mugs": "park:mug_shelf", "hats": "park:hat_stand", "balloons": "park:balloon_bunch", "board": "park:order_board", "balloon": "park:balloon", "hat_shark": "park:hat_shark", "hat_duck": "park:hat_duck"};
export const HATS = {"none": 0, "paper": 1, "crown": 2, "snow": 3, "shark": 4, "duck": 5};
export const CARRY = {"none": 0, "bag": 1, "balloon": 2, "plush": 3, "foam": 4};
