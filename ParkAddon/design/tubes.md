# Tube slides

Asked for on 2026-12-23: "a bunch of tube slides", "a sewer slide, like you're going in a sewer pipe", "and a bunch more".
Code: `tools/park/things/tubes.py` (plans, ways, words), `tools/park/tube_models.py` (pipes, heads, creatures), `scripts/brains/tubes.js`.
Test: `tools/test_park_tubes.py [server] [port] [thing ...]`. Pictures: `tubes_<key>.png` (`python tools/preview_park_tubes.py [key ...]`).

| key | $ | stars | ticket (before PAY) | fun | size | what is special |
|---|---|---|---|---|---|---|
| wiggle_tube | 240 | 0 | 2 | 6 | 9 x 12 | cheap, for the start of the game; a caterpillar's head at the end |
| tube_slide | 650 | 1 | 3 | 10 | 9 x 12 | windows |
| racing_tubes | 1900 | 2 | 4 | 15 | 11 x 22 | three lanes, races, `lean` |
| snake_slide | 2600 | 3 | 6 | 17 | 12 x 15 | a snake's head at the end |
| sewer_slide | 3800 | 4 | 7 | 23 | 17 x 21 | a tunnel of real blocks (dark!), manhole in a street on the roof, Chompy and two rats |
| big_flush | 5200 | 6 | 8 | 26 | 15 x 20 | a bowl of blocks, the way winds inward and down the drain |
| black_hole | 7200 | 7 | 8 | 28 | 17 x 19 | a funnel; stars inside the pipe |
| shark_tube | 8200 | 8 | 8 | 27 | 11 x 23 | a glass tunnel through a tank; the shark and fish are ONE mob whose bones turn round the tunnel |
| twin_tubes | 9500 | 9 | 9 | 31 | 18 x 17 | two lanes wound round each other |

* **A tube is a lane**: a pretend thing the "slide" brain plays (as in the Giant Slide Tower), its way worked out tick by tick in Python. So a tube
  costs the game nothing but moving who is on it.
* **The pipe** is one bone a ring, turned round y (its way) and x (its slope). Kinds of ring: `full`, `window` (no walls), `open` (a gutter), `hoop`.
* **On the way** things happen (`cues`): (share of the way, {"s": sound, "t": big words, "a": small words}). Only players get them.
* **Races**: a player who starts in a racing tube gets a rival in each other one: a guest who is just going down, or a rubber ring. `lean`:
  looking more than `SL.LEAN` degrees down makes every third tick count double. First in the water wins.
* `check()` stops the build if a rider would hit a block, two pipes touch, a way goes up, or a pipe hangs over the way in.

Only the real game can show: how it feels inside a pipe (first person), whether the camera sees out of the windows, how dark the sewer is, the
creatures' movements, how loud the sounds are.
