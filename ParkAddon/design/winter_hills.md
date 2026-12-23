# The snowy hills: Tumble Tube Hill, Ski Lift & Slalom, Avalanche Express

Part of Shiverpop Valley (winter.md). Files: `tools/park/things/winter_hills.py` (plans, numbers, words, `check()`),
`tools/park/winter_hills_models.py` (models, heights, paths), `scripts/brains/winter_hills.js`, `scripts/brains/look.js` (steering by looking),
`tools/preview_park_winter_hills.py`, `tools/test_park_winter_hills.py`. Needs the modules `slides`, `coasters` and `thrill`.

| Ride | Size | Price | Snowflakes | Ticket | Fun |
|---|---|---|---|---|---|
| `tube_hill` | 11 x 17, 11 high | W$60 | 0 | W$2 | 5 |
| `ski_slalom` | 36 x 18, 20 high | W$1200 | 3 | W$7 | 18 |
| `avalanche` | 38 x 21, 30 high | W$6000 | 5 | W$15 | 36 |

Pictures: `winter_hills_tube.png`, `_ski.png`, `_avalanche_front.png`, `_avalanche_back.png`, `_avalanche_top.png`, `_mobs.png`, `_map.png` (the train's ways).

## Steering by looking (`brains/look.js`)

`steer(player, heading)` is -1 (looking left) .. 1 (looking right) of a world yaw. Rules that came out of building with it:
the mob a player sits on keeps ONE yaw while they steer (lean and spin are bones of its model, set by a property), the action bar shows a
pointer that moves with the look, and wherever a ride puts a player on a seat it first turns them the way the ride goes. A question asked in a
moving train uses `Choice`: turning the head well to one side counts, wherever it pointed when the question came.

## Tumble Tube Hill

The hill is stepped snow blocks with one mob's smooth snow over them. Three lanes: smooth (fastest), bumpy (four humps), spinny (the tube's
model turns, not the seat). Stepping into a lane at the top puts a player on a tube; for `WH.PICK` ticks a look moves it to the next lane, each
move gives new time. At the bottom: poof, a short white screen, in front of the hill. Guests stay in the pile up to the hat for a moment.

## Ski Lift & Slalom

`SKI.track` is the chairs' round, one place a tick; chair n is n/8 of the round further on. On the red mat the next free chair takes up to two
players, or one guest; never both. The slope's height is one curve (`ski_height`), sent to the script as a list. Ten gates; a gate counts within
1.45 blocks of its middle, and players get a gentle pull toward the next one (`HELP`). Every gate passed plays the next note of the scale, so all
ten make a tune. The jump's speed is worked out so that it always lands behind the penguins, who duck. Guests miss a gate now and then (`MISS`).

## Avalanche Express

The coasters' brain plays the train (`COASTERS.avalanche`), nothing in it was changed. The two ways are two whole closed paths that are the same
up to the fork; the ride's list of frames is way a, then the rest of way b. At the fork the brain sets `v.k` to where the chosen way goes on. The
avalanche's place on every tick is worked out in Python too (`_avalanche_rows`): it starts beside the yeti and comes closer whenever the train
is slow (the deep snow before the fork, the end of the cave), but never closer than the last car; its size is a property.

- About 19 s of climb and waiting beside the yeti, then the chase: 17 s by the Ice Cave, 15 s by the Big Jump.
- Without a player on board chance decides at the fork; with several, the one furthest in front.
- The yeti here is a cousin of Mittens (winter_town): four moods in one animation controller (`park:act`: asleep, tickle, sneeze, oops).
- The mountain is a height field with room for the train cut out of it; every loose block is taken away again.
- Its snowmen have a tummy of white wool: a pumpkin on two blocks of snow comes alive as a snow golem, walks off and leaves snow behind.

## Tests

`tools/test_park_winter_hills.py [tube] [ski] [avalanche]` (`tube:24` = only parts 2 and 4 of that ride). The simulated player really turns its
head, held by the test every tick. What a real player sees and feels while seated has not been tried yet.
