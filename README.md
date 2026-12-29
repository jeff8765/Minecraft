# Our Minecraft Bedrock add-ons

| Add-on | What it is |
| --- | --- |
| [End Adventures](EndAddon) | New places, mobs and gear in The End (this page, below) |
| [Ant Colony](AntAddon/README.md) | Be an ant |
| [Fishing Shack](OceanAddon/README.md) | Fishing, sea creatures, boss battles and an aquarium |
| [Water Park](ParkAddon/README.md) | Build and run a water park, with a winter park too |
| [Trampoline Park](BounceAddon/README.md) | Build and run a trampoline park, and bounce on everything |
| [Hamster Habitat](HamsterAddon/README.md) | Build rooms and tubes, take care of hamsters and keep robbers away |

# End Adventures — a Minecraft Bedrock add-on

## How to try it
1. Run `.\tools\deploy.ps1` (copies the packs into Minecraft).
2. In Minecraft: Create New World -> Behavior Packs -> activate **End Adventures (Behavior)**
   (the resource pack comes along automatically). Creative mode makes testing easy.
3. Find the **Ender Sword** in the creative inventory under Equipment -> Swords,
   or type `/give @s endx:ender_sword`.
4. After changing anything, run deploy again and re-open the world.

Tip: Settings -> Creator -> turn on **Content Log GUI** so the game shows errors on screen.

### Quick test commands (world needs cheats on)
| Command | What it does |
| --- | --- |
| `/function end` | Go to The End, above the main island (any world) |
| `/function end_jungle` | Finds the nearest Voidwood jungle and takes you there |
| `/function end_village` | Finds the nearest End Village (lands you in the village square) |
| `/function end_cave` | Finds the nearest End Cave (lands you inside it) |
| `/function end_stone_fields` | Finds the nearest Void Stone field (spires, boulders and glowing crystals) |
| `/function end_plains` | Finds the nearest End Plains (open meadows of purple End Grass) |
| `/function end_lake` | Finds the nearest End lake (teal End Water) and lands you on its glowing beach |
| `/function end_mountain` | Finds the nearest Endstone Mountains (where Void Crystals grow) and puts you high up on one |
| `/function end_kit` | Gives **everyone** the Celestial sword, pickaxe + axe, End Bow, arrows, Endurn, 64 Void Crystals, Endurn armor, Enderite sword, pickaxe + armor, gems, skeleton eggs (only items they don't already have) |
| `/function end_sites` | Lists the jungles, villages, caves, Void Stone fields, End Plains, End lakes and mountains the finder remembers |
| `/function end_warmup_off` / `end_warmup_on` | Turn the quiet background search off/on |

The finders work in **any world seed**, and they **remember** what they find (saved in the world):
- The first search looks through the outer End one patch at a time (usually a few seconds) and
  remembers every jungle, village, cave and Void Stone field it sees on the way, so later searches are instant.
- Villages remember themselves when they first load (when their villagers appear).
- While someone is in The End, a quiet background search checks one new patch every 30 seconds
  until it knows 3 of each. `/function end_warmup_off` / `end_warmup_on` to switch it.
- Use a finder again to go to the **next** remembered site, so you can tour them all.
- If a remembered site was destroyed (trees chopped, cave dug out), it's skipped and forgotten.
- `/function end_sites` lists what's remembered.
- Mountains are different: the finder already knows where every range is (same sum as the world
  generator), so `/function end_mountain` never has to search. It just skips ranges that would be out over the void.

You get a few seconds of slow falling when you arrive. Code: `behavior_pack/scripts/end_finder.js`
and `scripts/sites.js`.

## Voidwood Jungle (The End)
Giant purple-bark trees with glowing teal leaves grow in groves on The End's outer islands,
on patches of teal End Moss. The main dragon island is left alone.
- New blocks: Voidwood Log, Voidwood Leaves, Voidwood Planks (1 log -> 4 planks), End Moss.
- Voidwood Planks work like normal planks for crafting tables, sticks, wooden tools, chests, bowls and shields
  (recipes `behavior_pack/recipes/*_from_voidwood.json`).
- Groves only appear in **newly explored** End chunks, so use a new world or fly somewhere new.
- Tested world seed `20261031`: dense groves around x=1224 z=56, x=1016 z=-984, x=-1160 z=24.
  In the End: `/tp @s 1224 120 56` (creative mode so you can fly).
- Change how tall/wide the trees are in `behavior_pack/features/voidwood_giant_tree.json`,
  and how common groves are in `behavior_pack/feature_rules/voidwood_grove_rule.json`
  (`"denominator": 4` means 1 in 4 chunks gets a grove; bigger number = rarer).
  Groves and Void Stone fields skip End Plains chunks (the long `iterations` line; see End Plains).
- `python tools/test_in_server.py` generates End terrain in a local test server and counts the blocks.
- Glowing **Void Vines** hang from the small trees' leaves and down the giant trunks.

## End Skeletons
Purple skeletons with glowing teal eyes that live in the Voidwood jungle. They climb up to hang
under the leaves and vines, slide along above you, then **drop down to surprise you** and start shooting.
- They appear on End Moss near you now and then (at most 4 nearby, none on Peaceful); see `scripts/end_animals.js`.
- Hit one while it's hanging (or chop its leaves) and it falls. With no one around, it climbs back up.
- 25% chance to drop the **End Bow** when you kill one (more with Looting). Arrows from the
  End Bow make whatever they hit float up for 2 seconds.
- Test it: in creative, stand under a Voidwood tree, use the **End Skeleton Spawn Egg** (or
  `/summon endx:end_skeleton`) on the ground under the leaves, then walk a few blocks away and back.
  `/give @s endx:end_bow` to try the bow.
- Tweak the ambush in `behavior_pack/scripts/end_skeleton.js` (`SLIDE_SPEED`, `NOTICE_RANGE`, ...).
- `python tools/test_skeletons.py` checks the climb-slide-drop in the test server.
- They show up on their own in Voidwood jungles on the outer islands (not near the dragon island,
  not on Peaceful): every 20 seconds there's a chance one appears 18-36 blocks from you, up to 4
  nearby. Tweak in `behavior_pack/scripts/end_animals.js` (`SKELETON_CHANCE`, `SKELETON_CAP`, ...).
  `python tools/test_skeleton_spawns.py` checks it (takes about 5 minutes).

## End Caves
Hollow caves with branching tunnels inside The End's outer islands (never the main dragon island).
Some have a hole up to the surface; others open out the side of an island.
- **Endurn Ore** (blue, smelts into Endurn Ingots), **Enderite Ore** (dark purple, rare; smelts into
  Enderite Ingots) and **Celestial Gem Ore** (glows, drops 1-2 Celestial Gems) line the cave walls.
- 9 Enderite Ingots = Block of Enderite; 9 Celestial Gems = Block of Celestial Gems (glows).
- Tested seed `20261031`: a cave at `/execute in the_end run tp @s -36 44 -1177` (you land inside it; gems are on the west wall).
- Caves only form in **newly explored** End chunks. How common: `"denominator": 5` in
  `behavior_pack/feature_rules/end_cave_rule.json`. Ore mix: `features/end_cave_ore_pick.json`.
- `python tools/test_caves.py` counts ores and prints side views of caves in the test server.
- Celestial Gems are the **rarest** ore (rarer than Enderite).

## Void Stone Fields
Rocky patches on The End's outer islands (never the main dragon island) where the End stone turns
into dark purple-black **Void Stone**, with boulders, small rocks, tall stone **spires** (some
tapered with a wide base, some leaning) and a few glowing **Void Crystals**.
- Blocks: Void Stone, Polished Void Stone, Void Stone Bricks, Chiseled Void Stone Bricks. A few Void Crystals grow
  here too, but most are up in the **Endstone Mountains** (see that section: they are money now).
- Recipes: 4 Void Stone (2x2) -> 4 Polished; 4 Polished (2x2) -> 4 Bricks; 2 Bricks stacked -> 1 Chiseled.
  The stonecutter turns Void Stone (or Polished, or Bricks) into the fancier ones 1 for 1.
- Mines fastest with a pickaxe; every Void Stone block drops itself.
- Tested seed `20261031`, in the End: `/tp @s -57 75 -1201` (a big field with lots of spires),
  also x=1146 z=-36, x=-1222 z=31, x=-982 z=908. Or `/function end_stone_fields`.
- Fields only form in **newly explored** End chunks. How common: `"denominator": 8` in
  `behavior_pack/feature_rules/void_stone_field_rule.json` (1 in 8 chunks; groves are 1 in 4 but smaller; bigger = rarer).
  Field size: `features/void_stone_patch.json` (`horizontal_radius`) and `features/void_stone_field.json`
  (`iterations` = how many patches per field). What grows on it and how often:
  `features/void_stone_decor.json` (weights) and `vegetation_chance` in the patch.
  Spire heights: `features/void_stone_spire_top.json`, `_base.json`, `_leaning.json`.
- Textures: `python tools/make_void_stone_textures.py EndAddon` (or repaint them in Blockbench).
- `python tools/test_void_stone.py` counts Void Stone per area, prints a map and side views of a
  field and its spires, and tries the finder (uses `server_stone/`, port 19210).

## End Plains
Wide, calm meadows on The End's outer islands (never the main dragon island). The End stone is covered
in blue-violet **End Grass**, dotted with **End Grass Tufts**, **Tall End Grass** (with teal tips) and
little glowing **Starbloom** flowers. No Voidwood trees and no Void Stone fields grow there, so the
plains are the open space between the jungles and the rocks.
- Blocks: End Grass (End stone with grass on top; drops itself; mines fastest with a pickaxe),
  End Grass Tuft, Tall End Grass, Starbloom (glows a little).
- The plants only sit on End Grass or End stone, and pop off if you dig out the block under them.
  Tufts and Tall End Grass break in one hit and only drop themselves if you use **shears**;
  a Starbloom always drops itself.
- Find them: `/function end_plains`. Tested seed `20261031`, in the End: `/tp @s 746 63 742`,
  also around x=1560 z=8, x=-136 z=1368, x=776 z=-824, x=-952 z=696.
- About 28% of the outer End is plains, in blobs roughly 300 blocks across. The plains are in the
  **same places in every world** (only the islands under them change with the seed), so those
  coordinates are worth a try in any world.
- Plains only form in **newly explored** End chunks.
- Good to know: End Villages build bigger on the plains (flat ground, nothing in the way).
  Chorus plants need bare End stone, so only about a quarter as many grow there.
- Where the plains are: the long `iterations` line in `behavior_pack/feature_rules/end_plains_rule.json`
  adds four gentle waves together, and a chunk is plains when the sum is over `0.9` (bigger number =
  less plains). The **same line** is in `voidwood_grove_rule.json` and `void_stone_field_rule.json`
  (that's how they know to skip the plains), so change all three together.
  How much of a plains chunk turns to grass: the `? 3 : 0` in the rule (patches per chunk) and
  `horizontal_radius` in `features/end_plains_patch.json`. How many plants: `vegetation_chance` there
  (0.05 comes out as about 1 plant per 8 grass blocks). Which plants: `features/end_plains_plants.json`.
- Textures: `python tools/make_plains_textures.py EndAddon` (or repaint them in Blockbench).
- `python tools/test_plains.py` builds The End with and without the plains, counts the grass and
  plants, grows a patch over a test platform to prove it only replaces bare End stone, tries the
  finder and prints a map (uses `server_plains/`, port 19230, about 7 minutes).

## End Lakes (End Water)
Pools of glowing teal **End Water** on The End's outer islands (never the main dragon island). Each
lake has a beach and a bed of **Glimmer Sand**, which glows and lights the water up from underneath.
- **End Water is real water**: swim in it, scoop it up with a bucket, pour it out again. Bedrock
  add-ons can't make a brand-new liquid, so instead the resource pack colours **all water in The End**
  teal. Water you bring in a bucket turns teal there too, and a bucket of End Water looks like normal
  water again in the Overworld.
- The colours are two files in `resource_pack`: `biomes/the_end.client_biome.json` (`surface_color` is
  the water seen from above, `surface_opacity` is how see-through it is, 0 to 1) and
  `fogs/the_end_fog_setting.json` (the two `fog_color`s under `"water"` are what you see when you dive
  in). They're colour codes like `#22E6CF`. Those two files are copies of the game's own with only the
  water colours changed.
- New block: **Glimmer Sand** (glows, digs fast with a shovel, drops itself, and doesn't fall like
  normal sand). Texture: `python tools/make_water_textures.py EndAddon` (or repaint it in Blockbench).
- Three sizes: **ponds** (about 5 blocks across, 2 deep), **lakes** (about 8 across, 3 deep) and
  **big lakes** (about 14 across, 4 deep). Each size has 3 shapes, turned a random way.
- Find one: `/function end_lake`. Tested seed `20261031`, in the End: `/tp @s 11 60 1153` (a big lake
  by a jungle), also x=-1151 z=75, x=-43 z=1176, x=-1024 z=973 and a pond at x=-1223 z=14.
  (Worlds don't always grow exactly the same, so if one is missing use the finder.)
- Lakes only form in **newly explored** End chunks, on flat ground: bare End stone or End Plains grass.
  They never dig into trees, End Moss, Void Stone, villages or chorus plants, and they stay off the
  Endstone Mountains. A tree can still grow next to a lake afterwards and hang its leaves and vines
  over the water.
- Every lake is a sealed bowl, so the water can't run off the island or into a cave: every block of
  water has water or Glimmer Sand on all sides and underneath, and the bowl has a coat of End stone.
- How common, how big, how deep: `LAKES` at the top of `tools/make_lake_structures.py`, then run
  `python tools/make_lake_structures.py EndAddon` (it prints a picture of every lake). Right now there's
  about 1 lake for every 75 to 100 chunks of island (6 to 8 in the test's 600 chunks).
- Good to know: the normal game grows **magma blocks** (with bubble columns that pull you under) on
  the floor of deep water in every dimension. `behavior_pack/feature_rules/overworld_underwater_magma_feature.json`
  is the game's own rule plus one line that switches it off in The End, so the lakes are safe to
  swim in. The Overworld keeps its magma.
- `python tools/test_water.py` grows The End, measures every lake and checks none leak, then builds
  lakes on a test platform in the sky to prove they hold water, are refused when anything is in the
  way, and survive a village being built next to them. It also tries the finder (uses `server_water/`,
  port 19250, about 15 minutes). It can't see colours, so look at a lake in the game after changing them.

## Celestial Tools
The strongest tool tier — better than netherite. All of them sparkle, last 3000 uses, take
better enchantments, and can be repaired with a Celestial Gem on an anvil.
| Tool | Recipe (G = Celestial Gem, S = stick) | Damage |
| --- | --- | --- |
| Celestial Sword | G / G / S (straight up) | **+15** shown in-game |
| Celestial Pickaxe | GGG / S / S | 8 |
| Celestial Axe | GG / GS / S | 11 |
| Celestial Shovel | G / S / S | 7 |
- Mines faster than netherite and can mine everything netherite can (obsidian, ancient debris...).
- Change the numbers in `behavior_pack/items/celestial_sword.json` etc. The sword uses
  `"minecraft:damage": 16`, which the game shows as "+15 Attack Damage".
- Try them: `/give @s endx:celestial_sword`.

## Endurn Armor
A full suit of bright-blue Endurn armor with teal trim, made from Endurn Ingots. A bit tougher
than iron (iron total is 15 armor points, Endurn is 16) and easier to enchant (12; iron is 9).
| Piece | Recipe (I = Endurn Ingot) | Armor | Durability |
| --- | --- | --- | --- |
| Endurn Helmet | III / I I | 3 | 275 |
| Endurn Chestplate | I I / III / III | 6 | 400 |
| Endurn Leggings | III / I I / I I | 5 | 375 |
| Endurn Boots | I I / I I | 2 | 325 |
- Repair it with an Endurn Ingot on an anvil (or combine two of the same piece).
- Try it: `/give @s endx:endurn_chestplate` (also `_helmet`, `_leggings`, `_boots`).
- Change the numbers in `behavior_pack/items/endurn_helmet.json` etc. (`protection`, `max_durability`).
- Textures: `python tools/make_endurn_armor_textures.py EndAddon` draws the icons and the worn
  armor (`resource_pack/textures/models/armor/endurn_1.png` / `endurn_2.png`, vanilla armor layout).

## Enderite Gear
Enderite is the dark purple "ender" metal from End Caves, so the things you make from it can do
**enderman tricks**. It sits in the middle: stronger than Endurn, but the Celestial tools still
hit harder, dig faster and last longer.
| Item | Recipe (E = Enderite Ingot, R = End Rod) | Numbers | Ender trick |
| --- | --- | --- | --- |
| Enderite Sword | E / E / R (straight up) | hits for 12, 2200 uses | **Blink**: use it (right-click / hold the screen) to teleport up to 10 blocks to where you're looking. 2 second cooldown |
| Enderite Pickaxe | EEE / R / R | diamond speed, 2200 uses | **Ender Pocket**: whatever you mine warps to your feet instead of falling away |
| Enderite Helmet | EEE / E E | 3 armor, 385 | **Dark Sight**: night vision while you wear it |
| Enderite Chestplate | E E / EEE / EEE | 8 armor, 560 | |
| Enderite Leggings | EEE / E E / E E | 6 armor, 525 | |
| Enderite Boots | E E / E E | 3 armor, 455 | **Void Rescue**: fall out of the world and they pull you back to where you last stood |
- The full suit is 20 armor points (the same as diamond; Endurn is 16). Everything enchants at 15
  (Endurn 12, Celestial 20) and is repaired with an Enderite Ingot on an anvil.
- End Rods are the handles: End Villagers sell 4 for 1 Endurn Ingot (or craft them: blaze rod + popped chorus fruit).
- **Blink is always safe**: it only lands you on solid ground with room to stand, never goes
  through walls, and if there's nowhere safe it just says so. Each blink uses 1 durability.
- **Void Rescue** uses 25 durability from the boots each time (about 18 rescues), never breaks
  them, and stops working when they're worn out, so keep an Enderite Ingot handy. If the place
  you last stood is gone, they use the place before that; if you dug straight down through an
  island, they put you on the rim of the hole. They don't work in creative mode (you can fly).
- The pickaxe mines what a diamond pickaxe can (obsidian included) at diamond speed. It uses 1
  durability per block and breaks when it runs out, like a normal tool (the script does this:
  the game doesn't wear out add-on pickaxes by itself, which is why Celestial ones never wear from mining).
- Try it: `/function end_kit`, or `/give @s endx:enderite_sword` (also `_pickaxe`, `_helmet`,
  `_chestplate`, `_leggings`, `_boots`).
- Change the numbers in `behavior_pack/items/enderite_*.json` (`minecraft:damage`, `protection`,
  `max_durability`) and at the top of `behavior_pack/scripts/enderite_gear.js` (`BLINK_RANGE`,
  `BLINK_COOLDOWN`, `RESCUE_COST`, ...).
- Textures: `python tools/make_enderite_textures.py EndAddon` draws the 6 icons and the worn armor
  (`enderite_1.png` / `enderite_2.png`); add `--preview some_folder` for big pictures to check.
  The helmet is a full mask with two glowing eyes, like an enderman.
- `python tools/test_enderite.py` tries all of it with a pretend player in the test server
  (uses `server_enderite/`, port 19270; like the animal spawn test it turns on Beta APIs in a
  throw-away test world only).

## Endstone Mountains & Void Crystals
Big ranges of pale End stone on The End's outer islands (never the main dragon island). Each range
has a main peak 45-61 blocks above the ground (summits around y=105-120) with three smaller peaks
around it, ledges to rest on, and slopes you can walk and jump all the way up. A whole range is
about 100-130 blocks across. They are rare: at most one range in every 320 x 320 blocks.
- **Void Crystals** grow on the mountainsides, more of them near the peaks (about 100 on a whole
  range). A Void Crystal is a glowing purple-and-teal **eight-sided (octagonal) prism**. Break one
  (by hand is fine, a pickaxe is quicker) and you get it. They stack to 64, End Villagers take them
  as money (prices in the End Villages section), and you can stand one on any block as a lamp.
- Blue specks in the rock are Endurn Ore.
- Trees, Void Stone, End Grass and villages only reach the low foothills. Higher up it is bare rock.
- A mountain only rises where the island under it is thick. Over thin island edges and over the
  void there is none, so a range can stop at a cliff, or have a hole in it that goes straight down
  to the void. Watch your step!
- Find one: `/function end_mountain` (use it again for the next range). Tested seed `20261031`, in
  the End: `/tp @s 869 122 887`, also x=-446 z=-1056, x=-1051 z=201, x=-1046 z=-382 (creative mode so you can fly).
- Mountains only form in **newly explored** End chunks.
- Change them with the numbers at the top of `tools/make_mountains.py` (`MOUNTAIN_CHANCE`, `PEAK_MIN` /
  `PEAK_MAX`, `STEEPNESS`, `LEDGE_SIZE`, `BUMPINESS`, `CRYSTAL_TRIES`...), then run
  `python tools/make_mountains.py EndAddon --preview some_folder` (the preview draws a few ranges
  from above). Don't edit `feature_rules/end_mountain_*.json` or `features/end_mountain_*.json` by hand:
  the script writes them, and `scripts/end_mountain_spots.js` for the finder.
- The crystal's shape and colours: `python tools/make_void_crystal.py EndAddon` (`ACROSS`, `TALL`),
  or repaint `resource_pack/textures/blocks/void_crystal.png` in Blockbench. Its model is our own
  (`resource_pack/models/blocks/void_crystal.geo.json`: four flat boxes crossed like an asterisk make the 8 sides).
- How it works: a mountain is far bigger than a chunk, so nobody builds "a mountain". Every column
  works out from its own x and z how many blocks of End stone to stack on the ground, and because all
  columns use the same sum they line up across chunk borders. Ranges sit in the gaps between the
  places End cities can start (at least 13 blocks clear), so a mountain doesn't swallow a city.
- `python tools/test_mountains.py` builds The End four ways in the test server (bare, mountains only,
  everything without mountains, everything) and checks the heights column by column, the crystals,
  the trades and the finder (uses `server_mountain/`, port 19330, about 12 minutes).

## Layout
- `EndAddon/behavior_pack/` — how things work (items, mobs, blocks, loot)
- `EndAddon/resource_pack/` — how things look (textures, models, sounds)
- `tools/make_textures.py` — draws starter pixel art; repaint anything in Blockbench
- `tools/deploy.ps1 -Package` — builds `EndAdventures.mcaddon` to share with friends

## End Villages, End Villagers & Endurn Golems
End Villages are towns on The End's outer islands (never the main dragon island). A full town
is up to about 143 x 143 blocks: a town center with a district on each side.
- **Town center** (47 x 47): a big 17 x 17 **town square** in the middle with the glowing
  **Endurn Beacon**, benches, lamp posts, moss beds and two Endurn Golems (if the big square
  doesn't fit, a smaller 11 x 11 one); **4 streets** going out north, south, east and west;
  2 houses along each street (doors facing the street); and a big building on each of the 4
  corner lots between the streets, plus lamps and moss patches in the gaps.
- **Districts**: at the end of each street the road carries on for another 30 blocks with 4 more
  houses, and ends in the district's own **little square** (a small beacon, a villager and a
  golem) with a big building beside it. So a town has room for up to **32 buildings**.
- **Hamlets**: a district can also grow where the town center couldn't (there was no flat land
  for the big square). Then it's a little hamlet on its own: a lane, a few houses, its square
  and its golem. There are more hamlets than full towns.
- Houses: Voidwood Cottage, Purpur Hut, Endurn Tower, **Endurn Forge** (the blacksmith), and the
  two-floor ones: **Voidwood House** (a ladder, 2 villagers) and **Purpur Townhouse** (End brick
  downstairs, purpur upstairs, a real staircase, 2 villagers). Big buildings: **Endurn Hall**
  (the town hall, 11 x 9 with a spire, 2 villagers), **Voidwood Manor** (11 x 9, two floors, a
  staircase, a porch, 3 villagers), Endurn Forge or Chorus Garden.
- Like normal villages, every villager who lives in a building has a **bed** there (purple beds in the Voidwood
  houses and the Chorus Garden, light blue ones in the Endurn and purpur buildings). Beds don't
  explode in The End in this add-on, so you can sleep in them.
- Every spot picks a random design, so each village looks different. Spots that don't fit on the
  island (edge of the island, a hill, a tree trunk) stay empty or get a lamp / moss patch instead.
  In the test server a town came out with about 15-20 homes, a hamlet with a handful.
- **Endurn** is the new bright-blue metal. **Endurn Ore** is in the End stone of outer islands.
  Smelt it into **Endurn Ingots**; 9 ingots = **Block of Endurn** (glows). 4 End stone bricks
  around 1 ingot = 4 **Endurn Bricks**.
- **End Villagers** (purple robes, glowing teal eyes) use **Void Crystals** as money (you find them
  on the Endstone Mountains). They pay you 1 crystal for 12 chorus fruit, 24 End stone, 6 Voidwood
  logs or 2 ender pearls, and they sell:
  | You pay | You get | | You pay | You get |
  | --- | --- | --- | --- | --- |
  | 1 crystal | 1 ender pearl | | 8 crystals | Endurn Golem spawn egg |
  | 1 crystal | 4 End rods | | 16 crystals | Ender Sword |
  | 2 crystals | 8 popped chorus fruit | | 32 crystals | Elytra |
  | 4 crystals | 1 shulker shell | | | |

  (Villagers that already lived in a world before this change probably keep their old Endurn Ingot
  trades - not tested; new villagers use crystals. Endurn is still for armor, bricks and golems.)
- **Endurn Golems** guard villages and fight monsters (but not endermen or you). Heal one with an
  Endurn Ingot. **Build your own**: 4 Blocks of Endurn in a T shape + a carved pumpkin on top.
- Each house has a hidden **Village Heart** in its floor that spawns its villager the first time
  the area loads (the big square spawns 2 villagers and 2 golems). It then turns into Endurn Bricks.
  Hearts also wake up within a couple of seconds whenever a player comes within 32 blocks (backup in
  `scripts/end_villages.js`, because the hearts' own timer doesn't always start in generated villages).
- Villages only grow in **newly explored** End chunks (ones nobody has visited yet), so villages
  you already found stay the size they were. Find one with `/function end_village`.
  Where villages try to grow is the same in every world (only whether there is land there
  changes): `python tools/make_village_structures.py EndAddon` prints the nearest few spots.
  In the test server (seed `20261031`) towns grew at x=-1192 z=56 and x=376 z=-1976.
- Try things: `/give @s endx:endurn_ingot 64`, `/summon endx:end_villager`, `/summon endx:endurn_golem`.
- Change the buildings, which designs each spot can pick (`STREET_HOUSES`, `CORNER_BUILDINGS`,
  `DISTRICT_ENDS`), the town plan (`LAYOUT`, `DISTRICT`) or how common villages are (`VILLAGE_CELL`)
  in `tools/make_village_structures.py`, then run `python tools/make_village_structures.py EndAddon`
  (it prints a top-down plan of the town). Limit: Bedrock only lets a feature build in its own
  chunk and the 8 chunks around it, so the town center and each district are separate features,
  and nothing may be more than 23 blocks from the middle of its own one (`REACH`; the script
  refuses layouts that break this or where spots overlap).
  Trades are in `behavior_pack/trading/end_villager_trades.json`.
  Textures: `python tools/make_village_textures.py EndAddon` (or repaint them in Blockbench).
- `python tools/test_villages.py [server-folder] [port]` checks ore, villages (prints a map of each,
  and counts the villagers and golems in each) and mobs in the test server.

## Beds in The End
Beds don't explode in The End. Using one fades the screen like falling asleep, skips the night if
it's night, and makes that bed your respawn point: when you die, you come back next to it. If the bed
was broken, you go back to your normal spawn. Sleeping in an Overworld bed switches your spawn back.
Code: `behavior_pack/scripts/end_beds.js`.

## Void Cows & Void Milk
A **Void Cow** looks like an ordinary cow (brown with white patches, same shape) except for its
**bright purple eyes** and the **purple spots on its horns**. Calves use the game's little calf shape.
- **Void Milk**: use an empty bucket on a grown-up Void Cow to get a **Bucket of Void Milk**
  (calves give none). Drinking it washes away every effect, like normal milk, then makes you light
  as a feather: **Slow Falling for 30 seconds**. You get the empty bucket back.
  Change the seconds with `FLOAT_SECONDS` in `behavior_pack/scripts/void_cow.js` (0 = plain milk).
- Otherwise it's a cow: 10 health, drops 1-3 raw beef (steak if it dies on fire) and 0-2 leather,
  moos, panics when hit, takes a lead. **Wheat or chorus fruit** makes it follow you and breed;
  calves grow up after about 20 minutes (feeding them speeds it up).
- Where they live: herds of 2-3 graze on the **End Grass** of the End Plains, and a few wander plain
  End stone on the outer islands (never the main dragon island). The game's spawn rules can't use
  our grass block, so `scripts/void_cow.js` places the plains herds near players (`HERD_CAP` = 5
  cows nearby, `HERD_EVERY`, `HERD_CHANCE`; none if Mob Spawning is off in the world's settings).
  End-stone herds come from `behavior_pack/spawn_rules/void_cow.json` (`"weight": 6`; boars and hens
  are 10, so cows are a bit rarer there). Calves you breed never despawn; wild cows can wander off.
- Try it: `/function end_kit` (Void Cow spawn eggs, buckets, wheat), `/summon endx:void_cow`,
  `/give @s endx:void_milk_bucket`.
- Model: `resource_pack/models/entity/void_cow.geo.json` and `void_cow_baby.geo.json` (our own copies of
  the cow shapes, with our own animations in `animations/void_cow.animation.json`). Skins and the
  bucket icon: `python tools/make_void_cow_textures.py EndAddon` (add `--preview some_folder` for big
  labelled pictures of the skins and of the cow and calf from every side). Or repaint in Blockbench.
- Test: `python tools/test_void_cow.py` (summon, spawn egg, milking, drinking, drops, breeding,
  tempting, leads, herds on the plains and End stone, none on the main island). It uses simulated
  players, so it turns on the Beta APIs experiment in a throw-away test world; `server_cow/`, port 19310.

## End Animals
Two farm animals live on The End's outer islands (never the main dragon island):
- **Void Boar** — a purple pig-like grazer with a glowing teal crystal crest, teal spots and little tusks.
  Drops 1-3 **Raw Void Pork** (more with Looting; already cooked if it dies on fire).
- **Chorus Hen** — a lavender chicken with teal wings and tail and a tiny chorus-flower plume.
  Drops **Raw Chorus Chicken** and 0-2 feathers, lays eggs like a chicken, and flutters down
  slowly when it falls (no fall damage).
- **Chorus fruit** makes them follow you and breed; babies grow up after about 20 minutes
  (feeding them chorus fruit speeds it up). Leads work on both.
- Cook the meat in a furnace, smoker or campfire:
  | Food | Hunger | | Food | Hunger |
  | --- | --- | --- | --- | --- |
  | Raw Void Pork | 3 | | Cooked Void Pork | 8 |
  | Raw Chorus Chicken | 2 | | Cooked Chorus Chicken | 6 |
- Where they live: herds of 2-4 graze on the **End Moss** of the Voidwood jungles (and village moss),
  even under the canopy, and a few herds wander plain End stone. Babies you breed never despawn
  (name tags and leads also keep an animal); wild ones can wander off like Overworld animals.
  The game's spawn rules can't use our moss block, so `scripts/end_animals.js` places the moss herds
  near players (`HERD_CAP`, `HERD_EVERY`, ...).
  End-stone herds come from `behavior_pack/spawn_rules/void_boar.json` / `chorus_hen.json`.
- Try them: `/function end_kit` (spawn eggs, chorus fruit, cooked food), `/summon endx:void_boar`,
  `/summon endx:chorus_hen`, `/give @s endx:cooked_void_pork`.
- Models: `resource_pack/models/entity/void_boar.geo.json` and `chorus_hen.geo.json` (our own, with our
  own animations in `animations/end_animals.animation.json`). Textures and food icons:
  `python tools/make_animal_textures.py EndAddon` (add `--preview some_folder` for big labelled
  pictures of the skins and front/side/top views of each animal).
- Tests: `python tools/test_animals.py` (summons, babies, hen fall speed, drops, furnace/smoker,
  main-island cleanup) and `python tools/test_animal_spawns.py` (breeding, tempting, leads, natural
  spawns — it turns on the Beta APIs experiment in a throw-away test world to use simulated players,
  because a dedicated server only spawns mobs near players). Both use `server_animals/` on port 19190.

### Ender Chicken
A black chicken with **purple square eyes** that glow in the dark, like a tiny enderman. He has
black feathers with a faint purple shine, a dark purple mohawk comb and purple-tipped tail feathers.
- Drops 0-2 **End Feathers** and 1 **Raw Ender Chicken** (already cooked if he dies on fire; Looting
  can add one more of each). Babies drop nothing.
- **He blinks away**: when something hurts him he teleports 3-6 blocks with a puff of purple sparkles
  and an enderman "vwoop". He never blinks off the edge of an island, and never while he is on a
  lead — but he can hop out of a pen if he gets hurt in it.
- Chorus fruit makes him follow you and breed, like the other End animals, and leads work.
  He flutters down slowly like a chicken (no fall damage). He doesn't lay eggs.
- Food: Raw Ender Chicken 2 hunger, Cooked Ender Chicken 6 (furnace, smoker or campfire).
  The raw meat is **black** like his feathers, but the bone is a normal white bone. Cooked, it
  turns a very dark roast brown with black grill marks (same normal bone).
- **End Feather**: flint, stick, End Feather in a column (like a normal arrow) makes 4 arrows.
- Where he lives: alone or in pairs on plain **End stone** out in the open on the outer islands,
  where the endermen walk (never the main dragon island, not under the jungle trees, not on the
  End Grass). Every 20 seconds there's a chance one or two appear 24-44 blocks from you, but never
  more than 3 nearby, so they stay special. Tweak in `scripts/end_animals.js` (`CHICKEN_CAP`,
  `CHICKEN_CHANCE`, `CHICKEN_GROUP`, ...). He has no spawn rule file: the game's own spawning was
  too hit-and-miss for him (in 5-minute tests some places got three and some got none).
- Try him: `/summon endx:ender_chicken`, the Ender Chicken Spawn Egg (`/function end_kit` gives 4),
  `/give @s endx:end_feather 8`.
- Change him: blink distance and rest in `scripts/end_animals.js` (`BLINK_MIN`, `BLINK_MAX`,
  `BLINK_REST`). Colours in `tools/make_animal_textures.py` (`ENDER_EYE`, `BLACK`, ...), model
  `resource_pack/models/entity/ender_chicken.geo.json` (his own model and animations). The glow is a
  second picture with nothing but the eyes, `textures/entity/ender_chicken_eyes.png`, which the
  game draws on top at full brightness; the script makes both pictures.
- Tests: both animal tests cover him. `test_animals.py` adds his flutter, the blink (always back on
  solid ground), a batch of 20 (exactly 20 raw meat, about 20 feathers), cooking, the spawn egg from
  a dispenser and End Feather arrows from a crafter. `test_animal_spawns.py` adds breeding, tempting,
  a lead (no blinking on a lead), a real hit from a player, and that he shows up near players in the
  jungle and on a bare island (on End stone only, never a crowd, never near the main island).
