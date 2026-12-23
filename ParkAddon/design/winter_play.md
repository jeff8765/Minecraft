# Winter play rides

Four rides of Shiverpop Valley ([winter.md](winter.md)), module `winter_play`. Pictures: `winter_play_preview.png`
(`python tools/preview_park_winter_play.py`). Test: `tools/test_park_winter_play.py`.

| Ride | Size | W$ | Snowflakes | Ticket | What you do |
|---|---|---|---|---|---|
| Build-a-Snowman Yard | 15 x 13 | 120 | 1 | 3 | Tap the heap three times, dress him, tap the heart: he lives |
| Human Curling | 30 x 9 | 250 | 1 | 4 | Sit in a teapot, aim by looking, slide at the golden middle |
| Shake-Me Snow Globe | 13 x 13, 14 high | 500 | 2 | 5 | Tap its foot; everybody inside floats |
| Yeti Toss | 15 x 15, 26 high | 2500 | 4 | 10 | Socks throws your basket; look up for higher |

## Build-a-Snowman Yard
* In front of the snow heap stand five little stumps with a **hat, nose, scarf, arms** and a big **heart** on them, each with its
  word over it. Tap a stump to change that part (5 hats, 6 noses, 5 scarves, 5 pairs of arms). Tapping the snowman himself changes
  the part you point at; on his tummy he only giggles, so nobody wakes him by accident.
* The heart wakes him. What was not chosen he finds himself. He says something silly, hops to his place, and the whole yard dances
  ten seconds to the Snowman Boogie. Tap one later and he talks and dances again.
* Six live here (`YARD.men`); a seventh takes the oldest one's place. They are saved in the thing's own record:
  `th.snow = { work: [balls, hat, nose, scarf, arms], men: [[place, hat, nose, scarf, arms, dance], ...] }`, oldest first. Packing the
  yard up forgets them.
* Guests build small ones on four places of their own, so they never push a child's snowman out. Those are not saved.

## Human Curling
* Five teapots wait at the left. Once somebody sits, a game starts after 3 seconds (longer while guests are still climbing in). One
  after another they go to the red line and slide: one guest first (something to bump into), then the players, then the rest.
  A player may hop into a waiting teapot in the middle of a game.
* Aiming (5.5 s for a player): left and right up to `TURN` degrees, looking up or down for the push (`PITCH`). Straight and about level (`EVEN`)
  stops on the golden middle. An arrow on the ice and a bar show it.
* `stepIce` is the Bumper Boats' sum with ice: the speed goes down by `SLOW`, teapots swap speeds when they meet. Every teapot that comes
  to rest is judged once, and again only if a bump makes it better. The pot turns inside its mob, so a player's view never turns.
* When all lie still for 2.5 seconds everybody gets out on the walk in front and the teapots trot home.

## Shake-Me Snow Globe
* The foot is our own block (`park:globe_base`, five pink buttons `park:globe_button`): a tap shakes it, more taps make it wilder (3 steps,
  `GLOBE.UP`). The village inside can be tapped too. Sneak and tap the foot, or tap the Ride Sign, for the ride's page.
* `H` is how high the snow flies now. Everybody in the ring round the village goes up and down with it at 1.2 blocks a second at most and is
  carried round. A player inside is put on a seat nobody can see (four of them) and set down on the floor at the end. Who sneaks off
  floats down and is left alone until the next shake.
* With guests inside and nobody shaking, it shakes itself after 8.5 seconds.

## Yeti Toss
* Socks: blue-grey, green bobble hat, stripy socks. (Mittens, the white giant with one red mitten, is somebody else.)
* One trip is a function* (`wholeTrip`): up, throw, throw, the throw he pretends to miss (over his head, caught behind his back), a little
  one home to the front, down. The basket is in his hands (`heldY`, `heldZ`: from his arms and how low he sits) or it flies (`fly`).
  The same sums are in `things/winter_play.py` (`held`, `flight`), whose `check()` makes sure the basket never meets his head, a block or the
  edge of the ride. **A changed number has to pass that check.**
* Players choose with where they look just before each throw: 11, 16 or 23 blocks high and everything between.

After a flight in the globe or a trip with Socks a guest has a heap of snow on his head for ten seconds (`snowOn`, `park:hat` 3).

## Few boxes (for weak tablets)
A snowman is 371 boxes with all his choices (was 1,126) and Socks 832 (was 2,479); `winter_play_lighter.png` shows both before (top, left) and
after. Balls are made by `lump` and `tin`: every layer is a few long boxes laid across each other, all of one colour. Speckles are a few stuck-on
patches (`tufts`); faces are `drawn` on the front.

## Not seen in the real game yet
The models moving (Socks' arms and the basket together), words over the stumps, the particles inside the globe, how it feels to be put on
the globe's seat, aiming by touch, the pointing at a part of the snowman on a touch screen, all sounds.
