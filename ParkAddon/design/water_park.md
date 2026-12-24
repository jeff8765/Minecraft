# Water Park

The family asked (2026-12-20): "a new Minecraft mod where you build and run a water park ... buy rides with dollars
and have guests come pay you dollars", and "start only with a baby pool and a newb check in station".

It is its own add-on (folder `ParkAddon`, names start with `park:`), so it can be used alone or in the same world as
the Fishing Shack. It reuses the Fishing Shack's people models and water drops through `tools/ocean/`.

## The game

* **Room to build** (`scripts/land.js`, asked for 2026-12-21). When the first player joins a brand-new world (younger
  than `PARK.LAND_NEW` ticks, no park), the builders make a flat field `PARK.LAND` blocks each way, slope its edges, and
  put the players and the world's spawn in the middle; the kits come after that. If something is built at the start (a
  village), or it is mostly sea or steep, up to four places 192 blocks away are looked at and the best one is taken.
  Buildings are never cleared; if every place has some, the land stays as it is. A flat world is left alone. Saved in
  `state().land`, so a game closed in the middle goes on with it. Test: `tools/test_park_land.py`.
* **The whole park stays loaded** while a player is within `PARK.ACTIVE` blocks (`land.js` `keepPark`, two ticking areas
  called `parkopen0/1`): the park is wider than most games keep loaded round a player.
* A new player gets two kits and the Park Guide: the **Newbie Check-In Station** and a **Baby Pool**.
* **Kits.** Everything is built from a kit item. Hold it and look at the ground: sparkles show the footprint (green
  fits, flames do not) and the action bar says why not. Tap the ground: the thing's entrance goes on the tapped square
  and it is built away from you. The builders clear plants, fill small holes and dig away small bumps. They refuse if
  something built is in the way, if it is within one square of another thing, or more than 72 blocks from the
  Check-In Station.
* **Dollars.** The park's money is shared by everyone in the world. It starts with $250 when the Check-In Station is
  first built. Guests pay the entry fee at the Check-In Station and a ticket at each ride or stand.
  **How fast the dollars come in** is one number: `PAY` in `tools/park/plan.py` (3 since 2026-12-21, because saving up
  took too long). Every ticket, entry fee, tip and catching reward is that many times the number written in the tables
  (`things/*.py`, `core_gen.py`, and the ticket columns of the other design notes). Prices are not changed by it.
* **The Check-In Desk** (tap it): dollars, stars, guests, one tip about what to do next; the shop (rides, food stands,
  decorations); My Park (every thing built: pack it up, mend it); a better Check-In Station; open or close the park;
  the Park Guide.
* **Guests** come while a player is within 104 blocks. They appear a little way off, walk to the Check-In Station, pay,
  then pick things to do, weighted by how much fun each is, and go home. They get hungry (a food stand fixes that),
  rest on Beach Chairs (and then stay for one more go), give up on a full ride after 14 seconds, and say so when there
  is nothing new to do. Tap a guest to hear what they think. A very happy guest leaves a $6 tip.
* **Stars.** Every thing adds its points (fun plus beauty; a second copy of the same thing half, later copies a
  quarter; decorations at most 120 in all). `STARS` lists the points for one to twenty stars (1, 14, 34, 62, 100 ... 640);
  `core_gen.py` `check()` makes sure each star can be reached with what the shop sells before it. A star the park
  never had is announced with the new things in the shop (`hud.js` `newStar`). More stars: guests
  come more often, more at once, and stay for more goes. A happy park gets up to a quarter more guests.
* **The Check-In Station** has five levels, bought at the desk and built round the same entrance square: Newbie
  ($6 entry, 8 guests at once), Ticket Booth ($300: $12 entry, 16 guests), Grand Entrance ($1500: $18 entry, 24 guests),
  Rainbow Entrance ($9000: $27 entry, 36 guests), Royal Palace Entrance ($25000: $39 entry, 48 guests).
* **Pack It Up** takes a thing down, puts the ground back and gives the kit back. **Mend** builds its blocks again.
* **Better levels.** A thing may have `up={"key": <next level>, "price": n}`. The next level is a thing of its own
  in group `start` (never sold). My Park -> the thing -> Make it better rebuilds it round the same entrance square
  and turn, keeping its guest count and takings (`desk.js` `upgradeThing`). The Check-In Station, the Cafeteria
  and the Park Gate work this way. The old level's own blocks (and its overhanging sign) are not in the new one's way.
* **The Main Gate** (a thing with `GATE={"level", "more"}`, one for a park: `ONLY="gate"`). Guests turn up outside
  it, walk through its opening (the square in front of it, then the one behind), and leave the same way
  (`guests.js` `gateOf`, `g.way`, `g.back`). `more` multiplies how often guests come and how many fit at once (`park.js` `gateMore`, `mostGuests`). If the gate cannot be walked
  through, guests come as they do without one.
* **Robbers** (`scripts/security.js`, numbers in `core_gen.py` `SAFE`). From two stars and $150 in the desk a raid
  comes every 200 to 320 seconds (the first after 150): one to three robbers (`park:robber`, script-moved like
  guests) appear 24 to 34 steps from the Check-In Desk and sneak to it. At the desk a robber fiddles for 2.5
  seconds, takes half the park's dollars and runs back. Caught (a player taps or hits him, or a guard gets him) he
  gives back what he carries. Gone with it, it is lost.
* **Defenses** are things with `GUARD={"radius", "rest", "mob"}`: the Guard Dog (8 blocks), the Security Guard
  (14), the Watch Tower (24, catches from its platform with a searchlight), the Royal Gate (12). The guard (the
  thing's `mobs[mob]`) runs at a robber who comes within `radius` of its post, catches him, walks back and rests
  `rest` seconds. A robber who is spotted freezes for a second and then runs slower, so guards catch what they see.
  A guard only helps if its post is near the Check-In Desk: the kit's hint, the thing's page and the desk's tip
  say whether it reaches (`security.js` `guardReach`). One raid takes half the dollars once, however many robbers
  reach the desk (`SAFE.ROB_ONCE`).
* **Kinds of robber** (`SAFE.ROB_KINDS`): plain; `fast` (3 stars); `sneaky` (4 stars: hidden 5 of every 7 seconds, `showOrHide`:
  he wears the see-through look at the end of `people.py` LOOKS, leaves dust puffs, and guards cannot spot him while hidden;
  once spotted he stays visible); `stealer` (5 stars: takes three quarters. After another robber's half he takes the rest up to three
  quarters of what there was, never more). From `GANG_STARS` a raid is the gang with chance `GANG_CHANCE`: `GANG_EACH` of every kind.
* **Thunder Legs and the Taser** (2026-12-23, asked for: "thunder legs, double the speed of fast legs who spawns when you buy the taser").
  `needs: "taser"`: he only comes to a park that has bought the Taser (`safe().taser`), the first one alone `TASER.thunder` seconds after
  (`firstThunder`). He has Fast Legs' speeds and takes `steps: 2` of them a tick, so he is exactly twice as fast. `bold`: a guard's shout
  does not freeze him, so a guard on foot mostly just chases him off. The Taser (`park:taser`, numbers `SAFE.TASER`) is bought once for the park (a lost
  one is free); `zap` catches the nearest robber within `reach` close to the line you look along; a sneak only if you look straight at him.
* **Sneaks** (from three stars; about 7 guests in 100, one in the park at a time) come in as guests in a long coat
  (`people.py` role "sneak") with a sword, an axe or a stink bomb. A park with an X-ray Machine (a thing with
  `XRAY={"light": (x, y, z)}`, `ONLY="xray"`) catches each one as he checks in ($45). Otherwise he walks to a ride,
  hangs about 14 to 22 seconds (tap him: caught, $30), then: sword - back to the desk, half the dollars, and he
  turns into a running robber; axe - the ride is `th.broken` (guests skip it, it smokes, the desk's tip says so)
  until it is mended; stink bomb - guests within 14 blocks run home unhappy and nobody new comes for 45 seconds.
* `guests.js` knows nothing of all this: `security.js` sets `hooks.plan`, `hooks.checkedIn`, `hooks.tapped` and
  `hooks.mayCome`, and moves a sneak through the guest state "act".

All numbers: `tools/park/core_gen.py` (`PARK`, `CHECKIN`, `STARS`, `SAFE`) and each thing's own entry.

## Files

| What | Where |
|---|---|
| numbers, words, shared blocks, kit items | `tools/park/core_gen.py` |
| how a thing is written | `tools/park/plan.py` |
| the things | `tools/park/things/*.py` (listed in `tools/make_park.py` `THINGS_FROM`) |
| the people | `tools/park/people.py` (poses: `POSES`) |
| build everything | `python tools/make_park.py` |
| saved state, money | `scripts/state.js` |
| where a thing's squares are, fits or not, building, packing up | `scripts/build.js` |
| the walk map and fields | `scripts/grid.js` |
| guests | `scripts/guests.js`, moving them: `scripts/people.js` |
| what happens at a thing ("brains"), its mobs and water effects | `scripts/rides.js`, `scripts/brains/*.js` |
| kits, the welcome, pack up, mend | `scripts/kits.js` |
| the desk's menus, better levels | `scripts/desk.js` |
| robbers, sneaks, guards, the X-ray's effect | `scripts/security.js` |
| birthday parties (numbers, words, song, table, confetti: `tools/park/party.py`; hats: `people.py` `HATS`) | `scripts/party.js` |
| tests | `tools/test_park.py` (core), `tools/test_park_*.py`; server helper `tools/park_bds.py` |
| script check (syntax, imports) | `python tools/check_park_scripts.py` |

## How guests walk

`grid.js` keeps a walk map: every square a guest can stand on, found by spreading out from the Check-In Station's
entrance, one step at a time, at most one block up or down. Squares covered by a thing are not on the map, except a
thing's `walk` squares (the Grand Entrance's archway). The map covers 80 blocks each way. It is made again when a
player places or breaks a block nearby, when something is built or packed up, and every minute. If nothing changed the
old one is kept; the fields to every entrance are worked out ahead, a little at a time.

To go somewhere a guest follows a field: the number of steps from every square to one goal square. A field needs no
block look-ups and is shared by all guests going to the same place. Guests are mobs with no game brain: the script
moves them a little every tick.

A thing whose entrance square is not on the map is "lost": guests skip it and the desk's tip says so.

## Adding a ride

1. Write a module `tools/park/things/<name>.py` with `THINGS = [thing(...), ...]` (see `plan.py` for every field and
   `things/starter.py` for examples). A thing has its own squares: x across, z from the front row to the back, y up
   from the ground (y 0 is the ground's top layer; you stand at y 1). The entrance square is in front of it.
2. Pick a brain: `spots` (guests go in and play at one of the `spots`), `rest`, `stall`, `none`, or write your own in
   `scripts/brains/<name>.js` with `addBrain` (the brain's functions are listed at the top of `scripts/rides.js`) and
   list the file in the module's `BRAINS`.
3. If it has models of its own, give the module a `build(pack)`; numbers for its script go in `table_js()`.
4. Add the module's name to `THINGS_FROM` in `tools/make_park.py`, run it, run the tests.

A private copy for working on one module while others change:
`python tools/make_park.py --things starter,<name> --addon _work/park_<name>`, and `ParkServer(addon=...)` in the test.

Rules that keep things working together:

* Names start with `park:` (blocks, items, mobs, particles); geometry `geometry.park.*`; animations
  `animation.park.*`; textures under `textures/park/`.
* A thing's own mobs are made with `spawnMob(th, id, name, at, yaw, props)` (or listed in `mobs`), so they carry the
  thing's tag and are taken away when it is packed up. A brain's `setup` is called every 3 seconds while the park
  runs: it must not make a second copy of a mob that is already there (`mobNamed`).
* Guests on a ride are moved with `people.js` (`glide`, `place`, `face`, `setPose`, `say`). A brain's `step` returns
  true only when the guest is back on the entrance square (`backToEntrance`).
* Everything must work for all four turns of a thing (`pt`, `at`, `yawOf`, `worldDir` in `build.js`).
* Hiding a bone in a render controller does not hide the bones that hang from it: name each one
  (`python tools/check_hidden_parts.py`). All guests carried a sandwich until 2026-12-21.
* Our own blocks never drop themselves (`blocks.add` sees to it).

## The modules

| Module | Things | Notes |
|---|---|---|
| `starter` | Check-In Stations, Baby Pool, Sprinkler, Beach Chairs, Lemonade Stand (retired), Palm Tree, Flower Bed, Lamp Post | this file |
| `slides` | Little Slide, Twister Slide, Lazy River | [slides.md](slides.md) |
| `pools` | Swimming Pool, Diving Pool, Hot Tub, Wave Pool, Ice Cream Stand and Snack Bar (retired), six decorations | [pools.md](pools.md) |
| `big` | Splash Pad, Big Splash Bucket, Dolphin Lagoon, Ferris Wheel | [big_rides.md](big_rides.md) |
| `kids` | Trampoline, Rocking Whales, Carousel, Playground Slide, Rainbow Slide (the Fishing Shack aquarium's rides) | [kids.md](kids.md) |
| `coasters` | Spiral Slide, Loop Coaster, Tall Water Coaster (needs `slides`) | [coasters.md](coasters.md) |
| `cafeteria` | Cafeteria, Big Cafeteria, Food Court and their eight add-ons (all the food the shop sells) | [cafeteria.md](cafeteria.md) |
| `security` | Guard Dog, Security Guard, Watch Tower, X-ray Machine, Park Gate, Grand Gate, Royal Gate (content only: the rules are in `security.js`) | [security_things.md](security_things.md) |
| `thrill` | Swinging Pirate Ship, Bumper Boats, Splash Drop Tower, Volcano Slide, Spinning Octopus, Sky Coaster (needs `slides`, `coasters`) | [thrill.md](thrill.md) |
| `more` | seven walk-in places (Foam Party ... Rainbow Castle), four food stands (retired), seven decorations | [more.md](more.md) |
| `lightspeed` | Lightspeed Water Coaster (needs `slides`, `coasters`, `thrill`) | [lightspeed.md](lightspeed.md) |
| `deepsea` | Deep Sea Coaster (needs `slides`, `coasters`, `thrill`, `more`) | [deepsea.md](deepsea.md) |
| `tower` | Giant Slide Tower: four slides on one tower, after a photo (needs `slides`, `coasters`). Each slide is a LANE: a pretend thing the "slide" brain plays; `brains/tower.js` shares the guests out | top of `things/tower.py`, picture: `tower_preview.png` |
| `tubes` | nine closed tube slides, thirteen tubes (needs `slides`, `coasters`); every tube is a lane, `brains/tubes.js` shares the guests out and runs the races | [tubes.md](tubes.md) |
| `parking` | Parking Lot, Big Parking Lot, Parking Lot and Bus Stop: `PARKING.room` more guests fit (`park.js` `mostGuests`); the cars and the bus are `brains/parking.js`, which brings guests through `guests.js` `hooks` (coming, byCar, toCar) | top of `things/parking.py`, picture: `parking_preview.png` |
| `hotel` | Splash Hotel, Wave Hotel, Royal Splash Resort (shop page "Hotel") | [hotel.md](hotel.md) |
| `shops` | Souvenir Cart, Gift Shop, Gift Emporium, Snowy Gift Shop, the shops at fifteen rides' exits, Supply Store (shop page "Gift shops and supplies") | [shops.md](shops.md) |
| `winter_hills` | Tumble Tube Hill, Ski Lift & Slalom, Avalanche Express (zone "winter": the winter park, see [winter.md](winter.md)) | [winter_hills.md](winter_hills.md) |
| `winter_play` | Build-a-Snowman Yard, Human Curling, Shake-Me Snow Globe, Yeti Toss | [winter_play.md](winter_play.md) |
| `winter_town` | the three Lodges with Mittens, three food places, six decorations, and what happens in the valley (`brains/winter_magic.js`) | [winter_town.md](winter_town.md) |
| `winter_ice` | Penguin Fishing Holes, Penguin Disco Rink | [winter_ice.md](winter_ice.md) |
| `winter_sky` | Husky Sled Dash, Snowflake Flyer | [winter_sky.md](winter_sky.md) |
| `winter_food` | three more food places (needs `winter_town`) | [winter_food.md](winter_food.md) |

(`winter_lodge_stub` and `winter_stub` are plain stand-ins for tests, never in the game.)

Each has its own test (`tools/test_park_<module>.py`, on a private copy with only that module);
`tools/test_park_robbers.py` tests the robbers', sneaks' and gate's rules; and
`tools/test_park_all.py` builds every thing in one park, measures the dollars a minute at three stages of the game
and checks every ride gets guests. Measured 2026-12-21, with every ticket, fee and tip three times what it was (`plan.py` `PAY`; the son found money too
slow): the start (Check-In + Baby Pool) earns about $67 a game minute (it was $22), a small two-star park about $128,
the old 47 things with the Grand Entrance and the Royal Gate (five stars) about $708, and the full twenty-star park with
the Royal Palace Entrance about $1900. The dearest thing ($30000) is then 16 minutes' takings. A birthday party adds
$75 and $30 a star. With 74 guests at once the server kept its full 20 ticks a second. With the Parking Lot and Bus Stop as well (91 fit, 100 with a birthday party) it earned about $2600 and still kept 20 ticks. `--start` and `--full` run the
two halves of the test, which can go at the same time on two servers. In that park's raids (three robbers each) a Guard Dog, a Security Guard and a Watch Tower built
across the walkway from the Check-In Desk lost no dollars; the same guards built 28 blocks away stopped nothing.

**Thin ground.** A pool digs down, and a flat world's ground is only 3 blocks thick over the bottom of the
world. Where a plan would dig deeper than there is ground, it is built shallower (`build.js`: `lowOf`, `squash`):
its bottom layer (the floor) goes on the lowest layer of the world, the layers that do not fit are left out, and
`pt()` keeps everything that moves above the floor. Packing up puts the bedrock back. Only the Diving Pool and
the Dolphin Lagoon (5 down) are made shallower in a default flat world. With less than 3 blocks of ground a dug
thing is refused. Test: `tools/test_park_thin.py`.

## Not seen in the real game yet

Everything so far was checked on a test server with test players, not by eye. To look at in the real game:

* the kit's sparkles and the action bar hints
* guests walking (smooth? facing the right way?), their words over their heads, the "+$1" when they pay
* the swimsuits, and the splash, swim, sit and eat poses (pictures: `guests_looks.png`, `guests_poses.png`, drawn by
  our own code from the same model)
* the Check-In Desk, ride sign and food counter blocks; the treats' pictures; the kit icons
* every moving model: slide chutes, rubber rings, the wheel and its gondolas, the dolphins, the bucket, the wave
* particles and sounds (a wrong sound name plays nothing and gives no error)
* a real player's empty-hand taps (test players had to hold an item) and sneaking to get off a ride
* the Taser in the hand, its line of sparks and sounds, Thunder Legs' lightning clothes, and whether he is easy enough to zap
* robbers and sneaks: the masks and coats, the "Catch!" tap, whether a robber is easy enough to tap while he
  runs (he runs 3.3 blocks a second, a player sprints 5.6), the warning in the middle of the screen, Rex running
  and barking, the Watch Tower's line of sparks, the X-ray Machine's beeps, the stink bomb's green cloud
* the "Make it better" page (tests use the `upgrade` debug command), the Cafeteria's counters and tables, guests
  eating sitting down, the three gates at full size and guests walking through them
* the coasters' tracks and boats (do the boats tilt the right way?), how riders sit in them; the Spiral Slide's
  chute is 3042 boxes, which may be slow to draw on a weak tablet
* the Carousel's music, the Trampoline with a real player
