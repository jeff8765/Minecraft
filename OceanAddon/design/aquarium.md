# The Aquarium

The request, in the young designer's words: *"Can you buy an aquarium for 2500 sand dollars that you can put fish
in and have visitors, adults just look, kids play on slides too, and visitors pay more money the more they like the
aquarium."*

Code: `OceanAddon/behavior_pack/scripts/aquarium.js` (the game), `tools/ocean/aquarium_gen.py` (every number and
word), `tools/ocean/aquarium_models.py` (the visitors, the tank creatures, the desk), the `AQUARIUM` part in
`tools/ocean/shack.py` (the building). Tests: `tools/test_ocean_aquarium.py`.

## How to play
1. Buy **Aquarium** at the Shack Desk (2500 Sand Dollars). A prismarine building goes up on the deck next to the
   shack (to the left, looking out to sea), with a gap in the railing to walk in. Inside: three tanks, a desk, and a
   kids' corner with a ladder, a slide and a soft carpet to land on.
2. **Put creatures in.** Hold a fish or sea creature you caught (anything from the Catch Book) and tap a tank's
   glass. One goes in, and you see it in the tank, looking just like it does in the sea (the same 3D model, colours
   and tail-wagging; the game's own cod, salmon, tropical fish, pufferfish and squid look like the game's): fish swim
   to and fro and turn round at the ends, lobsters and sea pigs crawl along the bottom, crabs go sideways facing the
   glass, clams and starfish sit still, jellyfish float up and down.
   - Tap the glass holding something else (not a block) and you see what is in that tank; tap one to take it back.
   - The **Aquarium Desk** does the same with menus (put in / take out), for players who prefer buttons.
   - The Big Blue Tank holds 8, the Coral Tank 5, the Window Tank 3.
3. **Visitors come** while you are near. They walk over from the land, through the door, to two or three tanks with
   something in them, and stand at the glass saying what they see ("WOW! A real Leviathan!"). Grown-ups mostly look
   with their hands behind their backs; kids mostly point, and they climb the ladder and go down the slide
   ("Wheee!"), then cheer on the mat ("Again! Again!").
4. **They pay on the way out**, and say how many stars they give it. The more they like it, the more they pay:
   3 Sand Dollars at one star up to 25 at five; a kid who went down the slide pays 2 more. More stars also mean
   visitors come more often and more of them at once.
5. **Stars** are on the sign over the door and on the desk, with what would make it better.
6. **Aquarium Upgrades** (Aquarium Desk -> Aquarium Upgrades, paid from the shack's Sand Dollars):

| Upgrade | Price | What it does |
| --- | --- | --- |
| Bigger Tanks (3 levels) | 600 / 1200 / 2500 | each level: the Big Blue Tank holds 2 more, the Coral and Window Tanks 1 more (8/5/3 -> 14/8/6) |
| Sea Decorations | 800 | kelp and sea grass in the tanks' water, more coral and sea lanterns in their sand; 8 more points |
| Gift Shop (2 levels) | 1000 / 2000 | a barrel of toys with a sign, in front of the slide's tower; visitors walk there before going home, say which toy they buy (the best creature they saw) and pay 3 (level 2: 6) more |
| Big Signs | 700 | three signs on the aquarium's wall facing the deck (by its door); visitors come 30% more often and one more at a time |
| Play Floor | 1800 | a second floor upstairs, up real stairs: the Rainbow Tank, and room for the kids' rides |
| Sky Gallery | 3000 | a third floor on top (needs the Play Floor): glass walls, a glass roof with a little dome, the Sky Tank and the Sunny Reef Tank |
| Deep Sea Room | 2200 | a basement UNDER the water, down the stairs: dark and glowing, the Abyss Tank and the Glow Tank, and glass walls to look out at the real sea |

7. **More floors** (2026-12-12, the young designer: *"add second and third floors as well as a basement"*). Buy them
   at the Aquarium Desk (Aquarium Upgrades). The builders put up a stairwell on the deck side of the aquarium (next
   to the deck's corner, over the water) with a doorway into every floor, and real stairs you can run up and down:
   three steps, a landing, three steps back, and you are one floor up. It only goes as far up and down as the floors
   you bought. Tanks on the new floors work just like the ground floor's (tap the glass holding a catch, or use the
   desk). Visitors walk to the stairs, go up or down, and look at the tanks there; in the Deep Sea Room they also
   look out of the big windows at the real sea ("Look at the real sea!", or "A wild Cod swimming past!" when a real
   creature is out there). Every extra floor with something on show: 4 more points, visitors pay 2 more each, look
   at one more tank, and one more comes at a time.

### What visitors like (points -> stars)
| | points |
| --- | --- |
| every different kind on show | 3 |
| every creature, by its rarity | Common 1, Uncommon 2, Rare 4, Epic 7, Legendary 12, Mythical 18 ... Godly 35 |
| ...a second (third...) of the same kind | half of that |
| every tank with something in it | 2 |
| every tank has something in it | 4 more |
| the slide works | 4 |
| every extra floor (Play Floor, Sky Gallery, Deep Sea Room) with something on show | 4 |

("every tank has something in it" counts the tanks of every floor that is bought.)

1 point = one star, 15 = two, 35 = three, 60 = four, 100 = five. An empty aquarium has no stars and nobody comes.
Only tanks that still have their water count. Examples (tested): one cod = 10 points (1 star); cod, salmon,
clownfish in two tanks = 21 (2 stars); six kinds in all three tanks = 44 (3 stars); seven kinds with one very rare
creature = 84 (4 stars).

## Why it works the way it does
- **Tap the glass to put a creature in.** That is where a child looks, and the tank they tap is the tank it goes in.
  Holding a block, a glass tap does nothing special, so you can still build against the aquarium.
- **Each creature wears its sea model** (2026-12-11, asked for by the family: "make the fish in the aquarium look the
  same as the fish in the ocean"; before that they were flat pictures of the catch). Still ONE display mob
  (`ocean:tank_fish`) for all the catches (120 since 2026-12-18): its render controller picks the model, skin and material by `ocean:kind`,
  and it plays that creature's own animations (tail, fins, tentacles: they run on the clock, so they work without the
  creature really moving). Each model is copied as `geometry.ocean.tank.<key>` inside wrapper bones (`tk_move` where
  it is, `tk_size` how big, `tk_turn` which way it faces, `tk_mid` centres it), so the tank can shrink it (`SIZES`:
  its longest side 0.45-1.3 blocks, at most `MOST_TALL` 1.5 high) and swim it about by animation: no script work
  every tick. The game's own fish use the game's models (copied into `tools/ocean/vanilla_fish_geo.json`) and the
  game's skins by path; the tropical fish is coloured by the game from `minecraft:color` / `color2` (orange, white
  stripes). Picture of all of them to scale: `aquarium_models.preview_tank_fish`. Tank mobs made before this are
  replaced once (`ocean:aqv`).
- **The tank's contents are saved, the mobs that show them are not "the truth".** The world remembers which catches
  are in which tank; every second (while somebody is within 64 blocks) the script makes the mobs match: one mob per
  creature, tagged with its tank and number. So nothing doubles after a reload, a creature in a tank that lost its
  water disappears and comes back when it is mended, and stray mobs are taken away.
- **Visitors are their own mob** (`ocean:visitor`): the restaurant's people (same bodies, clothes and kid sizes)
  with extra poses (look, point, climb, slide). They have their own id because the restaurant's script takes away
  any customer it does not know. Like the restaurant's customers, they are walked by the script along a path over
  the shack's floor, are not saved, and nothing hurts them.
- **Paid on the way out, only while you are near.** You see the money coming in ("+16 Sand Dollars from a visitor
  at the Aquarium"), and an aquarium nobody visits earns nothing (it is a thing to play with, not an idle farm).
  When nobody has been near for 20 seconds the visitors go home.
- **Stars come from variety and rarity**, which is what the child does anyway (catching new things), and the hints
  say what to do next. A full aquarium of common fish gets about four stars; five needs some rare ones.
- **Forgiving when things break.** A tank without water: its creatures are hidden but still yours, it doesn't
  count, and the desk says so (with a Mend button that rebuilds the whole aquarium as it was). A broken slide: kids
  skip it. The door blocked: visitors just appear inside. No path out: they wave and vanish. Nothing throws.

## The floors: how they are built (2026-12-12)
Plan: `tools/ocean/aquarium_floors.py` (picture: `aquarium_models.preview_floors` -> `design/aquarium_floors.png`).
Plan coordinates as in shack.py; every storey is 6 high:

| Floor (key) | floor block | you stand | room | tanks (water x, z) | where visitors stand |
| --- | --- | --- | --- | --- | --- |
| Deep Sea Room (`basement`) | -6 | -5 | -5..-1 | Abyss x -18..-13, z 14 (its back is the land-side window); Glow x -17..-14, z 19 | Abyss (-17,16) (-14,16); Glow (-16,17) (-14,17) (-16,21) (-14,21); windows on the sea (-21,15) (-21,18) (-21,21) looking -x, (-16,22) (-12,22) looking +z |
| ground (`ground`) | 0 | 1 | 1..5 | as before | as before |
| Play Floor (`floor2`) | 6 | 7 | 7..11 | Rainbow x -21..-20, z 20..22 (rainbow-glass lid) | (-18, 20..22) looking -x |
| Sky Gallery (`floor3`) | 12 | 13 | 13..17 | Sky x -21..-20, z 14..18; Sunny Reef x -17..-13, z 22 | Sky (-18,15) (-18,17); Reef (-17,20) (-15,20) (-13,20) |

- **The stairwell**: x -9..-7, z 17..23 (inside x -9..-8, z 18..22), over the water past the deck's corner. A doorway
  into every storey through the aquarium's wall x -10 at z 18 (the ground floor's windows on that side become wall).
  From a storey whose floor block is F: stairs at (-8, F+1, 19), (-8, F+2, 20), (-8, F+3, 21) going +z, a landing at
  z 22, then (-9, F+4, 21), (-9, F+5, 20), (-9, F+6, 19) going back, and you come out on (-9..-8, 18) one storey up.
  Visitors walk the same line (a scripted line of points along the real steps, `STAIRS["up"]`).
- **Parts** (all LOOSE), built in this order, each putting back what an earlier part's AIR wiped:
  `aq_stairs_0` (the stairwell's ground storey; with the first of Play Floor / Deep Sea Room), `aq_stairs_down`,
  `aq_basement`, `aq_stairs_up1`, `aq_floor2`, `aq_stairs_up2`, `aq_floor3`. Mending builds the ground floor, then all
  of these that are bought, then the other upgrades.
- **Under the water**: the Deep Sea Room and the stairs down are built shell first (floor, walls, glass), then the
  inside is filled with glass, then made air, then the tanks; the doorway between them last. The glass step matters
  in the real sea: kelp and sea grass hold water in a second layer, and a script turning them straight into air
  leaves that water behind. On a copy of the family's world (kelp right where the stairs go down) the stairs and the
  room flooded a second after building, so visitors could never get down. Through glass it stays dry. `shack_gen.check_floors()` builds every way of buying the
  floors box by box (and mends them) and fails if water could pour into air at any moment; it also checks that every
  visitor square is reachable from the stairs on its floor, looks at its glass, every tank is full and lidded, and
  that the stairs can be walked (a block underfoot, two of air above) all the way.
- **Mending with the Play Floor**: the ground floor's part starts by clearing y 1..6, which would let the Rainbow
  Tank's water fall through for a moment, so mending builds `aq_ground_mend` instead (the same part, clearing y 1..5).
- **The window strip**: in a shallow sea the sea floor could cover the Deep Sea Room's long window, so natural ground
  in a strip 3 wide outside it (-x side only) is turned into water after building and mending (`clearWindow`).
- **Old worlds**: nothing is built until bought. The Big Signs used to hang at z 17, 19, 21 (where the stairwell
  goes): a world that had them gets them moved once (`D().signsMoved`). The worker fishing spot that would have faced
  the stairwell, (-8, 1, 16), was swapped in place for (2, 1, 29) on the dock (workers remember spots by index).
- **Hooks for other scripts** (exported by aquarium.js, used by the kids' rides): `hasFloor(key)`, `standY(key)`,
  `addAquariumButton({label, icon, open})`, `addLike(fn)`, `addVisitorPlan(fn)`, `addVisitorStep(kind, go)`,
  `visitorWalk(v, {floor, x, z}, then)`, `visitorLine(v, point, seconds, yaw, then)`, `visitorPose`, `visitorSay`,
  `visitorNext`, `visitorMob`, `planPoint(lx, ly, lz)`, `planCell(x, z, y)`. `findPath` in workers.js takes an optional
  fourth argument, the world y to search at.
- **Kept free for the rides** on the Play Floor (`RIDES_ROOM`): nothing of ours at y 7..8 on x -20..-16 z 14..18,
  x -14..-12 z 14..16, x -16..-14 z 21..22, x -13..-11 z 17..22 and row z 19 (x -18..-11); the +z wall is plain
  between x -15 and -11.

## Numbers you might want to change
All in `tools/ocean/aquarium_gen.py` (then `python tools/make_ocean.py` and deploy). The price is in
`tools/ocean/upgrades.py`; the building in `tools/ocean/shack.py` (`AQUARIUM`, `AQ_TANKS`, `AQUARIUM_SPOTS`).

| Name | Now | What it does |
| --- | --- | --- |
| `A["PAY"]` | 3, 6, 10, 16, 25 | what a visitor pays at 1..5 stars |
| `A["KID_TIP"]` | 2 | extra from a kid who went down the slide |
| `A["EVERY"]` | 70-100 ... 30-45 s | time between visitors at 1..5 stars |
| `A["MOST"]` | 2, 3, 3, 4, 5 | visitors in the aquarium at once |
| `A["KIDS"]` | 0.4 | share of visitors who are kids |
| `A["VIEWS"]`, `A["VIEW"]` | 2-3 tanks, 4-7 s | how long a visit is |
| `A["SLIDES"]` | 1-2 | goes on the slide per kid |
| `A["WALK"]`, `CLIMB`, `SLIDE`, `LAND` | 2.5 blocks/s, 1.6 s, 1.2 s, 1.6 s | how fast they move |
| `A["NEAR"]`, `A["AWAY"]`, `A["FIRST"]` | 40 blocks, 20 s, 4 s | when visitors come and go |
| `A["WORKS"]` | 0.6 | a tank counts while this much of its water is there |
| `LIKE`, `STARS` | see the table above | how much visitors like it |
| `HOLDS` | 8, 5, 3; Rainbow 5; Sky 6, Reef 5; Abyss 5, Glow 4 | creatures per tank |
| `FLOOR_BONUS` | 4 points, 2 Sand Dollars, 1 more tank, 1 more visitor | for every extra floor with something on show |
| `STAIRS_SPEED`, `SEA_LOOK` | 2 blocks/s, 0.35 | how fast visitors take the stairs; how many go down just to look at the sea |
| `STYLE`, `SPEED`, `STILL`, `SIZES`, `MOST_TALL`, `MOST_ACROSS` | | how creatures move in a tank and how big they look |
| `AQ_UPGRADES` | see the upgrades table | the Aquarium Desk's upgrades: names, prices, words |
| `MORE_ROOM`, `DECOR_POINTS`, `GIFT`, `GIFT_STOP`, `SIGN` | 2/1/1, 8, 3/6, 2.5 s, x0.7 +1 | what the upgrades do |
| `SAYS`, `HINTS`, `STAR_WORDS` | | everything visitors and the desk say |

Roughly what it earns while you are near: about 140 Sand Dollars an hour at one star, about 650 at three stars and
about 2500 at five (one visitor every 30-45 s, 25 each). So the 2500 it costs comes back in an hour or two of
playing near a really good aquarium, more slowly at first.

## Tested (`tools/test_ocean_aquarium.py`)
2026-12-11 (65 checks): everything below, plus the upgrades: Bigger Tanks costs the table's price and each level adds
room (a fourth sardine goes into the Window Tank, a fifth doesn't; after 3 levels "as good as it gets", no money
taken); Sea Decorations puts kelp and sea grass in the water, the tanks still count as full, points go up by exactly
8, and mending puts the kelp back; Big Signs puts up three signs, one more visitor at a time and 0.7x the waiting;
Gift Shop builds the barrel, a visitor plans the stop, stands at it and pays PAY + 3; Gift Shop 2 makes it 6; the
levels are remembered after /reload.

On a local Bedrock Dedicated Server (flat world, test sea, a simulated player; 2026-12-06):
- Without the upgrade nothing is there and nobody comes; buying it costs the table's price and builds the desk, the
  sign, three tanks with water and glass in front of every place visitors look from, the ladder and slide, the gap
  in the railing and the doorway.
- Empty: no stars, nobody comes, the sign says so.
- A real tap on the glass holding a cod puts it in (one from the bag), and its mob appears inside that tank with the
  cod's picture, style and size, swimming no further than the tank goes; holding a stick puts nothing in; taking it
  out gives the cod back and the mob goes; a full tank says no; one mob per creature.
- Points and stars for five different aquariums match the table exactly; the sign and the desk show them.
- A grown-up appears where the bridge meets the land, walks in, stands at a tank's glass facing it, says what they
  see, answers a tap, looks at 2-3 tanks, pays exactly `PAY[stars]`, walks out and is gone; the aquarium counts it.
- A kid climbs (climbing pose, going up), slides (sliding pose, from about 2 blocks up down to the floor), lands and
  cheers, and pays `PAY + KID_TIP`.
- By the clock: visitors come up to `MOST`, each at their own place; with nobody near they go and no more come; the
  `/scriptevent ocean:aquarium visitor` cheat works.
- Wrecked: a tank emptied of water hides its creatures, scores less, refuses new ones and the desk says why; a
  broken slide stops counting and a kid skips it; a blocked doorway still lets a visitor in and out (paying);
  mending puts the water, slide and doorway back and the creatures reappear.
- Strays (a visitor and a tank creature nobody knows) are taken away; after `/reload` the tanks are remembered,
  every creature shows once, old visitors are gone, the earnings are remembered.
- No content-log errors from our packs.

### On a copy of the family's real world (`--real`, 2026-12-06)
The shack there faces north, with the Lighthouse and Bunk Room. Buying the aquarium built it whole (water in every
tank, a working slide); four creatures showed in their tanks; a grown-up and a kid walked in from the land on foot,
looked, the kid went down the slide, and they paid 14 together (two stars: 6 each, and 2 more for the slide); no
content-log errors.

### The floors (section 12 of the test, 2026-12-13)
The Sky Gallery can't be bought before the Play Floor (no money taken). Each floor costs its price and is built:
real stairs, the doorway, the tanks full of water behind glass, the rides' room on the Play Floor left empty. A real
tap on the Rainbow Tank's glass upstairs puts a cod in, and it swims in that tank. The points count every floor (4
more for every extra floor with something on show). A simulated player walks up the real stairs to the Play Floor and
back down. This found that the ceiling over each landing left only 2 blocks of head room, so nobody could turn onto
the second flight. The gap over the landing is open now, with a rail block beside it, and `shack_gen.check_floors()`
checks head room for every step. A visitor goes up, looks into the Rainbow Tank, comes down and pays 2 more. The Deep
Sea Room is built under water, stays dry (only its tanks hold water), and the sea strip outside its window is water.
A visitor goes down, looks into both tanks and out of a window ("the real sea"), and pays more. The Sky Gallery has
both its flights, both tanks and its dome; a visitor climbs two flights and back. Wrecking the aquarium (a tank
emptied, a stair taken away, a basement window broken so the sea pours in) is noticed. The desk offers Mend, nobody
tries the broken stairs, and mending puts everything back: the Deep Sea Room is dry again and the points are as
before. The hooks: addLike (points, desk line, hint), addAquariumButton (a button whose label is made for the
player), hasFloor/standY, and a plan step that walks a visitor up to the Play Floor, hops and goes on to pay. A plan
hook that throws, and a step that never ends, don't strand the visitor. /reload remembers floors, tanks and
creatures. On the real copy: the Play Floor and the Deep Sea Room bought and built whole, their stairs whole, the
window squares dry; one visitor goes up and one goes down.

## NOT tested (look at these in the real game)
The test server has no screen, so nothing about how things LOOK was seen in the game:
- The floors: the Rainbow Tank's coloured lid, the Sky Gallery's glass roof and dome, the dark Deep Sea Room with its
  froglights. Is it dark enough to feel deep, and bright enough to see? Do the stairwell's glass and sea lanterns look
  right? Seen only in `design/aquarium_floors.png`.
- The floors' upgrade icons (fireworks, feather, nautilus textures) in the Aquarium Upgrades form.
- A real player running up the stairs (only a simulated player walked them) and real sea creatures swimming past the
  Deep Sea Room's windows ("A wild ... out there!"; nothing swims past on the test server).
- A shallow sea in the real world: is the sea floor right outside the Deep Sea Room's window turned into water as
  planned (`clearWindow`)? In the test sea and the real copy there was nothing to clear.
- The tank creatures (3D models since 2026-12-11): do they swim HEAD FIRST? (`aquarium_models.TURN` = -90 turns a
  model to face +x; if they swim backwards, make it 90.) Do they stay inside the glass, and is the size right? Do
  crabs face the visitors? Does the game's tropical fish show orange with white stripes (it depends on the game
  colouring our mob like its own)? Do the cod/salmon/pufferfish tails wag?
- The upgrades: the kelp and sea grass in the tanks, the Gift Shop barrel and sign, the Big Signs' text.
- The visitors' new poses (look, point, climb, slide) were checked only in pictures drawn by
  `aquarium_models.preview(folder)`, with the same numbers. Does the slide pose sit ON the copper, leaning back?
- The Aquarium Desk block's look and its light.
- The sign text with the stars (the star letter `★` should show on signs).
- The forms (putting in / taking out from the desk) on a phone or tablet.
- A tap on the glass with an EMPTY hand (a simulated player's empty hand does not tap, so the test taps holding a
  stick). If an empty hand does nothing in the real game, the desk's Take out button still works.
- How it feels: are visitors too many / too few, is the money right for this family's game?

## Cheats (for grown-ups; cheats must be on)
- `/scriptevent ocean:aquarium visitor` (`visitor kid`, `visitor adult`) — a visitor walks up now
- `/scriptevent ocean:aquarium stars` — points, stars and the best hint
- `/scriptevent ocean:aquarium mend` — rebuild the aquarium as it was (its creatures stay)
- Tests use more: `aquarium buy <tanks|decor|gift|sign|floor2|floor3|basement>`, `aquarium floors`,
  `aquarium visitor adult <floor|-> [hook]`, `aquarium hooks`, `aquarium buttons`, `aquarium unmove` (Big Signs
  back in their old place), `aquarium window`, `aquarium uplevel <key> <n>`,
  `/scriptevent ocean:debug aquarium put big cod` (a creature in without one from the bag),
  `aquarium clear`, `aquarium set PAY 1,2,3,4,5`, `aquarium where`, `aquarium score`.

## Ideas for later
- Feeding time: tap a tank with bait and every creature in it comes to the front; visitors cheer.
- A second floor with a walk-through tunnel tank.
- Name signs that show the rarest creature in each tank.
- Visitors who ask for a creature ("Do you have a Seahorse?") and pay a bonus when it is there next time.
- The Leviathan or Neptune's Crab as a "star attraction" tank of its own.
