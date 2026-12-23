# Fishing Shack — a Minecraft Bedrock add-on

You start at a little fishing shack on stilts over the sea. Take a rod from the Tool Stand, catch fish,
sell them for Sand Dollars, buy upgrades for the shack, hire workers, and build an Old Boat Port.
**Your goal: catch as many fish and sea creatures as you can!**

## How to try it
1. Run `.\tools\deploy_ocean.ps1` (copies the packs into Minecraft).
2. In Minecraft: Create New World -> Behavior Packs -> activate **Fishing Shack (Behavior)**
   (the resource pack comes along automatically). Turn **cheats on** if you want the test commands below.
   A world type with lots of ocean near spawn is best, but not needed.
3. After changing anything, run deploy again and re-open the world.

Tip: Settings -> Creator -> turn on **Content Log GUI** so the game shows errors on screen.

## Starting out
- When you first join, the game looks for the sea: first right around you, then farther and farther out
  (up to about 1000 blocks; the screen says how far it is looking). When it finds open sea with a beach, it builds
  your **Fishing Shack** there and puts you inside, wherever you were. The shack becomes everyone's spawn point.
  Anyone who joins while it is looking is brought along too. It can take a minute or two when the sea is far away.
- The shack has a big cabin (11 x 9 inside, with a crafting table, a furnace, two chests and a bed), a deck all
  round it, a long dock (5 wide), and its own **Boat Port** with the Old Boat waiting. Where the bridge comes
  ashore, the land is cleared and made flat (a yard about 15 x 15) so you have room to build.
- Only if there is no sea anywhere near do you get a **Fishing Shack Kit**. Walk to the ocean, stand on the beach
  looking out over the water, and use the kit. (It needs open sea about 34 blocks wide and 45 blocks out.)
- Everyone gets a **Catch Book**. A "Fish Caught" scoreboard on the side of the screen shows who has caught the most.

## In the shack
The shack has wooden doors (they put themselves back if a monster breaks one), and there are **no drowned**
in this add-on: they never spawn, and any that turn up (like a zombie that sinks) are taken away.

| Thing | What it does |
| --- | --- |
| **Tool Stand** | Free tools: a fishing rod, and after upgrades a Fishing Net, Crab Traps, a Harpoon, Diving Gear and the Sea Garden's Seed Box. Lost your Catch Book? Get a new one here. |
| **Fish Crate** | Sell your catch (and sea plants) for Sand Dollars. Tap it holding a fish to sell that stack, or tap it to sell everything. |
| **Shack Desk** | The money jar. Buy upgrades here, and hire workers. |
| Barrel by the Fish Crate | The **Crew Barrel**: hired workers put their catch in it. |
| Boat Port on the dock | The shack's own dock for boats, with the **Old Boat** (see Boats below). |

The Sand Dollars are shared: everybody at the shack puts money in the same jar and the upgrades are for everyone.

## Catching things
- **Fishing Rod**: cast it into the water. When a fish bites you'll see **! ! !** and hear a ping — reel it in!
- **Fishing Net** (upgrade): look at the water and use it. Small sea creatures get scooped up (shrimp, starfish, seahorses,
  fish eggs, baby fish, scallops...).
- **Crab Traps** (upgrade): put them IN the sea. Come back later; crabs show inside when something is caught. Tap to empty.
  Crabs, lobsters, clams, oysters, sea urchins - and once in a while a Clam with a Pearl.
- **From a boat**: some creatures only bite out at sea from a boat (see Boats below)!
- **Harpoon** (upgrade): right-click (tap) and it shoots at once, straight and fast, where you look - under water too.
  It isn't used up. Hit a swimming sea creature and it's your catch (see Diving below).

There are **120 fish and sea creatures** (sharks too!). Where you fish matters: rivers and ponds only have cod and salmon;
the sea has much more - and every kind of sea (warm, cold, even frozen) has every creature, so you can fill the
whole Catch Book from your own shack. Deep water and night time each hide special ones, and the rarest
only bite from a boat. The Catch Book shows a shadow and a hint for every creature you haven't found yet,
plus a true fact about each real animal once you catch it.

New on 2026-12-06 (the son asked for "more fish: fish eggs, baby fish, clams, oysters, cuttlefish, white tipped reef
shark, Caribbean reef shark, clam with pearl, and a bunch of other fish"): Fish Eggs, Baby Fish, Clam, Oyster, Scallop,
Sea Urchin, Horseshoe Crab, Lion's Mane Jellyfish and the Clam with a Pearl (Epic) in the net (most of the
shellfish in crab traps too); Blue Crab and Nautilus (deep) in crab traps; Herring, Barracuda,
Flounder, Red Snapper (deep), Clownfish, Blue Tang, Lionfish, Moray Eel (night), Cuttlefish, Whitetip Reef Shark,
Goliath Grouper (deep), Mahi-Mahi (boat), Ocean Sunfish (boat), Manta Ray (deep), Sailfish (boat) and the legendary
Coelacanth (deep, at night) on the rod. (The Caribbean Reef Shark was already there. Some of these needed a warm or a
cold sea until 2026-12-14.)

New on 2026-12-18 ("more fish through all the different tiers, especially more in the higher tiers"): 35 more.
Common: Sea Bass, Mussel, Krill. Uncommon: Parrotfish, Triggerfish, Garden Eel. Rare: Flying Fish, Boxfish,
Blue-Spotted Ray, Mantis Shrimp. Epic: Tiger Shark (deep), Blue Lobster (trap), Blue-Ringed Octopus, Sawfish, Firefly
Squid (night). Legendary: Oarfish, Megamouth Shark, Blobfish and Dumbo Octopus (all in deep water) and the Immortal
Jellyfish (net, any sea). And three more in every super-rare tier - Mythical: Hippocampus (boat), Wishing Flounder
(night), Ammonite (deep trap); Cosmic: Galaxy Shark, Aurora Eel, Black Hole Anglerfish; Secret: three more real
deep-sea oddities to find out for yourself; Celestial: Sunburst Jellyfish, Eclipse Ray, Moonlight Nautilus; Godly:
Megalodon, the Sea Queen's Pearl and Poseidon's Marlin. Every one swims, crawls or drifts in the sea too, so the
Harpoon catches them, and they can go in the Aquarium and on the trophy wall.

Rarity: Common (white), Uncommon (green), Rare (blue), Epic (purple), Legendary (gold) - and five super-rare tiers
above Legendary: **Mythical** (red), **Cosmic** (aqua), **Secret** (dark purple), **Celestial** (yellow) and
**Godly** (bold dark red). Each super-rare creature hides in one special place, and catching one is a big moment:
a huge title, a sound and sparkles for everybody, and a message to everyone in the world (a hired worker's catch
too). Secret ones show only as "???" in the Catch Book - no picture, no hint - until somebody catches one.
Luck of the Sea helps them only as much as it helps a Legendary (`LUCK_TOP` in `catches.py`).

| Tier | Weight | Creature | Tool | Where | Price | 1 in ... catches there (Luck 0 / Luck III) |
| --- | --- | --- | --- | --- | --- | --- |
| Mythical | 1.5 | Baby Kraken | rod | deep water, night, Old Boat | 600 | 2,200 / 1,000 |
|  |  | Sea Serpent | rod | deep water | 650 | 1,800 / 750 |
|  |  | Glowing Mermaid's Purse | net, trap | night | 550 | net 1,400, trap 740 |
|  |  | Spider Crab | trap | deep water | 580 | 760 |
| Cosmic | 1 | Japanese Spider Crab | trap | deep water | 1150 | 1,100 |
|  |  | Comet Fish | rod | night | 1100 | 2,300 / 900 |
|  |  | Nebula Ray | rod | deep water, Old Boat | 1200 | 2,900 / 1,300 |
|  |  | Starlight Jellyfish | net | night | 1000 | 2,100 |
| Secret | 0.6 | Barreleye | rod | deep water, night | 2000 | 4,900 / 2,100 |
|  |  | Ghost Octopus | trap | deep water, night | 2100 | 2,100 |
|  |  | Sea Pig | net | deep water | 1900 | 3,500 |
| Celestial | 0.4 | Moonfish | rod | deep water, night, Old Boat | 3500 | 8,100 / 3,800 |
|  |  | Sunrise Flying Fish | rod | Old Boat | 3200 | 5,700 / 2,300 |
|  |  | Constellation Starfish | trap | night | 3000 | 2,800 |
| Godly | 0.22 | Leviathan | rod | deep water, night, Old Boat | 7500 | 14,700 / 6,900 |
|  |  | Neptune's Crown Crab | trap | deep water | 7000 | 5,200 |
|  |  | Golden Sea Dragon | net | night | 6500 | 9,700 |

(Luck only comes with the rod. A rod bite comes every 20-30 s, so a Godly is many hours of fishing even with Luck III.)
The first of each kind pays a bonus (Common 5 ... Legendary 150, Mythical 300, Cosmic 500, Secret 800, Celestial 1200,
Godly 2000), and so do big totals (10, 25, 50, 100, 250, 500, 1000 catches).

The creatures that also swim in the sea bite **much more often** than others of the same rarity (`boost` in
`catches.py`): anchovy 2x (it is common anyway), School of Sardines, yellowfin and bluefin tuna, butterflyfish,
Caribbean reef shark and mako shark 5x, great white, octopus, anglerfish and giant squid 4x, the (red!) lobster and
the whale shark 2x; cuttlefish and whitetip reef shark 3x (yellowfin and butterflyfish 3x since 2026-12-14, when
every creature moved into every sea). What that comes to today, with no luck:

| Where (plain rod unless it says so) | Chance of each |
| --- | --- |
| Any sea | anchovy 9.2%, yellowfin tuna 8.3%, butterflyfish 8.3%, octopus 6.2%, cuttlefish 4.7%, Caribbean reef shark 7.8%, whitetip reef shark 4.7%, clownfish 2.8%, bumblebee goby 2.8% |
| Deep water | bluefin tuna 6.4%, mako shark 6.4% |
| Deep water from a boat | great white 2.8%, whale shark 1.4% |
| Deep water at night (from a boat) | anglerfish 2.7%, giant squid 2.5% |
| Net, any sea | School of Sardines 8.0%, pistol shrimp 1.6% |
| Crab trap, any sea | lobster 11.8%, octopus 13.4%, pistol shrimp 3.3% |

## Diving
Seventeen creatures also **swim in the sea** where you can see them:
- every sea - warm, cold, even frozen: little anchovy shoals, sardine balls, striped cuttlefish with rippling fins,
  butterflyfish, bumblebee gobies, clownfish, yellowfin tuna, Caribbean reef sharks and whitetip reef sharks, and on
  the sea floor octopuses and red lobsters crawling about;
- deep water (10 or more blocks down): bluefin tuna, mako and great white sharks, the little anglerfish with its
  glowing lure, the giant squid with its long tentacles and the huge, slow, spotted whale shark (only one of each
  of those two at a time).

They are all gentle: nothing can hurt them, sharks never attack (a curious one may swim along with you for a bit),
and anything that bumps or hits them makes them swim away. One that ends up on land splashes back to the sea.
There aren't too many of them, so the game's own cod and squid still turn up.

- **Harpoon**: hit a swimming creature (or the game's cod, salmon, tropical fish, pufferfish or squid) and it's your
  catch - in the Catch Book, with the first-catch bonus and on the scoreboard, just like the rod. A bolt that
  only just misses a small fish still gets it. It never hurts players, workers, dolphins, turtles or pets; it gives
  drowned and guardians a little poke. A named creature is somebody's friend: it isn't caught. A harpoon catch
  counts wherever you are (an anglerfish you hit at noon is still an anglerfish; the rod only finds one deep at night).
  Seals, sea lions, dugongs and seagulls are sea friends: "you can't catch a friend!"
- **Diving Helmet**: water breathing and night vision while your head is under water (and Aqua Affinity: dig at
  normal speed under water).
- **Flippers**: move fast in the water (Depth Strider III, and Speed while in the water).
- **Wetsuit**: bumps hurt less in the water (Resistance).

The Catch Book has a **Harpoon catches** page.

## Sea Friends
**Seals**, **sea lions**, **dugongs** and **seagulls** can't be caught (not with the rod, not with the harpoon) and
nothing hurts them - but you can make friends with them! Tap one while holding something it likes to eat:
- seals, sea lions and seagulls eat fish (any catch you could eat yourself, or cod and salmon; seagulls love
  sardines and anchovies best);
- the dugong is a sea cow: it only eats seagrass (or kelp).

It eats one, hearts pop up, it makes a happy sound, and it goes on the **Sea Friends** page of your Catch Book
(how many times you fed it, and a true fact). The first friend of each kind pays **15 Sand Dollars**. A friend stays
around instead of wandering off.

Where to find them, by every kind of sea: seals on beaches, rocks and ice (and swimming there), sea lions on
beaches and rocks (they bark!), dugongs grazing in shallow sea water, seagulls flying over every coast. In the daytime a seagull or two flies round your shack and likes to perch on its fence posts.

## Sea Garden
Buy **Sea Garden** at the Shack Desk and the **Tool Stand** gets a **Seed Box** full of free cuttings. Swim down and
tap the sea floor holding a cutting to plant it (Sea Beans go on the beach, right by the sea). It grows - a new
cutting, young, growing, ripe - in 5 to 12 minutes, even while you are away. **Tap a ripe plant to pick it**: the
crop goes in your bag and the plant grows back. Tap one that isn't ripe to see how long it needs. Break a plant to
get its cutting back. Sell the crop at the **Fish Crate**; the Catch Book has a **Sea Garden** page.

| Plant | Where | Ripe after | Sells for |
| --- | --- | --- | --- |
| Seaweed, Sea Lettuce | any sea | 5 / 6 min | 1 / 2 each |
| Sea Grapes, Nori | any sea | 6 min | 3 each |
| Giant Kelp | any sea at least 4 deep: it grows 4 blocks tall! | 8 min | 2 each |
| Wakame / Dulse / Mermaid's Wineglass (Sea Garden 2) | any sea / deep water / any sea | 10 / 10 / 12 min | 4 / 4 / 6 each |
| Sea Beans (Sea Garden 2) | on the beach, at the water's edge | 9 min | 3 each |
| Kelp (the game's own) | it grows by itself | - | 1 for every 4 |

The garden can have 8 plants (16 with Sea Garden 2, 24 with Sea Garden 3, which also makes them grow faster). All
the details: `design/farm.md`.

## Upgrades (at the Shack Desk)
| Upgrade | Levels | Price | What it does |
| --- | --- | --- | --- |
| Fishing Net | 3 | 40 / 250 / 700 | The Tool Stand gets a Fishing Net; then a Big Net and a Giant Net: farther, fuller, sooner ready - the Giant Net sometimes scoops up two |
| Better Rod | 3 | 60 / 250 / 800 | The stand's rods get Lure + Luck of the Sea (faster bites, rarer fish) |
| Double Hooks | 3 | 200 / 600 / 1500 | A rod catch is sometimes TWO at once: 1 time in 5, 1 in 3, then every other time |
| Crab Traps | 3 | 75 / 300 / 800 | 3 / 6 / 10 crab traps, filling faster each level |
| Harpoon | 3 | 120 / 450 / 1200 | The Tool Stand gets a Harpoon; then a Quick Harpoon and a Master Harpoon: ready sooner, a faster bolt, and a near miss still catches |
| Diving Gear | 1 | 200 | The Tool Stand gets a Diving Helmet, Flippers and a Wetsuit |
| Chum Bucket | 3 | 300 / 800 / 2000 | Every few minutes a RARE creature swims up close to you by the sea - follow the sparkles |
| Crew Boat | 1 | 300 | A blue rowing boat for your workers: send them out to sea in it |
| Crew Training | 3 | 200 / 600 / 1500 | Your workers catch a quarter, a half, then three quarters faster |
| Fish Restaurant | 1 | 400 | A restaurant next to the shack: cook for customers (see below) |
| Sea Garden | 3 | 150 / 500 / 1200 | A Seed Box at the Tool Stand: grow sea plants on the sea floor (8 / 16 / 24 plants; more kinds at level 2, faster at 3) |
| Treasure Magnet | 3 | 250 / 700 / 1800 | Now and then a catch brings treasure up with it: Sand Dollars for the money jar |
| Market Stall | 2 | 400 / 1200 | Fish and sea plants sell for 25% / 50% more |
| Lighthouse | 1 | 2000 | A tall lighthouse! Workers catch 50% more, rare fish bite more at night |
| Aquarium | 1 | 2500 | Glass tanks for your catches and a kids' slide: visitors come and pay, more the more they like it (see below) |
| Water Park | 1 | 4000 | A park off the end of the dock: a Ferris wheel with a sprinkler over every seat and a Dolphin Lagoon (see below) |

## Boats
Craft an **Old Boat Port** from 5 planks + 2 fence gates of the same wood:

```
G . G
P P P
P . P
```

Stand at the water's edge, look out over the water and use it: a little old dock gets built, with the
**Old Boat** waiting at the end (slow, seats four). The shack comes with one Boat Port already, on the side of its dock. Tap a boat to get in. The first one in is the captain:
the boat goes the way the captain looks. Sneak to get out. If the captain gets out, the next rider takes over.
Getting out of a boat parked at a Boat Port puts you right on the end of its dock. Fell in the water? Every dock
has **ladders** on its sides (the shack's dock has four) to climb back up. Docks from before there were ladders
get them by themselves, and every dock upgrade puts a missing ladder back.

Tap the **Boat Port Post** at the land end of the dock to call your boat back, open the **Boat Shop**,
the **Boat Upgrades**, or **Change boat** (choose which of your boats waits at this dock). Bought boats are
everyone's, for ever.

| Boat | Price | Seats | Speed | Special |
| --- | --- | --- | --- | --- |
| Old Boat | free with every port | 4 | slow | |
| Flotation Raft | 30 | 4 | very slow | steady: doesn't rock on the waves |
| Old Canoe | 40 | 2 | slow | |
| Raft with Rescue Ring | 120 | 4 | slow | pulls swimmers nearby onto the raft: "Rescued!" |
| New Canoe | 250 | 2 | the fastest | |
| Raft with Motor | 400 | 4 | fast | putt-putt and smoke puffs |
| Old Fishing Boat | 700 | 6 | slow | small wheelhouse; its old net catches a creature every 40 s of sailing |
| New Fishing Boat | 1500 | 6 | fast | radio mast and lights; its net catches every 20 s |

(The game's own boat is faster than all of them, until you buy a Faster Engine.) Breaking the post gives you the
Boat Port item back.

### Boat Upgrades (at any Boat Port Post)
Paid from the shack's money jar, and they work on **every** boat, for everyone:

| Upgrade | Price | What it does |
| --- | --- | --- |
| Fix Up the Old Boat | 80, 200, 400, 700, 1200 | levels 2-6 for every Old Boat (see below) |
| Faster Engine | 200, 500, 1000 | every boat goes 20%, 40%, then 60% faster on the water (the New Canoe: 7 -> 11 blocks a second) |
| Fish Finder | 500 | fishing from a boat is luckier (rare fish bite more), and it goes *ping!* when you stop over deep water |
| Bigger Nets | 400, 900 | the fishing boats' nets catch 1.5 times, then twice as often (the New Fishing Boat: every 10 s) |

**Fix Up the Old Boat**, level by level (each level keeps everything from the ones before):

| Level | What changes | Speed (blocks a second) |
| --- | --- | --- |
| 1 | the Old Boat as it comes: oars and an old sooty lantern | 4 |
| 2 | a rusty little motor with a propeller that spins | 5 |
| 3 | a lamp on the post that lights up at night - it really lights the water round the boat | 5 |
| 4 | the propeller is cleaned: shiny metal | 5.75 |
| 5 | the whole boat is cleaned and varnished, with a white stripe | 5.75 |
| 6 | two steel propellers, and a clean net that dunks into the water and catches sea creatures every 30 s of sailing | 6.5 |

The Faster Engine makes every level faster still (level 6 with the best engine: about 10.5).

**The Boat Port grows with the Old Boat.** Every time the Old Boat goes up a level, every Boat Port in the world
gets better too (the shack's own one as well, and ports you build later start at the level you have):

| Old Boat level | What the Boat Port gets |
| --- | --- |
| 2 | the sunken half boards are mended, and a second lantern at the end of the dock |
| 3 | a tall lamp post that turns itself on at night |
| 4 | fresh new boards and clean, smooth stilts |
| 5 | a wooden gate over the way onto the dock |
| 6 | a shiny steel walkway down the middle, and a harbour bell on the gate - tap it to ring it |

The post's menu shows the port's level. Only the dock's own blocks are changed, so things you built on your dock stay.

## Workers
At the **Shack Desk**, press **Hire a worker**: 50 Sand Dollars for the first, 25 more for each one after.
Every new worker needs a **Fishing Kit**: buy one at the Shack Desk for 30 Sand Dollars (it goes in your bag, and hiring uses it up). The crew can be up to 6 workers.
Workers walk to their own spot on the dock and fish, about one catch a minute each, into the **Crew Barrel**
(when it is full they sell the catch into the money jar). The scoreboard has a **Workers** line, and every 5 minutes
there's a crew report in chat.

Tap a worker to talk: **Come with me** (they follow you, and hop into your boat if there's a seat, where they
fish too), **Go back to fishing**, **Change tool**, **Go out on the Crew Boat** or **Let them go home**. Workers
can't get hurt. Their catches don't go in your Catch Book: only what you catch yourself does.

**Tools.** Every worker starts with a fishing rod. **Change tool** gives them a **Harpoon** (the shack needs the
Harpoon upgrade) or a **Crab Trap** (the Crab Traps upgrade) instead:
- a harpoon worker spears the creatures that swim in the sea - tuna, sharks, octopuses, sardine schools. If one is
  swimming close by they spear that very one; you see the harpoon fly.
- a crab trap worker lowers a trap on a rope and hauls up crabs, lobsters, clams, oysters...
- harpoon and crab trap workers catch a little less often (every minute and a half), but what they bring up is
  worth more.

**The Crew Boat** (a Shack Desk upgrade, 300 Sand Dollars) is a blue rowing boat tied up by the end of the dock.
Only workers sit in it (six seats). Tell a worker **Go out on the Crew Boat**: they walk to the end of the dock
and step in, and the boat rows out to sea by itself. Out there they fish with their own tool, and the creatures
that only bite from a boat (hammerheads, great whites, the Golden Marlin...) can turn up. Send another worker and
the boat comes in to pick them up; **Come back to the dock** and it brings them in again.

## The Fish Restaurant
Buy **Fish Restaurant** at the Shack Desk (400 Sand Dollars): an open deck under a striped awning is built next to
the shack, with four tables and a kitchen. Tap the **Kitchen Rack** for the cooking tools, flip the **Restaurant
Sign** to OPEN, and customers walk in, sit down and order. Cook their dish, tap them with it in your bag, and they
pay - more for a better fish, more for good cooking (one to three stars), and a tip if you were quick.

| Dish | How to make it |
| --- | --- |
| Fish Sandwich | **Cutting Board**: put a fish on it, mash it flat with the Fish Masher (tap when the meter is in the green), peel it with the Fish Shredder (drag your crosshair across the fish, three times). **Fish Grill**: flip it with the Spatula when it says so, then take it off. **Sandwich Board**: tap to drop the top bun over the middle. |
| Grilled Fish | **Cutting Board**: peel it (don't mash). **Fish Grill**: flip, take off. |
| Fish Soup | **Cutting Board**: peel it (don't mash). **Soup Pot**: hold the Soup Ladle and move your crosshair round and round the pot. |

A customer whose three hearts run out just leaves; you keep the dish for the next one. All of it is explained in
`design/restaurant.md`.

## The Aquarium
Buy **Aquarium** at the Shack Desk (2500 Sand Dollars): a prismarine building with three glass tanks (the Big Blue
Tank, the Coral Tank and the Window Tank) and a kids' corner with a ladder and a slide is built on the deck next to
the shack, through a gap in the railing.
- **Put a creature in:** hold a fish or sea creature you caught and tap a tank's glass. You see it swimming (or
  crawling, or floating) in the tank. Tap the glass holding anything else that isn't a block to see what is in that
  tank and take one back out.
- **Visitors** come while you are near. Grown-ups walk round and look into the tanks; kids look too, then climb the
  ladder and go down the slide. On the way out they pay.
- **Stars:** the **Aquarium Desk** (and the sign over the door) shows how much visitors like it, one to five stars,
  and what would make it better: lots of different kinds, rare ones, something in every tank, a working slide.
  More stars, more visitors, and each one pays more (3 Sand Dollars at one star, 25 at five).
- Something broken (a tank lost its water, the slide is gone)? The desk has a **Mend the aquarium** button.
All of it is explained in `design/aquarium.md`.
- **Aquarium Café** (Aquarium Upgrades, 1300 Sand Dollars): a little pink café next to the Lighthouse, on a walkway
  from the deck. Visitors buy a Fish Cookie, Sea Ice Cream or Sea-Foam Lemonade (the **Bigger Menu** adds Jellyfish
  Jelly and Octopus Pancakes), but only while a worker serves there: with nobody behind the counter the shutters
  are down and it is closed. Send a worker from their own menu, or from the café's board. More in `design/cafe.md`.

## The Water Park
Buy **Water Park** at the Shack Desk (4000 Sand Dollars): the builders build a park on stilts off the end of the
dock - walk along the boardwalk from the dock to its gate.
- **Ferris wheel:** tap the gondola at the bottom to get in. The wheel turns while you ride, and the sprinkler over
  your seat sprays you (a big shower at the top!). Sneak to get off: you float down onto the platform.
- **Dolphin Lagoon:** Bubbles the dolphin swims round and leaps. Jump in (you can breathe in the lagoon) and tap a
  dolphin to ride it; sneak to get off onto the edge.
- **Water Park Desk** (at the gate): how much guests like it (one to five stars), the park's own upgrades - Wheel
  Lights, Splash Pad, More Dolphins, Dolphin Hoops, Water Slide, Big Splash Bucket - and **Mend the park**.
- **Guests** come while you are near: they watch the dolphins, ride the wheel, splash about, and kids go down the
  slide. They pay on the way out. No boss can be called at the park. More in `design/waterpark.md`.

## Changing things
Almost everything is in tables — change a number, run `python tools/make_ocean.py`, then deploy:
- `tools/ocean/catches.py` — every fish and sea creature: name, rarity, where it lives, size, price, colours, fun fact.
- `tools/ocean/upgrades.py` — upgrade prices and what they say; worker and Fishing Kit prices; how much Double Hooks,
  Crew Training, the Treasure Magnet and the Chum Bucket do (`HOOKS`, `TRAINING`, `MAGNET`, `CHUM`).
- `tools/ocean/shack.py` — the shack's building plan (and the Lighthouse).
  `python tools/preview_ocean_shack.py out.png` draws it so you can see a change without the game.
- `tools/ocean/fish_art.py` — the pictures of the fish (drawn by code from the colours in catches.py).
- `tools/ocean/boat_gen.py` (`BOATS`) — every boat: name, price, seats, speed, net timing; `BOAT_UPGRADES`: the
  Boat Upgrades' prices and how much they do; `boat_models.py` draws the boats.
- `tools/ocean/restaurant_gen.py` — the Fish Restaurant: dishes and what they pay, how hard the cooking games are,
  how many customers come and how patient they are.
- `tools/ocean/workers_gen.py` — workers' names, looks and what they say; `TOOLS` (rod, harpoon, crab trap: how
  much slower each one catches) and `CREW_BOAT` (where it waits, how far out it rows, how fast).
- `tools/ocean/dive_gen.py` — the swimming creatures (size, speed, where and how often they turn up), the harpoon
  (speed, cooldown) and the diving gear (what each piece does); `dive_models.py` draws the creatures.
- `tools/ocean/friends_gen.py` — the sea friends: what they eat, where they live, the new-friend bonus;
  `friends_models.py` draws them. `python tools/preview_ocean_dive.py out.png` draws creatures and friends.
- `tools/ocean/farm_gen.py` — the Sea Garden: every sea plant (where it grows, how long, how much a picking gives,
  price, fact, its pictures), the game's kelp at the Fish Crate, plants per Sea Garden level.
- `tools/ocean/aquarium_gen.py` — the Aquarium: how often visitors come and what they pay (`A`), what makes them
  like it (`LIKE`, `STARS`), how many creatures each tank holds, how creatures move in a tank, what visitors say;
  `aquarium_models.py` draws the visitors, the tank creatures and the desk. The building is `AQUARIUM` in `shack.py`.
- `tools/ocean/cafe_gen.py` — the Aquarium Café: price, menu (treats, prices, who buys what), what visitors say;
  `cafe_plan.py` is the café building.
- `tools/ocean/waterpark_gen.py` — the Water Park: guests, the wheel, the dolphins, the upgrades and their prices,
  what guests say; `waterpark_plan.py` is where everything is built, `waterpark_models.py` draws it.

## Cheats (cheats on; type in chat)
- `/scriptevent ocean:money 500` — put 500 Sand Dollars in the money jar
- `/scriptevent ocean:shack here` — build the shack at the best spot by the sea near you
- `/scriptevent ocean:shack tp` — go to your shack
- `/scriptevent ocean:shack repair` — put back a missing Tool Stand, Fish Crate or Shack Desk
- `/scriptevent ocean:shack far 300` — new players: look for the sea at most 300 blocks away (`far 0`: only nearby)
- `/scriptevent ocean:board off` (or `on`) — hide or show the scoreboard
- `/scriptevent ocean:drowned on` — let drowned back into the world (`off` takes them away again)
- `/scriptevent ocean:boat here` — build a boat port in front of you (no item needed)
- `/scriptevent ocean:boat own new_fishing_boat` — have a boat without paying (`own none` forgets them all);
  then `/scriptevent ocean:boat use new_fishing_boat` puts it at the nearest port.
  Boat names: `raft`, `old_canoe`, `rescue_raft`, `new_canoe`, `motor_raft`, `old_fishing_boat`, `new_fishing_boat`
- `/scriptevent ocean:boat upgrade engine 3` — a Boat Upgrade at that level for free (`fixup` 1-6 (the Old Boat's
  level), `engine` 0-3, `finder` 0-1, `nets` 0-2; no number = one level more); `/scriptevent ocean:boat buyup engine` buys the next level with money
- `/scriptevent ocean:dive gear` — a Harpoon and all the Diving Gear (no upgrades needed);
  `/scriptevent ocean:dive wear` (or `off`) puts the gear on (takes it off)
- `/scriptevent ocean:dive spawn great_white 3` — sea creatures in front of you (look at the water). Names: `anchovy`,
  `sardine_school`, `butterflyfish`, `bumblebee_goby`, `yellowfin_tuna`, `bluefin_tuna`, `octopus`, `lobster`,
  `reef_shark`, `mako_shark`, `anglerfish`, `great_white`, `giant_squid`, `whale_shark`, `clownfish`, `cuttlefish`,
  `whitetip_reef_shark`
  (they have spawn eggs in Creative too)
- `/scriptevent ocean:dive list` — how many of each sea creature are near you
- `/scriptevent ocean:friends spawn seal 2` — sea friends in front of you: `seal`, `sea_lion`, `dugong`, `seagull`
  (spawn eggs too); `/scriptevent ocean:friends list` — the friends you have made;
  `/scriptevent ocean:friends gulls off` (or `on`) — no seagulls round the shack
- `/scriptevent ocean:garden grow` — every sea plant is ripe at once; `/scriptevent ocean:garden seeds` — cuttings
  of every kind; `/scriptevent ocean:garden list` — your Sea Garden
- `/scriptevent ocean:aquarium visitor` (or `visitor kid`, `visitor adult`) — a visitor walks up now;
  `/scriptevent ocean:aquarium stars` — the points and stars; `/scriptevent ocean:aquarium mend` — rebuild it as it was
- `/scriptevent ocean:park guest` (or `guest kid`, `guest adult`) — a Water Park guest walks up now;
  `/scriptevent ocean:park stars`; `/scriptevent ocean:park mend` — rebuild the park as it was

## For grown-ups: how it's built
- `OceanAddon/behavior_pack` + `OceanAddon/resource_pack`, namespace `ocean:`.
- Generated by `python tools/make_ocean.py` from the tables in `tools/ocean/` (one `<feature>_gen.py` per feature).
  Hand-written: `behavior_pack/scripts/*.js` (one file per feature, imported from `main.js`).
- The rod is the game's own; the add-on's fishing loot makes every fish a stand-in item that `scripts/catch.js`
  swaps on the spot for a catch from the table, picked by biome, water depth, night, being in a boat and rod luck.
- Tests: `python tools/test_ocean.py` (core, ~8 min), `tools/test_ocean_boat.py`, `tools/test_ocean_workers.py`,
  `tools/test_ocean_crew.py` (the workers' tools and the Crew Boat), `tools/test_ocean_restaurant.py`,
  `tools/test_ocean_dive.py` (harpoon, diving gear, swimming creatures, catch rates, sea friends),
  `tools/test_ocean_farm.py` (the Sea Garden: planting, growing, picking, selling sea plants),
  `tools/test_ocean_aquarium.py` (the Aquarium: tanks, stars, visitors, the slide, wrecking and mending; `--real`
  also buys it in a copy of the newest real world), `tools/test_ocean_cafe.py` (the Aquarium Café),
  `tools/test_ocean_waterpark.py` (the Water Park: the wheel, the dolphins, the upgrades, guests, mending, reloads),
  `tools/test_ocean_wild.py` (a real generated world: a player who joins far from the sea gets the shack)
  (a local Bedrock Dedicated Server with simulated players; see `tools/ocean_bds.py`).
- Design notes: `OceanAddon/design/`.
