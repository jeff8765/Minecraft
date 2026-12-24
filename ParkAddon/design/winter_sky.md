# Husky Sled Dash and Snowflake Flyer

Part of Shiverpop Valley (winter.md). Files: `tools/park/things/winter_sky.py` (plans, numbers, words, `check()`),
`tools/park/winter_sky_models.py` (models, lanes, the flight), `scripts/brains/winter_sky.js`, `tools/preview_park_winter_sky.py`,
`tools/test_park_winter_sky.py`. In a build it needs only `starter` (in Python it borrows helpers from slides, coasters and thrill).

| Ride | Size | Price | Snowflakes | Ticket | Fun |
|---|---|---|---|---|---|
| `husky_sled` | 27 x 19, 10 high | W$800 | 2 | W$6 | 15 |
| `snow_flyer` | 15 x 15, 24 high | W$1800 | 3 | W$8 | 20 |

Pictures: `winter_sky_sled_front.png`, `_sled_back.png`, `_sled_top.png`, `_flyer.png`, `_mobs.png`.

## Husky Sled Dash

Two sleds (two places each) and Flops, a penguin on his tummy, race three rounds, 24 to 33 seconds: over the finish, through the snow tunnel,
over two bumps, round again. Who sits in front steers by looking.

- **Where somebody is** = `s` (blocks along the middle line, the same for all three lanes, so equal `s` is side by side) and `off` (blocks to the
  right of the own lane's middle, at most `OFF`). `DASH.rows` has the place, yaw and pitch for every 0.1 of `s` and how far on the huskies are.
- **Biscuits and heaps** are one mob (`sled_goodies`): ten slots a lane, each a number 0 to 6 (nothing; biscuit left/right; heap left/right;
  both, either way), five numbers in one property. Left or right is a half turn of the slot's bone. They are laid out anew behind the sled.
  The huskies' noses get the biscuits, the runners hit the heaps.
- A biscuit: 1.3 s faster. A heap: POOF, 1.1 s slower. Whoever is behind gets a little help (`PULL`). Flops may nod off in the last round (`NAP`).
- **A player who taps a sled always gets in**: a guest in that place finds another one or goes back to the queue.
- Third place is "FLUFFIEST THIRD! Beaten by a penguin on his tummy": nobody loses here.
- Tap a husky at any time to pet it. Their names: Waffles and Pancake (red), Button and Boots (blue).

**Steering in bends.** The rule in winter_hills.md is that the mob a player sits on keeps one yaw. That cannot be so on a closed track: the sled turns
with the track (never with the steering, that is only sideways movement and a bone). So "straight on" is worked out every tick: from the
sled to the middle of its lane 1.6 blocks ahead, with 10 degrees to spare on each side. Then a view that turns with the sled and a player who
keeps looking at the huskies both go straight on in the bends (with 3.2 blocks and 6 degrees the first kind drifted to the outside). Looking more
than 95 degrees aside counts as no steering.

## Snowflake Flyer

`FLYER.rows` is one row a tick: how far the flake has turned, how high it is, how far the chairs swing out, and `free` (0 to 1): how much a
chair may go its own way. Three whole turns in 27 seconds, so it ends where it began. The swing comes from the turning speed (about 31 degrees at
most). Each of the twelve chairs is its own mob with its own chains: with `free`, looking up swings it 11 degrees further out on shorter
chains, looking down 5 degrees less on longer ones. The top of the chains is hidden in a snowball of the flake.

Cap 8 guests on 12 chairs: there is always a place for a player. Getting off up high gives Slow Falling.

## What `check()` proves (at every build)

No jump in any lane; sled and huskies stay inside their own lane at every steering place; no block in a lane up to y 3; riders never meet a block;
the huskies stay 1.85 to 2.35 blocks ahead; queue and exit ways are free. Chairs never meet a block, the flake or each other, whatever their
riders want, and stay inside the ride's squares; the flake's ring never touches the tower.

## Tests

`tools/test_park_winter_sky.py [sled] [flyer]` (`sled:24` = only parts 2 and 4 of that ride).
