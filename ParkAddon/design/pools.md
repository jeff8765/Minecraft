# Pools, food and decorations

The module `pools`: four pools, two food stands, six decorations, so the shop has something at every price.
(2026-12-22: the two food stands are **retired**: not sold any more, see [cafeteria.md](cafeteria.md). Their counters and treats are used by its add-ons.)

| Files | |
|---|---|
| plans, kit pictures, numbers | `tools/park/things/pools.py` |
| models (counters, giant cone, treats, wave mob, particles) | `tools/park/pools_models.py` |
| what guests do in the pools | `ParkAddon/behavior_pack/scripts/brains/pools.js` (brains `lanes`, `dive`, `tub`, `waves`) |
| tests | `python tools/test_park_pools.py [a\|b\|all]` (server_mountain, port 19380, its own copy in `_work/park_pools`) |
| picture of every plan | `python tools/preview_park_pools.py` -> `pools_preview.png` |

## The things

| key | name | shop | $ | stars | ticket | fun | beauty | cap | size | brain |
|---|---|---|---|---|---|---|---|---|---|---|
| hedge | Hedge | decor | 15 | | | | 2 | | 5 x 1 | none |
| bench | Bench | decor | 30 | | | 1 | 2 | 3 | 3 x 1 | rest |
| flags | Flag Poles | decor | 45 | | | | 3 | | 5 x 1 | none |
| lifeguard | Lifeguard Chair | decor | 90 | | | | 5 | | 3 x 3 | none (a lifeguard sits on it) |
| arch | Welcome Arch | decor | 140 | | | | 6 | | 5 x 1 | none (guests walk under it) |
| fountain | Fountain | decor | 220 | | | | 7 | | 5 x 5 | none |
| ice_cream | Ice Cream Stand | food | 300 | 1 | 3 | 5 | | 1 | 3 x 3 | stall (Ice Cream Cone) |
| hot_tub | Hot Tub | rides | 400 | 1 | 2 | 6 | | 4 | 5 x 5 | tub (grown-ups only) |
| swimming_pool | Swimming Pool | rides | 500 | 1 | 2 | 9 | | 8 | 11 x 9 | lanes |
| snack_bar | Snack Bar | food | 500 | 2 | 5 | 7 | | 1 | 9 x 5 | stall (Hot Dog) |
| diving_pool | Diving Pool | rides | 900 | 2 | 3 | 12 | | 4 | 9 x 11 | dive |
| wave_pool | Wave Pool | rides | 1600 | 3 | 4 | 14 | | 10 | 13 x 15 | waves |

All twelve together are 54 fun + 25 beauty = 79 points (four stars).

## How they work

* **Swimming Pool**: 2 deep over the lanes, 1 deep at the shallow end (x 1..2, quartz steps down into it), lane lines on
  the floor, two ladders on the front wall. A swimmer walks along the rim, climbs down a ladder facing the wall, swims
  to a lane corner and goes round and round like a real lap swimmer: out along one side of the lane, back along the
  other (`lane_side` 0.3 either side of the lane's middle), 2 to 4 lengths, then back to the ladder and out. Two
  swimmers per lane start at opposite ends, so they never meet. Kids split: most splash in the shallow end (6 spots).
  A swimmer's own height is `swim_y` 0.25 (the swim pose lifts and tips the body, so the back is at the water's top).
* **Diving Pool**: 5 deep, a deck at the front with the tower (ladder on its front) and a board out over the water.
  Guests wait on the deck (4 spots); one at a time climbs, walks to the end of the board, bounces three times, jumps
  (up `jump_high` 1 block, then falls with `gravity` 24 to the landing point 1.8 under the water), SPLASH (park:splash,
  park:foam, `random.splash`), swims to one of the two ladders at the front wall and climbs out. The next diver may
  climb as soon as one jumps. The player can climb the same ladder and jump: deep water, no fall damage.
* **Hot Tub**: raised one block, 2 deep, four seats (quartz blocks under the water) round a deep middle with a sea
  lantern under it; bubbles (park:bubbles, `bubble.pop`) and steam (park:steam). Guests step over the rim, walk round on
  it to their seat and sit facing the middle (`who: grownups`; the brain checks that too).
* **Wave Pool**: a sand beach (z 0..2) with two sun umbrellas, 1 deep (3..5), 2 deep (6..7), 3 deep (8..13), the wave
  machine at the back. Guests wade in from the beach (10 spots in the shallow water) or swim out (9 spots). Every 22-32
  seconds (`wave_every`) the horn blows (`horn.call.0`) and three waves roll from the deep end to the beach at 2.8
  blocks a second: the `park:wave` mob (a long see-through wave model, shown only during a set: property `park:up`)
  slides along with foam particles along its top and sinks as the water gets shallow; guests near the crest are lifted
  up to `bob` 0.5 and cheer (pose happy); a player in the water gets a push toward the beach. The wave mob is made by
  the brain's `setup` (one per pool, found again with `mobNamed` after a restart).
* **Ice Cream Stand / Snack Bar**: the core `stall` brain; their own counter blocks face the entrance with a helper
  behind; tap the counter for an Ice Cream Cone (3 food) or a Hot Dog (5 food). The Snack Bar has a stripy awning over
  the entrance, a menu sign and two picnic tables (birch slabs) beside it.
* **Decorations**: the Bench is a `rest` thing like the Beach Chairs (3 seats on spruce stairs, on paving); the
  Lifeguard Chair has a lifeguard helper sitting up on it (pose sit); the Welcome Arch's middle three squares are
  `walk` squares; the Hedge is 5 squares long and says so in the shop (guests walk round it).

Debug commands (for tests): `pools <id>` (who is on it, in its own points; tower; wave; how many guests and kids have
been on it), `track <id> <seconds>` (where its guests go, every 5 ticks, and the biggest step in one tick),
`wave <id>` (the horn blows now).

## Not seen in the real game yet

Everything was checked on the test server with test players, not by eye:

* the swim pose's height in the water (`swim_y`), and the sitting height in the Hot Tub
* the wave mob (its look, see-through colours, how it sinks on the beach), the horn sound id `horn.call.0` and
  `bubble.pop` (a wrong sound id plays nothing and logs nothing)
* the bubbles, steam and foam particles
* the counter blocks, the giant cone, the treat pictures, the kit pictures
* the push a player gets from a wave (only the code path ran: no test player was in the water during a wave)
