# The Sea Garden: farming under the sea

The ask (2026-12-06): *"Can you also add farmable seaweed, kelp, sea grapes, and some other underwater crops"*

## How to play
1. Buy **Sea Garden** at the Shack Desk. The **Tool Stand** now has a **Seed Box**: free cuttings (4 of a kind at a time).
2. Swim down and **tap the sea floor** holding a cutting. It is planted on the spot (sand, gravel, dirt, clay, mud or
   stone - on a bump, at the foot of a rock, or in place of seagrass). Sea Beans are different: plant them on the
   beach, on the sand right next to the sea.
3. The plant grows through four looks - **a new cutting, young, growing, ripe** - in 5 to 12 minutes. It keeps growing
   while you are away fishing.
4. **Tap a ripe plant** to pick it: the crop goes in your bag and the plant grows back (from "young": a bit quicker
   than the first time). Tap one that isn't ripe and it tells you how long it still needs - nothing is lost.
5. Sell the crop at the **Fish Crate** (tap it holding the crop, or "Sell everything"). The Market Stall makes sea
   plants sell for more too.
6. The Catch Book has a **Sea Garden** page: every plant you have grown, how many you picked, where it grows, and a
   true fact. The first picking of each kind pays a little bonus (5 Sand Dollars).

Changed your mind about where a plant should be? **Break it**: you get the cutting back to plant again (and its crop,
if it was ripe). Breaking works on Giant Kelp's stem too: the base is what counts.

## The plants (`CROPS` in `tools/ocean/farm_gen.py`)
**2026-12-17: every sea plant grows in every kind of sea.** The family asked for all the fish in every type of ocean
(2026-12-14) and then said yes to the same for sea plants and sea friends. Before, Wakame needed a cold sea and
Mermaid's Wineglass a warm one, and Sea Grapes (warm), Nori and Giant Kelp (cold) grew 1.5 times faster in the sea
they "liked". Now no plant asks what kind of sea it is in, and so that nobody's garden got slower those three grow
faster everywhere instead: 8 -> 6, 8 -> 6 and 12 -> 8 minutes (a little slower than they were in "their" sea, a
quarter faster than anywhere else). What is left of "where": deep water (Dulse), water 4 deep (Giant Kelp), the
beach (Sea Beans). A plant planted before the change keeps the speed it was planted with. Older lines below that
talk about cold and warm seas are how it was.

| Plant | Where it grows | Ripe after | One picking | Price each | About per minute* | Fact |
| --- | --- | --- | --- | --- | --- | --- |
| Seaweed | any sea | 5 min | 2-4 | 1 | 0.8 | no roots: a holdfast like a little hand; air bubbles float it up to the light |
| Sea Lettuce | any sea | 6 min | 2-3 | 2 | 1.1 | each leaf is only two cells thick |
| Sea Grapes | any sea | 6 min | 2-3 | 3 | 1.7 | tiny bubbles that pop in your mouth: "green caviar" |
| Nori | any sea | 6 min | 1-3 | 3 | 1.3 | red-purple when it grows, dried into the green sushi sheets |
| Giant Kelp | any sea 4+ blocks deep | 8 min | 3-5 | 2 | 1.3 | grows half a metre in one day |
| Wakame | any sea | 10 min | 2-3 | 4 | 1.3 | the silky seaweed in miso soup |
| Dulse | deep water (6+ blocks above it) | 10 min | 2-3 | 4 | 1.3 | red catches the blue light deep down; fried, it tastes a bit like bacon |
| Mermaid's Wineglass | any sea | 12 min | 1-2 | 6 | 1.0 | each one is ONE giant cell, shaped like a tiny umbrella |
| Sea Beans | on the beach, right by the sea | 9 min | 2-4 | 3 | 1.3 | samphire, "sea asparagus": grows on salty beaches |
| Kelp (the game's own) | grows by itself | - | - | 1 for 4 | - | sea otters wrap themselves in kelp so they don't drift away while sleeping |

\* Sand Dollars a minute from one plant that is picked the moment it is ripe again (a picked plant regrows in 3/4 of
its time). The Seed Box has the first five with Sea Garden 1, the last four with Sea Garden 2.

**Sea Garden upgrade** (prices in `upgrades.py`, key `garden`; plants and speed in `farm_gen.py` `GARDEN`):

| Level | Plants at once | What else |
| --- | --- | --- |
| 1 | 8 | Seed Box: Seaweed, Sea Lettuce, Sea Grapes, Nori, Giant Kelp |
| 2 | 16 | Seed Box: Wakame, Dulse, Mermaid's Wineglass, Sea Beans |
| 3 | 24 | everything grows 1.25x faster |

Balance: a common fish is 2-10 Sand Dollars and bites about every 25 s (~12 a minute with a plain rod). Eight
plants picked on time make about 8 a minute, but only if you swim round tapping them all the time; a child who picks
the garden now and then between fishing gets "a nice steady extra". A full level-3 garden picked perfectly could
make ~30 a minute - about what an upgraded rod (Lure III, Luck III) makes, for a 1850 Sand Dollar investment (150 + 500 + 1200) and lots
of swimming. To make farming pay less: raise `grow`, lower `price` or `crop`, or lower `GARDEN` plants.

## Choices I made (and why)
- **Where cuttings come from: a Seed Box at the Tool Stand**, free, like the other tools (4 of a kind; take more when
  you run out). Cuttings can't be sold, so free cuttings can't make money by themselves; the **garden cap** (8 / 16
  / 24 plants, like the 3 / 6 / 10 crab traps) is what keeps the money fair. The special-place plants are not
  hidden: you get their cuttings at level 2, and the challenge is finding a cold sea, a warm sea, deep water or the
  beach - just like the special fish. The Fishing Net bringing up cuttings was left out (see ideas).
- **Picking keeps the plant** (it grows back from "young"), like real seaweed farmers who cut their seaweed and let
  it regrow. A child doesn't have to replant after every picking, and a mis-tap can't lose a plant. Breaking a plant
  always gives the cutting back, so "a mistake costs nothing much".
- **Kelp**: the game's own kelp already IS a farmable underwater plant (plant it, it grows tall by itself, break it
  to pick it). Making a second "kelp" crop would have been confusing, so **the game's kelp is welcomed as it is**:
  the Fish Crate buys it and it is counted on the Sea Garden page (by how much you sold: the add-on can't tell a
  player's kelp from wild kelp before that). Wild kelp forests are huge and a whole column drops at once, so a
  Sand Dollar each would beat fishing: the crate buys kelp **4 for 1 Sand Dollar** (fewer than 4 stay in your bag,
  and the crate says why). For a showy "kelp crop" there is our own **Giant Kelp** (a real, different seaweed:
  golden-brown with air floats) that visibly grows **4 blocks tall**: a base on the floor and stalk blocks above it,
  one more for each look, with a crown of blades on top when it is ripe. Picking cuts it back to one stalk.
- **Seagrass is not a crop**: in the game it doesn't grow by itself, you need shears to pick it, and it is the
  dugongs' food (selling it would empty their meadows). A cutting tapped on seagrass simply takes its place.
- **Growth: a saved timestamp, not random ticks.** Each plant is a world dynamic property
  `ocean:farm:x,y,z` = "garden clock when planted, speed". The **garden clock** (`ocean:farm_clock`) counts the
  seconds the world has been running (it is not the time of day, so `/time set` and sleeping don't change it). How
  grown a plant is comes from the clock, so a plant keeps growing in an unloaded chunk; the block's tick (every 2-3 s,
  only while loaded) just brings its look up to date, and a tap or a break works it out from the clock first. A
  plant placed by a command (no record) is adopted at the look it has. Records of plants whose block is gone are
  forgotten when the garden is counted.
- **Refusals explain themselves** on the action bar ("that's a sea plant! It grows under water...", "Wakame only grows
  in cold seas", "Dulse grows in deep water: ... (here: 3)", "Your Sea Garden is full: 8 plants...") and the cutting
  stays in your hand. A tap holding a cutting on something that isn't ground (a chest, a door, glass) is left alone.
- Every sea plant needs **salt water** (a sea, beach or mangrove biome), like the sea creatures: rivers and ponds won't
  do. "Cold" / "warm" / "deep" mean the same as for catches (deep for plants: water ABOVE the plant).
- The crops are food (small amounts; not the wineglass), and they're `ocean:crop` tagged.

## Numbers to change (`tools/ocean/farm_gen.py`)
`CROPS` (where, likes, grow, crop, price, food, stand, look, fact), `KELP` (price, per), `GARDEN` (plants, speed per
level), `FARM` (cuttings 4, deep 6, tall 4, likes 1.5, new_bonus 5, check [40, 60] ticks), `STAGES` (0, 0.25, 0.6, 1:
when each look starts), `WILD` (the wild sea gardens: chance, depth, bumpy, shack, ripe, regrow, remember, seas).
Prices of the upgrade: `upgrades.py` (`garden`; one price per `GARDEN` row after level 0 -
the build checks this). The pictures are drawn by code (`draw_*`); `python -c "from ocean.farm_gen import preview;
preview('x.png')"` (run in `tools/`) draws every look of every plant big.

## Cheats
- `/scriptevent ocean:garden grow` - every sea plant is ripe at once
- `/scriptevent ocean:garden seeds` - 4 cuttings of every kind (even without the upgrade; planting still needs it)
- `/scriptevent ocean:garden list` - how many plants the garden has, and what you have grown
- tests: `/scriptevent ocean:debug farm skip 300` (the garden clock 5 minutes on), `farm fast 60`, `farm info x y z`,
  `farm tap x y z`, `farm take <key>`, `farm book <key>`, `farm check x y z <key>`, and the `farm` part of the dump

## What the tests check (`python tools/test_ocean_farm.py`, server_water 19450, about 3 minutes)
The upgrade (nothing without it; its price), the Seed Box (how many, which kinds at which level), planting with real
taps (sand, seagrass, a gravel bump, a stone pillar's top and foot, a shallow pool; refused: on the beach, half way up
a pillar, not salty, wrong sea, too shallow for dulse and giant kelp, sea beans under water / inland / on stone, a
full garden; glass is ignored; the cutting is used only when planted), every look at its time, the block tick alone,
"likes" and level-3 speed, picking (unripe: nothing lost; ripe: the table's range, back to young, Sea Garden count,
new-kind bonus once), Giant Kelp's stalks and crown (and a block in its way), a lonely stalk, breaking (cutting back,
crop if ripe, stalks gone, record gone), selling at the Fish Crate (plants, Market Stall, kelp bunches, catches exactly
as before), the Sea Garden page, `/reload` (plants, looks, records, clock), no content-log errors.
`--real` also plants on a COPY of the newest real world's sea floor round the shack's dock (`tools/ocean_real_copy.py`).

## Not seen in the real game (only the test server)
- **How every look of every plant looks under water** - the two crossed see-through cards (like seagrass), the colours
  in water and at night, and whether `alpha_test` shows both sides as expected. The preview picture is the only check.
- Giant Kelp's crown and stalks swaying... they don't sway (blocks can't), and how it looks next to the game's kelp.
- Tapping with an **empty hand** on a real phone / mouse: test players can't (they need an item). The block's own
  `onPlayerInteract` is there for that case as well as the usual tap event.
- The item pictures in the bag, the Seed Box and Sea Garden page menus (forms can't be opened by test players).
- How it feels to plant while swimming: the tap needs to reach the floor (deep water may need diving gear).

## Wild sea gardens
The ask (2026-12-07): *"Can you also add some seed plant gardens, as prebuilt areas where some of the sea crops are
growing?"*

**What it became:** little old garden plots you come across on the sea floor out in the sea (`scripts/wildgarden.js`,
numbers in `WILD` in `tools/ocean/farm_gen.py`). Each is 7 x 7 and follows the real sea floor: a border of mossy
cobblestone / mossy stone bricks / cracked stone bricks set into the floor, three moss beds with little coarse-dirt
paths between them, and in the middle a short mossy stone brick wall post (1 high, 2 where the water is 10+ deep) with
a **sea lantern** on top, so it glows and can be spotted from a boat at night (the lantern is always 2+ blocks under
the surface). In the beds grow **7 to 10 plants of 2 or 3 kinds** (one kind per row), at least half of them ripe, the
rest young or growing. Everything except the plants is the game's own blocks, so the gardens stay if the add-on is
taken away.

Kinds a garden may have, in every kind of sea (`WILD["kinds"]`; until 2026-12-17 warm seas, cold seas and the
others each had their own short list): Seaweed, Sea Lettuce, Sea Grapes, Nori, Giant Kelp (4+ deep), Wakame, Dulse
(6+ water above), Mermaid's Wineglass.

No Sea Beans (they are beach plants). **Picking is for everybody**, Sea Garden upgrade or not, exactly like a garden
plant: the crop goes in the bag, it counts on the Sea Garden page, the first of a kind pays the bonus, and the plant
grows back. Tapping one that isn't ripe says "Wild ... is still growing - come back later!". Breaking one is like
breaking any sea plant (its cutting, and the crop if ripe) - so a wild garden is also a place to find cuttings.

**Where:** only in ocean biomes, on natural sea floor (sand, gravel, dirt, clay, mud, stone ...), with 4 to 22 blocks of
water above it, the floor going up and down no more than 2 blocks inside the plot, nothing else in the way (no planks,
bricks, glass, coral blocks, magma ... in the floor or the water just above it; seagrass and kelp are cleared away), and
not within 40 blocks of the Fishing Shack. That is the sea floor **as the game made it** (an ordinary ocean is 12-17
deep): the garden is built first, and then the add-on digs the sea deep all round it (`deep_sea.md`). A garden is not
plain sea floor, so the digging leaves it alone - **it ends up on top of an underwater hill**, 12 or so blocks under
the surface, with the deep sea (35+) on every side. A deep ocean (30 deep to begin with) has none.

**How the world makes them:** the deep-sea pass (deepsea.js, `onSeaChunk`) calls `tryWildGarden(dim, cx, cz)` once
for each sea chunk near a player, **before it digs in that chunk or any chunk next to it** (with the digging switched
off: once the chunk is loaded). "Once" is remembered in the world (`ocean:sea_offered:...`). A hash of the chunk's
place says at once whether that chunk may have one (`WILD.chance` = 1 in 25: about 5 chunks within 80 blocks of you
get a look, and in the tests about half of those had a spot that fits; it was 1 in 10 while gardens could only be on
the coast's shelf; the same every time); for those, up to 9 plot middles in the chunk are looked at (one ray each) and up to 3 are looked
at fully (49 rays), and the first that fits is built (about 10 ms). The plot always stays inside the chunk, a block from
its edges. The dice for the garden's kinds and looks come from the same hash.

### Choices I made (and why)
- **A wild plant is the same block with the state `ocean:wild`**, not a new block: it looks and picks the same, and
  the farm code needs only a few "if wild" lines. It has **no saved record** (a world may have hundreds of gardens),
  never counts against the Sea Garden cap, and the garden clock doesn't touch it.
- **It grows by chance on its own block tick** (every 2-3 s while loaded, like the game's crops): one look at a time,
  with a chance that makes a picked plant ripe again in **4 minutes (Seaweed) to 6 minutes (Giant Kelp, Mermaid's
  Wineglass)** on average while you are near (`WILD.regrow`, scaled by each plant's own growing time). Far away it
  doesn't grow - fine for a place you visit. Giant Kelp's stalks follow its look as usual.
- **Kinds by row and mostly ripe**, so a garden looks planted (not random) and the first find is a reward.
- The world remembers the **last 100 gardens** (one small world property, `ocean:wild_gardens`) so the **Sea Garden
  page** can say where the nearest one is ("The nearest wild sea garden is about 230 blocks north-east of you").
  Before any is known it says that wild gardens grow out in the sea with a glowing lantern.

### Cheats
- `/scriptevent ocean:wildgarden here` - a wild sea garden on the sea floor under you (whatever the hash says; it
  still says why if it can't: "the sea is too deep here", "something is in the way" ...)
- `/scriptevent ocean:wildgarden near` - where the nearest wild sea garden is
- `/scriptevent ocean:wildgarden auto off` - no more gardens by themselves (`auto on`: again). The tests run with
  it off (and with the deep sea off) and build their gardens by command.
- tests: `/scriptevent ocean:debug wildgarden try <cx> <cz>` (what the world would do in that chunk), `wildgarden at
  <x> <z>`, `wildgarden rate 100`, `wildgarden hint`, `wildgarden forget`, `wildgarden chance 0.33` (more chunks, until the game stops), `farm wildfast 40` (wild plants grow 40x
  faster), the `wildgarden` part of the dump (asked, candidates, built, refusals by reason, the last result)

### What the tests check (`python tools/test_ocean_wildgarden.py`, server_water 19450, about 1.5 minutes)
The block state; the hash (about 1 in 25, the same as a Python copy, "no" chunks untouched); gardens in candidate
chunks (inside the chunk, border / beds / paths / post / lantern, 7-10 waterlogged wild plants of 2-3 kinds in rows,
kinds for an ordinary / warm / cold sea, no dulse 5 deep, half or more ripe, nothing saved per plant); picking without
the upgrade (crop, bonus, page, young again, still wild), an unripe tap, the "grow" cheat leaves them alone, breaking;
regrowth chances (4-6 minutes), regrowth by the block tick, wild Giant Kelp's stalks; the cap (wild plants don't count,
a planted one does); refusals (too deep, too shallow, land, not sea, planks, glass, bumpy, a garden already there, by
the shack); the cheats, the page line, /reload; no content-log errors. `tools/test_ocean_farm.py` still passes.
`tools/test_ocean_deepsea.py` (a real ocean) checks the rest: a garden built on the old floor is exactly as it was
after the sea round it was dug (lantern, beds, paths, the water over it) and stands on a hill; and further out,
gardens the world built by itself are whole, 4-22 deep, with deep sea round them.

### Not seen in the real game (only the test server)
How a garden on its hill looks to a diver, how far the lantern's glow can be seen from a boat at night, and whether
1 in 25 chunks feels like "some" (a kelp forest or a bumpy floor refuses). `/scriptevent ocean:debug dump` shows the refusals by reason after some exploring.

## For the Fish Restaurant (later, not built)
A dish can use the crops by item id: `ocean:seaweed`, `ocean:sea_lettuce`, `ocean:sea_grapes`, `ocean:nori`,
`ocean:giant_kelp`, `ocean:wakame`, `ocean:dulse`, `ocean:mermaids_wineglass`, `ocean:sea_beans` (and the game's
`minecraft:kelp`). The table is `scripts/farm_table.js`: `CROPS` (key, name, item, price, ...), `CROP_BY_ITEM`,
`CROP_BY_KEY`; in Python `tools/ocean/farm_gen.py` `CROPS` with `produce_id(c)`. All items carry the tag `ocean:crop`;
the edible ones `minecraft:is_food`. Sushi would want nori (+ a fish); miso soup wakame; a sea salad sea lettuce,
sea grapes and sea beans.

## Ideas for later
- The Fishing Net sometimes brings up a cutting of a plant that grows where you threw it (it says "Only seaweed..."
  when it catches nothing: that could become a Seaweed Cutting).
- (Wild sea gardens: built - see above.) A wild garden could sometimes have a chest with a few cuttings in it.
- Dugongs (sea friends) could eat Sea Lettuce and Sea Grapes too; a worker job "gardener" who picks ripe plants into
  the Crew Barrel.
- Plants that wilt if their water is drained (now they just keep growing).
