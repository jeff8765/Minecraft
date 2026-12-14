# Ant Colony — a Minecraft Bedrock add-on

Be an ant! Pick one of ten kinds of ant, shrink down, climb walls, use your ant power,
and start a colony with a queen and a nest full of workers.

## How to try it
1. Run `.\tools\deploy_ants.ps1` (copies the packs into Minecraft).
2. In Minecraft: Create New World -> Behavior Packs -> activate **Ant Colony (Behavior)**
   (the resource pack comes along automatically). Turn **cheats on** if you want the test commands.
3. You start with the **Ant Guide** book. Use it and tap **Choose my ant**.
4. After changing anything, run deploy again and re-open the world.

Tip: Settings -> Creator -> turn on **Content Log GUI** so the game shows errors on screen.

## Being an ant
- **You are tiny.** You fit through one-block holes and under one-block roofs.
- **Climb walls:** walk into a wall and keep pushing forward. You run straight up it.
- **Falling never hurts** an ant, and ants can't get squashed in low tunnels.
- **Ants can't wear armor.** Their shell is their armor (tougher ants get it for free).
- **Your power item:** each ant gets one. Hold it and use it (right-click / long-press).
- **The camera** follows your ant from close behind, down at ant height. Change it in the guide
  (Close-up / Ant view / Far / Normal Minecraft view). When the ground or a wall is behind your ant
  (look up, or stand with your back to something) the camera slides in towards the ant instead of
  going into the block, and slides back out when there is room again.
- Choose **Human again** in the guide to turn back.

## The ten ants
| Ant | Size | Hearts | Power (use the item) | Always |
| --- | --- | --- | --- | --- |
| Ghost Ant | tiniest | 6 | **Ghost Fade**: invisible and super fast for 8 seconds | very fast |
| Bulldog Ant | big | 14 | **Bulldog Leap**: a long leap; your next bites hit extra hard | jumps high |
| Green Ant | small | 9 | **Acid Spray**: sprays stinging acid at everything in front | bite poisons |
| Army Ant | small | 10 | **Call the Swarm**: 5 soldier ants fight beside you for 30 seconds | |
| Weaver Ant | small | 9 | **Silk Glue**: glue leaves into a bridge where you look (look up for stairs). Sneak + use: glue a monster in sticky silk | bite slows enemies |
| Dinosaur Ant | big | 13 | **Ancient Roar**: blasts enemies away and leaves them weak | sees in the dark |
| Trap-Jaw Ant | small | 9 | **Jaw Snap**: sends an enemy flying. Look down and snap to launch yourself! | bite knocks back |
| Bullet Ant | big | 12 | **Bullet Sting**: huge damage to one enemy | tough |
| Carpenter Ant | medium | 11 | **Chew Wood**: chews through wood, logs, planks and leaves | digs faster |
| Honeypot Ant | medium | 15 | **Honey Share**: heals and feeds you and every friend nearby | never hungry, slowly heals |

Every number (size, health, speed, bite, cooldown), every colour and every body shape is in
**`tools/ants/species.py`**. Change it there, then run `python tools/make_ants.py` and deploy.
To repaint an ant by hand, open `resource_pack/models/entity/ant_<kind>.geo.json` in Blockbench
with `resource_pack/textures/ants/ant_<kind>.png` (running make_ants.py again repaints them, so
keep hand-painted skins somewhere safe or stop the generator from overwriting that one).

## Your colony
- When you first become an ant you get a **Queen Egg**. Stand on open, flat ground and use it:
  your queen digs a nest right in front of you: a hole, stairs down, and four rooms
  (the queen's royal chamber, a nursery, a food store and a rubbish room).
- The queen and three worker ants of your kind are waiting inside.
- **Feed the queen:** hold food and tap her (sneak + tap gives the whole stack). Seeds are worth 1,
  berries 2, carrots 3, apples and raw meat 4, bread 5, cooked meat and honey 6, cake 14.
- Change what kind of ant you are and your whole colony changes with you.
- **Wild ants** of other kinds turn up in little groups out in the world. Ants of your own kind
  are friends; other kinds fight you if you get close.

## Ant jobs
Your worker ants do real jobs. Tap one of your ants to give it a job, or let new ants choose
their own (the Ant Guide has a **Jobs** page: who does what, food, babies, how messy the nest is,
"Everyone follow me!" and "Back to work!").

| Job | Band colour | What the ant does | What YOU can do |
| --- | --- | --- | --- |
| Follow me | none | walks with you and fights beside you | |
| Guard | red | marches between the guard posts and bites wild ants, spiders and other bugs that come near | place guard posts where you want guards to stand |
| Gatherer | green | runs outside, chews a plant, carries food home to the food pile | hold food and tap the **food pile** (or the queen); bite open food finds near the nest |
| Nurse | pink | feeds hungry grubs and helps new ants out of their cocoons | tap a baby to tend it; tap a hungry grub with food; tap a wiggling cocoon to help it hatch |
| Cleaner | blue | mops up mess and carries the rubbish to the rubbish pile | use the **Ant Mop** near a mess (your first mop is free) |

- **Babies:** when there is enough food the queen lays an egg in the nursery. Egg -> hungry grub ->
  growing grub -> cocoon -> wiggling cocoon -> a new worker ant. Nothing ever dies if you ignore it;
  it just takes longer.
- **Mess** shows up in the tunnels now and then. A messy nest makes the babies grow slowly, a
  sparkling one makes them grow faster. That is all mess does.
- A full **rubbish pile** grows mushrooms you can take (tap it).
- Every number (how long babies take, what food is worth, how often mess appears) is in the
  `J` block at the top of `behavior_pack/scripts/jobs.js`.

## Fruit
Eleven kinds of fruit grow on plants. A few wild plants come up near every nest (the first after about
a minute, at most four), and more grow out in the world in land you have not explored yet.

| Fruit | Grows on | On one plant | Worth (colony food) | Grows wild in |
| --- | --- | --- | --- | --- |
| Strawberry | Strawberry Plant | 2 to 3 | 3 | plains, forests, meadows |
| Blueberries | Blueberry Bush | 3 to 5 | 2 | taiga, forests |
| Lemon | Lemon Tree | 1 to 2 | 4 | savanna, plains |
| Cranberry | Cranberry Bush | 3 to 5 | 2 | swamps, taiga |
| Clementine | Clementine Tree | 1 to 2 | 4 | jungle, forests |
| Apricot | Apricot Tree | 2 to 3 | 3 | birch forests, meadows, cherry groves |
| Guava | Guava Tree | 1 to 2 | 4 | jungle, mangrove swamps |
| Mango | Mango Tree | 1 to 2 | 5 | savanna, jungle |
| Banana | Banana Plant | 2 to 3 | 4 | jungle |
| Honeydew | Honeydew Vine | 1 | 6 | plains, meadows, flower forests |
| Watermelon | Watermelon Vine | 1 | 7 | jungle, savanna, plains |

Honeydews and watermelons are **melons**: one big fruit on a vine on the ground. A plant only has one
at a time, but it is worth the most.

- **Pick:** tap a plant that has fruit on it. The plant stays and the fruit grows back in about 4 minutes.
- **Eat** it, or carry it home (hold it and tap the food pile or the queen). A lemon is SOUR: it makes you zoom for a moment.
- **Plant:** hold a fruit and tap grass or dirt. Biting a plant off gives its fruit back (always at least one).
- **Gatherer ants** pick ripe fruit within reach of the nest door: 5 food a trip, and then that plant has to grow back.
- **Villagers** sometimes drop a fruit as well (see "Villagers drop food").
- The Ant Guide has a **Fruit** page. The table of fruit is `tools/ants/fruit.py`; the timing numbers are in the
  `F` block at the top of `behavior_pack/scripts/fruit.js`.

## Raids
Sometimes enemies attack your nest! An alarm horn sounds, **every ant drops its job and runs to the
nest door**, and you all fight side by side until the last wave is beaten.

| Raid | Who comes | What they want | You win |
| --- | --- | --- | --- |
| Trap-Jaw Scouts | 2 waves of trap-jaw ants | to reach the queen and bite her | 30 points, 8 food, Trap-Jaw Trophy |
| Spider Attack | 3 waves of spiders and cave spiders (at night) | to hunt ants at the door | 30 points, 8 food, Spider Fang |
| Ghost Ant Thieves | 3 waves of ghost ants | to sneak food out of the food pile | 60 points, 12 food, Ghost Flag |
| Army Ant March | 4 waves in a marching column, then their Captain | the queen | 100 points, 16 food, Army Banner |
| Beetle Bash | 3 waves of big beetles that toss your ants about, then the golden **Beetle King** | your ants | 100 points, 16 food, Golden Horn |
| Antlion Trap | antlions that flick sand and pull your ants in | your ants | 150 points, 16 food, Antlion Jaws |
| The Anteater | one giant anteater | to slurp up the food store | 250 points, 24 food, Anteater Claw |

- You start with the scouts. **Winning a raid for the first time unlocks the next one** and gives its trophy block.
- **The queen is never lost.** If raiders get her down to 40% health the raid ends, she is shielded and
  healed, and the raiders run off with a little food. Thieves and the anteater "win" by taking about a
  third of the food store. The store never goes below 5 food.
- **Ants that fall in a raid come back** ten seconds after it ("hurt ants are back on their feet").
- The line above your hotbar shows the wave, how many raiders are left and the queen's health, and an
  arrow pointing home when you are far from the nest door. If you fall, you wake up at the door.
- **Surprise raids** only start while you are near your nest, never sooner than 10 minutes after the
  last one, and only when the colony has 4 ants or more. The Ant Guide's **Raids** page can switch
  them off, lets you start any raid you have unlocked, and has a **Tunnel home!** button during a raid.
- After two lost raids in a row the next one is smaller.
- The **Alarm Scent** tool: in a raid it makes every defender charge (faster, stronger); at other
  times it calls your guards (the best one: every ant) to fight beside *you* for a while.
- The **Guard Statue** colony upgrade gives a longer warning, then stronger, then tougher defenders.
- Every number (how many raiders, how long, what you win) is in the `R` and `RAIDS` blocks at the top
  of `behavior_pack/scripts/raids.js`.
- Beetle Bash came in later as raid 5: a world saved before that keeps what it had unlocked (the
  antlion and the anteater move up one place).

### BONUS: The Ultimate Bug Rumble
Beat **The Anteater** and a bonus raid appears on the Raids page. Start it and you (and every player
standing within 16 blocks) are **teleported up to an arena high in the sky** right above you.
- **Ten rounds**, each harder than the last: Bedbug Brawl, Scout Squad, Bug Mix, Beetle Buddies, Army Charge,
  Ghost Gang, The Antlion Pit, Royal Beetles (the Beetle King!), Bullet Storm, and THE ANTEATER.
  Bugs come in through the four red gates, a few at a time. Everybody is healed between rounds.
- **Nobody dies up there:** at two hearts you are knocked out and sent home, healed. When everybody is out
  the Rumble is over (10 Ant Points per round you cleared). Walking out of the arena counts as leaving.
- **Win all ten** and you are the **Bug Rumble Champion**: 300 Ant Points, and the first time, **every tool
  you own becomes Reinforced Crystal** (the fourth tool level; the Ant Shop then sells it for the rest).
- Afterwards you are back exactly where you started and the arena is gone. Anything lying in it comes down
  with you.
- Numbers and the ten rounds: the `R` and `ROUNDS` blocks at the top of `behavior_pack/scripts/rumble.js`.
- Test: `python tools/test_ant_rumble.py` (Beetle Bash too; about 5 minutes).

## Nest defenses (doors, walls and traps)
The Ant Shop has a **Defenses** page (the shield button on its first screen, once you have a colony).
It sells a door, walls and four traps (see **Traps** below), all for the whole colony. Stand near your queen to buy them.

**The Nest Door.** Your ants put it at the bottom of the nest tunnel, in the doorway to the queen's chamber.

| Door | Costs | How strong | |
| --- | --- | --- | --- |
| Iron Door | 100 | 40 | one raider ant needs half a minute to chew through it |
| Gold Door | 250 more | 80 | twice as strong |
| Diamond Door | 500 more | 140 | |
| **Laser Door** | 900 more | 200 | a shimmering grid of red beams that **zaps** every enemy touching it (2 damage every 2 seconds, and it throws them back up the stair) |

- You buy them in that order: each one replaces the door before.
- **On quiet days the door is no trouble at all:** it slides open when you or one of your ants walks up,
  and nothing ever gets stuck at it.
- **The moment an enemy steps into the tunnel the door LOCKS.** Raiders, wild ants and monsters cannot
  get through. Only raiders chew on it: a raider ant takes 2 off the door every 1.5 seconds (two can chew
  at once), a beetle 5, the Beetle King 10. A raider that one of your ants is fighting right there does
  not chew. The raid line shows `Door 60%` and the door gets cracks
  (a Laser Door loses beams). At 0 it **breaks** and the raiders walk in.
- **You and your ants still get through a locked door.** Walk into it, or tap it, and you slip through to
  the other side. One of your ants slips through to get at an enemy on the other side. The raiders stay out.
- **Your ants mend the door for free**, half a minute after the raid: good as new.
- Tap the door any time to see how strong it still is.

**The Nest Walls.** A raider that cannot walk in digs itself into the nest instead, straight through the
wall, and so do thieves on their way to the food. The walls round the queen's chamber and beside the
stair turn into tougher blocks:

| Walls | Costs | What they do |
| --- | --- | --- |
| Stone Walls | 80 | raiders need 2 times longer to dig in |
| Iron Walls | 200 more | 3 times longer |
| **Crystal Walls** | 450 more | **nobody digs through** while your door stands: those raiders have to go down the tunnel and break the door |

- So a door stops the raiders that come down the tunnel, and walls slow the ones that dig. With a
  Laser Door and Crystal Walls your queen sits in a fortress, but the door can still be broken.
- Only real nest wall is swapped. A tunnel you dug, a chest you set into the wall or a block of your own
  is never touched, and if something of yours is in the doorway the door waits until you take it away.
- Rival colonies' nests have no doors, and the Bug Rumble is fought in its own arena. The antlion and
  the anteater are too big for the tunnel, so they never get to the door.
- Prices are in `tools/ants/shop.py` (rows `door` and `walls`). How strong every door and wall is, how
  hard each raider bites and all the colours are in `tools/ants/defenses.py`. How it behaves (how fast
  raiders chew, how often the laser zaps, how long mending takes, `VISITORS` = may other players use
  your door) is in the `D` block at the top of `behavior_pack/scripts/defenses.js`.
- Commands (cheats on): `/scriptevent ants:points level door 4` and `level walls 3` (for free; 0 takes
  them away), `/scriptevent ants:defenses` (what your nest has), `ants:defenses hit 10` (batter your
  door), `ants:defenses mend`.
- Pictures without the game: `python tools/preview_ant_defenses.py`. Test: `python tools/test_ant_defenses.py`
  (about 14 minutes).

### Traps (on the same Defenses page)
Four more things to buy for the whole colony, three levels each. The first three are things real ants do.
You, your ants, villagers and animals are never hurt or slowed by them: only raiders, rival ants and monsters.

| Trap | Levels (cost) | What it does |
| --- | --- | --- |
| **Sticky Traps** | Sticky Sap (90), Honey Glue (220 more), Spider Silk (450 more) | goo on every step of the nest tunnel. Raiders in it are slowed (Slowness II, then IV); Spider Silk also **holds them completely still** for 2 seconds when they step in. Some ants really plug their nest with sticky stuff. |
| **Acid Sprayers** | Acid Squirter (150), Acid Sprayer (350 more), Acid Cannon (700 more) | acid tanks on the mound beside the nest hole (one, then two) that **squirt** enemies on the ground: 2 damage every 3 s up to 6 blocks; then 8 blocks and the acid stings (Poison); the Cannon does 3, reaches 10 blocks and **splashes** everyone next to the target. They can't see down the tunnel or through walls. Wood ants really spray acid! |
| **Pebble Traps** | Pebble Drop (100), Rock Drop (250 more), Boulder Drop (500 more) | pockets of stones in the tunnel ceiling just in front of the door (one, then two). A raider under one gets **bonked** (1, then 2, then 4 damage) and is too dizzy to move or **chew the door** for 1-2 seconds. A pocket refills in 3-4 s. Desert ants really drop stones on enemies. |
| **Barbed Wire** | Barbed Wire (80), Razor Wire (200 more), Electric Wire (400 more) | a ring of wire on the grass round the nest hole (the guard post stands inside it). Raiders in it are slowed and scratched every second (1, then 2); **Electric Wire** also zaps them (3 more) and throws them back, away from the hole. |

- Traps work together: goo and silk keep raiders at the door longer, where the pebbles fall on them; the
  wire slows them where the acid tanks can squirt them.
- Tap any trap to see what it is. A missing trap block is put back by your ants within a few seconds;
  a block of yours where a tank goes is left alone (the tank waits until you take it away).
- Prices: rows `sticky`, `acid`, `pebbles`, `wire` in `tools/ants/shop.py`; how strong each level is (and the
  colours): `STICKY`, `ACID`, `PEBBLES`, `WIRE` in `tools/ants/defenses.py`; how it behaves (how far the wire
  ring reaches, how fast a squirt flies...): the `T` block at the top of `behavior_pack/scripts/traps.js`.
- Commands (cheats on): `/scriptevent ants:points level sticky 3` (and `acid`, `pebbles`, `wire`; 0 takes
  it away), `/scriptevent ants:traps` (what your nest has). Test: `python tools/test_ant_traps.py`
  (about 8 minutes).

## Rival colonies (you raid them!)
Out in the world live other ant colonies. Now **you** are the raider.
- **Finding one:** a rival colony is an ant hole with a mound and a **coloured flag on a pole** (the colour
  tells which kind of ant lives there: bullet ants black, bulldog ants red, weaver ants orange, and so on). They live far
  apart (about one every 200 blocks, never near your own nest). When you come close as an ant you get a
  message; the Ant Guide's **Rival colonies** button tells you where the nearest one you have found is.
- **The raid:** walk up to their hole (or tap their queen). A horn sounds and **guards rush out of the hole
  in waves**: 2 waves the first time, 3 waves at level 2 and 3, and a **Royal Guard** with the last wave.
  Ants that follow you fight with you, and so do friends (each extra ant player means one more guard per wave).
- **Winning:** beat every wave. The barrel in their **food store** (down their tunnel, next to the queen's
  room) fills with food, and every ant player there gets **Ant Points** (40 / 70 / 110 by level, plus 15 the
  first time). The colony then rests for 20 minutes and comes back one level tougher (up to level 3).
- **Losing:** if you fall, or run far away, the guards go back inside. Try again in half a minute.
- Nobody can hurt the rival queen. It is a raid for food, not a war.
- Numbers (how far apart, how many guards, the prizes) are in the `V`, `WAVES` and `LOOT` blocks at the top
  of `behavior_pack/scripts/rivals.js`; how the guards behave is in `tools/ants/rivals_gen.py`.
- Colonies dig themselves the first time a player comes within 64 blocks of their spot, only on open, dry,
  fairly flat ground, so they also turn up in worlds made before this was added.
- Tests: `python tools/test_ant_rivals.py` (3 minutes) and `tools/test_ant_rivals_wild.py` (a normal world; 3 minutes).

## Picnic food
People food is a feast for an ant! There are six meals (and breakfast and dinner, below). Give them to the
queen or the food pile like any other food, or eat them yourself.

| Meal | Worth to the colony | Fills you (drumsticks) | Make it from | Makes |
| --- | --- | --- | --- | --- |
| Hamburger | 12 food | 4 | bread + cooked beef | 1 |
| Hot Dog | 6 food | 2.5 | bread + cooked porkchop | 2 |
| Chicken Nuggets | 5 food | 2 | cooked chicken + wheat | 2 |
| Pizza Slice | 6 food | 2.5 | bread + beetroot + brown mushroom | 2 |
| Salad | 4 food (but it keeps YOU full the longest) | 2 | carrot + beetroot + dandelion | 2 |
| French Fries | 6 food | 2 | baked potato | 1 |

- **Picnics:** now and then somebody leaves a **picnic** (a checked blanket with a basket) on the grass
  10 to 18 blocks from your nest door. Chat tells you which way it is, it sparkles, and while you are
  out on the grass an arrow above your hotbar points to it. **Bite it or tap it** and you get 3 to 5
  meals. The first picnic comes after about 5 minutes near the nest, then one every 10 minutes, and
  never a second one while the first is still waiting.
- **Cooking:** the recipes work in any shape and are in the recipe book from the start. Cooking never
  loses food: a hamburger (12) is worth a little more than its bread (5) and cooked beef (6).
- The Ant Guide has a **Picnic food** page (what each meal is worth, and where the picnic is).
- The meals are the table in **`tools/ants/meals.py`** (change it, run `python tools/make_ants.py`,
  deploy). How often picnics come and how big they are is the `M` block at the top of
  `behavior_pack/scripts/meals.js`. The pictures are the letter grids in `tools/ants/meals_gen.py`.
- Commands (cheats on): `/scriptevent ants:picnic` lays a picnic out near your nest right now,
  `/scriptevent ants:picnic here` puts one at your feet, `/scriptevent ants:picnic meals` gives one of
  every meal, `/scriptevent ants:picnic info` says where the picnic is and when the next one comes.
- Test: `python tools/test_ant_meals.py` (about 6 minutes).

### Breakfast
Toast, fried eggs, bacon, sausages, waffles and breakfast croissants. Eat them or carry them home like any other food.

| Breakfast | Worth to the colony | Fills you (drumsticks) | How to get it |
| --- | --- | --- | --- |
| Toast | 6 food | 3 | cook **bread** in a furnace or smoker, or on a campfire |
| Fried Egg | 5 food | 2.5 | cook an **egg** (plain, brown or blue) the same way |
| Bacon | 3 food | 1.5 | craft a **cooked porkchop** (makes 3) |
| Sausage | 5 food | 2 | craft **cooked porkchop + wheat** (makes 2) |
| Waffle | 4 food | 2 | craft **wheat + egg** (makes 2) |
| Breakfast Croissant | 8 food | 3.5 | craft **wheat + egg + cooked porkchop** (makes 2) |

- **Breakfast picnics:** a picnic laid out in the **morning** (5 to 10 o'clock in the game) has only
  breakfast in it: chat says "A breakfast picnic!". It stays a breakfast picnic even if you open it later.
- **Villagers** drop breakfast foods too, next to their apples and cookies (any time of day).
- The Ant Guide has a **Breakfast** page. The table is `BREAKFAST` in `tools/ants/meals.py` (a `cook`
  column makes furnace/smoker/campfire recipes, `villager` is how often villagers drop it); the
  morning hours are `MORNING_FROM` / `MORNING_TO` in the `M` block of `behavior_pack/scripts/meals.js`.
- Commands (cheats on): `/scriptevent ants:picnic breakfast` gives one of each breakfast food.
- Test: `python tools/test_ant_breakfast.py` (about 5 minutes; it also checks the three newest drinks).

### Dinner
Spaghetti, roast chicken, vegetable soup, mashed potatoes and apple pie. Eat them or carry them home like any other food.

| Dinner | Worth to the colony | Fills you (drumsticks) | Make it from | Makes |
| --- | --- | --- | --- | --- |
| Spaghetti | 10 food | 4 | wheat + wheat + beetroot | 1 |
| Roast Chicken | 15 food (the biggest meal there is) | 5 | cooked chicken + carrot + baked potato | 1 |
| Vegetable Soup | 5 food | 2.5 | carrot + potato + beetroot | 2 |
| Mashed Potatoes | 6 food | 2.5 | baked potato + baked potato | 2 |
| Apple Pie | 10 food | 3.5 | apple + wheat + sugar | 1 |

- **Dinner picnics:** a picnic laid out in the **evening** (from 4 in the afternoon, and through the
  night) has only dinner in it: chat says "A dinner picnic!". It stays a dinner picnic even if you
  open it later. So the day goes breakfast (5 to 10 o'clock), lunch (10 to 4), dinner (from 4).
- The plates of a **Big Picnic** (below) hold dinner from the afternoon on.
- Crafting never loses food here either: spaghetti (10) is worth a little more than two wheat and a
  beetroot (9).
- The Ant Guide has a **Dinner** page. The table is `DINNER` in `tools/ants/meals.py`; the evening
  starts at `DINNER_FROM` in the `M` block of `behavior_pack/scripts/meals.js`.
- Commands (cheats on): `/scriptevent ants:picnic dinner` gives one of each dinner food.
- Test: the first part of `python tools/test_ant_bigpicnic.py`.

## The Big Picnic
Out in the world, on open flat ground, lie **Big Picnics**: three checked blankets (red, blue and
green), a wooden picnic table with two benches, a red and yellow parasol with the basket under it and
a lantern on a post at each side. **The villagers there never leave.**

- **The villagers:** three grown-ups **sit** there - one on the red blanket, one on the blue blanket,
  one on the bench at the table - and a child runs about on the lawn between the blankets. They stay
  day and night. They munch (you can hear it), nothing can hurt them, and if one is ever lost the
  picnic brings a new one after 5 minutes. Monsters that come within 12 blocks of the middle of a picnic
  vanish in a puff of smoke (so no creeper blows the blankets away). When a Big Picnic is laid out, villagers who happen to
  stand within 12 blocks are asked to sit down first; the picnic brings its own for the seats left over
  (so far from any village it brings all four).
- **The food depends on the time of day.** There are five plates (one on each blanket, two on the
  table), and each shows the food it holds: **breakfast** in the morning (5 to 10 o'clock), **lunch**
  around noon (the six picnic meals; 10 to 4) and **dinner** from 4 in the afternoon on. When the
  meal changes, every plate is filled with the new meal at once.
- **Pinching food:** tap or bite a plate and you get its food (1 or 2). The plate is empty then and
  fills up again after about 4 minutes - or at the next meal. Plates never break.
- **Don't get caught!** A villager who is **looking your way** notices you from 6 blocks away when you
  walk, but only from 2.5 blocks when you crouch (sneak). So crouch and keep your distance, or come
  up behind their backs. (Nobody sits at the green blanket: it is the easy one.) Reach for a plate
  while one notices you and you are **caught**: "Hey! That's our lunch!", nothing taken, and the plates
  give you nothing for 3 seconds. Being caught never hurts. Players in Creative are left alone.
- **Prankster Points:** every plate you pinch at a picnic that has villagers earns 2 Prankster Points.
  The picnic villagers are ordinary villagers in every other way: you can snatch their snacks and
  prank them (they cannot jump or run while they sit), and they drop food like any villager.
- **At night** (from just after sunset until just before sunrise) the villagers doze ("Z z z" floats
  over them) and notice nothing: the dinner on the plates is all yours.
- **The basket** is the heart of the picnic: tap it and it tells you which meal it is and when the
  next one comes. If the basket is taken away (only in Creative), the picnic is over and the
  villagers are free again. Putting a Picnic Basket down (from the Creative menu) starts a picnic:
  villagers turn up and sit down round it.
- **Where they are:** no world generation is needed, so Big Picnics also turn up in **land you
  explored long ago**. The world is cut into squares of 176 blocks; about 6 squares in 10 have one
  picnic spot (always the same spot). The first time a player comes within 48 blocks of a spot, the
  script looks at the ground there and up to 24 blocks round it: grass, sand or snow, dry, fairly flat
  (it levels a few bumps and dips) and no tree trunk in the way (branches may hang over it; low ones
  are trimmed). Then it lays the picnic out; if no place suits, that square has none. In the forests
  and by the sea of the test world one spot in four became a picnic - about one Big Picnic in every
  450 x 450 blocks, like a village; on plains there are more. Never within 24 blocks of a player's nest. When you come within 48 blocks of one, chat says "You smell a picnic!"
  and which way it is.
- **How the villagers stay:** each grown-up rides an invisible seat (`ants:picnic_seat`) with no legs
  and no weight, so it sits exactly where the script puts it, sunk a little into the blanket so it
  looks seated. The child is on a leash: more than 6 blocks from the middle of the lawn and it is
  fetched back. The basket checks on everybody every few seconds.
- The Ant Guide has a **Big Picnic** page.
- What the picnic looks like, where the seats are and how rare Big Picnics are is the table in
  **`tools/ants/bigpicnic.py`** (change it, run `python tools/make_ants.py`, deploy; a new plan only
  shows in picnics laid out afterwards). How far the villagers see, how fast plates fill up, the leash
  and how deep they sit (`SIT_DEEP`) is the `B` block at the top of
  `behavior_pack/scripts/bigpicnic.js`. The plate and the basket are drawn in
  `tools/ants/bigpicnic_gen.py` (`python tools/preview_ant_bigpicnic.py some_folder` draws the plan from
  above and every plate). Which foods a meal has is `tools/ants/meals.py`.
- Commands (cheats on): `/scriptevent ants:bigpicnic here` lays one out right in front of you (it
  tells you if there is water or something in the way); `/scriptevent ants:bigpicnic find` says which
  way the nearest one is (or where the next ones may be); `/scriptevent ants:bigpicnic meal` says
  which meal it is and fills every plate of the picnic you are at (`meal breakfast`, `meal lunch` and
  `meal dinner` change the time of day first); `/scriptevent ants:bigpicnic remove` packs the one you
  are at up again; `/scriptevent ants:bigpicnic off` / `on` stops new ones turning up / lets them.
- Tests: `python tools/test_ant_bigpicnic.py` (flat test world; about 9 minutes; dinner is its first
  part) and `python tools/test_ant_bigpicnic_wild.py` (a normal world: do Big Picnics lay themselves
  out, and only on good ground; about 5 minutes).

## Rich Guy's Mansion
Very rarely, out in the world, stands a **Rich Guy's Mansion**: a huge dark-wood manor on a stone ground
floor, **five floors** high, 45 blocks wide and 33 deep (a woodland mansion has three floors), with golden
windows at the top, two smoking chimneys and a line of gold along the roof. At the very top lives
**the Rich Guy**. Beat him and your colony wins a prize - and there are five prizes to win.

- **The house:** every floor has a long hall with a carpet down the middle and three rooms on each side.
  The **stairs** are at the ends of the hall and they **swap ends on every floor**, so you have to cross
  each floor on your way up. Ground floor: the entrance hall, kitchen, pantry, dining hall, the butlers'
  bedroom and a lounge with a fireplace. Second floor: library, music room (with a grand piano), gallery,
  study, games room (a chess board in the floor). Third floor: bedrooms, a bath, an indoor garden with
  little trees, a wardrobe and a swimming pool. Fourth floor: the trophy room, a toy room with a
  trampoline (slime blocks!), the security office, a juice bar - and **the vault**, behind iron bars,
  with gold blocks, emerald blocks, a diamond block and treasure chests. In the cellar: the prison
  cell. Fifth floor: the Rich Guy's
  bedroom, his office and his **throne hall**. There are 15 chests in the house. Lanterns hang in every
  room and all along the halls: there is no dark corner for the game's own monsters to turn up in.
- **Butlers and security guards** look after the first four floors (two butlers on floor one and two,
  a guard joins on three, three guards watch the vault floor). They go for any ant or player they SEE
  (not through floors). A butler has 16 health and hits for 2; a guard (blue uniform, sunglasses, a
  torch) has 28 and hits for 3. Players in Creative are left alone.
- **The Rich Guy** (top hat, monocle, big white moustache, golden waistcoat, a cane) has 120 health and a
  health bar at the top of the screen. He **hits with his cane** (4), **throws bags of gold coins** at
  anyone who keeps 3 to 14 blocks away - a ring of little flames shows where the bag will land a good
  second before it does (3 damage to everyone in the ring), so MOVE - and when he is **half beaten he
  calls two butlers**. He shouts silly things ("You scratched my monocle!"). He never leaves the fifth
  floor: carry him off and he is back in a blink.
- **Your ants help:** colony ants that follow you fight the staff and the Rich Guy (he is a monster to
  them), and the Alarm Scent calls them. Beating a butler or a guard pays Ant Points like any monster.
- **Caught! The prison:** nobody is beaten for good in a mansion. When a butler, a guard or the Rich Guy
  brings you down to **two hearts** you are **CAUGHT**: you are dropped into the **prison cell** in the
  cellar, healed to five hearts, and you keep everything you had. The cell is a little stone room with a
  lantern and two caged ants (see below) - and a way out: **two bricks in the wall are cracked. They are
  loose: dig them out** (it takes a moment, even by hand), crawl through the hole, and a short tunnel
  with three steps brings you up to the terrace in front of the house. A hint comes after 20 seconds,
  and the caged ant in the cell whispers the secret when you free it. **You can never be stuck:** after
  two minutes the loose bricks fall out by themselves. When you get out, the mansion's people **stand
  still for 10 seconds** (they cannot move or hurt), so you are not caught again at once. The next time
  somebody is caught the bricks are back in the wall. You can also find the cellar stairs on the terrace
  and dig your way IN to visit the two caged ants. Only the mansion's own people catch you; everything
  else in the world works as always, and players in Creative are never caught.
- **Caged ants - rescue them!** The Rich Guy keeps **fifty ants in cages**: **five of each of the ten
  kinds**. Two are in the prison cell, 6 on the ground floor, then 8, 10, 12 and 12 going up; the
  commoner kinds (ghost, green, weaver) are downstairs and the rarer ones (bullet, dinosaur, bulldog) high
  up. A cage is a block with bars, and you can see the face of the ant inside. **Tap a cage (or bite
  it) and stay close for 2.5 seconds** while the lock is picked - walk away and you let go. Then the cage
  is open for good and the ant comes out: "Thank you! I am coming with you!" It is **a worker of your
  colony from that moment**: it follows you ("follow me"), fights at your side in the mansion, and
  **nothing can hurt it until it is home** (the butlers and guards go for ants too, and a little Ghost
  Ant would not last five seconds; `SAFE` in the script switches this off). When
  it comes home (within 24 blocks of your queen) it picks itself a job like any new ant. A rescued ant
  **keeps its own kind** - also when you change yours - so a weaver colony can have bullet ants and
  honeypot ants working in it (rescued honeypot ants make the food store bigger, like any honeypot).
  Every rescue pays 8 Ant Points (15 more the first time). You need a colony to open a cage (an ant
  with no colony is told to start one first; the ant waits).
- **How many can join:** your nest usually holds 15 ants (more with the Bigger Nest). Rescued ants may
  take it up to **20 over** that. When it is that full, a freed ant still thanks you and pays its Ant
  Points, but it "runs home to its own colony" (it is gone in a puff a few seconds later). While the
  colony is over its usual size the queen lays no new eggs.
- **Winning:** every player who hurt him (or whose ants did) and is still within 40 blocks when he falls
  gets **one win**. He drops gold and emeralds, his staff throw down their trays and go home two seconds
  later, and the house is yours to look through. Each mansion has ONE Rich Guy: for the next win you
  must find the next mansion. (`MOVE_IN_DAYS` in the script can let a new one move in after some days.)
- **The prizes** go by how many Rich Guys your colony has beaten:

  | Wins | Prize |
  | --- | --- |
  | 1 | the walls of your nest turn to **gold** |
  | 2 | ...to **diamond** |
  | 3 | ...to **emerald** |
  | 4 | ...to **netherite** |
  | 5 | the Ant Shop becomes the **Golden Ant Shop** |

  Every win also pays 100 Ant Points (and 25 more the first time). More wins after the fifth keep
  counting and keep paying. Nothing ever goes backwards.
- **The golden nest:** a few seconds after the win (or, when you won far from home, as soon as you are
  back near your queen) your ants swap every wall block of the nest - the four rooms, the stairs, and
  the Drink Room and Resting Room if you have them - for the prize wall, and you get a big "Your nest
  is GOLD!". **Only the nest's own wall blocks are swapped**, one for one: your chests, anything you
  built or put into a wall, lamps, floors and holes you dug all stay exactly as they are. Rooms your
  ants dig later are built of the wall you have by then.
- **No fortune from your own walls:** the prize walls are their own blocks (Golden / Diamond / Emerald /
  Netherite Nest Wall). They look the part, with the pattern of the nest's mud bricks, but dig one out
  and you get plain **packed mud**, just as before the prize. (The REAL gold is in the mansion's vault.)
- **The Golden Ant Shop** (5 wins): the shop's screens get a golden title, **every tool and every
  upgrade costs 25% less** from then on (the screens show "was 60"), and the first screen has a new
  page, **Rich Guy's Vault**, with four things you can get nowhere else:

  | Thing | Ant Points | What it does |
  | --- | --- | --- |
  | Top Hat | 80 | Use it and your ant wears a little top hat with a golden band (use it again to take it off). Everybody sees it. |
  | Money Rain | 60 | Party time! Gold coins rain all around you for 8 seconds, everyone near gets a spring in their step (Speed and Jump Boost for 15 seconds) and your ants hop about. They are party coins: they melt away. Rests 20 seconds. |
  | Golden Cane | 120 | BONK! An enemy you hit while holding it flies about three times as far. |
  | Royal Banquet | 45 | Use it next to your queen: the food store is full at once. Used up; you can buy more (16 in a stack). |

  The hat, the rain and the cane stay with you when you are beaten. Each player's wins are their own
  (each player has their own colony); the colony's queen keeps a copy, and a new colony started later
  inherits the wins - prizes never go backwards.
- **Where they are:** no world generation is needed, so mansions also turn up in **land you explored
  long ago**. The world is cut into squares of 640 blocks; 3 squares in 4 have one mansion spot (always
  the same spot). That makes them much rarer than Big Picnics (thirteen picnic squares fit into one
  mansion square). The first time a player comes within 64 blocks of a spot the script looks at the
  land there and at 24 more places up to 32 blocks round it: at most a quarter water, not too hilly
  (it digs up to 8 blocks into a slope and lays a stone foundation up to 6 deep under the house), and
  **nothing that somebody built** - a hut, a village house, a path. Trees are cleared. If no place
  suits, that square has none. Never within 64 blocks of a player's nest. In the test world's forests
  two of the three nearest spots became a mansion; the third was in the sea.
- **Finding one:** the Ant Guide has a **Rich Guy's Mansion** page. It tells you which way the nearest
  one is and how far ("People say there is a Rich Guy's Mansion about 430 blocks to the north-east"),
  how many you have beaten and which prizes are still to win. When you come within 80 blocks of one,
  chat says "You found a Rich Guy's Mansion!".
- How big the house is, what it is built of, which room is where, who lives there, the treasure, the
  prizes and the vault's things and prices are the table in **`tools/ants/mansion.py`** (change it, run
  `python tools/make_ants.py`, deploy; a new plan only shows in mansions built afterwards). The
  generator (`tools/ants/mansion_gen.py`) works the whole house out from that table and checks, without
  the game, that you can walk from the front door to every room, up every stair and to the throne;
  `python tools/preview_ant_mansion.py some_folder` draws every floor from above, the Rich Guy, the
  butler, the guard and the pictures. The numbers of the fight and of the search for a place are the
  `M` block at the top of `behavior_pack/scripts/mansion.js`.
- Commands (cheats on): `/scriptevent ants:mansion here` builds one right in front of you (to the north,
  the front door looking your way; it takes a few seconds); `find` says where the nearest is;
  `win` counts a win as if you had just beaten a Rich Guy (so you can see each prize); `wins 0` (or any
  number) sets your wins, and the nest follows; `buy top_hat` (or `money_rain`, `golden_cane`,
  `royal_banquet`) buys from the vault without the screen; `escape` gets you out of the prison cell;
  `catch` drops you into the cell of the mansion you are at (to try it out); `remove` takes the mansion
  you are at away again; `off` / `on` stops new ones turning up / lets them.
- Tests: `python tools/test_ant_mansion.py` (flat test world; about 18 minutes: every block of the
  house, a player walking from the front door to the fifth floor, the fight, the four walls, the
  chests and your own blocks left alone, the Golden Ant Shop and the vault, being caught and getting
  out of the prison, the fifty cages and the ants that come out of them, the scripts loaded again)
  and `python tools/test_ant_mansion_wild.py` (a normal world: do mansions build themselves, whole and
  on solid ground? about 6 minutes).

## Santa's Workshop
Max's idea: "a new structure called Santa's workshop. He makes toys and food for stockings. If you get
caught, you might have to battle him!"

Out in the world, in a patch of **magic snow** (it is there even in a hot desert), stands **Santa's
Workshop**: a red-and-white wooden house with a snowy roof, candy-cane posts by the front door, a big
brick chimney, fairy lights along the roof and a red sleigh in the yard. Inside, **elves** hammer toys
and bake treats, and **Santa** fills the **stockings** over the fireplace.

- **The house** (37 blocks wide, 25 deep, two floors). Downstairs: the **Toy Workshop** (the biggest
  room: four elf workbenches, a conveyor belt that runs, and six **toy shelves**, one for every toy), the
  **Kitchen** (an elf baking), the **Stocking Hall** (the great fireplace with **8 stockings**, a big
  decorated tree with presents under it, and the stairs) and the **Wrapping Room** (stacks of wrapped
  presents and an elf wrapping more). Upstairs: **Santa's Office** (his big red chair and the
  **Naughty & Nice List**), the elves' bunk room and a storeroom. There are 5 chests upstairs. Lanterns
  everywhere: no dark corners.
- **Toys and treats** ("he makes toys and food for stockings"): six toys - **Toy Soldier, Teddy Bear, Toy
  Train, Yo-Yo, Spinning Top, Rubber Duck** - and six treats - **Candy Cane, Gingerbread Ant, Christmas
  Cookie, Chocolate Coin, Peppermint** and **Hot Cocoa** (a drink: warm and cosy, it heals you a little).
  Treats are food for you and for the colony's food store. **Toys are for the baby ants:** tap your queen
  holding a toy and it goes in the colony's **toy box** ("The baby ants love it!"): 6 Ant Points, and 5
  more the first time for each kind. Every morning Santa fills every empty stocking with one toy or treat,
  and the toy shelves fill up again.
- **Nice or naughty?** Taking the thing out of a stocking, a toy off a shelf, or opening one of the
  workshop's chests is **NAUGHTY** (biting Santa is too). Being naughty is fine... as long as nobody
  SEES you! An **elf sees 10 blocks** (only 5 when you **sneak**, and never through a wall). An elf that
  sees a naughty ant rings its bell and shouts **"SANTAAA! A naughty ant!"**, and Santa comes. Santa
  himself sees 14 blocks. Naughty is forgotten after one game day.
- **When Santa catches you** (he is right next to you):
  - **Nice** (you took nothing): "Ho ho ho! A nice little ant!" He gives you **a present: a toy and a
    treat** (once a day; after that just "Merry Christmas!").
  - **Naughty**: "HO HO... NO! Somebody has been NAUGHTY!" - **you have to battle him!**
  - Players in Creative are never caught.
- **The battle.** Santa has 150 health and a health bar. His moves:
  - **Belly Bump**: BOING! you fly backwards (3 damage).
  - **Snowball Storm**: a fan of five snowballs at anyone who keeps away (1 damage and a little push).
  - **Lump of Coal**: a ring of snowflakes shows where it will land - **MOVE!** (4 damage in the ring).
  - Half beaten he shouts **"ELVES! Help me!"** and for 15 seconds the elves throw snowballs too - but
    the elves' snowballs are SOFT: they only push. **Elves never hurt anybody**, and nobody can hurt an elf.
  - Your colony ants help you fight (Santa only counts as a monster to them while he is cross: the rest
    of the time they leave him alone, and he never hurts them outside a battle).
- **Caught, not beaten.** Nobody is beaten for good in the workshop. When Santa brings you down to **two
  hearts** you are **put outside the front door** in the snow, healed to five hearts. The toys and treats
  you took from the workshop are taken back, and you get a **Lump of Coal** ("You were naughty!" - it is
  worth nothing at all). Naughty goes back to nice. Nothing else is lost.
- **Beat Santa!** He never dies: at his last bit of health he laughs **"HO HO HO! What a strong little ant!
  You win!"**, jumps in his sleigh and flies off. He is back the next game morning. Everybody who hurt him
  and is still near gets the win:
  - every win: a **Big Gift Sack** (use it: 2-3 toys and 4-6 treats tumble out, plus 20 Ant Points) and 80
    Ant Points (25 more the first time);
  - the **first** win also: the **Santa Hat** (use it to put it on your ant or take it off; an ant wears
    one hat at a time, so the Top Hat comes off) and a **Christmas Stocking** for your nest. Hang it up
    in your nest and **Santa fills it with one toy or treat every game morning**.
- **Where they are:** no world generation is needed, so workshops also turn up in land you explored long
  ago. The world is cut into squares of 448 blocks, and 4 squares in 5 have a workshop spot. The first time
  a player comes within 64 blocks of a spot, the script looks for dry, flat-enough ground where nobody has
  built anything, and the house goes up in a few seconds. Never near a player's nest. The Ant Guide has a
  **Santa's Workshop** page that tells you which way the nearest one is and whether you are naughty or nice.
- The toys, treats, prizes and how big the house is are the table in **`tools/ants/santa.py`** (change it,
  run `python tools/make_ants.py`, deploy). `tools/ants/santa_gen.py` works the house out from it and
  checks that you can walk to every room; `python tools/preview_ant_santa.py some_folder` draws the floors,
  Santa, an elf, the blocks and the pictures. The battle's numbers are the `S` block at the top of
  `behavior_pack/scripts/santa.js`.
- Commands (cheats on): `/scriptevent ants:santa here` builds one right in front of you (to the north);
  `find` says where the nearest is; `win` = as if you had just won the battle (the prizes); `morning` =
  a new morning now (stockings, shelves and your nest's stocking are filled); `naughty 3` / `naughty 0`
  makes you naughty / nice; `catch` puts you outside as if Santa had caught you; `remove` takes the one
  you are at away; `off` / `on` stops new ones turning up / lets them.
- Tests: `python tools/test_ant_santa.py` (flat test world, 4 parts: the house, naughty or nice, the
  battle, the prizes at home) and `python tools/test_ant_santa_wild.py` (a normal world: do workshops
  build themselves?).

## Fast-food restaurants
Out in the world stand little **Burger Bars**: white walls, a teal roof and a giant burger on a pole
on top, so you can spot one from far away. Sneak in and pinch some food!
(There is a second kind of restaurant too: **Billy Bob's Normal-Sized Shrimp**, further down.)

- **Inside:** a black-and-white dining room with two tables, a long counter, and the kitchen behind
  it with the grill. Seven **trays** (one for every meal, French fries twice): five on the counter, the
  hamburger on the shelf at the back of the kitchen, and one somebody left on a table. A **soda
  machine** stands by the wall. Ways in: the open front door, or the **ant hole** in the back wall
  (only an ant fits) that leads straight into the kitchen.
- **Pinching food:** tap or bite a tray and you get its meal (1, sometimes 2). The tray is empty then
  and fills up again after about 5 minutes. Trays never break.
- **The cook** stands at the grill and never leaves. **The cook shoos you out if it can see you:
  walking, it sees you from 7 blocks away; crouching (sneaking), only from 2 blocks. It cannot see
  through walls, the counter or a table**, so an ant tucked right under the counter is hidden. First you
  get a warning above the hotbar ("The cook is looking your way! Crouch or hide!") and a second and
  a half to do it. Reach for a tray while the cook can see you and you are shooed at once.
- **Being shooed never hurts.** The cook calls "Shoo, ant!", you get a little push toward the door,
  and the tray you were after gets a **lid** for 30 seconds. The cook cannot be hurt or pushed, and
  if it is ever lost its grill calls a new one. Players in Creative are left alone.
- **The staff room:** a ladder in the kitchen goes up to a bedroom on the first floor, with two beds
  for the workers, two lockers (barrels) and a rug. The building is two floors tall now, so the
  burger sign stands higher.
- **Bedtime:** at night (from just after sunset until just before sunrise) the cook climbs up to
  bed, takes off its hat and goes to sleep ("Z z z" floats over it). **Nobody guards the trays while
  it sleeps.** But tiptoe: walk right up to the sleeping cook without crouching (2.5 blocks) and it
  wakes up ("Huh?! Who's there?"), goes back down to the grill and stays up for a minute before it
  goes back to bed. In the morning it gets up by itself. Restaurants built before the staff room came
  in have no beds, so their cook stays up all night.
- **Soda:** the soda machine pours one drink, then has to fizz up again (about 2 minutes), but only
  for ants whose colony has a **Drink Room**: then it pours a Cola. Without one it just says so.
  (`scripts/drinks.js` tells the machine what to pour, with `offerSoda` from `scripts/restaurants.js`.)
- **Where they are:** only in **new land** (parts of the world nobody has visited yet), on flat, dry
  ground in plains, savanna, desert, meadow, forest, taiga, badlands and snowy plains: about one in
  every 500 x 500 blocks, like a village. Never in water, never dug into a hillside, never through a
  tree. When you come within 64 blocks of one, chat says "You smell French fries!" and which way it is.
  For land you have already explored use the `here` command below.
- **How it works:** the game plants a few crumb-sized "restaurant spot" blocks in one chosen chunk of
  every 12 x 12 chunks. When a player comes within about 80 blocks, the script checks the ground and
  builds the restaurant (so one can pop up in the distance as you walk toward it).
- The Ant Guide has a **Fast food** page (with a button for Billy Bob's menu: see below).
- The building plan, what is on the trays and how rare restaurants are is the table in
  **`tools/ants/restaurants.py`** (change it, run `python tools/make_ants.py`, deploy; a new plan only
  shows in restaurants built afterwards). How far the cook sees, how long lids stay on and how fast
  trays fill up is the `R` block at the top of `behavior_pack/scripts/restaurants.js` (bedtime:
  `BEDTIME`, `WAKEUP`, `WAKE_NEAR`, `GRUMPY`). The cook's looks are in `tools/ants/restaurants_gen.py`
  (`python tools/preview_ant_cook.py some_folder` draws it, lying down too). In the plan, `H` and `F` are
  the two ends of a bed and `|` is the ladder; `TURNED` says which way they point, `NIGHT_BED` which
  bed is the cook's.
- Commands (cheats on): `/scriptevent ants:restaurant here` builds one right in front of you, its
  door facing you (it tells you if there is water or something in the way);
  `/scriptevent ants:restaurant find` says which way the nearest one is (or where new land might have
  one); `/scriptevent ants:restaurant fill` fills every tray of the one you are in;
  `/scriptevent ants:restaurant remove` takes the one you are in or next to away again.
- Tests: `python tools/test_ant_restaurants.py` (flat test world; about 7 minutes) and
  `python tools/test_ant_restaurants_wild.py` (a normal world: do restaurants come up, and only on
  good ground; about 5 minutes). The staff room and bedtime are in `python tools/test_ant_bedbugs.py`.

### Billy Bob's Normal-Sized Shrimp
A second kind of restaurant: a seaside **shrimp shack**. Sun-bleached plank walls, a blue and white
striped roof, a porch with two signs - and on the roof a GIANT pink shrimp, so you can spot it from
far away. Billy Bob says his shrimp are completely **normal sized**. And they are! But you are an
**ant**, so to you one normal shrimp is as long as you are. That is the joke. (Billy Bob is made up:
no real restaurant.)

- **The signs** say: "BILLY BOB'S Normal-Sized Shrimp", "No jumbo shrimp here. Just normal.",
  "Our shrimp are completely NORMAL sized!" (over the shelf in the kitchen) and upstairs
  "Billy Bob's bed (also normal sized)". And down at ant height, on the front of the counter, is one
  just for you: "NOTICE TO ANTS: The shrimp are NOT for you. - Billy Bob".
- **Inside:** the counter and the shelf are rows of **barrels**, fishing **nets** hang in the corners
  (always above your head), there is a wash tub, a pink door mat, two tables and a soda machine. In
  the kitchen stands the **fryer**, and at the fryer stands **Billy Bob** himself: straw hat, big
  ginger beard, a sailor's striped shirt, an apron with a shrimp on it and yellow rubber boots. His
  name floats over him.
- **Everything works like the Burger Bar:** tap or bite a tray to pinch food, crouch to sneak, hide
  under the barrel counter, mind the cook, the ant hole in the back wall, the ladder up to the staff
  room with two beds (bedbugs like those too), Billy Bob goes to bed at night ("Billy Bob Z z z").
  The **porch** is outdoors: Billy Bob only shoos ants who come inside.
- **Billy Bob's lines:** "Shoo, ant! Normal-sized customers only!", "Out of my shack, little ant!",
  "Shoo! That shrimp is bigger than you are!", "No ants on the barrels! Shoo, shoo!" - and if you wake
  him: "Huh?! Who's there? A JUMBO shrimp?!".
- **Eight trays, eight shrimp foods:**

  | Food | Worth to the colony | Fills you (half drumsticks) | Make it at home |
  | --- | --- | --- | --- |
  | **Normal-Sized Shrimp** (the bucket on the shelf: 1 or 2) | 4 | 3 | you cannot: pinch it at Billy Bob's |
  | **Fried Shrimp** | 4 | 4 | shrimp + wheat (makes 2) |
  | **Shrimp on a Stick** | 9 | 6 | 2 shrimp + a stick |
  | **Popcorn Shrimp** (a quick snack: 2 or 3 from the tray) | 3 | 2 | 2 shrimp + wheat (makes 4) |
  | **Shrimp Burger** | 10 | 7 | bread + shrimp |
  | **Shrimp Soup** | 6 | 5 | shrimp + carrot + potato (makes 2) |
  | **Shrimp Fried Rice** | 8 | 6 | shrimp + wheat + egg + carrot (makes 2; the wheat is the rice) |
  | **Normal-Sized Shrimp Platter** (a big plate with ONE shrimp on it) | 14 | 10 | 3 shrimp |

  Cooking never loses food: what a recipe makes is worth a little more than what went in. The recipes
  are in the recipe book from the start. All eight count as food at the food pile and for the queen.
- **Funny lines:** when you pinch something the line above the hotbar adds "It is bigger than you
  are!" or "How will you ever carry THAT home?", and when an ant has EATEN one it is told how big that
  was ("One shrimp. ONE. Normal sized. And you are SO full!").
- **Ant Points:** the first thing you pinch at Billy Bob's pays **10 Ant Points**, once
  (`FIRSTS` row `shrimp` in `tools/ants/shop.py`).
- **Villagers** drop a shrimp, fried shrimp, popcorn shrimp or shrimp on a stick now and then
  (the `villager` column). Flies smell the trays and cockroaches steal from them, as at a Burger Bar.
- **Where they are:** only in **new land**, on flat, dry ground. Billy Bob likes the seaside and warm
  places: beaches, river banks, deserts, savanna, plains, swamps, jungle, badlands and meadows. Beaches
  are narrow, so most shacks stand a little way inland. They come up about as often as Burger Bars,
  and never right beside another restaurant (40 blocks apart at least). When you come within 64 blocks,
  chat says "You smell fried shrimp!" and which way it is.
- **How it is built:** one more row in the `KINDS` table at the bottom of `tools/ants/restaurants.py`.
  Billy Bob's own table (the foods, the trays, the shack plan, the signs, where it turns up) is
  **`tools/ants/shrimp.py`**; the pictures, Billy Bob's clothes, the fryer and the recipes are in
  `tools/ants/shrimp_gen.py`; what the cooks SAY is the `SAYS` block at the top of
  `behavior_pack/scripts/restaurants.js`, which runs every kind of restaurant. To add a third kind:
  write a table like `shrimp.py`, add its row to `KINDS`, and give it lines in `SAYS`.
  `python tools/preview_ant_shrimp.py some_folder` draws the foods, Billy Bob, the shack and the trays.
- Commands (cheats on): `/scriptevent ants:restaurant here shrimp` builds a shack right in front of
  you (plain `here` is still a Burger Bar); `find` tells you the way to the nearest of each kind;
  `fill` and `remove` work in whichever restaurant you are standing in.
- Tests: `python tools/test_ant_shrimp.py` (flat test world: the shack, Billy Bob, the trays, the
  foods, and that the Burger Bar next door works as before; about 8 minutes) and
  `python tools/test_ant_shrimp_wild.py` (a normal world: do shacks come up, and only on good ground;
  about 6 minutes).

## Bedbugs
Little rusty-red bugs, about half a block long, that live in beds and crawl out to bite.
- **Which beds:** village beds (a villager lives within 24 blocks) and the beds in a Burger Bar's
  staff room (its cook is that close). A bed you put in your own house far from a village stays clean.
- **When:** mostly at night. Every 10 seconds there is a chance (4 in 10 at night, about 1 in 12 by day)
  that one bug crawls out of one of those beds within 20 blocks of you. Never more than 4 round you,
  never more than 2 round one bed, never out of the bed you are standing on, and none on Peaceful or
  with mob spawning switched off. The first time, chat tells you what they are.
- **What they do:** chase players they can see (10 blocks) and bite for 1 heart. They are quick (a bit
  faster than most ants) and **climb walls like spiders**. 6 health: a weaver ant needs two bites.
  When nobody is near they wander off and disappear, so they never pile up.
- They count as **monsters**: your colony's ants fight them, and beating one as an ant pays Ant Points
  (the "Beat a monster" prize). Players in Creative are left alone.
- Try one: the **Bedbug Spawn Egg** (creative inventory) or `/summon ants:bedbug`.
  `/scriptevent ants:bedbugs now` lets a bug out of a village or restaurant bed near you right away
  (or says why not); `/scriptevent ants:bedbugs off` / `on` switches them off and on for the world.
- Change how often and how many: the `B` block at the top of `behavior_pack/scripts/bedbugs.js`.
  Health, bite, speed and looks: the top of `tools/ants/bedbugs_gen.py` (run `python tools/make_ants.py`;
  `python tools/preview_ant_bedbug.py some_folder` draws it).
- Test: `python tools/test_ant_bedbugs.py` (also the restaurant staff room and bedtime; about 5 minutes).

## Beetles
A big, shiny, armoured beetle with a forked horn (a rhinoceros beetle), about a block long: much bigger
than you. It lumbers about near trees and logs.
- **The horn toss:** whatever a beetle butts (you, one of your ants, anything) is flung about 2 blocks up
  and 5 blocks back. The landing never hurts: you float down with Slow Falling, which ends when you land.
- **Tough but slow:** 24 health (a hard shell: an ant that bites for 4 needs 6 bites), a butt does 2 hearts,
  but only one every 3 seconds, and it walks about half as fast as an ant, so every ant can get away.
  It notices players from 8 blocks. Players in Creative are left alone.
- **Your worker ants** fight it (it counts as a monster). They are so light that a butt mostly just sends
  them flying: they take only a quarter of the damage, and three workers beat a beetle.
- **Prizes:** beating one as an ant pays Ant Points ("Beat a monster"; your ants winning pays too), and
  about one beetle in three leaves its horn behind. Hold the **Beetle Horn** and use it to toss whatever
  is right in front of you (not your own ants; it does not hurt; 3 seconds rest between tosses).
- **Where and when:** every 20 seconds there is a chance (1 in 4 where there are logs within 16 blocks,
  1 in 20 on open ground) that one turns up on the ground 10-20 blocks from you, next to a log if it can,
  also under the leaves of a tree, never under a roof. Never more than 2 round you, never within 20 blocks
  of your nest, none with mob spawning switched off, and on Peaceful the ones round you go away.
  When nobody is near they wander off and disappear. The first time, chat tells you what they are.
- Try one: the **Beetle Spawn Egg** (creative inventory) or `/summon ants:beetle`.
  `/scriptevent ants:beetles now` brings one near you right away (or says why not);
  `/scriptevent ants:beetles off` / `on` switches them off and on for the world.
- Change how often and how many, and how hard the toss is: the `B` and `T` blocks at the top of
  `behavior_pack/scripts/beetles.js`. Health, butt, speed, looks and the horn's chance: the top of
  `tools/ants/beetles_gen.py` (run `python tools/make_ants.py`; `python tools/preview_ant_beetle.py some_folder`
  draws it).
- Test: `python tools/test_ant_beetle.py` (about 6 minutes).

## Cockroaches
A shiny brown, flat bug with very long feelers, about a block long with them. It is the fastest runner of
all the bugs, and it comes out when it is dark.
- **Its trick: it scurries away.** A roach runs up and gives quick little nips (1 heart, about one a second).
  Hit it and it gets a fright: it runs off faster than any ant can follow (about 11 blocks in 2 seconds),
  and then it **comes back**. So you have to chase it down, or stand your ground and wait for it.
  10 health: an ant that bites for 4 needs three bites, which means catching it three times.
  It notices players from 10 blocks. Players in Creative are left alone.
- **Food thieves:** about half of all roaches are thieves. A thief runs to food lying on the ground (your
  fruit and meals, bread, cookies, a villager's dropped lunch...) and grabs **one piece**, or snatches the
  meal from a Burger Bar tray it is standing next to (the tray is empty then, until the cook fills it again).
  It runs off with a golden crumb in its mouth. **Beat the thief and it drops what it took.**
- **The cook shoos them:** a cook that is awake waves any roach within 5 blocks out of its kitchen
  ("Shoo, cockroach!"). The roach gets a fright and runs; nobody is hurt. At night the cook is asleep...
- **Where and when:** in Burger Bar **kitchens** (by the grill, inside the building), next to **food lying
  on the ground**, and by **village beds** (a villager lives within 24 blocks). Every 10 seconds there is a
  chance (3 in 10 **at night**; by day only about 1 in 17, and then only in a dark corner where the light
  is 7 or less) that one comes out at such a place within 20 blocks of you, never closer than 4 blocks.
  Never more than 3 round you or 2 round one place, never within 16 blocks of your nest, none with mob
  spawning switched off, and on Peaceful the ones round you go away. When nobody is near they wander off
  and disappear. The first time, chat tells you what they are.
- They count as **monsters** (and arthropods): your colony's ants chase and fight them, and beating one
  as an ant pays Ant Points ("Beat a monster"; your ants winning pays too).
- Try one: the **Cockroach Spawn Egg** (creative inventory) or `/summon ants:cockroach`.
  `/scriptevent ants:roaches now` brings one out near you right away, whatever the time (or says why
  not: it needs a kitchen, lying food or a village bed); `/scriptevent ants:roaches off` / `on` switches
  them off and on for the world.
- Change how often, where and how many, the tray snatching and the cook: the `B` block at the top of
  `behavior_pack/scripts/roaches.js`. Health, nip, speed, how long it stays scared, how many are thieves
  and the looks: the top of `tools/ants/roaches_gen.py` (run `python tools/make_ants.py`;
  `python tools/preview_ant_crawlers.py some_folder` draws it).
- Test: `python tools/test_ant_crawlers.py` (roaches and centipedes; about 12 minutes).

## Centipedes
A long orange bug made of eight segments, with a pair of yellow legs on every one, two feelers and two
little fangs: nearly two blocks long. Its body wiggles when it walks. It lives **underground**.
- **It rears up before it bites.** When it is close it lifts its front end like a little cobra, sways, and
  then strikes: you have a bit more than half a second to back away. A bite does 2 hearts and is
  **venomous**: Poison for 3 seconds, which takes about one more heart (Poison never takes your last one).
  It bites about every 2.5 seconds.
- **Slow, tough, and it climbs:** it walks at about half an ant's speed, so every ant can get away on
  flat ground, but it **climbs walls like a spider**, so a ledge does not save you. 30 health: an ant that
  bites for 4 needs eight bites. It notices players from 10 blocks. Players in Creative are left alone.
- **Your worker ants** fight it (it counts as a monster). They take only a quarter of its bite and no
  poison; three workers beat one in about half a minute, and sometimes one of them is lost. So help them!
- **Where and when:** in **caves and dark tunnels**. While you are underground yourself, every 30 seconds
  there is a chance (1 in 5) that one turns up 7-16 blocks from you: on stone, dirt, gravel and the like,
  at least 4 blocks under the surface, and only where it is **dark** (light 7 or less), so **torches keep
  centipedes away**. Never more than 1 round you, none with mob spawning switched off, and on Peaceful
  the ones round you go away. When nobody is near they wander off and disappear.
- **In your own nest**, now and then, a **young** one (a bit smaller, half the health) crawls up into the
  **rubbish room** at the back (never the queen's room, the nursery or the food store). It is rare and fair: only while you are at home, only when
  the colony has 5 workers or more, not during a raid, at most one at a time and one every 10 minutes
  (on average one in about a quarter of an hour at home). The queen is never hurt by it.
  `/scriptevent ants:centipedes nest off` stops these visits and leaves the cave centipedes.
- Beating one as an ant pays Ant Points ("Beat a monster"; your ants winning pays too).
  The first time you meet one, chat tells you what they are.
- Try one: the **Centipede Spawn Egg** (creative inventory) or `/summon ants:centipede`.
  `/scriptevent ants:centipedes now` puts one in a cave spot near you right away, lit or not (or says why
  not); `now nest` puts one in your rubbish room; `off` / `on` switches them off and on for the world.
- Change how often, where and how many, the poison and the nest visits: the `B` block at the top of
  `behavior_pack/scripts/centipedes.js`. Health, bite, how long it rears up, speed and looks (even how
  many segments): the top of `tools/ants/centipedes_gen.py` (run `python tools/make_ants.py`;
  `python tools/preview_ant_crawlers.py some_folder` draws it).
- Test: `python tools/test_ant_crawlers.py` (parts 3 and 4).

## Bees
A big, fuzzy, yellow-and-black bee with see-through wings and a stinger, about a block long and half a
block fat: bigger than you. It flies. By day it buzzes from flower to flower.
- **It leaves you alone** - until you hit it or **crowd** it: stay within 2.5 blocks of a bee for 6 seconds
  and it turns angry (after 3 seconds it buzzes a warning: "back away!"). Creeping (sneaking) past never
  bothers it. Move away and it forgets.
- **Angry:** its eyes go red, it curls its stinger under, it calls every bee within 10 blocks to help, and
  each of them dives at you to **sting**: 1 heart and Poison for 3 seconds (Poison never takes your last
  heart). A bee that cannot get at you gives up after 20 seconds.
- **After a sting it is worn out:** it flies off, rests for 6 seconds and is calm again (it does not die
  of its sting, as the game's own bees do). And it has had enough: for 30 seconds it does not come when
  another bee calls, and crowding does not bother it. So each bee stings you once - unless you go on
  hitting that bee.
- 14 health (an ant that bites for 4 needs 4 bites). Players in Creative are left alone.
- **Your worker ants** leave a calm bee alone (it is not a monster). An angry or resting bee is one: they
  fight it when it dives at them (and so do the ants you call with the Alarm Scent). A sting does a worker
  ant only half the damage, and three workers beat a bee.
- **Prizes:** beating a bee as an ant pays Ant Points ("Beat a monster"; your ants winning pays too), and
  about two bees in five leave a piece of **honeycomb** (worth 5 food at your food pile).
- **Where and when:** by day, every 20 seconds, there is a chance (3 in 10) that one turns up over a flower
  or at a bee nest within 16 blocks of you. No flowers, no bees. Never more than 3 round you, never within
  6 blocks of you or 16 of your nest, none with mob spawning switched off; at night the calm ones go home,
  and on Peaceful all of them go. When nobody is near they fly off and disappear. The first time, chat
  tells you what they are.
- Try one: the **Bee Spawn Egg** (creative inventory) or `/summon ants:bee`.
  `/scriptevent ants:bees now` brings one to a flower near you right away (or says why not);
  `/scriptevent ants:bees off` / `on` switches them off and on for the world.
- Change how often, how many, how patient and how long the Poison lasts: the `B` block at the top of
  `behavior_pack/scripts/bees.js`. Health, sting, speed, size, how long it stays angry and rests, the
  honeycomb's chance and the looks: the top of `tools/ants/flyers_gen.py` (run `python tools/make_ants.py`;
  `python tools/preview_ant_flyers.py some_folder` draws the bee and the fly).
- Test: `python tools/test_ant_flyers.py` (bees and flies; about 10 minutes).

## Flies
Small, quick, buzzy pests with huge red eyes, a shiny blue-green back end and clear wings: smaller than
the smallest ant. They come in little **swarms of 3 to 5** to wherever it **smells**.
- **What smells:** a mess in your nest (most of all), a full rubbish pile (an empty one does not smell),
  a picnic, rotten flesh lying on the ground, a composter, a restaurant's trays and - a little - your
  food pile. So a messy nest gets flies often and a clean one hardly ever: mop up, and empty the rubbish!
- **What they do:** flit about the smell and **pester** anybody who comes close: with a fly within 1.5
  blocks you lose half a heart every 3 seconds (once for the whole swarm, however many flies), but never
  below 3 hearts: flies cannot beat anybody. At your **food pile** they nibble the colony's food: every 30
  seconds 1 food is gone (2 if there are more than three flies), never below the last 5. Chat tells you.
- **Easy to swat:** 2 health, so one bite from any ant does it, and their hit box is a bit bigger than
  they look. Your worker ants swat them too (a fly counts as a monster, a small one).
- **Prizes:** 1 Ant Point a fly ("Swat a fly"), whether you or your ants swat it.
- **Where and when:** every 30 seconds one smelly thing within 20 blocks of you is picked (smellier things
  more often) and there is a chance (1 in 4 for a mess, 1 in 40 for the food pile) that a swarm turns up
  in the air round it. Never more than 6 flies round you, no second swarm where there are still flies,
  none with mob spawning switched off, and on Peaceful they go. A swarm whose smell is gone (the picnic
  opened, the mess mopped) flies off, and so do flies nobody is near. The first time, chat tells you
  what they are.
- Try one: the **Fly Spawn Egg** (creative inventory) or `/summon ants:fly`.
  `/scriptevent ants:flies now` brings a swarm to something smelly near you right away (or says why not);
  `/scriptevent ants:flies off` / `on` switches them off and on for the world.
- Change how often, how many, how much they pester and eat, and how much each thing smells: the `F` and
  `SMELL` blocks at the top of `behavior_pack/scripts/flies.js`. Health, speed, size and looks: the top of
  `tools/ants/flyers_gen.py`.
- Test: `python tools/test_ant_flyers.py`.

## Villagers drop food
Villagers are messy eaters. Stay near one for a while and now and then it drops a bit of its lunch
at its feet: an apple, a cookie, a slice of melon, sweet berries, a baked potato, dried kelp,
cooked fish or chicken, and once in a while a whole pumpkin pie. You hear a little munch and a pop,
and the line above your hotbar says what fell. Walk over it to pick it up, then carry it home to
the food pile or the queen.

- It only happens while a player is within 16 blocks of the villager. Each villager near you has a
  small chance every 10 seconds (about one drop every 3 minutes per villager), and waits at least a
  minute before its next one.
- **No litter:** a villager drops nothing while 2 foods already lie within 6 blocks of it, or 6
  within 32 blocks (the whole village). Food nobody picks up fades away after 5 minutes like any
  dropped item.
- They also drop the ten **fruits** and the five **breakfast** foods now and then, and **drinks** once
  your colony has a Drink Room.
- Baby villagers, sleeping villagers, wandering traders and zombie villagers do not drop food.
- Bread, carrots, potatoes and beetroot are **not** on the list on purpose: villagers pick those
  straight back up themselves (measured: gone within a second).
- Every number is in the `V` block at the top of `behavior_pack/scripts/village.js`, and the list
  of foods (`DROPS`: item and how often) is right under it. A food the game does not know is
  skipped quietly. Other scripts can add foods with `addVillagerDrops({ "ants:strawberry": 8 })`.

| Command | What it does |
| --- | --- |
| `/scriptevent ants:village off` | Villagers stop dropping food (`on` to allow it again; the world remembers) |
| `/scriptevent ants:village now` | The nearest villager drops something right away (it still will not litter) |
| `/scriptevent ants:village info` | How many villagers and dropped foods are near you |
| `/scriptevent ants:village set CHANCE 0.5` | Change a number from the `V` block until the world is closed |
| `/scriptevent ants:village drop minecraft:cake 5` | Add a food to the list until the world is closed (`0` takes it out, `drop reset` puts the list back) |

Test: `python tools/test_ant_village.py` (about 6 minutes).

## Prankster Points (prank the villagers!)
A second kind of points, just for pranksters. **Prankster Points** are not Ant Points: they have their own
wallet, you earn them only by pranking villagers and snatching their snacks, and you spend them only in
the **Prankster Shop** (a page of the Ant Guide) on more prank tools. Pranks are silly, never mean:
villagers jump, sneeze, drop a snack or run away squealing, but nobody ever gets hurt, so iron golems
stay calm and trading prices stay the same.

- **Snatch a snack** (+3): creep up **behind** a villager, crouch (sneak) and tap it with an empty hand,
  or use the free **Snack Snatcher** on it. A real snack (cookie, apple, bread, melon, berries, potato,
  carrot, pie, once in a while a cake, and strawberries, toast, bacon or sausages from the add-on's own food) jumps into your pockets and the villager shouts "Hey! My cookie!".
  If the villager is **looking your way** (anywhere in front of it), it catches you: it tells you off and
  keeps its snack. Sleeping villagers never notice, and nobody sees an invisible prankster.
  A plain tap (not sneaking) still opens the trading screen as usual. Baby villagers keep their snacks.
- **Not again so soon:** a villager that lost its snack has none for 2 minutes; one player can snatch
  once every 3 seconds; a prank on the same villager pays the same player again only after 45 seconds;
  and one player earns at most 40 Prankster Points a minute. Prank lots of different villagers!

| Tool | Price | What it does | Points per villager |
| --- | --- | --- | --- |
| Snack Snatcher | free | snatch a snack from 4 blocks away (from behind!) | 3 per snack |
| Whoopee Cushion | 5 | put it on the ground; a villager that steps on it goes TOOT and jumps. Lasts 5 minutes, 2 out at once | 2 |
| Confetti Popper | 12 | BANG! confetti, and every villager within 6 blocks jumps | 1 |
| Sneezing Powder | 20 | puff it at a villager: ACHOO! it drops a snack you can pick up | 3 |
| Fake Spider | 30 | put it on the ground; villagers that come within 3 blocks yell EEK! and run away. Lasts a minute | 3 |
| Stink Bomb | 45 | a green stink cloud 3 blocks in front of you; villagers in it run away holding their noses (6 seconds) | 2 |

- Tools never break and stay with you when you die; a lost one comes back free from the shop.
  Cushions and spiders on the ground break with one tap (they drop nothing) and go away by themselves.
- Prices and tool numbers: **`tools/ants/pranks.py`** (run `python tools/make_ants.py`). Points for a snack,
  the waiting times and the per-minute limit: the `PR` block at the top of `behavior_pack/scripts/pranks.js`.
- Test: `python tools/test_ant_pranks.py` (about 4 minutes). The test server cannot send a real player's
  tap on a villager, so the sneak-and-tap path is tested through `/scriptevent ants:prank steal`, which
  uses the same rules.

| Command | What it does |
| --- | --- |
| `/scriptevent ants:prank` | How many Prankster Points you have and which prank tools |
| `/scriptevent ants:prank add 20` | Give yourself Prankster Points (`points 50` sets them) |
| `/scriptevent ants:prank buy cushion` | Buy a tool with Prankster Points (`snatcher`, `cushion`, `popper`, `sneeze`, `spider`, `stink`) |
| `/scriptevent ants:prank give all` | Every prank tool for free (`give spider` for one; `take all` / `take spider` takes them away; `back` gets lost ones back) |
| `/scriptevent ants:prank steal` | Snatch from the villager in front of you (same as sneaking up and tapping it) |
| `/scriptevent ants:prank use popper` | Use a tool you carry right now, without waiting |
| `/scriptevent ants:prank traps` | List the cushions and spiders lying around (`clear` takes them all away) |
| `/scriptevent ants:prank tune STEAL_WAIT 0` | Change a number from the `PR` block until the world is closed |
| `/scriptevent ants:prank reset` | Back to 0 Prankster Points and no prank tools |
| `/scriptevent ants:prank shop` | Open the Prankster Shop without the guide |

## Ant Points and the Ant Shop
You earn **Ant Points** for doing ant things: the first time you try each kind of ant, climb a
wall, use your power or dig; bringing food; mopping; looking after babies; winning fights; and a
little trickle from your colony all the time. Open the **Ant Shop** from the Ant Guide.

Every tool has four levels: plain, **Amber**, **Crystal** and **Reinforced Crystal**.

| Tool | What it does | Level 1 / 2 / 3 price | Level 4: Reinforced Crystal |
| --- | --- | --- | --- |
| Ant Mop | mops up 1 / 3 / 6 messes near you in one swipe | free / 60 / 150 | mops the whole nest in one go (300) |
| Food Basket | scoops dropped things to your feet; food you bring counts for more | 25 / 75 / 180 | scoops from 12 blocks, food counts triple (360) |
| Honey Dropper | looks after 2 / 4 / 6 babies at once | 25 / 75 / 180 | feeds every baby for free, every 2 seconds (360) |
| Stinger Tip | your bite hurts more; level 2 weakens enemies, level 3 zaps enemies nearby | 30 / 90 / 220 | bite +8, a zap of 5 on everything within 5 blocks (440) |
| Alarm Scent | calls your guards (level 3: every ant) to you; in a raid everyone charges | 40 / 100 / 250 | every ant from 64 blocks, extra strong, every 5 seconds (500) |
| Digging Jaws | dig dirt fast; level 2 and 3 bite through stone | 30 / 90 / 220 | faster still in dirt and stone (440) |
| Leaf Glider | hold it to float down slowly; level 2 and 3 puff you up into the air | 40 / 100 / 250 | a sky-high puff every 2 seconds (500) |
| Home Trail | zip home to your queen; level 2 and 3 bring the ants following you | 50 / 120 / 300 | home every 2 seconds, with followers from 24 blocks (600) |

- **Reinforced Crystal** (level 4) is the prize for winning the **Ultimate Bug Rumble**. Until you win, the
  shop shows it as locked ("Win the Ultimate Bug Rumble to unlock") and no amount of points buys it. When you
  win, every tool you own, whatever its level, becomes Reinforced Crystal for free, right in your pockets.
  From then on the shop sells level 4 too (for tools you buy later; a later win makes those level 4 as well).
  Each player wins it for themselves. The pictures are the crystal ones with a grey metal rim.
- Tools never break and stay with you when you die. If one gets lost, the shop gives it back free.
- When one player earns points from colony work, everyone online gets the same (one switch,
  `SHARE_EARNINGS`). First-time prizes go only to the player who did the thing.
- The shop's "For the colony" page has **Tough Shell** (for you), **Bigger Nest** (room for more ants),
  **Royal Jelly** (eggs come faster), **Bigger Pantry** (more food fits) and **Guard Statue** (helps in raids).
- The same page has the **Drink Room** (110 points, bought once): your ants dig a room to keep drinks in. See below.
- The same page has the **Resting Room** (100 points, bought once) and **Comfy Beds** (60, then 150). See "Sleep" below.
- Beat five Rich Guys and the shop becomes the **Golden Ant Shop**: everything costs 25% less and there is a new
  page, **Rich Guy's Vault**. See "Rich Guy's Mansion" above.
- The shop's **Defenses** page sells the **Nest Door** (Iron, Gold, Diamond, Laser) and the **Nest Walls**
  (Stone, Iron, Crystal). See "Nest defenses" above.
- Every price and number is in **`tools/ants/shop.py`**. Change it there, run
  `python tools/make_ants.py`, deploy.
- Test for level 4: `python tools/test_ant_reinforced.py` (about 4 minutes; add the word `files` to check
  only the items, the table and the pictures, without a test server).

## Drink Room
Buy the **Drink Room** in the Ant Shop ("For the colony", 110 Ant Points, near your queen). Your ants
dig one more room right away: walk through the food store and you are in it. It has a blue floor and
a **Drink Cooler** full of ice.

- The cooler is where you **keep your drinks**. Nothing turns up in it by itself: it holds what you
  put in, up to **64 drinks** (all kinds together).
- **Tap the cooler while holding a drink** and the whole stack goes in. **Tap it with anything else**
  and a menu shows what is kept: pick a drink to take one out (the menu stays open so you can take
  more), or "Put in all my drinks" to empty your pockets of drinks.
- **Drink it** any time (even with a full tummy) for a little boost, or **carry it home**: hold it
  and tap the food pile or the queen.
- The cooler shows up to four cans standing in its ice, so you can see from the door whether it is empty.
- An older world whose cooler still had drinks waiting keeps them: they are now stored drinks.

| Drink | What it does when you drink it | Food for the colony |
| --- | --- | --- |
| Cola | fizzy: jump super high for 8 seconds | 3 |
| Orange Juice | heals you a little (5 seconds) | 4 |
| Apple Juice | dig faster for 12 seconds | 4 |
| Lemonade | run fast for 10 seconds | 6 |
| Berry Smoothie | two extra hearts for 30 seconds | 5 |
| Chocolate Milk | bite harder for 12 seconds | 5 |
| Cranberry Juice | breathe under water for 30 seconds (cranberries grow in bogs!) | 4 |
| Soy Milk | see in the dark for 30 seconds | 4 |
| Almond Milk | float down gently for 15 seconds | 4 |
| Clementine Juice | two more hearts to fill for 30 seconds | 4 |
| Strawberry Juice | fire and lava can't burn you for 20 seconds | 6 |
| Strawberry Milk | bites hurt less for 20 seconds | 5 |

- **The fruit drinks can also be crafted** (any shape), so you can have them before you own a Drink Room:
  Cranberry Juice from 2 cranberries, Clementine Juice from 1 clementine, Strawberry Juice from
  2 strawberries, Lemonade from a lemon + sugar. The other drinks only come from the drink drops below.

- **Drink drops:** once you have the Drink Room, drinks turn up elsewhere too. The **soda machine** in a
  Burger Bar pours you a Cola, every **picnic** has a drink in it, and about one in four of the foods
  **villagers** drop near you is a drink. (Those three numbers are in the same `D` block.)
- The room goes behind the food store. If a chest of yours is in the way there, the ants dig it on
  another side of the food store instead. It works for a nest you already have.
- The drinks (names, boosts, food, how often villagers and picnics give each) are in
  **`tools/ants/drinks.py`**; the price is in `tools/ants/shop.py`; how many the cooler holds (`HOLDS`)
  is in the `D` block at the top of `behavior_pack/scripts/drinks.js`. The Ant Guide has a **Drinks** page.
- Commands (cheats on): `/scriptevent ants:drinks unlock` (the room for free; `lock` takes it away
  again, the room and its drinks stay), `/scriptevent ants:drinks add cola 5` (put drinks in the cooler;
  leave the name out for a lucky dip), `/scriptevent ants:drinks take cola` (take one out, like its menu
  button), `/scriptevent ants:drinks putall`, `/scriptevent ants:drinks give` (one of each drink in your
  pockets), `/scriptevent ants:drinks info`.
- For other scripts: `drinkRoomUnlocked(playerOrQueen)` and `randomDrink()` in `drinks.js`; every drink
  item has the tag `ants:drink`.
- Tests: `python tools/test_ant_drinks.py` (about 6 minutes) and `python tools/test_ant_drink_drops.py`
  (the soda machine, picnics and villagers with and without a Drink Room; 2 minutes).

## Sleep (the Zz bar, the Resting Room and Comfy Beds)
Ants get sleepy too. Every ant player has a **Zz bar** (0 to 100). It goes down slowly while you are
awake: a full bar lasts about **50 minutes** (two and a half Minecraft days).

- The bar pops up on the action bar every time a bit is lost: `Zz ||||||||||` (blue = fine, yellow =
  sleepy, orange = very sleepy, red = empty). The Ant Guide has a **Sleep** page with the bar and all of this.
- At 30 you are told **"You're getting sleepy..."**, at 15 **"You are SO sleepy!"** (with a reminder every minute).
- **At zero you are too sleepy:** you lose **half a heart every 8 seconds** until you sleep.
  **Being sleepy never takes your last heart**, so it can't beat you by itself. (With a full tummy your
  hearts grow back about as fast, and your food runs out faster instead. No slowness.)
- **Sleep in a bed** at night: a whole night fills the bar. (Lying in bed gives 10 a second.)
- Or buy the **Resting Room** in the Ant Shop ("For the colony", 100 Ant Points, near your queen). Your
  ants dig a cosy room beyond the nursery (the baby room): moss floor, four **leaf beds** and a dim
  **firefly jar**. **Stand on a leaf bed, or right next to one, to rest. It works any time of day**:
  2.5 a second, so empty to full takes 40 seconds. Tap a leaf bed and it tells you how you are doing.
- **Comfy Beds** (the same shop page, just for you, two levels): **Comfy Bed** (a petal pillow, 60 points):
  you rest 2 times as fast. **Super Comfy Bed** (pillow and blanket, 150 more): 4 times as fast. It
  counts in every bed, real ones too, and the leaf beds in your Resting Room get their pillows and
  blankets. After a good rest in a comfy bed you are **well rested**: 2 extra hearts for a minute
  (Super Comfy: 4 extra hearts for two minutes).
- Only ants in Survival get sleepy (not humans, not in Creative). If you are beaten while too sleepy
  you come back with 40.
- The room goes beyond the nursery. If a chest of yours is in the way there, the ants dig it on another
  side of the nursery instead. It works for a nest you already have. A leaf bed or jar that goes missing
  is put back.
- Every number (how long a bar lasts, the warnings, how much and how often it hurts, the one-heart
  floor, `SLOW_AT_ZERO` if you do want slowness, how fast beds work) is in the `SL` block at the top of
  `behavior_pack/scripts/sleep.js`; the prices and the "2 / 4 times as fast" are in `tools/ants/shop.py`
  (rows `rest_room` and `comfy_bed`); the beds' names and colours are in `tools/ants/sleep.py`.
- Commands (cheats on): `/scriptevent ants:sleep status`, `set 5` (0 to 100), `fill`,
  **`off`** (nobody gets sleepy in this world; `on` switches it back), `room` (the Resting Room for free;
  `room off` locks it again), `comfy 2` (your Comfy Beds level, 0 to 2).
- For other scripts: `getSleep(player)`, `addSleep(player, points)` and `sleepIsOn()` in `sleep.js`.
- Tests: `python tools/test_ant_sleep.py` (about 7 minutes). Sleepiness is switched OFF in every test
  world (the test pack's `spawn()` does it), so the other suites never see it.

## Commands (cheats on)
| Command | What it does |
| --- | --- |
| `/scriptevent ants:become bullet` | Turn into that ant (`ghost`, `bulldog`, `green`, `army`, `weaver`, `dinosaur`, `trapjaw`, `bullet`, `carpenter`, `honeypot`, or `human`) |
| `/scriptevent ants:power` | Use your ant power right now (no item, no waiting) |
| `/scriptevent ants:guide` | Open the Ant Guide without the book |
| `/scriptevent ants:cam close` | Camera: `close`, `ant`, `far` or `human` |
| `/scriptevent ants:cam height -1.1` | Move the ant camera's centre up or down (default -1.25; closer to 0 = higher) |
| `/scriptevent ants:cam pull off` | The ant camera keeps its distance even when ground or a wall is behind it, as it used to (`on` = it slides in; `set CLEAR 0.4` changes one of the numbers in the `C` block of `scripts/camera.js` until the game is closed) |
| `/scriptevent ants:colony found` | Start your colony here (same as the Queen Egg) |
| `/scriptevent ants:colony info` | Food and number of ants |
| `/scriptevent ants:colony food 20` | Add food to the store |
| `/scriptevent ants:colony abandon` | Forget your colony so you can start a new one |
| `/scriptevent ants:wild now` / `on` / `off` | Make a wild ant group appear near you / switch wild ants on or off |
| `/scriptevent ants:jobs info` | Who does what in your colony (`follow`, `work`, `deal`, `auto on`, `auto off`, `post` also work) |
| `/scriptevent ants:points add 50` | Give yourself Ant Points (`get`, `set 200`, `buy basket`, `level mop 3`, `all 4`, `back`, `reset`, `sidebar off`) |
| `/scriptevent ants:points reinforced` | Unlock Reinforced Crystal as if you had won the Ultimate Bug Rumble: every tool you own becomes level 4 (`reinforced off` locks it again and turns level-4 tools back into Crystal) |
| `/scriptevent ants:shop` | Open the Ant Shop without the guide |
| `/scriptevent ants:prank add 20` | Give yourself Prankster Points (`buy cushion`, `give all`, `steal`, `use popper`, `reset`, `shop`; see Prankster Points above) |
| `/scriptevent ants:raid start scouts` | Start a raid now: `scouts`, `spiders`, `thieves`, `army`, `beetles`, `antlion`, `anteater` |
| `/scriptevent ants:rumble start` | The Ultimate Bug Rumble right now (`open` unlocks it without beating the anteater; `round 8` jumps to a round; `next` beats this round; `win` / `stop`; `off` / `on` for the world) |
| `/scriptevent ants:raid stop` | Call the raid off (`wave` skips a wave, `win` / `lose` jump to the end, `status` tells you what is going on) |
| `/scriptevent ants:raid off` | No surprise raids (`on` to allow them again; `due` makes one come now; `level 7` unlocks all seven raids; `gentle off` = fallen ants stay gone) |
| `/scriptevent ants:raid alarm` | Sound the best Alarm Scent without the tool |
| `/scriptevent ants:defenses` | Which door and walls your nest has (`hit 10` batters your door as raiders would; `mend` mends it now; get them for free with `/scriptevent ants:points level door 4` and `level walls 3`) |
| `/scriptevent ants:fruit sprout lemon` | A wild fruit plant near your nest, now (`strawberry`, `blueberries`, `lemon`, `cranberry`, `clementine`, `apricot`, `guava`, `mango`, `banana`, `honeydew`, `watermelon`, or no name for a surprise); `ripe` grows fruit on every plant near you; `give` hands you one of each |
| `/scriptevent ants:bigpicnic here` | Lay a Big Picnic out right in front of you (`find` tells where the nearest is; `meal` says which meal it is and fills the plates, `meal breakfast` / `lunch` / `dinner` changes the time of day first; `remove` packs it up; `off` / `on` for the world) |
| `/scriptevent ants:mansion here` | Build a Rich Guy's Mansion right in front of you (`find` tells where the nearest is; `win` = as if you had beaten a Rich Guy; `wins 0` sets your wins; `buy top_hat` buys from the vault; `escape` = out of its prison; `catch` = into it; `remove`; `off` / `on` switch new mansions for the world) |
| `/scriptevent ants:santa here` | Build a Santa's Workshop right in front of you (`find` tells where the nearest is; `win` = as if you had beaten Santa; `morning` fills the stockings now; `naughty 3` / `naughty 0`; `catch` = put outside; `remove`; `off` / `on` switch new workshops for the world) |
| `/scriptevent ants:bedbugs now` | Let a bedbug out of a village or restaurant bed near you (`on` / `off` switch bedbugs for the world) |
| `/scriptevent ants:beetles now` | Bring a beetle near you, by a log if there is one (`on` / `off` switch beetles for the world) |
| `/scriptevent ants:roaches now` | Bring a cockroach out near you: by a kitchen grill, lying food or a village bed (`on` / `off` switch cockroaches for the world) |
| `/scriptevent ants:centipedes now` | Put a centipede in a cave spot near you (`now nest` = in your nest's rubbish room; `nest off` / `nest on` = no more / again visits to nests; `on` / `off` switch centipedes for the world) |
| `/scriptevent ants:bees now` | Bring a bee to a flower near you, day or night (`on` / `off` switch bees for the world) |
| `/scriptevent ants:flies now` | Bring a swarm of flies to something smelly near you (`on` / `off` switch flies for the world) |
| `/scriptevent ants:rival here` | Dig a rival colony right in front of you (`here bullet` picks the kind); `find` tells where the nearest is; `start` / `win` / `stop` a raid on the nearest; `ready` ends its rest; `forget`; `off` / `on` for the world |
| `/scriptevent ants:sleep status` | How sleepy you are (`set 5`, `fill`; `off` / `on` switch sleepiness for the world; `room` = the Resting Room for free; `comfy 2` = your Comfy Beds level) |
| `/scriptevent ants:debug fast` | Make colony time run 20 times faster (for testing babies, mess and the surprise-raid timer) |

## How it is built
- `tools/ants/species.py` is the table of ants. `python tools/make_ants.py` turns the tables in
  `tools/ants/` into models, skins, icons, entity files, items and blocks
  (`--preview some_folder` also draws pictures of every ant, no game needed).
- The scripts are in `behavior_pack/scripts/`, one file per feature; each starts with a block of
  numbers you can tune. `main.js` lists them.
- Tests run the local test server with a pretend player: `python tools/test_ants.py` (ants, tunnels,
  climbing, wild ants, the colony; about 5 minutes), `tools/test_ant_shop.py` (points, shop, tools;
  7 minutes), `tools/test_ant_jobs.py` (jobs, babies, mess; 11 minutes), `tools/test_ant_raids.py` (raids; 12 minutes), `tools/test_ant_fruit.py` (fruit; 4 minutes) and
  `tools/test_ant_fruit_wild.py` (fruit growing wild, in a normal world instead of the flat test one; 8 minutes),
  `tools/test_ant_camera.py` (the ant camera keeps out of the ground and walls; 2 minutes).
  Picnic food, the Big Picnic, restaurants, bedbugs, beetles, cockroaches and centipedes, bees and flies, rival colonies, villager drops, Prankster Points and the Drink Room name their own test files in their sections.
  `python tools/check_ant_scripts.py` and `tools/load_ant_scripts.py` check the scripts in seconds
  without starting the game.
- The plans for jobs, the Ant Points shop and raids are in `design/`.

### Things to know
- A shrunk player's eyes are still at human height as far as Minecraft is concerned. That is why
  ants get their own camera, and why you point at blocks from a bit above your ant.
- If a queen is ever lost (only the `/kill` command can do that), `/scriptevent ants:colony abandon` lets you start again.
- This add-on replaces the game's `player.json` and `player.entity.json`. Another add-on that
  also replaces them (some skin or "morph" packs) will clash with it.
