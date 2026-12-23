# Kids' rides at the Aquarium

The young designer asked: *"is there any way to make the slide more smooth as well as adding more rides for kids?"*

So the old copper-staircase slide is now a **smooth slide**, and there are **four new rides** to buy.

## How to play

| Ride | Where | Price | How |
|---|---|---|---|
| **Smooth Slide** | ground floor, kids' corner (two lanes, x -15..-12, z 21..22) | free, comes with every aquarium (old worlds get it by themselves) | Climb the ladder and walk off the tower onto the yellow chute, or tap the slide. You sit down and glide down. |
| **Jelly Trampoline** | Play Floor, x -14..-12, z 14..16 | 400 | Stand on the pink jelly pads. BOING! Hold sneak to stop bouncing. |
| **Rocking Whales** | Play Floor, two whales at x -16 and x -14, z 21..22 | 500 | Tap a whale to sit on it. It rocks to and fro. Sneak to get off. |
| **Seahorse Carousel** | Play Floor, x -20..-16, z 14..18 (pole at -18, 16) | 900 | Tap a seahorse to ride it. Round and round, bobbing up and down to a music-box tune (Twinkle Twinkle). Sneak to get off. |
| **Giant Slide** | out of a door in the Play Floor's sea-side wall (x -13, z 23) | 1200 | Walk out of the door onto the little platform and step onto the rainbow chute. It runs all along the outside of the aquarium, round a U-turn and down to a deck by the water. The back door (x -17, z 23) leads back into the ground floor by the mat. |

You buy each ride once, at the **Aquarium Desk -> Rides** page, with the shack's Sand Dollars. Until the desk has that button you can use `/scriptevent ocean:rides`. The four new rides are on the Play Floor (or start there), so they need the **Play Floor** first.

You can always get off a ride by sneaking. A seat nobody sits on goes away by itself, so nobody can get stuck. If you get off a slide while you are high up, you float down gently (Slow Falling). Nothing on any ride can hurt anyone: the trampoline throws you about 2.5 blocks up, which is less than the 3 blocks it takes to get hurt by a fall.

## Numbers (tools/ocean/rides_gen.py)

| | Smooth Slide | Trampoline | Whales | Carousel | Giant Slide |
|---|---|---|---|---|---|
| price | 0 | 400 | 500 | 900 | 1200 |
| visitor points while it works | 0 (the aquarium already counts its slide: LIKE.SLIDE 4) | 3 | 3 | 5 | 6 |
| a kid who has a go pays on top | 0 (the aquarium's KID_TIP already covers the slide) | 1 | 1 | 2 | 3 |

Why these numbers:

- **Prices.** They sit among the aquarium's own upgrades (Play Floor 1800, Sky Gallery 3000), so a ride is a treat you save up for, not a must.
- **Points.** All four rides together add 17 points, about half a star at the top end (stars at 1, 15, 35, 60, 100 points). They help, but the creatures in the tanks stay the main thing.
- **Tips.** Small, like the slide's 2. They are a "thank you" from the kids.

Other numbers (`R` in rides_gen.py): the bounce (`BOUNCE` 0.55, about 2.5 blocks), how fast the carousel turns (`SPIN` 50 degrees a second), the whales' rocking (`ROCK` 14 degrees, `ROCK_TIME` 1.6 s), and how long a kid's turn is (`HOPS`, `ROUNDS`, `KID_ROCK`).

## How the smooth slide is smooth

- **Shape.** Each slide is a centre line, seen from above: straight pieces, plus a level half-circle for the Giant Slide's U-turn. Its height along the line is eased in and out (smoothstep). Every pixel column of the chute gets the height of the nearest point of the centre line, so the chute is made of 1-pixel steps, with no turned boxes anywhere. Each different block-sized piece becomes its own custom block (`ocean:slide_s1..6`, `ocean:slide_g1..31`). Pictures: `rides_slides.png`.
- **Riding.** You sit on an invisible seat (`ocean:ride_seat`). The script moves the seat to the next place on the path every tick. The path is worked out beforehand in Python (`rides_gen.track`) from a little physics model:
  - a slope pulls you along by how steep it is (`G`);
  - rubbing slows you all the time (`F`), with more of it in the U-turn (`TURN_F`);
  - a top speed (`VMAX`);
  - a soft stop: you are never faster than a gentle brake would allow before the end.
- **Result.** The smooth slide takes about 1.85 s (top speed 5.3 blocks a second). The Giant Slide takes about 4.7 s (top 7.5). Both start slowly, get faster, then slow down. Pictures: `rides_profile.png`.
- **Kid visitors** are moved along the very same path, without a seat.

## Where things are (plan coordinates, tools/ocean/rides_plan.py)

- **Smooth slide** (part `ride_slide`): lanes along z 21.5 and z 22.5, from the tower's edge (x -12, y 3) to the mat's edge (x -15, y 1.06). A rider carries on over the mat to x -16.4. It fills the cells the old copper slide used, so the aquarium's own checks (`PLAN.slide`) still see a working slide.
- **The smooth slide mends itself** (2026-12-18; the family's slide had all its blocks gone): if its squares are empty, or hold the old copper slide (a mend cut short when the game closed), for 8 looks in a row (about 8 s, with a player near), rides.js builds `ride_slide` again. It never builds over anything else, so a block somebody put there stays; it does this at most 3 times a session. The landing mat's carpets belong to the aquarium, so only the desk's Mend puts them back.
- **Giant Slide** (part `ride_giant`):
  - the annex covers x -22..-14 in z 24..26, plus x -13..-12 in z 24..25 only (z 26 at x -13..-12 is the boats' waiting room);
  - the chute runs along z 24.5 from 7.0 down to 3.5, round a level U-turn (x -22..-20), back along z 26.5 down to 1.06, and level on to x -13;
  - riders get up at (-13.5, 1, 25.5).
- **Jelly Trampoline** (part `ride_trampoline`): `ocean:jelly_pad` blocks, 5 px high, x -14..-12, z 14..16 at y 7.
- **Seahorse Carousel** (part `ride_carousel`): the pole `ocean:carousel_pole` at (-18, 16), y 7..10, a red-and-white wool canopy at y 11, a round carpet floor and four lanterns. The four `ocean:seahorse_ride` mobs circle (-17.5, 16.5) at radius 1.6.
- **Rocking Whales** (part `ride_whale`): light-blue carpets under two `ocean:rocking_whale` mobs, at (-15.5, 21.8) and (-13.5, 21.8), facing -z.

## Kid visitors (wired into aquarium.js's hooks)

- **Which rides.** A kid visitor's plan gets one or two of the rides that work and that they can reach (`KID_RIDES`). The Giant Slide always comes last of them.
- **The smooth slide.** The aquarium's own slide steps become smooth-slide steps. The kid walks to the ladder, climbs it, lines up at a free lane and goes down the very path players ride. They still pay the aquarium's `KID_TIP`.
- **A ride step.** The kid walks to the ride's square and has a go. If the ride is busy they wait a moment, up to `TRIES` times, then do something else. They pay the ride's tip at once.
- **The Giant Slide.** The kid goes out of the Play Floor's door, slides down, then walks round the deck and comes back in at the back door.
- **Grown-ups** don't go on the rides.
- **The Aquarium Desk** has a **Rides** button, and the rides' points count in the aquarium's stars (only while something is on show, like every other point).

## Tested on the test server (tools/test_ocean_rides.py)

The test server (BDS) uses a flat world and a simulated player. These things pass:

- **The smooth slide:**
  - it is built with the aquarium, once into an old world, and again after a mend;
  - it mends itself when its blocks are gone or a mend was cut short, but not over a block somebody placed;
  - stepping on or tapping sits you down;
  - the ride, sampled every tick, always goes forward, never jumps (at most 0.27 a tick), and is faster in the middle than at both ends;
  - you get up on the mat and the seat goes;
  - you can get off on the way down.
- **Buying:** each ride costs its table price and can be bought only once, and nothing can be bought before the Play Floor.
- **The rides work:**
  - the trampoline throws you about 2 blocks up again and again, you land unhurt, and sneaking stops it;
  - the carousel goes round at radius 1.6 with you on it, bobbing;
  - the whales rock about ±14° and come to rest;
  - the Giant Slide is smooth through the U-turn (at most 21° of turn a tick, top 7.5 blocks a second);
  - getting off high up gives Slow Falling and you land unhurt.
- **Kids:** a kid has a go on every ride.
- **Housekeeping:** stray mobs and seats are swept, /reload doubles nothing, and there are no content-log errors.

The latest pass/fail counts are in the report to the lead.

## NOT seen in the real game yet

Nobody has looked at these in the game. Please check them:

- **How the slide pieces look** (all `ocean:slide_*` blocks). Above all, check the Giant Slide's U-turn: it relies on the game mirroring a block model's x. The straight pieces look the same either way round, but a wrong U-turn would show its rails on the wrong side.
- **How high a rider sits** on the slide seat, on a seahorse and on a whale (`SEAT_UP`, `SEAHORSE_SEAT`, `WHALE_SEAT`, `SEAT_SEAT`). The test measures the height, but nobody has looked at it.
- **Whether a riding player's camera glides smoothly**, or judders as the seat is moved every tick.
- **The seahorse and whale models in the game**, and the whale's tipping (the `pitch` bone on `q.target_x_rotation`).
- **The sounds:** the music box (note.bell), "wheee" (mob.bat.takeoff), boing (mob.slime.big).
- **The carousel canopy and lanterns**, and the door out of the Play Floor and the back door on a real (not flat) world.
