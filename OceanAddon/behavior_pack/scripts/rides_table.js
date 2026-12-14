// MADE BY tools/make_ocean.py from tools/ocean/rides_gen.py (and rides_plan.py) - change it there, not here.
export const RIDES = [
 {
  "key": "slide",
  "name": "Smooth Slide",
  "price": 0,
  "floor": "ground",
  "points": 0,
  "tip": 0,
  "part": "ride_slide",
  "icon": "textures/items/gold_ingot",
  "says": "The kids' corner slide, now a smooth yellow chute with two lanes. Walk onto the top (or tap it) and down you go!"
 },
 {
  "key": "trampoline",
  "name": "Jelly Trampoline",
  "price": 400,
  "floor": "floor2",
  "points": 3,
  "tip": 1,
  "part": "ride_trampoline",
  "icon": "textures/items/slimeball",
  "says": "A big wobbly jellyfish pad on the Play Floor. Stand on it and BOING! - up you go, again and again. Hold sneak to stop."
 },
 {
  "key": "whale",
  "name": "Rocking Whales",
  "price": 500,
  "floor": "floor2",
  "points": 3,
  "tip": 1,
  "part": "ride_whale",
  "icon": "textures/items/bucket_water",
  "says": "Two smiley blue whales that rock to and fro when you sit on them. Tap one to climb on."
 },
 {
  "key": "carousel",
  "name": "Seahorse Carousel",
  "price": 900,
  "floor": "floor2",
  "points": 5,
  "tip": 2,
  "part": "ride_carousel",
  "icon": "textures/items/gold_nugget",
  "says": "Four seahorses going round and round under a striped roof, bobbing up and down to a music box tune. Tap a seahorse to ride it."
 },
 {
  "key": "giant",
  "name": "Giant Slide",
  "price": 1200,
  "floor": "floor2",
  "points": 6,
  "tip": 3,
  "part": "ride_giant",
  "icon": "textures/items/diamond",
  "says": "The star of the show! A rainbow slide from a door on the Play Floor, all along the outside of the aquarium, round a big U-turn and down to a deck by the water. A back door takes you inside again."
 }
];
export const NEEDS = {"floor2": "the Play Floor"};
export const R = {"SEAT_UP": 0.0, "BOUNCE": 0.55, "BOUNCE_EVERY": 6, "HOPS": 4, "HOP_HIGH": 1.4, "HOP_TIME": 0.7, "SPIN": 50.0, "SPIN_UP": 20.0, "BOB": 0.22, "ROUNDS": 2, "NOTE_EVERY": 8, "ROCK": 14.0, "ROCK_TIME": 1.6, "KID_ROCK": 6.0, "KID_RIDES": [1, 2], "STEP_TIME": {"slide": 35, "trampoline": 35, "whale": 35, "carousel": 50, "giant": 50}, "TRIES": 4, "CLIMB": 1.6, "LAND": 1.5, "WALK": 2.5, "AGAIN": 30, "SAFE_FALL": 2.0, "NEAR": 40};
export const MUSIC = [6, 6, 13, 13, 15, 15, 13, null, 11, 11, 10, 10, 8, 8, 6, null, 13, 13, 11, 11, 10, 10, 8, null, 13, 13, 11, 11, 10, 10, 8, null];
export const SOUNDS = {"wheee": ["mob.bat.takeoff", 1.3, 0.8], "land": ["random.pop", 1.3, 0.8], "boing": ["mob.slime.big", 1.2, 0.8], "music": ["note.bell", 1.0, 0.5], "coin": ["random.orb", 1.4, 0.6], "splash": ["random.splash", 1.4, 0.4]};
export const SAYS = {
 "on_slide": "\u00a7eWheee!\u00a7r \u00a77(sneak to get off)",
 "on_giant": "\u00a7eWHEEEEEE!\u00a7r \u00a77(sneak to get off)",
 "landed": [
  "\u00a7aAgain! Again!",
  "\u00a7aThat was fun!",
  "\u00a7aBest slide ever!"
 ],
 "on_carousel": "\u00a7dRound and round you go!\u00a7r \u00a77(sneak to get off)",
 "on_whale": "\u00a7bRock-a-bye whale!\u00a7r \u00a77(sneak to get off)",
 "boing": [
  "\u00a7dBOING!",
  "\u00a7dBoing!",
  "\u00a7dWheee!",
  "\u00a7dHigher!"
 ],
 "kid_slide": [
  "Wheee!",
  "Weeeee!",
  "Yaaay!"
 ],
 "kid_giant": [
  "WHEEEEEE!",
  "SO FAST!",
  "Look at me!"
 ],
 "kid_bounce": [
  "Boing!",
  "Boing boing!",
  "I can fly!"
 ],
 "kid_carousel": [
  "Round and round!",
  "I'm riding a seahorse!",
  "Wheee!"
 ],
 "kid_whale": [
  "Rock-a-bye!",
  "My whale is blue!",
  "Whoa!"
 ],
 "kid_climb": [
  "Up I go!",
  "Me first!",
  "Climb, climb, climb..."
 ],
 "kid_land": [
  "Again! Again!",
  "That was the best!",
  "Did you see me?",
  "Yay!"
 ],
 "kid_wait": [
  "My turn next!",
  "Waiting for a go...",
  "Is it my turn yet?"
 ],
 "kid_busy": [
  "Too busy - next time!",
  "Oh well, maybe later."
 ],
 "need_floor": "needs the Play Floor first (Aquarium Desk -> Aquarium Upgrades)."
};
export const HINTS = {"buy": "Kids would love a {name}! (Aquarium Desk -> Rides)", "broken": "The {name} is broken - mend the aquarium at the Aquarium Desk."};
export const SPOTS = {"slide": {"start": [-13.0, -12.0, 21.0, 23.0, 2.6, 3.5], "board": {"floor": "ground", "x": -11, "z": 20}, "after": {"floor": "ground", "x": -17, "z": 21}, "tower": [-11.5, 3.0], "lanes": [21.5, 22.5]}, "giant": {"start": [-14.0, -13.0, 24.0, 25.0, 6.6, 7.5], "board": {"floor": "floor2", "x": -13, "z": 22}, "door": [-12.5, 7, 24.5], "off": [-13.5, 1.0, 25.5], "after": {"floor": "ground", "x": -17, "z": 22}, "back_door": [-17, 1, 23], "play_door": [-13, 7, 23]}, "trampoline": {"box": [-14, -12, 14, 16], "top": 7.3125, "board": {"floor": "floor2", "x": -13, "z": 17}, "after": {"floor": "floor2", "x": -13, "z": 17}}, "carousel": {"box": [-20, -16, 14, 18], "pole": [-18, 16], "centre": [-17.5, 16.5], "radius": 1.6, "base": 7.5, "seahorses": 4, "board": {"floor": "floor2", "x": -17, "z": 19}, "after": {"floor": "floor2", "x": -17, "z": 19}}, "whale": {"whales": [[-15.5, 21.8, "-z"], [-13.5, 21.8, "-z"]], "y": 7, "board": {"floor": "floor2", "x": -15, "z": 21}, "after": {"floor": "floor2", "x": -15, "z": 20}}};
export const PIECES = {"little": [[-15, 1, 21, "slide_s6"], [-15, 1, 22, "slide_s6"], [-14, 1, 21, "slide_s4"], [-14, 1, 22, "slide_s4"], [-14, 2, 21, "slide_s5"], [-14, 2, 22, "slide_s5"], [-13, 1, 21, "slide_s1"], [-13, 1, 22, "slide_s1"], [-13, 2, 21, "slide_s2"], [-13, 2, 22, "slide_s2"], [-13, 3, 21, "slide_s3"], [-13, 3, 22, "slide_s3"]], "giant": [[-22, 3, 24, "slide_g29"], [-22, 3, 25, "slide_g30"], [-22, 3, 26, "slide_g31"], [-21, 3, 24, "slide_g26"], [-21, 3, 25, "slide_g27"], [-21, 3, 26, "slide_g28"], [-20, 2, 26, "slide_g24"], [-20, 3, 24, "slide_g22"], [-20, 3, 26, "slide_g25"], [-20, 4, 24, "slide_g23"], [-19, 1, 26, "slide_g20"], [-19, 2, 26, "slide_g21"], [-19, 3, 24, "slide_g18"], [-19, 4, 24, "slide_g19"], [-18, 1, 26, "slide_g16"], [-18, 2, 26, "slide_g17"], [-18, 4, 24, "slide_g14"], [-18, 5, 24, "slide_g15"], [-17, 1, 26, "slide_g13"], [-17, 4, 24, "slide_g10"], [-17, 5, 24, "slide_g11"], [-17, 6, 24, "slide_g12"], [-16, 1, 26, "slide_g9"], [-16, 5, 24, "slide_g7"], [-16, 6, 24, "slide_g8"], [-15, 1, 26, "slide_g6"], [-15, 6, 24, "slide_g4"], [-15, 7, 24, "slide_g5"], [-14, 1, 26, "slide_g3"], [-14, 6, 24, "slide_g1"], [-14, 7, 24, "slide_g2"]]};
export const TRACKS = {"little:21": [[-12.15, 2.986, 21.5], [-12.18, 2.98, 21.5], [-12.212, 2.972, 21.5], [-12.247, 2.963, 21.5], [-12.285, 2.951, 21.5], [-12.328, 2.936, 21.5], [-12.375, 2.917, 21.5], [-12.428, 2.893, 21.5], [-12.487, 2.864, 21.5], [-12.552, 2.827, 21.5], [-12.625, 2.783, 21.5], [-12.705, 2.729, 21.5], [-12.792, 2.666, 21.5], [-12.888, 2.591, 21.5], [-12.991, 2.505, 21.5], [-13.103, 2.407, 21.5], [-13.223, 2.297, 21.5], [-13.352, 2.174, 21.5], [-13.491, 2.04, 21.5], [-13.641, 1.895, 21.5], [-13.804, 1.741, 21.5], [-13.981, 1.581, 21.5], [-14.176, 1.42, 21.5], [-14.393, 1.268, 21.5], [-14.621, 1.148, 21.5], [-14.853, 1.076, 21.5], [-15.08, 1.062, 21.5], [-15.291, 1.062, 21.5], [-15.486, 1.062, 21.5], [-15.664, 1.062, 21.5], [-15.825, 1.062, 21.5], [-15.968, 1.062, 21.5], [-16.094, 1.062, 21.5], [-16.202, 1.062, 21.5], [-16.29, 1.062, 21.5], [-16.358, 1.062, 21.5], [-16.4, 1.062, 21.5]], "little:22": [[-12.15, 2.986, 22.5], [-12.18, 2.98, 22.5], [-12.212, 2.972, 22.5], [-12.247, 2.963, 22.5], [-12.285, 2.951, 22.5], [-12.328, 2.936, 22.5], [-12.375, 2.917, 22.5], [-12.428, 2.893, 22.5], [-12.487, 2.864, 22.5], [-12.552, 2.827, 22.5], [-12.625, 2.783, 22.5], [-12.705, 2.729, 22.5], [-12.792, 2.666, 22.5], [-12.888, 2.591, 22.5], [-12.991, 2.505, 22.5], [-13.103, 2.407, 22.5], [-13.223, 2.297, 22.5], [-13.352, 2.174, 22.5], [-13.491, 2.04, 22.5], [-13.641, 1.895, 22.5], [-13.804, 1.741, 22.5], [-13.981, 1.581, 22.5], [-14.176, 1.42, 22.5], [-14.393, 1.268, 22.5], [-14.621, 1.148, 22.5], [-14.853, 1.076, 22.5], [-15.08, 1.062, 22.5], [-15.291, 1.062, 22.5], [-15.486, 1.062, 22.5], [-15.664, 1.062, 22.5], [-15.825, 1.062, 22.5], [-15.968, 1.062, 22.5], [-16.094, 1.062, 22.5], [-16.202, 1.062, 22.5], [-16.29, 1.062, 22.5], [-16.358, 1.062, 22.5], [-16.4, 1.062, 22.5]], "giant": [[-13.3, 6.984, 24.5], [-13.33, 6.98, 24.5], [-13.359, 6.977, 24.5], [-13.389, 6.973, 24.5], [-13.419, 6.968, 24.5], [-13.45, 6.964, 24.5], [-13.482, 6.958, 24.5], [-13.516, 6.953, 24.5], [-13.55, 6.946, 24.5], [-13.587, 6.939, 24.5], [-13.625, 6.931, 24.5], [-13.666, 6.922, 24.5], [-13.71, 6.912, 24.5], [-13.756, 6.9, 24.5], [-13.806, 6.887, 24.5], [-13.859, 6.873, 24.5], [-13.917, 6.856, 24.5], [-13.978, 6.837, 24.5], [-14.044, 6.815, 24.5], [-14.115, 6.791, 24.5], [-14.191, 6.763, 24.5], [-14.272, 6.732, 24.5], [-14.359, 6.697, 24.5], [-14.452, 6.657, 24.5], [-14.552, 6.613, 24.5], [-14.658, 6.563, 24.5], [-14.771, 6.507, 24.5], [-14.891, 6.445, 24.5], [-15.018, 6.376, 24.5], [-15.153, 6.3, 24.5], [-15.296, 6.217, 24.5], [-15.446, 6.126, 24.5], [-15.605, 6.026, 24.5], [-15.772, 5.919, 24.5], [-15.948, 5.803, 24.5], [-16.132, 5.679, 24.5], [-16.326, 5.546, 24.5], [-16.528, 5.405, 24.5], [-16.741, 5.256, 24.5], [-16.964, 5.1, 24.5], [-17.198, 4.938, 24.5], [-17.443, 4.771, 24.5], [-17.7, 4.6, 24.5], [-17.969, 4.427, 24.5], [-18.253, 4.254, 24.5], [-18.551, 4.086, 24.5], [-18.865, 3.927, 24.5], [-19.195, 3.781, 24.5], [-19.541, 3.657, 24.5], [-19.901, 3.563, 24.5], [-20.272, 3.51, 24.5], [-20.644, 3.5, 24.51], [-20.991, 3.5, 24.629], [-21.267, 3.5, 24.859], [-21.443, 3.5, 25.166], [-21.5, 3.5, 25.509], [-21.439, 3.5, 25.845], [-21.272, 3.5, 26.136], [-21.024, 3.5, 26.352], [-20.725, 3.5, 26.474], [-20.408, 3.496, 26.5], [-20.098, 3.431, 26.5], [-19.802, 3.303, 26.5], [-19.518, 3.131, 26.5], [-19.241, 2.927, 26.5], [-18.965, 2.699, 26.5], [-18.692, 2.457, 26.5], [-18.429, 2.216, 26.5], [-18.172, 1.984, 26.5], [-17.916, 1.763, 26.5], [-17.659, 1.558, 26.5], [-17.398, 1.376, 26.5], [-17.129, 1.224, 26.5], [-16.852, 1.116, 26.5], [-16.57, 1.065, 26.5], [-16.295, 1.062, 26.5], [-16.032, 1.062, 26.5], [-15.781, 1.062, 26.5], [-15.543, 1.062, 26.5], [-15.317, 1.062, 26.5], [-15.103, 1.062, 26.5], [-14.902, 1.062, 26.5], [-14.713, 1.062, 26.5], [-14.537, 1.062, 26.5], [-14.374, 1.062, 26.5], [-14.223, 1.062, 26.5], [-14.086, 1.062, 26.5], [-13.962, 1.062, 26.5], [-13.852, 1.062, 26.5], [-13.756, 1.062, 26.5], [-13.675, 1.062, 26.5], [-13.609, 1.062, 26.5], [-13.561, 1.062, 26.5], [-13.55, 1.062, 26.5]]};
export const IDS = {"seat": "ocean:ride_seat", "seahorse": "ocean:seahorse_ride", "whale": "ocean:rocking_whale", "pad": "ocean:jelly_pad", "pole": "ocean:carousel_pole", "piece": "ocean:slide_"};
export const KID_UP = {"seahorse": 0.94, "whale": 1.09};
export const SEAHORSES = 4;
