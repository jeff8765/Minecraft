# Slides module: Little Slide, Twister Slide, Lazy River

Files: `tools/park/things/slides.py` (plans, tracks, mobs, table), `tools/park/slides_models.py` (chute and ring
models, the slide physics), `behavior_pack/scripts/brains/slides.js` (brains "slide" and "river"),
`tools/test_park_slides.py` (tests), `tools/preview_park_slides.py` (writes `slides_preview.png`).

| key | name | price | stars | ticket | fun | cap | size (w x d) | high |
|---|---|---|---|---|---|---|---|---|
| `little_slide` | Little Slide | $350 | 1 | $2 | 8 | 3 | 5 x 11 | 6 |
| `twister_slide` | Twister Slide | $1800 | 3 | $5 | 16 | 4 | 13 x 10 | 11 |
| `lazy_river` | Lazy River | $1200 | 2 | $4 | 12 | 4 | 11 x 11 | 8 |

## How they work

- **Chutes are mob models**, not blocks: one still mob per slide (`park:little_chute`, `park:twister_chute`), its
  model made of 1-pixel columns cut from the track (floor, rails, posts), coloured from one shared palette texture.
  This makes curves smooth and turns with the thing like any mob does.
- **The track** is worked out in Python (`slide_track`): the chute's line, a height curve, simple slide physics
  (speeds up going down, slows on the flat), then a skim across the pool. One point per tick. Little Slide: 49 ticks
  (2.5 s, top speed 5.5 blocks/s); Twister: 118 ticks (5.9 s, 1.25 turns round the tower, top speed 7).
- **Guests**: queue -> climb the ladder (pose climb) -> wait at the top until the chute is free (GAP 24 ticks)
  -> slide along the track (pose slide) -> splash (particle + sound) -> swim out (pose swim) -> walk back to the
  entrance.
- **Players**: step onto the top square (the start box) -> a seat mob (`park:slide_seat`) is made under you and
  you are put on it; the seat is moved along the track every tick; at the end you are got off and put in the pool.
  Sneak to get off early: the seat goes; if you are still high up you get Slow Falling. A player falling inside the
  slide's squares from up high also gets Slow Falling (never fall damage).
- **Lazy River**: 5 rubber rings (`park:tube`, five colour pairs) float round a rounded-square channel round a palm
  island, all the time (1.4 blocks/s, one lap 18.75 s). Guests wait at the dock, hop into a ring as it passes, go
  round once (pose sit), get out at the dock. A player taps a ring to sit in it; after 2 laps they are put on the
  dock (sneak to get off sooner).

## Checks

`python tools/test_park_slides.py` (parts 1-5): built as planned for turns 0-3, mobs once and in place,
guests go round all three and pay, player rides (smooth, always down, ends in the pool, unhurt, getting off early),
river ride, packup, restart, no content-log errors. Last full run: 75/75 checks passed (148 s).

## Not seen in the real game

Everything was tested on a dedicated server with a simulated player, so nothing has been *looked at*:
- what the chute models look like (colours, lighting, whether a column's faces show the right colour); the
  preview picture is drawn from the same cubes, but by my own drawing code, not the game's;
- whether a seated player looks like they sit *on* the chute (the server says your feet are 0.6 below the seat
  point, steady all the way down; the seat point is the chute's floor);
- whether sneaking gets a real player off the seat (the simulated player could not sneak off; the test used the
  game's eject instead);
- the rings' look in the water, and whether a real tap on a ring sits you in it (the test's tap does).
