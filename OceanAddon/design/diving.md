# Diving, the Harpoon and the swimming sea creatures

The ask (2026-12-04): *"Can you also add diving gear, a harpoon, make the added fish much more likely to spawn and have
the harpoon be launchable with a right click."* "The added fish" = the eight creatures added last: anchovy, School of
Sardines, yellowfin tuna, bluefin tuna, butterflyfish, Caribbean reef shark, mako shark, great white shark.

## What it became
| Idea | How it works | Where |
| --- | --- | --- |
| The added fish much more likely | Each of the eight has a `boost` in the catch table: 5x as likely as others of its rarity (anchovy 2x: it is common already; great white 4x so it stays the rarest). Rod/net/workers all use it. | `tools/ocean/catches.py`, `scripts/catch.js` rollCatch |
| ...and you can see them | The same eight are real mobs that swim in the sea (`ocean:<key>`), with blocky models and textures drawn by code from their catch-table colours, swim animations and spawn rules | `tools/ocean/dive_gen.py` (SWIMMERS), `dive_models.py` |
| A harpoon, launched with a right click | `ocean:harpoon`: use it and a bolt (`ocean:harpoon_bolt`) flies at once where you look, 2.2 blocks a tick, under water too; 0.6 s cooldown; not used up | `scripts/dive.js` throwHarpoon |
| Harpoon hits = catches | A creature the bolt hits (or brushes past within 1 block: small fish are hard to hit) becomes the thrower's catch through the normal `landCatch` (Catch Book, first-catch bonus, milestones, scoreboard); the creature disappears with a splash. The game's cod, salmon, tropical fish, pufferfish and squid count too. | `scripts/dive.js` harpoonHit |
| Diving gear | Diving Helmet (water breathing + night vision while your head is under water; Aqua Affinity), Flippers (Depth Strider III + Speed in water), Wetsuit (Resistance in water). Effects come from a 1-second script timer, only while worn and in the water. | `dive_gen.py` GEAR, `scripts/dive.js` gearTick |
| Getting them | Two Shack Desk upgrades: **Harpoon** (80) and **Diving Gear** (100); then the Tool Stand hands them out (like the Fishing Net) | `tools/ocean/upgrades.py`, `scripts/stand.js` |

## Choices I made (ask the son if he'd like them different)
- **Everything is gentle.** The swimming creatures can't be hurt by anything (swords, arrows, mobs): they just swim
  away from players for 5 s. Sharks never attack; now and then a shark swims along with a diver for a while.
  The harpoon never hurts players, the shack's workers, dolphins, turtles, axolotls or pets: it only "catches" sea
  creatures, and gives drowned and guardians a 2-damage poke. A creature with a name tag is somebody's friend: it
  isn't caught.
- **A miss is just a miss**: a bolt that lands in the water without hitting anything does nothing (no free fish), so
  aiming matters. To be fair to kids aiming at tiny fish, a bolt that passes within 1 block counts as a hit.
- **No Dolphin's Grace**: this Minecraft has no Dolphin's Grace effect for players, so the flippers use Depth Strider
  III (built into the flippers) plus Speed in the water. On the sea floor a diver with flippers moves about 3x faster.
- **Night vision lasts 16 s** at a time (shorter would flicker) and is taken away when your head comes out of the water
  (a night-vision potion's longer effect is left alone).
- **Spawning:** "water_animal" spawns, near players (12-32 blocks), up to (since batch 2, lowered so the game's cod
  and squid still get a place): anchovy 6 (groups of 3-5), sardine schools 2, butterflyfish 6, bumblebee gobies 5,
  yellowfin 3, bluefin 3, octopus 2, lobsters 3, reef sharks 2, mako 1, anglerfish 2, great white 1, giant squid 1,
  whale shark 1 (batch 3: clownfish 4, cuttlefish 2, whitetip reef sharks 2). Spawn weights 10 or less each (the
  game's cod: 75).
  Together ours are at most half the weight of the game's own fish in any sea (cod + salmon 101, warm: tropical
  fish + pufferfish 125); the test checks this from the numbers, because the game's fish seldom spawn in the flat
  test world (none in 90 s even with ours removed every tick; in another run, with ours, 4 squid turned up). Warm ones in warm and lukewarm oceans; "deep"
  ones only 10+ blocks under the surface. Frozen oceans have none. They despawn more than 48 blocks from every
  player (like the game's fish), so the sea never fills up.
- A creature that ends up out of the water (washed up, or spawned on land) splashes back to the sea (disappears)
  after about 6 s, instead of flopping around for ever.

## Numbers (tools/ocean/dive_gen.py)
- `SWIMMERS`: collision box, swim speed, where they live, spawn weight, group size, `most` (the cap).
- `HARPOON`: speed 2.2 blocks/tick, cooldown 0.6 s, poke 2, life 3 s, gravity 0.02, water drag 0.97 (a bolt goes
  about 15-20 blocks under water). The bolt uses the game's snowball flight (`runtime_identifier`): without it the
  game ignored the gravity / drag numbers and the bolt dropped like a stone.
- `GEAR`: each piece's slot, armour points, effects and enchantments.

## Things only the real game can show
The creatures' looks and swim animations, the bolt pointing the way it flies, the armour on a player (helmet,
wetsuit, flippers models), and how the harpoon feels to aim with a mouse / touch screen. `python
tools/preview_ocean_dive.py out.png` draws the models with their skins. The latest picture: `diving_preview.png` (in this folder).

## Batch 2 (2026-12-04): more swimmers, new catches, sea friends
The ask: *"Can you also add catches for Octopus, Giant Squid, and Anglerfish?"* (they were in the table but very
rare) - *"Let's do both [swimming + much more likely]! Also a red lobster, a yellow and black Gobi fish, pistol
shrimp, whale shark, dewgong, seal, sea lion, and seagulls."*

| Idea | What it became |
| --- | --- |
| Octopus, Anglerfish, Giant Squid | Now swim in the sea and the harpoon catches them; 4x as likely on the rod / trap (`boost`). The octopus crawls on the sea floor of any sea, waving eight arms; the anglerfish is small, deep down, with a glowing lure (its texture's lure pixels have alpha 1 and the model uses the `entity_emissive` material); the giant squid is deep down, 4 blocks long with two extra-long tentacles, swims pointy end first, at most one around. The rod still only finds an anglerfish deep at night and a giant squid deep at night from a boat; a harpoon hit always counts. |
| A red lobster | The Lobster is now red (picture and model) and also crawls about on the sea floor; the harpoon catches it; 2x as likely in a trap. Its fact now says some lobsters (the red rock lobster) are red all their lives. Called just "Lobster" ("Red Lobster" is a restaurant). |
| "Gobi fish" | The **Bumblebee Goby**: a tiny yellow-and-black-striped fish of warm seas; rod, net and harpoon; swims in little groups. |
| Pistol shrimp | **Pistol Shrimp**: net and trap, warm seas, rare. Fact: its snap makes a bubble almost as hot as the Sun's surface, one of the loudest sounds in the sea. (Scientists measured at least 4,700 C - the Sun's surface is about 5,500 C - so "almost", not "hotter".) It doesn't swim as a mob: it would be too tiny to see or hit. |
| Whale shark | **Whale Shark**: epic, warm + deep seas, the rod from a boat or the harpoon; a 5-block-long, slow, spotted grey-blue swimmer, at most one around. |
| "dewgong" | That's a Pokemon; the real animal is the **dugong**, a gentle sea cow. |
| Seal, sea lion, dugong, seagull | **Sea friends** (`friends_gen.py`, `scripts/friends.js`): real mobs that are never caught and never hurt. Tap one holding food (fish; the dugong: seagrass or kelp) to make friends: one is eaten, hearts, happy sounds, the Catch Book's Sea Friends page, 15 Sand Dollars the first time per kind, and it stays (persistent). The harpoon says "you can't catch a friend!". |

Choices:
- Seals and sea lions swim, and every 30-60 s they head for land and rest on the beach for 25-50 s (turtle-style
  `move_to_land` / `move_to_water`). Since 2026-12-17 all of them live by every kind of sea, warm to frozen (before: seals by
  cold, frozen and ordinary seas, sea lions by ordinary seas, dugongs in warm ones). Seals also rest on ice; dugongs
  stay in shallow water (y 50+). Seagulls fly over every coast, float on the water, and
  like to land on fence posts (`move_to_block`); in the daytime one or two are kept flying round the shack.
- Their calls are the game's own sounds at other pitches (sea lion: a deep dog bark; seal: a low whine; seagull: a
  high parrot call; dugong: a low turtle sound), played by the script now and then near a player - no new sound files.
- Spawn pools: "animal" (seals, sea lions, dugongs) and "ambient" (seagulls) - not "water_animal", so they don't
  push out the game's fish.
- The dugong only eats seagrass, because that's true; it was the one place the idea "feed it any catch" didn't fit.
- Fixed while doing this: the fins of all swimmers leaned the wrong way (the game's own dolphin model shows which
  way a turned box goes); back fins now lean back and side fins point down.

## Batch 3 (2026-12-06): more fish
The ask: *"Can you also add some more fish? Fish eggs, baby fish, clams, oysters, cuttlefish, white tipped reef shark,
Caribbean reef shark, clam with pearl, and a bunch of other fish you can think of."* 27 new rows in `catches.py`
(68 in all; the Caribbean Reef Shark was already there). Three of them also swim:

| Swimmer | What it is |
| --- | --- |
| Whitetip Reef Shark | The shark model (a bit smaller than the Caribbean reef shark), grey with white tips on its back fin and tail; warm seas; 3x as likely on the rod (`boost`). |
| Cuttlefish | A new model: a plump zebra-striped body, a fin all round its edge that ripples, two bulging eyes, eight short arms and two longer ones in front; any sea that isn't frozen; 3x on the rod. |
| Clownfish | A small orange fish with three white bands and black-edged fins; warm seas, in little groups (like the gobies). Rod, net and harpoon. |

Spawning: the three are light (clownfish 5, cuttlefish 3, whitetip 3) and anchovy and butterflyfish went from 15 to 10,
yellowfin from 10 to 9, so all our swimmers still add up to 100 (the "at most half of the spawns" check: a lukewarm
deep sea is the tightest at 0.50).

Choices: the Clam with a Pearl is Epic and only in the net and traps (pearls come from shellfish); Baby Fish and the
showy reef fish (clownfish, blue tang, lionfish) can't be eaten; the Nautilus is a deep, warm-sea trap catch (that's
how scientists catch real ones: baited traps).

## Batch 4 (2026-12-07): every creature swims, and the harpoon catches them all
The ask: *"Can you make it so all sea creatures can be caught by a harpoon and make the ocean much deeper?"* (the
deep half: `deep_sea.md`).

The harpoon has always caught **the creature it hits** - so "catch them all" means every creature in the catch table
has to be in the sea as a mob. Now they all are: **61 new swimmers** join the 17 (78 in all; cod, salmon, tropical
fish, pufferfish and squid are the game's own mobs, which the harpoon also catches). Their models:
`tools/ocean/dive_models_fish.py` (33: sardine, swordfish, golden marlin, manta ray, eels, seahorse, sea serpent,
leviathan, golden sea dragon...) and `tools/ocean/dive_models_floor.py` (28: crabs, shrimp, starfish, shells, sea
urchin, jellyfish, nautilus, baby kraken...). Each file also has `INFO`: how its creatures behave (size, speed,
swims / crawls, glows, shoal).

| Thing | How |
| --- | --- |
| Where each lives | (2026-12-14: EVERY creature lives in every kind of ocean, frozen ones too - there are no warm-sea or cold-sea creatures any more; only "deep" and "night" are left. What follows is how it was.) From its row in `catches.py` (`dive_gen.lives_of`): `warm` -> warm and lukewarm seas; `cold` -> cold and frozen seas (new); `deep` or "only from the Old Boat" -> 10+ blocks under the surface; `night` -> only turns up at night (new). |
| How often | Spawn weight 2 (Common) or 1 (everything else) - a weight can't be less than 1, so rarer ones mostly **vanish again the moment the game picks them**: the spawn rule fires the entity event `ocean:wild`, which keeps a Rare one 8 times in 10, Epic 65 in 100, Legendary 3 in 10, Mythical 6 in 100 ... Godly 12 in 1000 (`KEEP`; all raised 2026-12-09, "make everything more common"; `MORE` raises the Snow Crab, King Crab and Golden Lobster further), and takes night creatures away by day. One from a spawn egg, a command or the aquarium doesn't get the event and always stays. |
| Room for the game's own fish | The first 17 went down to about 4/10 of their old weights. All ours together are at most half of the picks in any sea (lukewarm deep is the tightest: 0.50) - checked by the test. |
| Sea-floor creatures | Crabs, lobsters, shells, starfish, sea urchins, sea pigs... are "crawlers": they sink and walk (or just sit) on the floor. Wild ones are put on the floor at once when they spawn (`dive.js`); if the floor is more than 44 blocks from every player that spawn is dropped. |
| The Catch Book | The "Harpoon catches" page lists every creature; each hint ends with where it swims or sits ("the Harpoon: it lives on the sea floor in cold seas"). |
| Harpoon workers | Unchanged on purpose: `how: harpoon` in `catches.py` now only says which big game a **worker** with a harpoon brings up by chance (the same 18 as before, so their pay is the same). A worker still spears whatever swims close by - any of the 78. |

Not catches: seals, sea lions, dugongs and seagulls are **sea friends** (you feed them); the harpoon still leaves
them alone.

Things only the real game can show: 61 new models in the water (they were looked at as pictures only), how crowded
or empty the sea feels with 78 kinds sharing the spawns, and how long it really takes to meet a Godly one (weight 1,
kept 8 times in 1000: don't hold your breath - the rod, net and traps still find them too).

## Ideas for next time
- A shipwreck or treasure chest to dive for.
- An underwater camera that "catches" a photo of a creature without taking it.
- A bigger harpoon gun upgrade (faster, longer range).

## Batch 5: the spider crabs (2026-12-07, the son: "add Japanese spider crab as cosmic and spider crab as mythic")

Two more catches, both REAL animals (their facts say so), both for the Crab Trap - and, like every creature, for the
Harpoon: they crawl on the sea floor.

| | Tier | Where the trap finds it | Size | Price |
|---|---|---|---|---|
| Spider Crab | Mythical | sea, deep water (8+) | 30-75 cm | 580 |
| Japanese Spider Crab | Cosmic | cold sea, deep water | 1-3.8 m | 1150 |

They use the crab picture and model with `spider=True`: a small shell high up on very long, thin legs (the Japanese
one is twice as big, with pale blotches). 85 catches and 80 swimmers now; the tiers have 2-4 creatures each.
To keep our creatures at no more than half of the spawns in a lukewarm deep sea, the two tunas' spawn weights went
from 4 to 3. Neptune's Crown Crab's fact now points at its real cousin in the same cold, deep water.

## Batch 6: 35 more (2026-12-18)
35 more catches in every tier (design/fishing_shack.md has the list and the why): 120 catches, 115 swimmers. Their
models are in `tools/ocean/dive_models_more.py`; `make_ocean.py` checks every creature's skin against its material
(`dive_gen.bad_pixels`). Spawn weights: see "The sea doesn't fill up with ours" there.
