# More places, stands and decorations

(2026-12-22: the four food stands are **retired**: not sold any more, see [cafeteria.md](cafeteria.md). Their counters and treats are used by its add-ons.)

The module `more`: seven places guests walk into, four food stands and seven decorations, so that something new unlocks
all the way from 0 to 20 stars.

| Files | |
|---|---|
| plans, numbers | `tools/park/things/more.py` |
| shapes, block models, penguins/fish/mermaid, particles, pictures, the plan checks | `tools/park/more_models.py` |
| what moves | `ParkAddon/behavior_pack/scripts/brains/more.js` |
| tests | `python tools/test_park_more.py [thing ...]` (server_villages, port 19490, its own copy in `_work/park_more`) |
| pictures | `python tools/preview_park_more.py [thing ...]` -> `more_preview.png`, `more_preview_inside.png`, `more_preview_models.png` |

## The things

Ticket is the number before `PAY`.

| key | name | shop | stars | $ | ticket | fun | beauty | cap | size | high | digs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| foam_party | Foam Party | rides | 1 | 450 | 2 | 8 | | 8 | 9 x 9 | 6 | 0 |
| bubble_garden | Bubble Garden | rides | 2 | 800 | 3 | 10 | | 7 | 11 x 11 | 8 | 0 |
| pirate_playground | Pirate Playground | rides | 7 | 6000 | 7 | 24 | | 10 | 17 x 15 | 17 | 1 |
| ice_world | Penguin Ice World | rides | 9 | 8000 | 8 | 27 | | 11 | 21 x 19 | 13 | 0 |
| mermaid_grotto | Mermaid Grotto | rides | 12 | 11500 | 9 | 31 | | 9 | 21 x 17 | 16 | 1 |
| sea_tunnel | Undersea Tunnel | rides | 16 | 17000 | 11 | 38 | | 9 | 21 x 19 | 16 | 0 |
| rainbow_castle | Rainbow Castle | rides | 20 | 30000 | 16 | 50 | | 15 | 25 x 21 | 26 | 0 |
| popcorn | Popcorn Cart | food | 3 | 700 | 5 | 7 | | 1 | 3 x 3 | 7 | 0 |
| cotton_candy | Cotton Candy Cart | food | 5 | 1500 | 6 | 9 | | 1 | 3 x 3 | 8 | 0 |
| smoothie | Smoothie Bar | food | 8 | 3000 | 8 | 12 | | 1 | 5 x 4 | 10 | 0 |
| donuts | Donut Shop | food | 13 | 6000 | 10 | 16 | | 1 | 7 x 5 | 11 | 0 |
| sandcastle | Sand Castle | decor | 0 | 60 | | | 4 | | 5 x 5 | 6 | 0 |
| big_duck | Giant Rubber Duck | decor | 3 | 500 | | | 8 | | 11 x 7 | 10 | 0 |
| dolphin_statue | Dolphin Statue | decor | 6 | 1200 | | | 10 | | 13 x 5 | 11 | 0 |
| rainbow_arch | Rainbow Arch | decor | 10 | 2500 | | | 12 | | 17 x 3 | 10 | 0 |
| lighthouse | Lighthouse | decor | 15 | 5000 | | | 15 | | 7 x 7 | 20 | 0 |
| fireworks | Fireworks Show | decor | 17 | 8000 | | | 18 | | 5 x 5 | 6 | 0 |
| gold_statue | Golden Trophy | decor | 19 | 15000 | | | 25 | | 7 x 7 | 11 | 0 |

## How they work

* **Plans** are drawn square by square on a `Canvas` (balls, discs, pixel pictures) and turned into boxes: walls first,
  then water, then what hangs on them.
* **The brain `visit`**: `nodes` (points), `links` (straight walks between them, with a pose, a speed, and "one way" for
  the pirate ship's slide) and `stops` (what to do where). A guest does `visits` stops picked by chance, or with
  `tour` all of them in order (the Undersea Tunnel), then walks back out. One guest at a stop.
* **Checked every time the add-on is built** (`place()` in `more.py`): `walk_check` (nothing solid along any link, and
  something to stand on) and `water_check` (every water block is shut in). A bad plan stops the build with the square.
* **`friends`** wander round a loop of points (6 penguins, 8 fish). The mermaid only waves.
* **`shows`**: `puff` (particles, with a sound now and then), `cannon` (foam toward the front, for a while, then a
  rest), `beam` (the lighthouse), `fireworks` (5 to 8 rockets every 17 to 26 seconds, 15 to 22 blocks up). Only
  particles and soft sounds. Friends and shows have a clock of their own, because a decoration with a brain would be
  picked by guests as a ride.
* **Water above the ground** (tunnel, waterfall, castle fountains) is taken out first when the thing is packed up
  (`cleanup`), so it does not run about while the walls come down.
* Gold is our own block `park:shiny_gold`: it drops nothing, so it can't be mined for gold and mended again.
* Lawns are moss (grass turns to dirt under a block); no sand, no real coral, no kelp.

## Not seen in the real game yet

Only on the test server and in our own drawings: the particles (foam, soap bubbles, snow, sparkles, the beam, the
fireworks' bursts) and their sounds; how the penguins, fish and mermaid look and move; the counters and the treats'
pictures; guests going down the pirate ship's slide and sitting on the castle's throne; fish seen through two layers of
glass and water. The test makes sure the way under the Rainbow Arch is free, not that a guest walked it.
