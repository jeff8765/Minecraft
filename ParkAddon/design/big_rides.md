# Big rides

The Fishing Shack water park's rides (OceanAddon/design/waterpark.md) as Water Park things you buy, build anywhere
and turn any of four ways. Module `big`: plans and numbers `tools/park/things/big.py`, models
`tools/park/big_models.py` (the Shack's bones, skins and animations under `park:` names), brains
`scripts/brains/big.js`, table `scripts/big_table.js`, tests `tools/test_park_big.py`.

| Thing | Key | Price | Stars | Ticket | Fun | Cap | Size | High | Brain |
|---|---|---|---|---|---|---|---|---|---|
| Splash Pad | `splash_pad` | $300 | 1 | $2 | 7 | 6 | 7 x 7 | 3 | `splashpad` |
| Big Splash Bucket | `splash_bucket` | $1000 | 2 | $3 | 10 | 6 | 7 x 7 | 10 | `bucket` |
| Dolphin Lagoon | `dolphin_lagoon` | $2000 | 3 | $5 | 15 | 10 | 21 x 16 (digs 5 down) | 4 | `lagoon` |
| Ferris Wheel | `ferris_wheel` | $3000 | 4 | $6 | 20 | 8 | 19 x 10 | 20 | `wheel` |

## How they work

* **Splash Pad.** A tiled floor with eight nozzles (`park:sprinkler`). Jets (`park:fountain`) go off two at a time,
  taking turns round the pad. Guests use the core's `spots` brain (run about, pose `splash`).
* **Big Splash Bucket.** Four striped posts and red beams; the bucket (`park:splash_bucket`, property `park:tip`)
  hangs from the hinge at (3.5, 8.9, 3.5). Every 30 s, or 6 s after a guest comes to wait under it, it wobbles and
  rings (`note.bell`, 3 s), tips, pours (`park:pour`) and comes back up. Guests wait under it (kids `splash`,
  grown-ups `look`) until a pour, then cheer. A player under it gets "SPLOOOSH!" on the screen.
* **Dolphin Lagoon.** The Shack's lagoon: water 17 x 12 and 4 deep, white walls, a quartz rim, four ladders, two
  hoops (`park:dolphin_hoop`). Bubbles and Pearl (`park:lagoon_dolphin`) follow the Shack's loop with hoops
  (`LOOP` in the table, a row a tick, moved into this lagoon), half a lap apart, leaping through the hoops. Guests
  walk along the rim to one of 12 spots, watch (`look`, sometimes `point`) and cheer (`happy`) when a dolphin leaps.
  A player taps a dolphin to ride it: water breathing while riding and while in the lagoon's water; getting off puts
  you on the rim behind the nearest ladder.
* **Ferris Wheel.** The Shack's wheel (radius 7, axle 11.1 up) over square (9, 5), eight gondolas
  (`park:gondola`) facing the boarding platform. It turns only while somebody rides, one turn in 32 s. Guests line
  up on the platform; the wheel stops with a free gondola at the bottom to let one in (they step in, pose `ride`),
  carries them right round once and stops again to let them out. A player taps the bottom gondola to ride; getting
  off (sneak) puts you on the platform with Slow Falling, never hurt. Sprinklers over the seats spray now and then
  and give a big shower near the top. A player who left the game up on the wheel is put back on the platform when
  they come back. The wheel's angle is kept in the thing's record (`th.wheel`), so after a restart every gondola
  goes back on its pin.

Each brain finds its mobs again with `keepMobs` (by the thing's tag and the mob's name tag): never a second copy,
extras taken away. Everything is placed through `pt()` / `yawOf()`; the test builds the four things at four
different turns and checks the gondolas and dolphins are where the turn says.

## Not seen in the real game yet

Checked on the test server with a simulated player only. To look at by eye:

* the models moving: gondolas level under their pins, the wheel turning the right way, the dolphins' pitch, the
  bucket tipping toward the right side
* the particles and sounds (jets, sprinklers, the pour, splashes)
* tapping a gondola or a dolphin with an empty hand (the test player held a stick); sneaking off (the test player's
  sneak did not dismount it, so the test took it off the way the game does)
* guests stepping into a gondola (they glide in through its open front), walking along the lagoon's rim

## Known limit

The lagoon digs 5 blocks down. In a default superflat world the grass is only 3 above the bottom of the world, so
its floor and walls would be below the world. The core's `canPlace` does not check that yet (asked for); the test
uses a flat world with deeper ground.
