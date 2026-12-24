# Winter ice rides

Two rides of Shiverpop Valley ([winter.md](winter.md)), module `winter_ice`. Pictures: `winter_ice_preview.png`
(`python tools/preview_park_winter_ice.py`). Test: `tools/test_park_winter_ice.py`.

| Ride | Size | W$ | Snowflakes | Ticket | What you do |
|---|---|---|---|---|---|
| Penguin Fishing Holes | 15 x 13 | 40 | 0 | 2 | Tap a hole, wait for the dip, tap: something silly comes up |
| Penguin Disco Rink | 21 x 17 | 160 | 1 | 3 | Step on the ice: you skate where you look; follow the penguin! |

## Penguin Fishing Holes
* Six holes, each with a rod, a float and a stool. Tap the hole, its rod or its stool (then you sit). When the float dips there is a
  bell and a big **PULL!**: tap within 2.5 seconds (`DIP`). After a miss the next bite comes quickly and waits a second longer
  (`HELP`), up to four times. Tapping too early does nothing bad. The line goes out again by itself until you walk away or get up.
* Ten kinds (`CATCHES`): boot, one of Mittens the yeti's mittens, rubber duck, very small shark in a hat, sleepy fish, one of Socks'
  socks, alarm clock, cold pizza, a penguin in the bath, and the **King Fish**. The first three are always new, later ones three times
  out of four (`SURE`, `NEW`). The King only comes when the other nine were found.
* All ten found: a golden fish to put down anywhere (`park:golden_fish`, tap it and it shines) and W$25, once a player. Saved on the
  player: `park:icefish` = `{ got: [kinds], prize: 1 }`. New kinds go **before** the King (he is always the last one), and then old saves
  need a look: they hold numbers.
* Captain Fishbeard (yellow hat, at the back) tells you what you have found when you tap him.
* Guests sit on the stools and pull things up too. Tap a guest's hole and he says "You have a go!" and makes room.
* There is no water: a hole is a painted block of our own (`park:ice_hole`), so nothing can flow or freeze.

## Penguin Disco Rink
* Step on the ice and a giant skate slides under you. It glides where you look and keeps its momentum (`GRIP`), looking far down stops
  it, the edge is soft. The mob never turns, only its model (`park:spin`), so the view never turns by itself. Sneak gets off;
  then the ice leaves you alone until you tap it or step off and on again.
* Bump a penguin and it spins like a top. Guests giggle.
* **FOLLOW THE PENGUIN!** 13 seconds after the first player starts and then every 28 to 45 seconds the leader (crown, star glasses) dances a
  flower round the stage. The line follows the leader's own trail: players first, then the penguins, then the guests. The ice pulls a little toward your
  place (`PULL`), so a small child can do it. Staying near earns up to five stars; at the end everybody jumps and claps. Nobody can lose.
* DJ Flippers plays three small tunes (`TUNES`, one step every 5 ticks) while a player skates. Tap the DJ for the next one.
* **The lights are gentle on purpose**: 21 pastel spots on the ice, all on one mob, that grow and fade in 12 seconds and turn slowly. No
  block is ever changed and nothing flashes. `check()` fails if a spot changes size too fast: keep it so.

## Few boxes (for weak tablets)
Penguin 122 (one model, eight kinds of clothes), skate 26, lights 127, rod 23, catch 114 (ten things, one shown).

## Not seen in the real game yet
The models moving, how the skate feels by touch, the lights and particles, words over the holes, the music and how loud it is, the
pose of a player in the skate and on the stool.
