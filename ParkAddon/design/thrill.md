# Thrill module: six big moving rides

Files: `tools/park/things/thrill.py` (plans, places, numbers, table), `tools/park/thrill_models.py` (models and the
movements, one row per tick), `behavior_pack/scripts/brains/thrill.js` (brains "thrill", "bumper", "volcano"),
`tools/test_park_thrill.py`, `tools/preview_park_thrill.py` (writes `thrill_preview.png`).

| key | name | price | stars | ticket (before PAY) | fun | cap | size (w x d) | high | digs |
|---|---|---|---|---|---|---|---|---|---|
| `pirate_ship` | Swinging Pirate Ship | $4500 | 5 | 7 | 22 | 10 | 21 x 9 | 14 | 1 |
| `bumper_boats` | Bumper Boats | $5000 | 6 | 7 | 22 | 6 | 17 x 14 | 5 | 1 |
| `drop_tower` | Splash Drop Tower | $7000 | 8 | 8 | 26 | 10 | 13 x 15 | 28 | 2 |
| `volcano_slide` | Volcano Slide | $10000 | 11 | 9 | 30 | 5 | 26 x 20 | 17 | 2 |
| `octopus_ride` | Spinning Octopus | $14000 | 14 | 10 | 34 | 12 | 19 x 21 | 12 | 1 |
| `sky_coaster` | Sky Coaster | $22000 | 18 | 14 | 42 | 8 | 31 x 21 | 30 | 2 |

## How they work

- **Ship, tower, octopus** ("thrill"): the model is one mob and its movement is worked out once in Python. Guests are
  moved along with their place each tick. Players tap a place: each has its own invisible seat mob
  (`park:thrill_seat`), and only the seats with a player on them move. The ship hangs from a second model that stands
  still (`park:pirate_frame`).
- **Bumper Boats** ("bumper"): seven boats worked out in the script. They push each other apart and stay in the pool.
  A player's boat goes where the player looks. `bumps` counts real knocks, not boats leaning on each other.
- **Volcano Slide** ("volcano"): the slides' own brain does the riding (`SLIDES.volcano_slide`); this one adds the
  rumble and a coloured puff. The "lava" is orange and yellow blocks: no real lava or fire. Under the hill and palms
  the plan puts dirt, because grass with a block on it withers to dirt anyway.
- **Sky Coaster**: the coasters' own brain (`COASTERS.sky_coaster`) and boats. Its track is two models.
- A player who gets off up high gets Slow Falling.

## Checking

    python tools/make_park.py --things starter,slides,coasters,thrill --addon _work/park_thrill
    python tools/test_park_thrill.py [rides] [parts]      (server_mountain, port 19380)

`T.check()` in thrill.py looks at the shapes and movements each time the add-on is built. The test's parts are listed
at its top. A simulated player's sneak does not get it off a seat, so the test puts it off with `ejectRider`.

Not seen in the real game: how smooth the models look while moving, the sounds, the puffs, and the seats on a real
player's screen.
