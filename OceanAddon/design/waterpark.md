# The Water Park

The family asked (2026-12-18): "Can you also add a water park you can purchase with a Ferris wheel with a sprinkler
above each seat? The water park should be upgradable like the aquarium and have a dolphin swim"

## What it is

A Shack Desk upgrade (**Water Park**, 4000 Sand Dollars, `tools/ocean/upgrades.py`). The builders build a park on
stilts off the end of the dock: a boardwalk leaves the dock at z 25 and runs along x 9 to the park's gate.

* **The Ferris wheel.** Eight gondolas, two seats each, on a wheel 14 blocks across whose bottom gondola stops by a
  striped platform. Tap the gondola at the bottom to get in. The wheel turns while anyone rides; one turn takes 40 s.
  Over every seat is a sprinkler that sprays now and then, with a big shower near the top. Sneak to get off: you are
  put back on the platform and float down gently. Nobody falls.
* **The Dolphin Lagoon.** A white-walled pool, 17 x 12 blocks and 4 deep, with a ladder on each side. Friendly
  dolphins swim a loop, leap and dive. Tap one to ride it. In the lagoon and on a dolphin you can breathe under water.
  Getting off puts you on the edge. Sea creatures that get into the lagoon are put back in the sea.
* **The Water Park Desk** at the gate, a ticket booth with a striped roof. It shows the stars, the guests so far,
  how to play and what would make the park better. It has the park's upgrades page and **Mend the park**, which
  builds every block again.
* **Guests** (`ocean:park_guest`, the aquarium's visitor model) come while a player is near. They watch the dolphins,
  ride the wheel, play on the Splash Pad, and kids go down the slide and swim to a ladder. Guests pay on their way out:
  4/6/9/13/18 Sand Dollars for 1-5 stars, +1 if they rode the wheel and +2 if they slid. A guest comes every 60-90 s
  at 1 star and every 32-50 s at 5 stars, with at most 2-5 in the park at once. That is steady money, not a lot.

## Upgrades (Water Park Desk)

| Upgrade | Price | What changes |
|---|---|---|
| Wheel Lights | 450 | blinking bulbs on the wheel's rims, glowing gondola roofs, lantern posts, sea lanterns in the platform and boardwalk |
| Splash Pad | 700 | a coloured tiled floor with 12 nozzles that shoot jets of water |
| More Dolphins | 600, 1500 | Pearl (a second dolphin, half a lap behind), then Little Fin (a baby that follows its mum) |
| Dolphin Hoops | 1000 | two striped hoops over the lagoon; the dolphins leap high through them |
| Water Slide | 1800 | a striped tower with a ladder; step onto the top and slide down a chute into the lagoon |
| Big Splash Bucket | 2600 (needs the Splash Pad) | a giant bucket on a frame over the pad; every 45 s it rings, tips and pours |

Points: the wheel 10, each dolphin 6, lights 6, splash 8, hoops 8, slide 12, bucket 12. Stars come at 1, 14, 30, 46
and 62 points. The park as bought scores 16 (two stars). Everything bought scores 74 (five stars). A lagoon without
water counts no dolphins and no hoops.

## Where (plan coordinates, `tools/ocean/waterpark_plan.py`)

* The boardwalk runs along (3..9, z 25), then (9, z 26..27). z 25 is the one row off the dock's side with no
  fishing lines over it. x 9 runs beside the Fish Restaurant's railing.
* The park covers x 9..34, z 27..60. That is outside `shack.FOOTPRINT`, so the parts have their own allowed box in
  `shack.WIDE`. The site checker (`findSite`) and the shack's box are not changed.
* The site is clear of every fishing line (the plan's `check()` proves it), of the Crew Boat's mooring and lane
  (x 2..6, z 34..57), and of every other part in the plan, whatever a world has bought.
* No boss can be called at the park. Bosses have no fixed arena: they come up wherever they are called, and the
  lagoon (4 deep) or the sea under the deck would otherwise do for Big Pinch. So boss.js asks `addCallBan` hooks
  first: neither the caller nor the spot may be within `WP.NO_BOSS` (12) blocks of the park's box.
* deepsea.js leaves the park as it is. The ray it measures each column with hits the deck, the rim or the lagoon's
  concrete floor, none of which is natural sea floor, so those columns are KEEP. The sea floor next to KEEP columns
  slopes away from them, so stilts are never undercut.
* Parts: `wp_walk`, `wp_base`, `wp_lights`, `wp_splash`, `wp_slide`, `wp_bucket`. They are built only by
  waterpark.js: when the park is bought, when an upgrade is bought, by Mend, and again if the shack is built
  somewhere else. If the park's ground is not loaded, the build waits until somebody comes near.

## How it works

Everything that moves is a mob that waterpark.js moves every tick, the same way rides.js does it.

* The wheel is one mob at the axle. Its `ocean:angle` property turns the wheel's bone.
* The gondolas are teleported round the axle (gondola k is at the plan angle 90 - 45k - angle). Players ride them as
  rideables; guests are teleported onto a seat.
* The dolphins follow a precomputed track, a stadium loop with leaps and dives (`LOOP` / `LOOP_HOOPS`, one row a
  tick). They pitch nose up or down as they jump.
* The slide's seat follows `SLIDE`, one row a tick, built by the plan with a speed limit of 0.45 blocks a tick.
* The bucket's `ocean:tip` property tips it.

Every park mob carries `ocean:wp` = its tag. Every second, while a player is within 72 blocks, the mobs are made to
match what is bought.

Particles: `ocean:park_spray` (the sprinklers, falling), `ocean:park_fountain` (the nozzles, a jet up),
`ocean:park_pour` (the bucket) and `ocean:park_splash` (landing in water). They all use the drop texture
`textures/ocean/particle/park_drop`.

## Not seen in the real game yet

The pictures are from `tools/preview_ocean_waterpark.py`. Nobody has yet watched the models move in the real game,
seen the particles, heard the sounds or felt the rides. The things to check by eye:

* that the gondolas stay level under their pins
* that the dolphins' pitch looks right
* that the bulbs blink

Tests: `tools/test_ocean_waterpark.py`.
