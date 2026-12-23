# The Old Boat Port, the Old Boat and the Boat Shop

The idea (in the son's words): *"You can build an old boat port for 5 planks and two gates, like a small dock for an
old slow version of the stock boat but that seats four."* And later: *"Can you add some boat types? Old canoe,
new canoe, flotation raft, raft with motor, raft with flotation rescue device, old fishing boat with an old net
hanging off and a small room, a new version of the same?"*

## How to play
1. **Craft an Old Boat Port**: two fence gates on top, planks below (any wood, but both gates the same kind):

   ```
   G . G
   P P P
   P . P
   ```
2. **Stand at the water's edge, looking out over the water, and use it**: tap the shore in front of you, or tap
   the water. A small, old wooden dock (3 wide, up to 5 long) is built out over the water. It has stilts, fence
   posts, a lantern at the end, and the **Boat Port Post** at the land end. The **Old Boat** waits at the end of
   the dock, facing out to sea.
   - No water in front of you? Nothing happens and you keep the item ("Stand on the shore and face the sea!").
   - A puddle that is too small, or a spot right on top of another Old Boat, is refused in the same way.
3. **Get in**: tap the boat. Four people fit. Whoever gets in first sits at the front and **steers**: the boat
   turns the way the captain looks and rows forward while they press forward. If the captain gets out, the next
   one moves to the front. Sneak to get out.
4. **Tap the post** for its menu: it says where the boat is, and **Call the ... back** brings it back to the
   dock if nobody is sitting in it. If the boat is lost (far away, or gone), a new one comes.
   - **Boat Shop**: buy another kind of boat with the shack's Sand Dollars (the same money jar as the desk). A
     bought boat is yours for ever, for everyone in the world, and it comes straight to this dock.
   - **Boat Upgrades**: make every boat better (see "Boat Upgrades" below).
   - **Change boat** (once you have bought one): pick which of your boats waits at this dock. The boat there now
     sails away (only if nobody is sitting in it). Big boats need more water round the dock: if the water is too
     small for it, you're told so and nothing changes.
5. The boat can't be broken by punching, arrows, fire or lava. Breaking the **post** gives you the Old Boat Port
   back and takes its boat away (unless someone is in it); the dock's planks stay.

## The boats
Every boat: steered by whoever sits in the captain's seat (seat 0: the front, or by the motor), can't be broken, floats, workers may ride too. Speeds
are measured on the test server (part 7), the table's wish in brackets. The game's own boat does about 8.

| Boat | Price | Seats | Speed (blocks/s) | Perk |
| --- | --- | --- | --- | --- |
| Old Boat | comes with every port | 4 | 3.96 (4) | |
| Flotation Raft | 30 | 4 | 2.0 (2) | steady: no bobbing on waves |
| Old Canoe | 40 | 2 | 3.0 (3) | narrow |
| Raft with Rescue Ring | 120 | 4 | 3.0 (3) | steady; pulls swimmers aboard |
| New Canoe | 250 | 2 | 6.97 (7) | the fastest |
| Raft with Motor | 400 | 4 | 6.0 (6) | steady; putt-putt and smoke puffs |
| Old Fishing Boat | 700 | 6 | 3.0 (3) | its net catches a net creature every 40 s of sailing |
| New Fishing Boat | 1500 | 6 | 6.0 (6) | its net catches every 20 s |

### Flotation Raft (`ocean:raft`)
Five logs side by side, lashed with three ropes, four barrels underneath and one spare barrel on top. 2.4 blocks
square, four seats (two in front, two behind). It doesn't bob on the waves (`simulate_waves` off): a steady
platform to fish from. Very slow and the cheapest.

### Old Canoe (`ocean:old_canoe`)
A narrow, patched, weathered canoe, 3.5 blocks long, two seats one behind the other. The front paddler's one paddle
dips side to side while it moves.

### New Canoe (`ocean:new_canoe`)
Shiny red with a white stripe and varnished trim, two seats, two paddles (front and back, out of step). The
fastest boat.

### Raft with Motor (`ocean:motor_raft`)
The raft with a little red outboard motor at the back. The captain sits at the back by the motor. While it moves
with someone aboard: the propeller spins, the motor shakes, and every half second a smoke puff and a "putt" (a
low note, two pitches in turn). Stops when the raft stops.

### Raft with Rescue Ring (`ocean:rescue_raft`)
The raft with a post at the front corner, an orange-and-white life ring hanging from it and a coil of rope. **Perk:**
a player who has been in the water (not in a boat) for 2 seconds within 7 blocks of it (measured flat, so someone
sinking right next to it counts too) is pulled onto a free seat: a big **"Rescued!"** title and a splash. Someone who
just got out of a boat isn't pulled straight back in for 10 seconds (so you can still go for a swim). Workers aren't
rescued: they don't drown (they're invulnerable) and they follow you into boats on their own.

### Old Fishing Boat (`ocean:old_fishing_boat`)
A big, weathered blue boat, 5.6 blocks long: a deck, a stepped bow, rails, a little wooden wheelhouse at the back
with a window, a roof and a ship's wheel (the captain sits in it), a lantern, a spare barrel and a tyre on the
side. An old torn net hangs over the side from a pole and sways. Six seats. **Perk:** while it sails at sea
with a player aboard, every 40 seconds of moving its net catches a net creature (`rollCatch("net", ...)` with the
boat's place, so boat-only creatures count) and gives it to a player aboard (taking turns), like any catch: it
goes in the bag and the Fish Book. Standing still doesn't count.

### New Fishing Boat (`ocean:new_fishing_boat`)
The same boat freshly painted white with blue and red stripes, a white wheelhouse with a blue roof, a radio mast
with a blinking red light on top, red and green side lights, a searchlight, and a bigger, cleaner green net with
floats. Twice as fast, and the net catches every 20 seconds.

## Boat Upgrades
The son asked: *"Can you also add a way to upgrade your boat?"* The **Boat Upgrades** page of the Boat Port Post's
menu sells three upgrades. Like the shack's upgrades they are paid from the shack's money jar, shared by everyone,
and saved with the shack's upgrades (`upgradeLevel("boat_engine")`, `"boat_finder"`, `"boat_nets"`). They work on
every boat, the ones you have now and the ones that come later. The page shows each one's level, its next price
and what it does; buying shows a title and plays the level-up sound, and is refused with "Not enough Sand Dollars"
or "already as good as it gets". No new controls: they all just work.

| Upgrade | Price | What it does |
| --- | --- | --- |
| Fix Up the Old Boat | 80 / 200 / 400 / 700 / 1200 | Old Boat levels 2-6 (below) |
| Faster Engine | 200 / 500 / 1000 | every boat 20% / 40% / 60% faster on water |
| Fish Finder | 500 | fishing from a boat: +1 Luck of the Sea; a sonar ping and a hint when the captain stops over deep water (until 2026-12-14 over warm water too: every sea has every fish now) |
| Bigger Nets | 400 / 900 | the fishing boats' nets catch 1.5x / 2x as often (Old: 40 -> 27 -> 20 s, New: 20 -> 13 -> 10 s) |

Measured on the test server (blocks/s, part 8; the wish in brackets):

| Faster Engine | none | 1 | 2 | 3 |
| --- | --- | --- | --- | --- |
| Old Boat | 3.94 (3.96) | 4.77 (4.75) | 5.53 (5.54) | 6.38 (6.34) |
| New Canoe | 6.97 (7.0) | 8.19 (8.4) | 9.65 (9.8) | 11.20 (11.2) |

- **Faster Engine**: every boat entity has four component groups, `ocean:engine_0` .. `ocean:engine_3`, each with
  its own `minecraft:underwater_movement` (`engine_values()` in `boat_gen.py`: the boat's own value times how much
  more the measured curve needs for the faster speed), and an event of the same name that swaps them. `boat.js`
  fires the event on every loaded boat when the level changes, on every new boat (`newBoat`: new ports, Call back,
  Change boat), on boats that are summoned or load again (`entitySpawn` / `entityLoad`), and checks every boat in
  the 5-second sweep. Each boat remembers the level it has in its dynamic property `ocean:engine`.
- **Fish Finder**: `catch.js` `contextAt` adds the luck when the player (or worker) is in a boat; the rod and the
  Fishing Net add their own luck on top. (Workers' catches set their own luck, so it doesn't count for them.) The
  ping (`fishFinder` in `boat.js`): a boat with a player captain that has stopped, over deep (8+ blocks) or warm
  water; once per stop, at most every 10 s (`FINDER_PAUSE`), and only after sailing 8 blocks (`FINDER_MOVE`) from the
  last ping. Action bar: "Fish Finder: deep water here! Big fish swim down there." (or "warm water", "deep, warm
  water") and two soft `note.pling` beeps.
- **Bigger Nets**: `netSeconds(kind)` = the table's `net` (or `netevery`) divided by 1.5 or 2.

### Fix Up the Old Boat
The son's design: *"level 2 rusty propeller boat, level 3 it gets a lamp that turns on, level 4 the propeller is
clean, level 5 the whole boat is cleaner, level 6 it has a clean net that dunks in and the boat has two steel
propellers"*. One level for every Old Boat in the world (saved as `boat_fixup` = levels bought, 0-5; the boat's level
is one more). Each level keeps what the ones before gave it.

| Level | Price | Looks | Speed wished (measured) |
| --- | --- | --- | --- |
| 1 | comes with every port | oars, an old sooty lantern that doesn't work | 3.96 (3.94) |
| 2 | 80 | a rusty little motor on the stern; its propeller spins while moving | 5.0 (5.02) |
| 3 | 200 | a lamp on top of the post (green cap): dark glass by day, glowing at night | 5.0 (4.98) |
| 4 | 400 | the motor and propeller are clean shiny metal | 5.75 (5.74) |
| 5 | 700 | the clean skin: fresh varnished boards with a white band, no patches or slime | 5.75 (5.74) |
| 6 | 1200 | two steel motors and propellers; a clean green net with yellow floats on a boom over the side, dunking into the water and up again every 4 s; it catches like the fishing boats' nets, every 30 s of sailing (Bigger Nets divide it) | 6.5 (6.53) |

With Faster Engine 3 on top: level 6 did 10.47 (wished 10.4): the engine multiplies the level's speed.

How it works:
- **One entity**, `ocean:old_boat`, with two entity properties (client_sync): `ocean:level` (int 1-6) and
  `ocean:lamp` (bool). `boat.js` `tune()` sets the level (and the speed event `ocean:speed_<level>_<engine>`) on every
  Old Boat whenever the level or the engine changes, and on every boat that is made, summoned or loads again.
- **The look**: every part is a bone of one model (`boat_models.old_boat`); its own render controller
  (`controller.render.ocean.old_boat`) shows the bones of the level (`OLD_BOAT_SHOW`: Molang on `q.property`), picks
  the clean skin from level 5 (`old_boat_clean.png`: the same boxes painted by `old_boat(clean=True)`), and draws the
  lit lamp's glass with `entity_emissive_alpha` (the glass pixels have alpha 0, which that material draws at full
  brightness). Pictures of every level: `boat_old_boat_l2` .. `_l6` (the Upgrades page shows the next one).
- **The lamp's light**: from level 3, at night (`isNight`: time 13000-23000) the lamp is switched on and a
  `minecraft:light_block_15` is put in the AIR one block in front of the boat's middle, 1.5 above it (or one higher;
  never anything but air). Every 0.5 s it moves with the boat (the old one is taken away first). Every light block put
  down is remembered in the world property `ocean:boat_lights`; it is taken away when day comes, when the boat is
  gone, fixed down below level 3, or not seen (also after the world was closed and opened again, once that place is
  loaded). Only light blocks are ever taken away.
- **The net**: `hasNet(kind)` is true for the fishing boats and for the Old Boat from level 6 (`level_net` 30 s), so
  it goes through the same `netCatch`.

### Where a boat waits
Every boat waits `back + 0.2` blocks past the end of the dock (`moor` in the table): the Old Boat 1.5, canoes about
2, rafts 1.6 (motor raft 2.0), fishing boats 2.6. "Change boat" checks there is water (and air above it) where
the whole boat would be. A new dock is refused if it would cover another port's boat, including a big one.

## Files
| What | Where |
| --- | --- |
| Item, recipes, post block, the boat table, entities, shop pictures, `scripts/boats_table.js` (generated) | `tools/ocean/boat_gen.py` -> run `python tools/make_ocean.py` |
| The boat models, skins and animations | `tools/ocean/boat_models.py` |
| Building the dock, the menus, the Boat Shop, calling the boat, remembering ports and bought boats, perks | `behavior_pack/scripts/boat.js` |
| Tests | `tools/test_ocean_boat.py` (needs the test server) |

Other scripts use `boatOf(entity)` from `boat.js`: any of our boats a player or worker is sitting in (or
undefined); `oldBoatOf` is the same function under its old name. `boatKind(boat)` gives the boat's row of the table
(`key`, `name`, `seats`, `speed`, `perk`...), and `boat.typeId` is its entity id (`ocean:raft`...). Every boat has
the entity family `ocean_boat` (and its own key as a family). The catch system uses `boatOf` for boat-only creatures.

## Numbers to tweak
| Number | Where | Now | Notes |
| --- | --- | --- | --- |
| Prices, speeds, seats, sizes, perks | `boat_gen.py` `BOATS` | see "The boats" | the speed in blocks/s is turned into `minecraft:underwater_movement` from the measured points in `MEASURED` |
| Old Boat speed on water | `boat_gen.py` `BOATS[0]["water"]` | 0.045 = **4.0 blocks/s** | |
| Rescue | `boat.js` `RESCUE_RANGE`, `RESCUE_AFTER`, `RESCUE_PAUSE` | 7 blocks, 2 s in the water, 10 s after leaving a boat | |
| Net | `boat_gen.py` `net` per boat | 40 s / 20 s of sailing | Bigger Nets divide it |
| Boat Upgrades | `boat_gen.py` `BOAT_UPGRADES` | see "Boat Upgrades" | prices, `faster` (engine), `luck` (finder), `more` (nets), what each level says |
| Old Boat levels | `boat_gen.py` `BOATS[0]["levels"]`, `level_net`; `boat.js` `LAMP_LEVEL`, `OLD_NET_LEVEL` | speeds 3.96 / 5 / 5 / 5.75 / 5.75 / 6.5; net 30 s; lamp from 3, net from 6 | what shows at each level: `boat_models.OLD_BOAT_SHOW` |
| Fish Finder pings | `boat.js` `FINDER_PAUSE`, `FINDER_MOVE` | 10 s, 8 blocks | |
| Speed on land | `boat_gen.py` `LAND_SPEED` (`minecraft:movement`) | 0.012 = 0.5 blocks/s | it only creeps, so a stranded boat can be wiggled back into the water |
| Seats | `boat_gen.py` `seats` per boat | Old Boat: captain front, two side by side in the middle, one at the back | `[side, up, forward]` in blocks; seat 0 steers |
| Who may ride | `boat_gen.py` `RIDERS` | `player`, `ocean_worker` | |
| Dock length | `boat.js` `DOCK_LONG` / `DOCK_MIN` | 5 / 2 | shorter in small water; it needs 3 more squares of water for the boat |
| How far the water may be | `boat.js` `REACH` | 5 blocks in front of you | |
| Dock planks | `boat.js` `PLANKS` | spruce 60, dark oak 22, pale oak (sun-bleached) 9, sunken half boards 9 | |

## Cheats (for grown-ups and tests)
- `/scriptevent ocean:boat here`: build a port in front of you (no item needed)
- `/scriptevent ocean:boat call`: call the nearest port's boat back
- `/scriptevent ocean:boat menu`: open the nearest port's menu
- `/scriptevent ocean:boat buy <key>`: buy a boat with the shack's money (keys: `raft`, `old_canoe`, `rescue_raft`,
  `new_canoe`, `motor_raft`, `old_fishing_boat`, `new_fishing_boat`); `/scriptevent ocean:money 1000` adds money
- `/scriptevent ocean:boat own <key>`: have a boat without paying (`own none` forgets every bought boat)
- `/scriptevent ocean:boat use <key>`: put one of your boats at the nearest port
- `/scriptevent ocean:boat netevery <seconds>`: the nets catch that often (0 = as the table says; Bigger Nets still
  divide it)
- `/scriptevent ocean:boat buyup <upgrade>`: buy the next level of a Boat Upgrade with the shack's money (`engine`,
  `finder`, `nets`), the same code as the menu
- `/scriptevent ocean:boat upgrade <upgrade> [level]`: set a Boat Upgrade's level for free (no level: one more);
  `upgrade fixup 4` makes every Old Boat level 4
- `/scriptevent ocean:boat forget`: forget every port and take their boats away
- `/scriptevent ocean:debug dump`: the `boat` part lists ports, boats, riders and the last thing that happened

## How it was built (and why)
- **A data-driven boat, not the game's boat.** I tried both on the test server. A custom entity with
  `"runtime_identifier": "minecraft:boat"` (the game's own boat physics) takes four riders. But its speed is built
  into the game: no component changes it. A simulated player also can't paddle it, or the game's own boat, so it
  could not be measured either. The Old Boat is a rideable "mob" instead: `minecraft:input_ground_controlled`
  (the front seat steers, like riding a horse), `minecraft:buoyant` (it floats and bobs), and a slow
  `minecraft:underwater_movement`. Its speed was measured with a simulated player driving it.
- **It can't be broken**: a `damage_sensor` lets no damage through except falling out of the world; it has
  knockback resistance and is fire immune. `/kill` still removes it, and Call back then makes a new one.
- **One boat per port.** Each boat remembers its port (entity dynamic property `ocean:port`), and each port
  remembers its boat (`ocean:boat_ports`, a world dynamic property holding JSON). Every 5 seconds, boats whose
  port is gone, or whose port has a newer boat, are taken away if empty. A newer boat appears when you call while
  the old one was too far away to be loaded. With someone sitting in it, such a boat becomes a free boat instead.
  Summoned boats (no port) are left alone.
- **Models**: every boat's model and skin are drawn by code in `boat_models.py` (boxes, painted pixel by pixel; no
  game textures borrowed). The net's holes are see-through (`entity_alphatest`). All boats share one render
  controller and one animation file; `v.row` (how fast it goes) drives oars, paddles and the net's sway, `v.run`
  (moving or not) the propeller and motor. The shop pictures are drawn from the models.
- **Bought boats** are a world dynamic property (`ocean:boats_owned`, a list of keys), shared by everyone. Each
  port remembers which kind of boat waits there (`type` in its record; no type = the Old Boat).
- The dock only puts blocks into air, water and small plants; it never breaks anything that is there. Logs,
  slabs and the lantern get their states set (upright logs, bottom slabs, standing lantern), and fences need none.

## Checked on the test server (`tools/test_ocean_boat.py`, 300 checks)
- the item; all 12 recipes exist and are unlocked (one per kind of wooden fence gate; gates have no item tag)
- using the item facing the sea builds the dock as planned (deck, stilts down to the sea floor, fences, lantern,
  post with its sign facing the land), one boat moored past the end facing out, and uses up one item; tapping the
  shore does the same; facing north into a canal builds a dock pointing north
- refused, item kept: no water in front, a tiny pond, a dock over another port's boat
- four riders fit, a fifth does not, a cow can't; the first in sits in front; `oldBoatOf` works
- it floats, empty and with four riders (it bobs between 0.27 and 0.43 below the top of the water block)
- **speed on water: 3.96 blocks/s** (about half the game's boat's ~8 blocks/s, as the Minecraft Wiki gives it:
  not measured here). On land: 0.53 blocks/s. Steering: looking south turns it south. When the captain gets out,
  the next rider moves to the front and steers.
- tapping the post opens its menu; Call back brings the boat home, refuses while someone sits in it, makes a new
  boat after the boat was removed or `/kill`ed; six sword hits and script damage do nothing
- breaking the post drops the Old Boat Port and takes the empty boat away; a post that vanishes is forgotten
- part 7, every bought boat: the shop refuses a boat you can't afford, one you already have and an unknown one; buying
  all of them costs 1780; you can't put a boat you haven't bought at a port; "use" puts it at the dock (the old one
  sails away), the right distance past the dock and facing out to sea; it floats (rafts bob less than 0.15); all
  its seats fit and one more rider doesn't; everyone sits in a different place; `boatOf` gives it and its type;
  the catch system's `contextAt` says `boat: true`; its speed on water (the table above); it stays afloat while
  moving; the motor raft puffs while moving and stops puffing when stopped; the fishing boats' nets catch while
  sailing (sped up to every 2 s for the test) and not while still; the rescue raft pulls a player in the water
  aboard, not again straight after they got out, but after 10 s it does; the plain raft doesn't; changing boat is
  refused while someone sits in it; the New Fishing Boat doesn't fit a short canal ("small") but the New Canoe does
- part 8, Boat Upgrades: refused without money and when maxed (nothing paid), each level's price taken, the levels
  saved with the shack's upgrades; the Faster Engine's speed measured at every level for the Old Boat (the boat
  already at the dock changes at once) and the New Canoe (within 15% of the wish); a boat that comes later has it
  too (Change boat, Call back after the boat was lost, a new port's Old Boat, a summoned raft: its
  `underwater_movement` read back); back to level 0 it slows down again. The Fish Finder: +1 luck in `contextAt`
  from a boat, none on the dock or without it; one ping when stopped over deep water, none while sitting still,
  "warm water" at a new spot only 10 s after the last, none over shallow, cold water. Bigger Nets: the net seconds
  for both fishing boats, and the time between two catches measured while sailing (`netevery 3`: 3 s, 2 s, 1.5 s)
- part 9, Fix Up the Old Boat: refused without money, each level's price, saved; at every level the Old Boat at the
  dock has the level (`ocean:level`) and speed (`underwater_movement`) at once, and its measured speed (table above);
  level 6 + Faster Engine 3; only Old Boats have a level; a called-back, a new port's and a summoned Old Boat come at
  level 6; the level-6 net (30 s, 15 s with Bigger Nets 2) catches while sailing (sped up) and not when still, and
  level 5 has no net; the lamp: off and no light block by day; at night `ocean:lamp` is on and one light block is in
  the air at the lamp; it moves with the boat (the old one goes); it goes when day comes, when fixed down to level 2,
  when the boat is removed; glass where the light would go stays glass (no light) and the light comes once it's gone
- no content-log errors about the boat

## NOT checked (try these in the real game)
- How the **Old Boat's levels look** in the game: the rusty and clean motors, the spinning propellers, the clean skin,
  the net dunking, and above all whether the lit lamp really glows (`entity_emissive_alpha` with alpha-0 glass is how
  the game's own glowing mobs do it, but no client was run). The pictures in `boat_old_boat_l2..l6.png` come from our
  own renderer. The light block's light itself was checked (it is there, and gone again), not how bright it looks.
- The **Boat Upgrades** page itself (form buttons), its icons (the engine and Fish Finder pictures are drawn by
  `boat_gen.py`), the title, the sonar beeps and the action-bar hint: the tests buy through `/scriptevent
  ocean:boat buyup` and read the pings from the dump. Whether a fast boat (11 blocks/s) still steers nicely.
  That the rod's catch really uses the Fish Finder's luck: the test checks `contextAt`, which the rod uses.
- How it all **looks**: the boat models and skins (only seen in preview pictures drawn by our own renderer),
  the oars and paddles, the spinning propeller, the blinking mast light, the swaying net, the smoke puffs, the
  shop pictures, the post, and whether riders sit nicely on the benches (seat heights were worked out, not seen).
- How the "putt" (`note.bd`) sounds, and the "Rescued!" title.
- The Boat Shop and Change boat pages: simulated players can't press form buttons, so the tests use
  `/scriptevent ocean:boat buy` / `use`, which call the same code.
- How steering **feels** with a real keyboard, controller or touch screen. The server test drives it the way a
  simulated player can (look + "forward"); a real player's game predicts the ride itself, as with a horse.
- The menu itself: simulated players can't press form buttons, so the test calls the same code through
  `/scriptevent ocean:boat call`.
- A worker in the boat: there was no worker yet. `boat.js` checks every second: if a worker sits in the
  captain's seat and a player sits behind it, the workers get out and straight back in, so the player steers.
  Untested.
- Using the item by tapping the water itself (`minecraft:liquid_clipped`), and the post's interact button on
  touch screens.

### The Boat Port grows with the Old Boat
Asked for after the Old Boat's levels: *"have the port upgrade every time the boat upgrades"*. Every Old Boat level
(2-6) builds something new at every Boat Port (`boat.js` `PORT_STEPS`, words in `boat_gen.py` `PORT_LEVELS`):

| Level | Built | Where (a = squares out, r = right, up from the deck) |
| --- | --- | --- |
| 2 | spruce slabs in the deck -> spruce planks; a second lantern | (end, post side, 2) |
| 3 | lamp post: fence, redstone lamp, inverted daylight detector (lights itself at night) | (0, other side, 2-4) |
| 4 | dark oak / pale oak boards -> spruce planks; spruce log stilts -> stripped spruce logs | deck, stilt columns |
| 5 | gate: a fence on the Boat Port Post, a stripped-log beam across | (0, post side, 2-3), (0, 0, 3) |
| 6 | the middle boards -> iron blocks; a standing bell on the beam | (a, 0, 0), (0, 0, 4) |

- A port remembers the level it is built to (`lv` in `ocean:boat_ports`; none = 1). `raisePort` builds the missing
  steps in order: at once when the level is bought (`setBoatUpgrade`), for a new port (`buildPort`), and in the
  5-second sweep for a port that was not loaded then. The level never goes down.
- The dock's shape is worked out from the saved post and boat spot (`dockOf`), so ports from older worlds upgrade too.
- Existing blocks are only swapped when they are the dock's own kind, and new ones only go into air, so a player's
  own building on a dock is kept. Nothing is built past the dock's end: the boats' mooring room stays free.
- Faster Engine, Fish Finder and Bigger Nets do not change the port: only the Old Boat's level does.
- **Ladders are looked after** (`hangLadders`): after every level, and once for every port (`lad` in
  `ocean:boat_ports`), a dock's missing ladders and their stilts are put back - only into air or water. A world whose
  shack and port were built before docks had ladders (the family's first big world, found 2026-12-06: no ladders at
  all, and level 2 had mended the half boards that were the only low step out of the water) gets them when it is
  loaded. `shack.js` `fitLadders` does the same for the shack dock's four ladders (`site.ladders`, and again whenever
  a port changes).
- Tested: `test_ocean_boat.py` part 9 (every level's blocks, the lamp by night and day, a new port at level 6, the
  other ports), `test_ocean.py` (the shack's own port).
