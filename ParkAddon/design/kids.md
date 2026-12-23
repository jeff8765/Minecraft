# Kids' rides (module "kids")

The family asked for "all the rides from the fishing mod". These are the five kids' rides of the Fishing Shack's
Aquarium (OceanAddon/design/rides.md) made into things you buy and build anywhere, turned any of four ways.

| key | name | price | stars | ticket | fun | cap | size | high | who |
|---|---|---|---|---|---|---|---|---|---|
| trampoline | Jelly Trampoline | $200 | 0 | $1 | 5 | 3 | 5 x 5 | 5 | kids |
| rocking_whales | Rocking Whales | $250 | 0 | $1 | 5 | 2 | 5 x 5 | 3 | kids |
| carousel | Seahorse Carousel | $700 | 1 | $3 | 9 | 4 | 7 x 7 | 6 | all |
| kiddie_slide | Playground Slide | $180 | 0 | $1 | 5 | 4 | 4 x 8 | 5 | kids |
| rainbow_slide | Rainbow Slide | $1500 | 2 | $4 | 13 | 4 | 6 x 12 | 10 | all |

Pictures: `python tools/preview_park_kids.py` -> kids_preview.png (each ride from the front-left and the
back-right, with the mobs' models, the slide paths as dots, and the kit pictures).

## Files

- `tools/park/things/kids.py`: the plans, the numbers (K), the words, the guests' ways round the slides (GO), the
  slide paths (worked out with `tools/park/slides_models.slide_track`), the mobs and blocks, the kit pictures.
- `ParkAddon/behavior_pack/scripts/brains/kids.js`: brains "trampoline", "whales", "carousel", "kidslide".
- `tools/test_park_kids.py` (`--part=rides` / `--part=guests`), `tools/preview_park_kids.py`.

What is borrowed (imported, never copied by hand): the seahorse, whale, jelly pad and pole models and the ride
numbers, words, sounds and tune from `tools/ocean/rides_models.py` / `rides_gen.py`; the chute models and the
tick-by-tick paths from `tools/park/slides_models.py` (chute_model, slide_track, hermite, rainbow). The slides
module's own "slide" brain reads only its own table, so the kids' slides have a brain of their own ("kidslide")
that works the same way and also knows lanes.

## How they work

- **Jelly Trampoline**: 3 x 3 `park:jelly_pad` blocks (5 pixels high) in a little fence. A kid walks to a free pad
  and hops 4 times (1.4 blocks). A player whose feet are on a pad, not sneaking and not going up, is thrown up
  (`applyKnockback`, 0.55: about 2 blocks measured, under 3 so no bump and no fall damage). Sneak to stop.
- **Rocking Whales**: two `park:rocking_whale` mobs on mats. A whale rocks (14 degrees, 1.6 s) only while a kid or
  a player sits on it, then settles. Tap a whale to sit on it; one with a kid on it says "taken".
- **Seahorse Carousel**: four `park:seahorse_ride` mobs round the `park:carousel_pole` under a red and white canopy.
  It turns (50 degrees a second, speeding up and slowing down gently) and plays Twinkle Twinkle on note.bell only
  while somebody rides. A guest goes twice round. Where it stopped is kept in the thing's record (`th.carousel`;
  also saved every 5 s while it turns), and while it stands still each seahorse is put back exactly where the angle
  says, so after a restart nothing is out of place.
- **Playground Slide**: one chute mob with both lanes. Each lane has its own path and its own gap between riders,
  so two kids can race. Guests queue, climb a ladder, slide, sit on the mat a moment, walk off at the side.
- **Rainbow Slide**: a 6-high tower, a rainbow chute on posts (in the model) round a level U-turn at 3.5 high,
  ending on a rainbow carpet mat. About 4.5 s down.
- Slides and the player: step onto the top of a lane and you sit on an invisible seat (`park:kids_seat`) moved
  down the path every tick, then you stand on the mat. Sneak to get off; from higher than 2 blocks you get Slow
  Falling, and anybody falling inside a slide's squares floats down too.

## Tests (tools/test_park_kids.py)

Part "rides": each ride placed twice at two different turns; every kind of block counted against the plan; the
ride sign at a front corner; mobs exactly once (and still once 4 s later), each where the turn says; the player
bounces (peaks about 2.0 blocks, never hurt, sneaking stops it), rocks on a whale, rides a seahorse (radius 1.60,
about 250 degrees in 4 s, bobbing 0.44, music notes), the carousel stops after getting off; both Playground lanes
and the Rainbow Slide ridden along the path (no jumps, never up, onto the mat, unhurt); getting off the Rainbow Slide
5.6 high floats you down unhurt. Part "guests": every ride used and paid for, no grown-up on a kids-only ride, kids
hop 1.4 high, whales rock, a guest rides a seahorse round; a restart keeps everything, doubles nothing and puts the
seahorses where the carousel stopped; Pack It Up leaves only grass.

## Not seen in the real game

- How a player looks sitting on a seahorse, a whale or a slide seat (seat heights are the Aquarium's; on a slide
  the player's feet are measured 0.6 below the chute's top, the same as the slides module).
- The chutes' look in the game (the preview draws the same cubes), and the carousel's tune sounding right.
- Bouncing with a real player (the simulated player bounces fine).
