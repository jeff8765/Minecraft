# Fishing Shack — the plan

The idea (in the son's words): *"A new ocean themed mod. You start at a fishing shack, you can get tools from a tool
stand. You can buy shack upgrades. You can build an old boat port for 5 planks and two gates, like a small dock for
an old slow version of the stock boat but that seats four. You should be able to hire workers. Your goal is to catch
as many fish and sea creatures as possible."*

## What each part became
| Idea | How it works now | Where |
| --- | --- | --- |
| Start at a fishing shack | You always start inside it: the game looks for the sea (near you, then farther out) and builds it there on stilts, with a yard on the land and its own Boat Port. It's your spawn point. The Shack Kit is only for worlds with no sea near. | `scripts/shack.js`, plan `tools/ocean/shack.py` |
| Tools from a tool stand | Tool Stand block in the shack: free rod, net, crab traps, Catch Book | `scripts/stand.js` |
| Buy shack upgrades | Shack Desk: Fishing Net, Better Rod, Crab Traps, Market Stall, Lighthouse | `scripts/desk.js`, `tools/ocean/upgrades.py` |
| Money | **Sand Dollars** from selling at the Fish Crate (and prizes) | `scripts/market.js`, `scripts/state.js` |
| Old boat port (5 planks + 2 gates) | Crafted, placed at the water's edge: a small old dock and the Old Boat (slow, seats four) | `scripts/boat.js`, `design/boat.md` |
| Hire workers | Hired at the Shack Desk; they fish from the dock and fill the Crew Barrel | `scripts/workers.js`, `design/workers.md` |
| Diving gear and a harpoon (added later) | Helmet, Flippers, Wetsuit and a Harpoon from the Tool Stand (two upgrades); seventeen creatures swim in the sea and the harpoon catches them | `scripts/dive.js`, `design/diving.md` |
| Catch as many as possible | 120 fish and sea creatures (sharks, tuna, a whole school of sardines, clams with pearls...) in ten rarity tiers, up to Godly, a Catch Book, a "Fish Caught" scoreboard, prizes for new kinds and big totals | `scripts/catch.js`, `scripts/book.js`, `tools/ocean/catches.py` |
| An aquarium café that needs a worker (2026-12-19) | Aquarium Upgrades -> Aquarium Café: visitors buy treats there, but only while a hired worker stands behind the counter; closed (shutter down) without one | `scripts/cafe.js`, `design/cafe.md` |
| A water park with a Ferris wheel and a dolphin swim (2026-12-19) | Shack Desk -> Water Park: a park on stilts off the dock, a wheel with a sprinkler over every seat, dolphins to ride, guests who pay, its own desk with upgrades | `scripts/waterpark.js`, `design/waterpark.md` |

## The shack and where it goes (2026-12-04: "spawn with the shack, and more space")
- **Sizes**: deck 19 x 17 with a railing; cabin 13 x 11 (11 x 9 inside, walls 3 high): Tool Stand, Fish Crate,
  Crew Barrel, crafting table, furnace, two chests along the walls, the Shack Desk and a bed on the other side,
  three lanterns. Dock 5 wide and 16 long; a 5-wide bridge to the land. Lighthouse on its own platform at the side.
  (Worlds that bought the old Bunk Room upgrade keep it; it is not sold any more.)
- **Boat Port**: an old 3-wide dock off the side of the main dock (`BOAT_PORT` in shack.py), built by
  `buildPortAt` in boat.js (the same code as a crafted port: post, old boards, the Old Boat waiting past its end).
- **Yard**: where the bridge comes ashore, 15 x 15 of land is cleared (trees, plants) and made flat at the deck's
  height: dug down at most 6, filled up at most 4 (grass on dirt, or sand on a beach). Hills, holes, water and
  anything built are left alone, except shallow water right where the bridge comes ashore, which is filled with sand.
- **Where**: the sea must be open (water, all at one height) under every part of the shack, the Boat Port and its
  boat, and 12 more blocks out past the dock (`OPEN_SEA`), with land 2-10 blocks behind and a sea biome out front.
- **The far search**: first the land round the player (one ticking area of 10 x 10 chunks). Then probes go out in
  rings 128 blocks apart (up to `S.FAR` = 1000): each probe loads one chunk with a ticking area for a moment (six
  at a time) and looks for sea water in a sea biome. Where one sees the sea, four more chunks back toward the
  player find the coast, the land round that coast is loaded, and a spot is looked for there. The action bar says
  how far out it is looking. Loading far-away land is the slow part (the game makes about one new chunk a tick).
  In the wild test (start 288 blocks from the coast, seed 20261203) the player was standing in the shack 31 s after
  joining: 41 probes, out to 512 blocks, one coast looked at. Nothing within 1000 blocks takes several minutes and
  ends with the Kit. Only one search runs at a time; the world remembers it and goes on if it was closed in the
  middle.
- **Ticking-area lessons** (measured on BDS): at most 10 per world; `tickingarea add` from a script just reports
  success 0 when it can't (no error). A chunk that is let go of and asked for again straight away can take
  minutes to come back (or not at all), so the probe chunks near a coast are kept until that coast has been looked
  at. A chunk that is still being made reads as all air, so "is it there?" looks at the bedrock at its bottom.
  `/scriptevent ocean:shack look x z` tries one place and says how it went (load ticks, why spots were turned down).

## Choices I made (ask the son if he'd like them different)
- The money is called **Sand Dollars** (a sand dollar is also one of the creatures — catching one is worth 25!).
- Money and upgrades are **shared** by everyone in the world (one shack, one team); catches are counted **per player**
  on the scoreboard, so you can race each other.
- Fish are counted when you **catch** them, not when you sell them, so selling never lowers your score.
- Rivers and ponds only have cod and salmon: all the special creatures live in the sea.
- Workers can't get hurt, and nothing at the shack can be broken by accident (the Tool Stand, Desk and Crate).

## Ideas for next time
- A fish tank / aquarium upgrade that shows off your best catches.
- Cooking fish (a smokehouse upgrade), fish-and-chips.
- Treasure maps, shipwrecks to dive at, a sea monster boss for the Old Boat.
- Trophies on the wall for the biggest fish of each kind.
- Fishing contests: who catches the most in five minutes.

## 35 more creatures, most of them in the higher tiers (2026-12-18)
The family: "can we add more fish through all the different tiers, especially more in the higher tiers". 85 -> 120.

| Tier | Before | Now | New |
|---|---|---|---|
| Common | 12 | 15 | Sea Bass, Mussel, Krill |
| Uncommon | 22 | 25 | Parrotfish, Triggerfish, Garden Eel |
| Rare | 19 | 23 | Flying Fish, Boxfish, Blue-Spotted Ray, Mantis Shrimp |
| Epic | 12 | 17 | Tiger Shark, Blue Lobster, Blue-Ringed Octopus, Sawfish, Firefly Squid |
| Legendary | 3 | 8 | Oarfish, Megamouth Shark, Blobfish, Dumbo Octopus, Immortal Jellyfish |
| Mythical | 4 | 7 | Hippocampus, Wishing Flounder, Ammonite |
| Cosmic | 4 | 7 | Galaxy Shark, Aurora Eel, Black Hole Anglerfish |
| Secret | 3 | 6 | Vampire Squid, Yeti Crab, Goblin Shark (all real) |
| Celestial | 3 | 6 | Sunburst Jellyfish, Eclipse Ray, Moonlight Nautilus |
| Godly | 3 | 6 | Megalodon, Sea Queen's Pearl, Poseidon's Marlin |

- **The tiers keep their themes**: Mythical = old sea stories, Cosmic = the stars, Secret = real deep-sea oddities,
  Celestial = sun and moon, Godly = rulers of the sea. Made-up ones say so in their fact and tie it to something
  true; the real ones (megalodon, ammonite, all three Secret ones, every Legendary) say that too.
- **No weights changed.** A row's chance is its tier's weight, so more kinds in a tier means that tier bites more
  often. From the dock by day (rod, deep sea, no luck): Epic 0.7% -> 2.5% of catches, Legendary 0 -> 1.7%; from the
  Old Boat over deep water at night: Legendary 1.1% -> 2.4%, the super-rare tiers together 0.20% -> 0.39%. Common,
  Uncommon and Rare hardly move (a point or two). The net had no Legendary at all before: it has two now. With a
  Luck III rod and a full Lucky Charm a super-rare is about 1 catch in 30 out there (was 1 in 55).
- **New rows go at the END of `CATCHES`**, whatever their tier: a creature's place in the list is its number in
  the aquarium tanks and on the trophy wall (`ocean:kind`), and creatures already on show keep theirs. The Catch
  Book sorts by tier itself.
- **Every one swims** (`tools/ocean/dive_models_more.py`). Most are an existing builder with new colours and
  something of their own (the sawfish's saw, the goblin shark's nose and shooting jaws, the dumbo octopus's ears,
  megalodon's teeth, the trident); the Boxfish and the Blobfish are new. Glow creatures must not have see-through
  pixels (they would show black), others must not have glow pixels (holes): `make_ocean.py` now checks every
  creature (`dive_gen.bad_pixels`).
- **The sea doesn't fill up with ours.** Every kind needs a spawn weight of at least 1, so with 115 swimmers the
  old rule "at most half of the game's picks are ours" can't hold (it is 57% in a deep sea now). What matters is
  who stays in the water: most super-rare creatures the game picks vanish at once (`KEEP`) and give their place
  back. Counted that way ours are 49.8% in a deep sea, 43% in a shallow one (`dive_gen.kept_weight`; anchovy and
  sardine school 3 -> 2, the three new Common ones 1). The dive suite checks both numbers.
- Not seen in the real game yet: the 35 new models in the water and in the tanks.

## Every fish in every sea, and more upgrades (2026-12-14)
Two wishes from the family in one go: "add some more upgrades, and make it so all the fish are available in every
type of ocean biome".

### Every kind of sea has every creature
Before, 35 of the 85 creatures needed a warm or a cold sea - 11 of the 17 super-rare ones among them - so a shack by
an ordinary ocean could never fill its Catch Book without a very long trip.
- `catches.py`: no row says `"warm"` or `"cold"` any more (`catches_gen.py` refuses those words now). What is left
  is HOW you fish: `sea`, `deep`, `night`, `boat`. The Arctic Char and the Snow Crab used to bite in any cold water,
  frozen rivers too; they are sea creatures like the rest now.
- The ones you see swimming (`dive_gen.py`): every spawn rule's biome filter is just "an ocean" - warm, lukewarm,
  ordinary, cold and FROZEN ones alike (frozen seas used to have only the cold-sea creatures). All ours together
  would have been 114 against the game's 101 (cod + salmon), so a dozen spawn weights came down by one - the ones
  that come in groups first - to keep ours at exactly half of a sea's spawns (the dive suite checks it).
- With the warm-sea creatures in every sea there are about three times as many Uncommon kinds on one rod (the rod at
  the dock: 10 kinds -> 23; from the Old Boat over deep water at night: 27 -> 50). Left alone that would have halved
  a Legendary's chances, so the tier weights moved: Rare 25 -> 34, Epic 12 -> 20, Legendary 8 -> 18, the five
  super-rare tiers 1.2 / 0.8 / 0.5 / 0.3 / 0.18 -> 1.5 / 1.0 / 0.6 / 0.4 / 0.22; and the Yellowfin Tuna's and the
  Butterflyfish's boost went from 5 to 3 (5 was for a warm sea's own short list).

| In an ordinary sea | before | now |
|---|---|---|
| Plain rod at the dock: Rare or better | 18% | 27% |
| Rod with Luck III from the Old Boat over deep water: a Legendary | 1 in 68 | 1 in 72 |
| ...at night: an Epic | 19% | 19% |
| ...at night: a Legendary | 1 in 43 | 1 in 42 |
| ...at night: a super-rare one | 1 in 412 | 1 in 229 |
| Net in the sea: an Epic | 1 in 114 | 1 in 53 |
| Crab trap in the sea: a Legendary | 1 in 28 | 1 in 19 |
| Crab trap in deep water at night: a super-rare one | 1 in 284 | 1 in 237 |

  (One creature alone is a little rarer than before - there are more kinds to pick from - but no tier is.)
- Words that said otherwise are gone: Catch Book hints and "How to play", the Telescope's "not your sea", and the
  Fish Finder, which pinged over warm water for the warm-sea fish and now only pings over deep water.
- The sea plants and the sea friends followed on 2026-12-17 (the family said yes when asked): every sea plant grows
  in every sea (`design/farm.md`), wild gardens have the same kinds everywhere, and seals, sea lions and dugongs
  live by every kind of sea (`design/diving.md`). Nothing in the add-on asks for a warm or a cold sea any more; the
  Lighthouse Telescope still SAYS which kind you are looking at.

### More upgrades
All at the Shack Desk, paid from the money jar like the others. Numbers live with the tables named here.

| Upgrade | Price | What it does | Numbers |
|---|---|---|---|
| Fishing Net 2 - Big Net | 250 | reach 6 -> 9 blocks, comes up full 55% -> 75% of the time, ready again in 3 s instead of 4 | `catches.py` `NET["better"]` |
| Fishing Net 3 - Giant Net | 700 | reach 12, full 90%, ready in 2 s, and 3 throws in 10 scoop up two at once | same |
| Harpoon 2 - Quick Harpoon | 450 | ready again in 0.5 s (was 0.6), bolt speed 2.2 -> 2.6, a bolt passing 1.25 blocks from a creature's middle still catches it (was 1.0) | `dive_gen.py` `HARPOON["better"]` |
| Harpoon 3 - Master Harpoon | 1200 | 0.4 s, speed 3.0, 1.5 blocks | same |
| Double Hooks | 200 / 600 / 1500 | a rod catch is two at once 20% / 35% / 50% of the time | `upgrades.py` `HOOKS` |
| Chum Bucket | 300 / 800 / 2000 | a Rare-or-better creature swims up close to you every 4 / 2.5 / 1.5 minutes while you are by or on the sea | `upgrades.py` `CHUM` |
| Crew Training | 200 / 600 / 1500 | workers catch 1.25 / 1.5 / 1.75 times as fast (on top of the Lighthouse) | `upgrades.py` `TRAINING` |
| Treasure Magnet | 250 / 700 / 1800 | 6% / 10% / 15% of your own catches bring treasure: 5 to 300 Sand Dollars, about 25 on average | `upgrades.py` `MAGNET` |

- The net and the harpoon are the same items as before: it is the shack's level that makes them better, so nobody
  has to fetch a new one (the Tool Stand's button shows the new name).
- **The harpoon and the bosses**: a shorter cooldown is more hits on a boss too. The Master Harpoon shoots half as
  often again as the first one and no more (the perks suite checks that), and it does no more damage a hit - the
  bosses stay about as hard as they were tuned to be on 2026-12-12.
- **Chum Bucket** (`scripts/chum.js`): the "lucky sightings" idea from 2026-12-13, for a fisher who hunts with the
  harpoon. Which creature comes is rolled like a catch - the tiers' weights and the Lucky Charm - among the ones
  that would turn up at that spot (deep ones only over deep water, night ones only at night, crawlers only where
  the sea floor is within 16 blocks below you). It appears 7-13 blocks away with a splash, a line saying what it is
  and which way to look ("on your left"), and sparkles over it for 30 s. No more come while 3 are still near; none
  inside the shack's own square (tanks, the basement, under the decks). Harpoon workers leave a sparkling visitor
  to the players. A Secret creature nobody has caught is announced as "something secret". It is different from the
  Lighthouse's Fog Horn: that one brings a shoal of mostly common fish to the end of the dock when you tap it.
- **Treasure Magnet** (`scripts/perks.js`): only your own catches (rod, net, crab trap, harpoon), not the crew's.
  The Sand Dollars go straight into the money jar; a pirate's chest (150-300) is told to everybody.
- **Double Hooks**: the second catch is rolled for the same spot and counts like any catch (Catch Book, prizes); it
  comes a moment after the first so both get their say. The Giant Net's "two at once" works the same way.
- Tests: `tools/test_ocean_perks.py` (server_water).

## One price list for everybody (2026-12-13)

Asked for: "all players in the game share a common price list after selling rather than it being per player".

The Fish Crate's **Price list** used to show only the kinds *you* had caught, so a fish Dad caught had no price on
his son's list. Now the shack keeps one shared record (`ocean:known` in the world, `knownKinds()` / `learnKinds()` in
`state.js`) and everybody sees the same list:

- a kind joins the list when **anyone catches it** (rod, net, trap, harpoon...) or when **anyone sells it** at the
  crate (a fish a friend handed you, one from the Crew Barrel), or when the crew sells one straight to the jar;
- kinds caught before this change are picked up from each player's own record the first time the list is opened
  while they are in the game;
- a small grey `*` marks a kind a friend found that is not in your own Catch Book yet.

The **Catch Book** is still each player's own collection (first-catch prizes, biggest sizes): only the price list is
shared. Money and upgrades were shared already. Checked by section 12 of `tools/test_ocean.py`.

## Lucky Charm (2026-12-12)
The son: "a way to upgrade 'luck' that makes higher tiers of fish more likely to spawn."

**Lucky Charm** = a Shack Desk upgrade with five levels (250 / 600 / 1200 / 2500 / 5000 Sand Dollars; `upgrades.py`
key `luck`). Numbers: `catches.py` `CHARM`; the game: `scripts/luck.js`, `catch.js` rollCatch, `dive.js` luckyStay.
It works for everyone and everything at the shack - rods, the net, crab traps, the workers:

- **Catches**: every tier above Common gets `1 + 0.08 x level` times the weight for every tier it is above Common.
  At level 5: Uncommon x1.4, Rare x2, Epic x2.7, Legendary x3.8, Mythical x5.4, Cosmic x7.5, Secret x10.5, Celestial
  x14.8, Godly x20.7. The rarer the tier, the bigger the help - but each tier still stays rarer than the one below.
- **Swimming in the sea**: rare creatures the sea takes away again at once (`dive_gen.KEEP`) stay more often: up to
  `1 + 0.8 x level` times as often - five times as often at level 5 (a Legendary always stays instead of 75%, a
  Mythical 75% instead of 15%, Cosmic 55% / Secret 40% / Celestial 25% instead of 11% / 8% / 5%, a Godly 17.5%
  instead of 3.5%). More to see and to harpoon. (It was `1 + 0.4 x level`, three times at the top, until the family
  asked for more on 2026-12-13: "he likes to hunt with the harpoon a lot". Only the Lucky Charm does this; the
  Lighthouse lamp, the rod's luck and a good night's sleep help catches, not what swims.)

What that means at the water (weights turn into chances, so a tier grows a bit less than its weight):

| | no charm | level 1 | level 3 | level 5 |
|---|---|---|---|---|
| Rod with Luck III from a boat over deep water: a Legendary | 1 in 72 | 1 in 61 | 1 in 45 | 1 in 34 |
| ...at night: a Legendary | 1 in 42 | 1 in 36 | 1 in 27 | 1 in 21 |
| ...at night: a super-rare one (Mythical or better) | 1 in 229 | 1 in 166 | 1 in 92 | 1 in 55 |
| Crab trap in the sea: a Legendary | 1 in 19 | 1 in 15 | 1 in 11 | 1 in 8 |
| Crab trap in a deep sea: a super-rare one | 1 in 420 | 1 in 300 | 1 in 163 | 1 in 94 |
| Plain rod at the dock: Rare or better | 27% | 29% | 33% | 37% |

(These are today's numbers, worked out again on 2026-12-14 when every creature moved into every sea - see the top
of this file's newest section. On 2026-12-12 the first row read 1 in 68 / 56 / 41 / 31.)

Why it multiplies instead of adding to the rod's luck: the first try gave every level +0.6 luck, and with a Luck III
rod a Legendary only went from 1 in 68 to 1 in 57 at the top level - the luck formula flattens out, and nobody
would have noticed what they paid for. The old rule that the rod's luck helps tiers 6-10 only as much as a Legendary
(`LUCK_TOP`) is unchanged; the charm is now the thing that lifts the top tiers.
Buildings can add luck of their own with `addLuck((ctx) => number)` in `luck.js` (the Lighthouse's +1 at night
lives there). Tests: `tools/test_ocean_luck.py`.

## Even more common (2026-12-11)
"Make all the tiers more common on the world, Legendary especially."

| Tier | 2026-12-09 | Now |
|---|---|---|
| Uncommon / Rare / Epic | 50 / 15 / 7 | 60 / 25 / 12 |
| Legendary | 2.5 | 8 |
| Mythical / Cosmic / Secret / Celestial / Godly | 0.6 / 0.4 / 0.25 / 0.15 / 0.08 | 1.2 / 0.8 / 0.5 / 0.3 / 0.18 |

Rod from the Old Boat over deep water: Legendary 1 in 446 -> 1 in 171 (at night 1 in 258 -> 1 in 101); trap in the
sea: Legendary 1 in 72 -> 1 in 28. Super-rare tiers about twice as often.
Wild swimmers (`KEEP` in `dive_gen.py`): Rare 0.8 -> 0.95, Epic 0.65 -> 0.85, Legendary 0.3 -> 0.75, Mythical ..
Godly 0.06 / 0.045 / 0.03 / 0.018 / 0.012 -> 0.15 / 0.11 / 0.08 / 0.05 / 0.035; Golden Lobster always stays.

## More common (2026-12-09)
Asked for after playing, one after the other: "make legendaries more common", "the snow crab, king crab and golden
lobster", "the uncommons", then "everything somewhat more common, especially epics".

| Tier | Weight before | Now |
|---|---|---|
| Common | 100 | 100 |
| Uncommon | 34 | 50 |
| Rare | 10 | 15 |
| Epic | 3 | 7 |
| Legendary | 0.7 | 2.5 |
| Mythical / Cosmic / Secret / Celestial / Godly | 0.4 / 0.25 / 0.15 / 0.09 / 0.05 | 0.6 / 0.4 / 0.25 / 0.15 / 0.08 |

Plus `boost=3` on the Snow Crab, King Crab and Golden Lobster. What that does (no luck):
- Rod from the Old Boat over deep water: Common 64% -> 54%, Epic 1.9% -> 3.8% (a Great White 1 in 78 -> 1 in 40),
  Golden Marlin 1 in 1335 -> 1 in 446.
- Trap in the sea: Golden Lobster 1 in 605 -> 1 in 72; in deep water a King Crab 1 in 43 -> 1 in 13; in a cold sea a
  Snow Crab 1 in 14 -> 1 in 5.
- The ones you see swimming and crawling stay more often too (`KEEP` and `MORE` in `dive_gen.py`).
Each tier's weight must stay under the tier before it (the core test checks that).

## Super-rare tiers (2026-12-06)
The son asked for five tiers above Legendary: Mythical, Cosmic, Secret, Celestial, Godly, with new fish in each.
- `RARITY` 6-10 in `catches.py`: weights 0.4 / 0.25 / 0.15 / 0.09 / 0.05 (Legendary 0.7) - these were the
  first numbers; see "More common" above for today's. Lower weights (0.3 ... 0.008
  were suggested) would have made a Godly about 1 in 130,000 rod catches - hundreds of hours. Instead they are rare AND
  each lives in one special place (deep + night + Old Boat, cold + deep, warm + night...), so you have to go looking.
  (Since 2026-12-14 no place is a warm or a cold sea any more: deep water, the night, the Old Boat.)
- Luck: the formula `1 + luck * 0.35 * (rarity - 1)` would give a Godly 10.45x with Luck III (a Legendary 5.2x) and
  squash the tiers together, so luck counts rarity only up to `LUCK_TOP` = 5 (`catch.js` rollCatch does the same).
- 15 creatures (3 per tier) over rod, net and trap; none swims or is caught with the harpoon. Made-up and legend
  ones say so in their fact and tie it to something true; Barreleye, Ghost Octopus, Sea Pig and the moonfish (opah)
  are real animals.
- Secret (8): the Catch Book shows "???" with the unknown-fish icon and no hint until caught (`book.js` bookEntry).
- Catching one (6+): a big bold title for 5 s, a totem sound + sparkles for every player, "*** GODLY CATCH! ***"
  to everyone (also when a hired worker catches one: `recordCrewCatch`). Prices 550-7500, first-catch bonus 300-2000.
- Pictures get a soft glow in the tier's colour and more sparkles the higher the tier (`fish_art._tier_magic`).
