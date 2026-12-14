# Building Upgrades (the cabin, the Lighthouse, the Fish Restaurant)

Asked for by the young designer (2026-12-12): "more upgrades to different things. To all the buildings... And cool
upgrades for the other buildings too." Every upgrade changes how the building LOOKS and does something you can USE.
Nothing here hurts anyone or makes the game harder.

## How to play

Shack Desk -> **Building Upgrades**. The page lists the cabin, and the Lighthouse and the Fish Restaurant once you
have bought them (Shack Desk -> Upgrades). Pick a building, pick an upgrade, read what it does, "Buy it!". It is paid
from the shack's Sand Dollars and the builders put it up at once. Bought upgrades say **all done!**. Each building's
page also has **Mend these upgrades**: the builders put back every block of its upgrades (handy after an accident).

## The upgrades

| Building | Upgrade | Price (Sand Dollars) | What you see | What it does |
|---|---|---|---|---|
| Cabin | Upstairs Bedroom | 500 | A second storey: stairs inside along the dock-side wall, 4 beds, a rug, a bookshelf, lanterns, windows all round, a door out to a balcony over the deck (posts down to the deck); the roof moves up a storey | Sleep in an upstairs bed at night: everybody is **well rested**: +1 luck on every catch all the next day (until dark) |
| Cabin | Trophy Wall | 250 | The land-side wall inside becomes a dark board with 5 signs and 4 mounted creatures | Shows the family's Rarest Catch, Biggest Catch, Tiniest Catch and Newest Rare One (rarity Rare or better), each with its size and who caught it. A new Rarest (a new kind), Biggest or Tiniest pays a **15 Sand Dollar prize** |
| Cabin | Cosy Stove | 150 | An iron stove with a glowing fire window in the corner by the chests, a brick chimney up through the roof with a smoking campfire on top | Tap it: a hot fish supper for everybody within 8 blocks: full tummy, a bit of healing, **breathe and see underwater for 3 minutes**. Once a minute |
| Lighthouse | Brighter Lamp 1 / 2 / 3 | 300 / 600 / 1200 | 1: two more lamps inside the lamp room and lanterns on the roof's corners. 2: a glowing band of sea lanterns round the lamp room's floor. 3: the whole roof top glows | **+1 / +2 / +3 luck at night** (on top of the Lighthouse's own +1). At night a beam of light sweeps round over the sea (16 / 24 / 32 blocks long) |
| Lighthouse | Telescope | 400 | A brass telescope in the lamp room, a sign by the door | Tap it: what bites by the end of the dock right now (the 6 most likely, in %, and how often something Rare or better), which sea creatures swim near the Lighthouse; then a page of **every super-rare creature and where it lives** (Secret ones nobody has caught show as ???; warm / cold sea ones say "not your sea" when the shack's sea isn't) |
| Lighthouse | Fog Horn | 300 | A red horn with a brass mouth on the platform by the door, and a sign | Tap it: BWAAAMP! A **shoal** of sea creatures that live in your sea swims up at the end of the dock: 4-6 of one common kind and 2-3 others (rarer ones much likelier than on a rod; never rarer than Legendary). Watch them or harpoon them. Every 90 seconds |
| Restaurant | More Tables 1 / 2 | 250 / 500 | 1: two tables, four chairs and a lantern at the back (z 25). 2: two tables, four chairs by the kitchen (x 20) | Customers at once: 3 -> 4 -> 5, and they come more often (time between them x0.85, then x0.7) |
| Restaurant | Music Corner | 250 | A jukebox, a note block and a lantern in the back corner | While the restaurant is open and someone is near, the jukebox plays a little tune of its own (note particles). Customers **wait 1.5 times as long** before giving up |
| Restaurant | Ice Cream Stand | 350 | A pink-and-white striped ice cream cart with an umbrella, just inside the way in | Every customer who liked their meal (happy or fine) buys an ice cream on the way out: **a quarter of what they paid, at least 5** more Sand Dollars |

All the cabin's upgrades: 900. The Lighthouse's: 2800. The Restaurant's: 1350. Kind on purpose: catches sell for 2-60,
and the family says good things come too slowly.

## Where the blocks go (plan coordinates: x across, y up from the deck, z out to sea; tools/ocean/building_plan.py)

- **cabin_upstairs**: clears the old roof (x -7..7, y 4..16, z 2..14); floor y 4 over x -6..6, z 3..13 with a hole
  over the stairs (x 2..4, z 12); walls y 5..7; roof gable from y 8 (top y 15). Stairs (x 4 -> 1, z 12, y 1 -> 4,
  planks under). Railing (2..4, 5, 11) and (5, 5, 12). Beds: foot squares (-4, 5, 5) and (-4, 5, 7) heads toward -x,
  (4, 5, 5) and (4, 5, 7) heads toward +x. Balcony door (0, 5, 13); balcony x -3..3, z 14..15 at y 4, posts (±3, 1..3, 15).
  The ground floor keeps every bit of furniture, both doors and the side door at (6, 8); the dock door (0, 13) and
  the chests (-4, 12) and (-2, 12) stay reachable.
- **cabin_trophies**: dark oak board (x -5..-1 and 1..5, y 2..3, z 3); signs at y 3, z 4 for x -4, -2, 0 (header), 2, 4;
  the mounted creatures in front of the board at y 2 (x -4 rarest, -2 biggest, 2 tiniest, 4 newest).
- **cabin_stove**: stove (-5, 1, 12) facing +x, bricks (-5, 2..3, 12); **cabin_chimney_low** bricks (-5, 4..6, 12) +
  campfire (-5, 7, 12) (no Upstairs Bedroom); **cabin_chimney_up** bricks (-5, 4..10, 12) + campfire (-5, 11, 12).
  Buying the Upstairs Bedroom after the stove builds the tall chimney too.
- **lh_lamp_1**: sea lanterns (-12, 15, 7) and (-12, 15, 9), lanterns on the roof's corners (-15/-11, 17, 6/10).
  **lh_lamp_2**: sea lanterns round the lamp room floor's edge (y 13, x -15..-11, z 6..10).
  **lh_lamp_3**: sea lanterns (-14..-12, 17, 7..9) and glowstone (-13, 18, 8).
- **lh_telescope**: (-12, 14, 9) facing +z; sign (-10, 2, 6). **lh_horn**: (-10, 1, 10) facing +x; sign (-10, 2, 10).
  The Lighthouse door (-11, 1..2, 8), (-10, 1, 8) and the walk across (x -9, z 7..9) stay free; so does the spot by
  the ladder at the top.
- **rs_tables_1**: tables (13, 1, 25), (17, 1, 25); chairs (12/14/16/18, 25); lantern (15, 3, 25).
  **rs_tables_2**: tables (20, 1, 19), (20, 1, 23); chairs (20, 18/20/22/24). **rs_music**: jukebox (20, 1, 26),
  note block (19, 1, 26), lantern (20, 2, 26). **rs_icecream**: cart (12, 1, 16) facing -x.

buildings_gen.check() (run by make_ocean) checks: every chair can be walked to from the deck and faces a table, the old
chairs and the kitchen stations can still be reached, the cabin's spots, doors and ways are free, the stairs have head
room, and the Lighthouse's lamp room still has room to step off the ladder.

## How it works (scripts/buildings.js)

- Levels are saved in the world (`ocean:buildings`), not in the Shack Desk's upgrades. Each level builds its parts at
  once (shack.js `buildParts`); `addPartsWanted` adds them to the shack's list (a new shack builds them, and the
  check that a building is all there knows them). If a building is built again (`onShackBuilt` sees its base part
  without its upgrades), the upgrades are built again on top.
- Old worlds: nothing appears until it is bought. The upgrades are only offered for buildings the family has.
- The mounted trophies are `ocean:trophy_fish` mobs that wear the aquarium creature's model (no swimming), kept in step
  with what is saved every 2 seconds (strays and doubles are removed, missing ones put back).
- The restaurant's upgrades plug in through a small hook in restaurant.js (`setRestaurantExtras`: more chairs, more
  customers at once, shorter gaps, more patience, something when a customer leaves).
- Luck goes through luck.js `addLuck` (the Lighthouse's own +1 at night stays there).
- Cheats for grown-ups and tests: `/scriptevent ocean:debug buildings buy <key> | set <key> <n> | mend <building> |
  trophy <catch> <cm> [who] | horn [reset] | stove [reset] | telescope | rest [on|off] | list | info | signs | sync`.

## Tested / not tested

Tested on the server (tools/test_ocean_buildings.py on server_plains, 2026-12-13): the flat test world 51/51 (the
page's lists, prices, every block of every part, the ground floor untouched, walking up the stairs, a real sleep in
an upstairs bed, the rest's luck, trophies, prizes, signs and mounted mobs, the lamp's luck and beam, the Telescope's
report and guide, the Fog Horn's shoal and wait, every chair walked to and sat on, customers at once, the tune,
patience, ice creams, /reload, mending, a Lighthouse built again, no content-log errors). A copy of the family's newest
real world (`--real-only`) 24/24: every upgrade bought there lands as the plan says, no errors. test_ocean_restaurant.py
74/74 after the restaurant.js hook.

NOT seen in the real game (no screen here): how the four new blocks look (pictures of their
textures only), how the mounted trophies look on the wall (positions measured on the server, the look not seen), the
beam's sparkles, the Telescope's pages (a simulated player can't press form buttons: the report itself is tested), the
tune, and how the sleep message feels.
