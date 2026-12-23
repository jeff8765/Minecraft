# Coasters module: Spiral Slide, Loop Coaster, Tall Water Coaster

Files: `tools/park/things/coasters.py` (plans, paths, numbers, mobs, table), `tools/park/coasters_models.py` (3D
centre lines, ride physics, track and car models), `behavior_pack/scripts/brains/coasters.js` (brain "coaster"; also
hands the Spiral Slide to the "slide" brain), `tools/test_park_coasters.py`, `tools/preview_park_coasters.py`
(writes `coasters_preview.png`).

| key | name | price | stars | ticket | fun | cap | size (w x d) | high | ride | top speed |
|---|---|---|---|---|---|---|---|---|---|---|
| `spiral_slide` | Spiral Slide | $1400 | 2 | $4 | 13 | 4 | 10 x 13 | 17 | 16.8 s | 7.0 blocks/s |
| `loop_coaster` | Loop Coaster | $2400 | 3 | $5 | 17 | 4 | 15 x 13 | 10 | 23.9 s | 10.3 blocks/s |
| `tall_coaster` | Tall Water Coaster | $4000 | 4 | $7 | 22 | 6 | 27 x 15 | 19 | 22.5 s | 12.2 blocks/s |

## How they work

- **Spiral Slide**: a round tower 12 high (ladder inside), its chute corkscrews round it 3 times (radius 3.5) into
  a pool at the back. Orange/yellow striped chute with teal rails, white tower with cyan and orange bands, orange
  roof. It is played by the slides' own "slide" brain (`brains/slides.js`): `coasters.js` adds its path to that
  brain's table (`SLIDES.spiral_slide = SPIRAL`). Nothing in the slides files was changed.
- **Coaster paths** are built in Python from pieces: lines and arcs seen from above, a smooth height curve, and
  banking on the arcs. Each sample of the line has a frame (forward, the track's up, left), so the car's yaw, pitch
  and roll follow the track.
- **The Loop Coaster's ring** (the family's design: "a flat circle of track on the ground with a bit of a break in
  it, then it continues as a watercoaster with a rise and fall"): seen from above a letter C. It is a level circle
  of track (radius 3.25, 310 degrees of it) round a little palm island, with a 50-degree gap at the front. The
  track comes into the gap's right end and leaves from its left end. Each end has a short curve the other way
  (radius 1), so the two run out of the gap side by side (1.6 apart, the walls just clear) and never cross.
- **The ride**:
  1. The station is on the right side; the boat faces the front.
  2. A U-turn into the gap.
  3. Round the ring at a steady 2.5 blocks/s (about 7 s).
  4. Out along the front.
  5. Up the left side and along the back: a long gentle lift to 6.6.
  6. Over the top at the back right corner and down the right side, with a splash through the water.
  7. Into the station again.
- **Ride physics** (`coasters_models.ride`): pushed out of the station, the chain lift at a steady speed (2.5 / 3
  blocks/s, clack sound), then gravity, rubbing and air drag (the cars never go slower than 1.2), extra drag in the
  water, a conveyor out of the water, then brakes into the station. One place per tick, worked out once. The Loop
  Coaster's ring is level, so the boat glides round it at its push-off speed.
- **Track models**: the trough's cross-section (floor plus two side walls) swept along the line into little cubes,
  8 to a block, merged into boxes. Posts go down to the ground every 1.6 to 2 blocks (not under low track). The track
  has no floor in the water, where the boats float. Every box is axis-aligned. The visible bounds cover the whole
  model. Box counts: spiral chute 3042, loop track 1016, tall track 2584.
- **Cars**: little boats (the Loop Coaster: one 4-seat raft; the tall one: a train of three 2-seat boats). Each tick the
  script moves the car mob and sets `park:pitch` / `park:roll`. The car's bones tilt the car about the riders' hips
  (bone x = -pitch lifts the nose; bone z = +roll dips the left side, per the Ocean dolphin's sign notes). The mob
  stands at P + up * 0.42 - (0, 0.42, 0), so the car's floor stays on the track when it tilts.
- **Riding**:
  - Tap a car at the station to get in (a real player's tap on a car that is out on the track is cancelled).
  - Once anybody sits in a car, the train waits 3 s for more riders, then goes.
  - Guests walk to the platform, take a free seat and ride with pose "ride", cheering on the drop, round the ring and
    at the splash. They get out at the station and walk back to the entrance.
  - At the end, players are put on the platform.
  - If you get off on the way and you are higher than 2.5 blocks, you get Slow Falling. Anyone falling inside a
    coaster's squares also gets it.
  - An empty train waits at the station.
- **Splash-down**: 14 `park:splash` particles and `random.splash` for each car as it hits the water.

## Checks

`python tools/test_park_coasters.py` (parts 1-5), on `server_animals` port 19470 with the private copy
`_work/park_coasters`. Last full run: **90/90 checks passed** (353 s). The test turns robber raids off
(`raid off`), because robbers would take half the dollars.

It covers:
- building at turns 0, 1, 2 and 3, and the mobs appearing once and in place;
- guests riding all three and paying;
- each coaster's ride, read every tick, matching the planned ride to within 0.06, with no jumps, the lift at
  exactly its speed, and the fastest point after the drop. For the Loop Coaster's ring, the boat stays level
  (1.25..1.25, the test allows 0.1), stays 3.25 from the ring's middle, and its heading turns 306 degrees (the
  test wants 300 or more; the ring is 310 and the first and last ticks lose a little). On a circle the heading
  turns as far as the boat goes round the middle, so the test measures that, which a tick read twice can't upset.
  Then it goes up the hill (5.3 above the ring) and down again (6.0). Then the train is back at the station;
- player rides, including getting off at the top of both lifts (Slow Falling, unhurt);
- packing up, a restart (nothing doubled, cars at the station), and no content-log errors.

## Not seen in the real game

Everything ran on a dedicated server with a simulated player, so nothing has been looked at:
- **The models**: the track and car models' look and lighting, and whether the car's bones really turn the way the
  signs above say (pitch up the lift, nose down the drop, leaning into the turns). The preview is my
  own drawing of the same boxes; it doesn't draw the tilted cars.
- **Rider placement**: whether riders and guests look seated in the boats. The seats follow the Ocean gondola's
  numbers.
- **Getting off**: whether a real player gets off by sneaking (the simulated player can't sneak off; the test uses
  the game's eject).
- **Blocking a moving car**: whether the "car is out on the track" refusal works. Simulated players skip
  `beforeEvents.playerInteractWithEntity`.
- **Sneaks**: a sneak guest (scripts/security.js, 3 stars and up) can break a ride, and there is no debug switch to
  stop sneaks in tests. It never happened in my runs, but it could make a guest check fail now and then.
- **Drawing cost**: the Spiral Slide's chute is 3042 boxes (the Twister's is 1431), which may be slow to draw on a
  weak tablet.
