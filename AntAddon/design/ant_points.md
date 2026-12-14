# Ant Points and the Ant Shop (design)

You earn **Ant Points** by doing ant things (looking after the nest, feeding the queen, winning
fights, trying new things) and spend them in the **Ant Shop** on tools. Every tool has 3 levels.

Fits the code that exists today (`scripts/util.js`, `morph.js`, `abilities.js`, `menu.js`,
`commands.js`, `tools/ants/entities.py`) and `design/ant_jobs.md` as it stands now (its section 13
lists the same calls as section 9 here). Raids (`design/ant_raids.md`, being written) plug in the
same way. `colony.js` and `jobs.js` don't exist yet.

Marks: **[checked]** = read in the stable API docs or already used in this repo.
**[needs a test]** = game behaviour I expect but nobody has seen on this machine.

---

## 1. The currency

| Question | Choice | Why |
| --- | --- | --- |
| Name | **Ant Points** (default). Other ideas: **Crumbs**, **Honeydew Drops** | It's the word the kid used. One constant (`CURRENCY`), so it can change any time |
| Whose are they? | **Each player has their own points, but earning is shared**: when anyone earns points from colony work, every player online gets the same amount. One-time "first time" prizes go only to the player who did it | A parent can help without spending the child's points, nobody can empty anybody's wallet, and tools are personal items anyway. One switch: `SHARE_EARNINGS` |
| Lose points on death? | **Never** | Young child |
| Where is the number? | Player dynamic properties (below) | Saved with the player, survives death and rejoining **[checked: `enderite_gear.js` saves `endx:enderite_safe_spot` the same way]** |
| How do you see it? | **(a)** a short "+5" pop-up on the action bar when you earn, **(b)** the number at the top of every shop screen, **(c)** a sidebar scoreboard "Ant Points" that is always on screen (default on, one command/button to hide) | The sidebar is the only always-visible number that doesn't fight with the action-bar messages `morph.js`, `abilities.js` and the jobs code send. Tests can also read it from the server console with `scoreboard players list` |

On the **player** (`player.setDynamicProperty`):

| Property | Type | Meaning |
| --- | --- | --- |
| `ants:points` | number | points you can spend now |
| `ants:points_earned` | number | all points ever earned (never goes down; for a rank title later) |
| `ants:tools` | string (JSON) | tool levels you own, e.g. `{"mop":2,"jaws":1}`. Missing key = not owned |
| `ants:firsts` | string | comma list of one-time prizes already paid, e.g. `welcome,climb,spot_bullet` |

On the **world**: `ants:points_sidebar` (boolean, default true).

The scoreboard objective `ants_points` (display name = `CURRENCY`) is only a **mirror**: the dynamic
property is the truth; the script copies it to the scoreboard after every change. Create the
objective the first time it's needed, not at the top of the file (script API 2.x runs the top of
each file before the world exists).

---

## 2. Earning points

`EARN` rows can be earned again and again. `FIRSTS` rows pay once per player.
Limits are the only anti-farming: `cooldown` = seconds before the same player can be paid for that
row again; `per_minute` = most points a player can get from that row in one minute. Hitting a limit
just pays nothing that time. Nothing is ever taken away.

### Again and again (`EARN`)

| id | When | Points | Limit | Who calls `award` |
| --- | --- | --- | --- | --- |
| `food_delivered` | you put food on the food pile or feed the queen | 2 per item, paid even if the store is full | `per_minute` 20 | jobs code at the food pile, colony code at the queen (not inside `addFood`, which NPC gatherers also use) |
| `mess_cleaned` | you mop (or break) an `ants:mess` | 5 each | – (the nest makes about one mess a minute) | jobs code, in its mop handler |
| `larva_tended` | you feed a hungry larva or help a pupa hatch, by hand or with the dropper (a plain "tend" tap pays nothing) | 4 | – (2-3 a minute at most) | jobs code |
| `job_done` | a job is finished: your swipe removed the last mess, no baby is left waiting, or your food filled the store | 10 | `cooldown` 60 | jobs code |
| `ant_hatched` | any new ant hatches in the colony | 10 | – | jobs code in the hatch step: `award(undefined, "ant_hatched")` (pays everyone) |
| `raid_won_1` .. `raid_won_5` | the colony beats a raid of that tier | 30 / 60 / 100 / 150 / 250 | – | raids code: `award(undefined, "raid_won_" + tier)` |
| `enemy_ant` | you defeat a wild ant that isn't your friend (raiders count) | 5 | – | `points.js` itself (`entityDie`) |
| `enemy_monster` | you defeat a monster | 4 | – | `points.js` itself |
| `colony_win` | one of YOUR colony ants defeats an enemy (raiders count; raids code pays nothing per kill) | 2 | – | `points.js` itself |
| `colony_helps` | once a minute: 1 point for every 4 ants in your colony (this is the pay for NPC workers' work; they never call `award`) | 1-3 | at most 3 a minute | `points.js` timer, needs `colonySize(player)` |

How fast this is for a child: bringing food up to 20 a minute (as long as they have food), baby
care about 10 a minute while there are babies, mopping about 5 a minute, `job_done` 10 a few times
every 10 minutes, fights 5 each, and `colony_helps` drips 1-3 a minute whatever you do, so you are
never stuck. Ordinary play comes to **about 10 points a minute**. `food_delivered` is deliberately
paid even when the store is full: otherwise a full colony with a full store has no job that pays.

An `EARN` row can name a first-time prize (`"first": "mop"`): `award` pays that prize by itself the
first time the row pays a player, so jobs code only ever makes the calls in the table above.

### First-time prizes (`FIRSTS`)

| id | First time you... | Points | Who calls `first` |
| --- | --- | --- | --- |
| `welcome` | become an ant | 10 | `points.js` via `onBecome` (morph.js) |
| `be_<species>` (10 rows, made from `species.py`) | try each kind of ant | 3 each | `points.js` via `onBecome` |
| `climb` | climb a wall | 5 | `points.js` reads `player.getProperty("ants:climb")` once a second (no change to morph.js) |
| `power` | use your ant power | 5 | one line in `abilities.js` where the cooldown starts: `if (worked) first(player, "power")` |
| `dig` | dig a block as an ant | 5 | `points.js` (`playerBreakBlock`) |
| `nest` | start a colony | 15 | nest builder / colony code |
| `feed` | give the colony food | 10 | automatic: `"first": "feed"` on `food_delivered` |
| `mop` | mop up a mess | 5 | automatic: on `mess_cleaned` |
| `baby` | feed a baby or help one hatch | 5 | automatic: on `larva_tended` |
| `win` | win a fight | 10 | automatic: on `enemy_ant` / `enemy_monster` |
| `job` | do any nest job yourself (mop, feed a baby, bring food) | 10 | jobs code: `first(player, "job")` |
| `spot_<species>` (10 rows) | get within 10 blocks of a wild ant of that kind | 8 each | `points.js` scan every 2 s; the chat line shows that species' `fact` |
| `far_50`, `far_150`, `far_300` | walk that many blocks away from your queen | 5 / 10 / 20 | `points.js` once a second, needs `nestOf(player)` |

Tuning check for a new player: `welcome` 10 + `be_x` 3 + `climb` 5 + `power` 5 + `dig` 5 =
**28 points in the first 2-4 minutes**, enough for a Food Basket or Honey Dropper (25) almost at
once and Digging Jaws (30) a moment later. `nest` 15 + `feed` 10 + `job` 10 + `mop` 5 + `baby` 5 by
about minute 8-10 = a second and third tool. A raid win (30 to 250 by tier) is worth about one
upgrade of the matching level. Everything at level 3 costs 2,700 points = roughly
4 hours of play.

---

## 3. The tools

Eight tools, three levels each: **level 1** (leaf green), **level 2 "Amber"** (orange), **level 3
"Crystal"** (pale blue, sparkles with `minecraft:glint`). Item ids are `ants:<key>_<level>`.
Names: `Ant Mop`, `Amber Ant Mop`, `Crystal Ant Mop`.

Every tool item (extend `entities.item()` with an `extra` dict of components):

```json
"minecraft:max_stack_size": 1,
"minecraft:hand_equipped": true,
"minecraft:icon": "ants_basket_1",
"minecraft:display_name": { "value": "Food Basket" },
"minecraft:cooldown": { "category": "ants_tool_basket", "duration": 3.0 },
"minecraft:tags": { "tags": ["ants:tool"] },
"minecraft:glint": true
```
(`glint` only on level 3; `cooldown` only where the tables below give one; no `minecraft:durability`
anywhere: **tools never break**.)

"Use" below means `world.afterEvents.itemUse` (right-click / long-press), exactly like the power
items in `abilities.js`: the handler returns `true` if it worked, and only then the script calls
`itemStack.getComponent("minecraft:cooldown")?.startCooldown(player)`; the game blocks using the
item again until it ends. No tool needs careful aiming: they work on "everything near you".

### Prices

| Tool | key | Goes with | Level 1 | Level 2 | Level 3 |
| --- | --- | --- | --- | --- | --- |
| Ant Mop | `mop` | cleaner job | **free** | 60 | 150 |
| Food Basket | `basket` | food gatherer job | 25 | 75 | 180 |
| Honey Dropper | `dropper` | nurse job | 25 | 75 | 180 |
| Stinger Tip | `stinger` | guard job | 30 | 90 | 220 |
| Alarm Scent | `scent` | guard job | 40 | 100 | 250 |
| Digging Jaws | `jaws` | everyone | 30 | 90 | 220 |
| Leaf Glider | `leaf` | exploring | 40 | 100 | 250 |
| Home Trail | `home` | getting home | 50 | 120 | 300 |

Rule of thumb if a price changes: level 2 = 3 x level 1, level 3 = 2.5 x level 2.

### What each one does

**1. Ant Mop** `ants:mop_1/2/3` (`ants_tool_mop`). The only mop in the add-on (NPC cleaners carry `ants:mop_N` too).
- Level 1 is free. Jobs code gives it the first time a mess appears (`setLevel(player, "mop", 1)` if `ownedLevel` is 0); the Jobs page's "Get a mop" button and the shop's `Free!` button call `claim(player, "mop")`.
- Use: a swipe, no aiming at the small mess. Jobs code owns it: `onToolUse("mop", (player, level, stats) => cleaned > 0)` removes the nearest `ants:mess` blocks within `radius` of the player, at most `max`, then `award(player, "mess_cleaned", cleaned)`.

| Level | `radius` (blocks) | `max` messes per swipe | cooldown | Text on the item |
| --- | --- | --- | --- | --- |
| 1 | 1.5 | 1 | 1.0 s | Mops up 1 mess per swipe. |
| 2 | 2.5 | 3 | 0.7 s | Mops 3 messes per swipe. |
| 3 | 4 | 6 | 0.4 s | Mops a whole room at once! |

**2. Food Basket** `ants:basket_N` (`ants_tool_basket`)
- Use: "scoop": every dropped item (`minecraft:item` entities) within `radius` jumps to your feet (teleport them to `player.location`: the Enderite pickaxe's pocket trick in `EndAddon/.../enderite_gear.js`) **[checked: that code works here]**. Good for food-find pieces, bug meat and seeds.
- Carrying it (anywhere in the inventory): food you put on the pile or give the queen is worth more to the colony. The deposit handler multiplies the item's food points by `foodBonus(player)` (round up) before `addFood`. Ant Points are paid on the plain value.

| Level | scoop `radius` | `bonus` (food counts x) | cooldown | Text |
| --- | --- | --- | --- | --- |
| 1 | 3 | 1.25 | 3 s | Scoops up food near you. A bit more food. |
| 2 | 5 | 1.5 | 2 s | Scoops from 5 blocks. Food counts extra. |
| 3 | 8 | 2.0 | 1 s | Scoops from 8 blocks. Food counts double! |

**3. Honey Dropper** `ants:dropper_N` (`ants_tool_dropper`)
- Use: looks after up to `max` babies within `radius` in one go. Per cradle, the best thing available: wiggling pupa -> hatches; else hungry larva -> fed (takes `feed_cost` food from the store; skipped if the store hasn't got it); else tended (the jobs design's "-10 s", once per 5 s per cradle). Pays `larva_tended` for each feed or hatch, like doing it by hand.
- Jobs code owns it: `onToolUse("dropper", (player, level, stats) => didAnything)`. Its design says 2 food per feed; the ask here is that it reads `stats.feed_cost` and `stats.fast` instead. If it doesn't, the levels still differ by `radius`, `max` and cooldown.

| Level | `radius` | `max` babies | `feed_cost` | Extra | cooldown | Text |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 3 | 2 | 2 | – | 8 s | Looks after 2 babies at once. |
| 2 | 4 | 4 | 1 | – | 6 s | 4 babies. Uses less food. |
| 3 | 6 | 6 | 1 | `fast`: larvae it feeds grow twice as fast (as if hand-fed) | 4 s | All the babies. They grow fast! |

**4. Stinger Tip** `ants:stinger_N` (no cooldown)
- `"minecraft:damage": 2 / 4 / 6`. Expected: your bite becomes species attack + that number (the known "damage N hits for N+1" is just the human's base attack of 1). **[needs a test]**: bulldog (attack 6) with `stinger_1` should hit for 8. If the item's number *replaces* the bite instead, drop `minecraft:damage` and add the bonus in the hook below with `target.applyDamage(bonus, { cause: entityAttack, damagingEntity: player })`.
- Hook: `world.afterEvents.entityHurt` with the filter `abilities.js` already uses for bites (attacker is a player, cause `entityAttack`), when the attacker's main hand holds a stinger.

| Level | `damage` | Extra (script) | Text |
| --- | --- | --- | --- |
| 1 | 2 | – | Your bite hurts more. |
| 2 | 4 | target gets Weakness for `weak` = 5 s | Bites harder. Enemies hit softer. |
| 3 | 6 | Weakness 8 s, and every other enemy within `zap` = 3 blocks of the target takes 3 damage (`util.enemiesNear`, centred on the target) | Bites hardest. Zaps enemies near it. |

**5. Alarm Scent** `ants:scent_N` (`ants_tool_scent`). The same item as the raids design's "Alarm Horn": one item, sold here, behaviour owned by raids code.
- Use: your guards (and at level 3 every ant of yours) within `range` drop what they're doing and run to you for `seconds`, then go back to their jobs. Raids code owns how (its rally: tag `ants_rally`, then the jobs design's `resumeJob(ant)`) and registers `onToolUse("scent", (player, level, stats) => cameCount > 0)`.
- Why pay when the Jobs page has a free "Everyone follow me!" button: the scent works from your hand in the middle of a fight, lasts a few seconds and sends the ants back to work by itself, and from level 2 it makes them fast and strong. The free button is a menu, moves the whole colony until you undo it, and gives no boost.

| Level | `range` | Who | `seconds` | Effects on them | cooldown | Text |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 16 | guards | 15 | – | 20 s | Calls your guards to you. |
| 2 | 32 | guards | 15 | Speed I | 15 s | Calls guards from far. They run fast. |
| 3 | 48 | every ant | 20 | Speed II + Strength I | 10 s | Calls EVERY ant. Fast and strong! |

**6. Digging Jaws** `ants:jaws_N` (no cooldown, no script: pure item JSON, so it's the first tool to build)
- `minecraft:digger` with the block queries copied from `EndAddon/behavior_pack/items/celestial_shovel.json` and `celestial_pickaxe.json`. Set `"minecraft:can_destroy_in_creative": true` on this one.
- Add-on diggers don't wear out and there is no durability, so nothing to script.

| Level | Soft ground speed (shovel blocks) | Stone speed (pickaxe blocks) | `minecraft:tags` | Text |
| --- | --- | --- | --- | --- |
| 1 | 6 (iron shovel) | – | `minecraft:is_shovel`, `minecraft:is_tool` | Digs dirt and sand fast. |
| 2 | 8 | 4 (stone pickaxe) | + `minecraft:is_pickaxe`, `minecraft:stone_tier` | Digs faster. Bites through stone too. |
| 3 | 12 | 8 (diamond speed) | as level 2, but `minecraft:iron_tier` instead of `stone_tier` | Super fast. Even iron ore! |

**[needs a test]** one item carrying both `is_shovel` and `is_pickaxe`: does stone drop cobblestone with `jaws_2`, iron ore drop raw iron with `jaws_3`?

**7. Leaf Glider** `ants:leaf_N` (`ants_tool_leaf`, levels 2-3 only)
- Holding it (main hand): a timer every 5 ticks gives `slow_falling` for 15 ticks while `player.isFalling` and `ants:climb` is false. Falls don't hurt ants anyway; this is for long floaty jumps off tall grass and trees.
- Use (levels 2 and 3): a puff of wind throws you up and forward: `player.applyKnockback({ x: look.x * 0.6, z: look.z * 0.6 }, up)` with `util.flatLook` (the call `abilities.js` already makes). Heights **[needs a test]** at ant scale.

| Level | Float | Puff `up` | cooldown | Text |
| --- | --- | --- | --- | --- |
| 1 | yes | – | – | Hold it to float down slowly. |
| 2 | yes | 0.9 (about 4 blocks) | 8 s | Float, and puff up into the air. |
| 3 | yes | 1.3 (about 8 blocks) | 4 s | Float, and puff up really high! |

**8. Home Trail** `ants:home_N` (`ants_tool_home`)
- Use: teleports you into your nest next to the queen (`nestOf(player)` -> `{ dimension, location }`, from the queen's `ants:nest` record), with a happy particle puff at both ends. No nest yet: action bar "You have no nest yet!" and no cooldown.
- Levels 2-3 also bring your ants whose job is "Follow me" (`ants:job` 0) that are within `bring` blocks. Working ants stay at work.

| Level | `bring` | cooldown | Text |
| --- | --- | --- | --- |
| 1 | – | 120 s | Zip home to your queen. |
| 2 | 6 | 45 s | Zip home. Ants following you come too. |
| 3 | 12 | 10 s | Zip home any time you like. |

### Small species bonuses (optional, build last)

Stored on the tool row as `"fan": {"species": "army", "stat": "range", "times": 2}`.
`statsFor(player, key, level)` returns the level's numbers with the bonus already applied, so tool
code never checks species itself. They match the species flavour in the jobs design.

| Species | Tool | Bonus |
| --- | --- | --- |
| Army Ant | Alarm Scent | `range` x 2 |
| Bullet Ant | Stinger Tip | `weak` time x 2 |
| Carpenter Ant | Ant Mop | `max` + 1 (mops one more at once, like carpenter cleaners) |

### Icons (16x16, `resource_pack/textures/ants/items/<key>_<level>.png`, texture name `ants_<key>_<level>`)

Draw each shape once and recolour it three times: level 1 leaf green + twig brown, level 2 amber
orange with one light highlight pixel, level 3 pale crystal blue with a white sparkle pixel in the
top-right corner.

| Icon | Looks like |
| --- | --- |
| `mop_N` | a diagonal twig with a fluffy moss tuft at the lower end and one blue water drop |
| `basket_N` | a little woven bowl with an arched handle and two crumbs inside |
| `dropper_N` | a small curled leaf cup with one fat golden honey drop falling from it |
| `stinger_N` | one sharp thorn pointing up-right with a tiny drop on its tip |
| `scent_N` | a round puff cloud with three shrinking dots trailing off to the right |
| `jaws_N` | two curved mandible tips facing each other like `( )`, sharp ends up |
| `leaf_N` | one big leaf held up by its stem like an umbrella |
| `home_N` | a small dirt mound (anthill) with a dark doorway and a dotted trail leading to it |
| `point` | a round golden crumb-coin with a darker ant-head shape in the middle (shop + "how to get points") |
| `shop` | a leaf sack tied at the top with a golden coin peeking out (guide button) |

---

## 4. How a level is stored: one item id per level

**Choice: three item ids per tool (`ants:mop_1`, `ants:mop_2`, `ants:mop_3`), and the level you OWN
is saved on the player (`ants:tools`), not on the item.**

| | Separate ids per level (chosen) | One id + level in an item dynamic property |
| --- | --- | --- |
| Different icon per level | yes | no (one icon per item id) |
| Different `minecraft:damage`, `minecraft:digger` speeds, cooldown length, glint per level | yes, plain JSON | no: fixed per item id |
| Different name per level | yes | only with `nameTag` (shows in italics) |
| Reading the level in script | `typeId` (also for an NPC's jaws or an item in a chest) | `getDynamicProperty`; gone if the item is recreated |
| Cost | 24 small item files + 24 icons, all generated by Python from one table | 8 files |

Rules that follow:
- A tool works at the level in its **item id**, whoever holds it. Ownership matters only in the shop (price of the next level) and for getting a lost tool back.
- Every tool item is made by one function `makeTool(key, level)`: `new ItemStack("ants:<key>_<level>", 1)`, `item.keepOnDeath = true` **[checked: stable property]** so dying never loses a tool, and `item.setLore(["§7Level 2 of 3", "§7<level text>"])` **[checked: at most 20 lines of 50 characters; the generator should refuse a level text longer than 48]**.
- Not stackable (`max_stack_size` 1). No durability.
- **Upgrade** = remove every lower-level copy of that tool from the inventory and put the new one in the slot the old one was in (hand included); if there was none, add it like `morph.giveItem` does (drops at the feet if the inventory is full).
- **Lost tool** (dropped, burned, left in a far-away chest): the shop shows **Get my tools back (Free)** whenever an owned tool isn't in the inventory at the owned level, and gives a fresh copy. A child can make spare copies this way by dropping one first; that's harmless and lets them lend Dad a mop, so no item lock and no clean-up of spares.
- No selling and no refunds (nothing to get wrong).

---

## 5. Upgrading yourself and the colony (later, after tools work)

Same shop, a second page "For the colony". Same table shape with `"kind": "self"` or `"colony"`.
Colony levels live on the queen as one more dynamic property `ants:colony_up` (JSON, e.g. `{"nest_size":1}`).

| key | Name | Kind | Levels: cost -> effect | Hook |
| --- | --- | --- | --- | --- |
| `nest_size` | Bigger Nest | colony | 100 / 250 / 500 -> colony size cap 15 -> 20 / 25 / 30 | jobs `J` cap + `colonyBonus(queen, "nest_size") * 5`. Most useful one: a full colony stops laying eggs, so this restarts the baby jobs |
| `jelly` | Royal Jelly | colony | 120 / 300 / 600 -> time between eggs 45 s -> 36 / 29 / 23 s | jobs egg timer |
| `pantry` | Bigger Pantry | colony | 80 / 200 / 400 -> food cap +25 each | `addFood` cap |
| `statue` | Guard Statue | colony | 100 / 250 / 500 -> what each level does is the raids design's call (longer raid warning, stronger defenders) | raids code reads `colonyLevel(queen, "statue")` |
| `shell` | Tough Shell | self (`ants:tools`) | 150 -> +1 armor, 400 -> +2 (total capped at 4) | `morph.js` `gifts()` adds a bonus it gets through a new hook `onArmor(fn)` (like `onBecome`); `shop.js` registers `(player) => ownedLevel(player, "shell")`. A hook, not an import: `points.js` already imports `morph.js` |

Colony upgrades are paid from the wallet of whoever taps the button and help everybody. Also later:
a rank title from `ants:points_earned` (0 Baby Ant, 100 Worker, 300 Soldier, 800 Captain, 2000 Royal
Guard) shown at the top of the shop.

---

## 6. The shop screens

All `ActionFormData` (`button(text, iconPath)`; `\n` gives a second line) **[checked]**. No
`MessageFormData`, so every screen behaves the same when closed with X.

**How you get there:** `addGuideButton({ label: (p) => "Ant Shop\n§8" + getPoints(p) + " Ant Points", icon: "textures/ants/items/shop", run: openShop })` (the hook already in `menu.js`). Optional later: a "Shop" button on the queen's menu calling the same `openShop`.

**Screen 1: Ant Shop**
- Title: `Ant Shop`
- Body: `You have §l37 Ant Points§r.` / `Tap a tool to look at it.`
- One button per tool, in table order. Icon = the level you'd get next (`textures/ants/items/basket_2`), or the one you have when it's the best.

| Situation | Button text (line 1 / line 2) |
| --- | --- |
| not owned, free | `Ant Mop` / `§2Free!` |
| not owned, enough points | `Food Basket` / `§2Buy: 25` |
| not owned, not enough | `Food Basket` / `§8Costs 25` |
| own level 1 or 2, enough points | `Food Basket ★☆☆` / `§2Make it better: 75` |
| own level 1 or 2, not enough | `Food Basket ★☆☆` / `§8Next: 75` |
| own level 3 | `Crystal Food Basket ★★★` / `§6The best!` |

- Then: `Get my tools back` / `§2Free` (only shown when something is missing), `How do I get points?` (icon `textures/ants/items/point`), `Back` (re-opens the guide).
- **[needs a look in the game]** that ★ and ☆ draw properly; if not, use `(1 of 3)`.

**Screen 2: one tool**
- Title: `Food Basket` (plus stars if owned).
- Body, enough points:
  `Carries more food home.` / blank / `§lNow:§r Scoops up food near you. A bit more food.` (left out if not owned) / `§lNext:§r Scoops from 5 blocks. Food counts extra.` / blank / `Costs §l75§r Ant Points. You have §l90§r.`
  Buttons: `Buy it!` (or `Make it better!`), `Back`.
- Body, **not enough points** (same text, then):
  `§cYou need 23 more Ant Points.§r` / `§7Tip: bring the queen 12 more food.`
  Buttons: `How do I get points?`, `Back`. There is no Buy button to press by mistake.
- Body, best level: `§6This is the best one!` Button: `Back`.
- The tip: the first first-time prize the player hasn't earned yet that has a `tip` text (`Tip: climb a wall for the first time (+5).`); when none are left, the tool row's own tip: `n = ceil(missing / EARN[tip].points)` put into its `tip_text` (`mop up {n} more messes`, `bring the queen {n} more food`).

**Buying** has no "are you sure?": the tool screen already is the confirmation (shop -> tool -> Buy it! = 3 taps) and every tool is useful. After a buy: big title `§6Food Basket!` with subtitle `It's yours!` or `Level 2!` (`onScreenDisplay.setTitle`), sound `random.levelup`, one chat line, then Screen 1 again showing the new number.

**Screen 3: How do I get points?**
- Body: one line per `EARN` row that has a `text` (`Mop up a mess  §e+5`), then `§lFirst-time prizes left:§r` with up to 6 unearned `FIRSTS` rows that have a `tip`. Button: `Back`.

**Form details:** if `show()` comes back `canceled` with `cancelationReason === "UserBusy"` (chat still open after typing a command), try again every 10 ticks, up to 10 times. Wrap `show()` in try/catch: it rejects for simulated players.

---

## 7. Script shape

### Files

| File | Written by | What's in it |
| --- | --- | --- |
| `tools/ants/shop.py` | hand: **THE one place for prices, tool numbers and point values** (like `species.py`) | `CURRENCY`, `SHARE_EARNINGS`, `TIERS`, `TOOLS`, `EARN`, `FIRSTS` |
| `behavior_pack/scripts/shop_table.js` | `make_ants.py` (do not edit) | the same tables as JS |
| `behavior_pack/items/<key>_<n>.json`, the icons, `item_texture.json` entries | `make_ants.py` | the 24 tool items |
| `behavior_pack/scripts/points.js` | hand | the wallet, `award`, `first`, toasts, sidebar, the automatic prizes, the `ants:points` command |
| `behavior_pack/scripts/shop.js` | hand | owned levels, buy / upgrade / get back, the three screens, the guide button |
| `behavior_pack/scripts/tools.js` | hand | what the tools do when used or held (basket, stinger, leaf, home) and `onToolUse` |

`main.js` gets three lines: `import "./points.js"; import "./shop.js"; import "./tools.js";`
Imports go one way: `shop_table` <- `points` <- `shop` <- `tools`. `jobs.js` / `colony.js` import
from all three; none of the three imports them (they register themselves, section 9).

### The table (in `tools/ants/shop.py`)

```python
CURRENCY = "Ant Points"
SHARE_EARNINGS = True          # True: when one player earns, everyone online gets the same

TIERS = ["", "Amber ", "Crystal "]   # put in front of the name at level 1, 2, 3

TOOLS = [
    {"key": "mop", "name": "Ant Mop", "job": "cleaner",
     "text": "Swipe to mop up messes in the nest.",
     "tip": "mess_cleaned", "tip_text": "mop up {n} more messes",
     "fan": {"species": "carpenter", "stat": "max", "add": 1},
     "levels": [
         {"price": 0,   "cooldown": 1.0, "radius": 1.5, "max": 1, "text": "Mops up 1 mess per swipe."},
         {"price": 60,  "cooldown": 0.7, "radius": 2.5, "max": 3, "text": "Mops 3 messes per swipe."},
         {"price": 150, "cooldown": 0.4, "radius": 4.0, "max": 6, "text": "Mops a whole room at once!"},
     ]},
    {"key": "basket", "name": "Food Basket", "job": "gatherer",
     "text": "Carries more food home.",
     "tip": "food_delivered", "tip_text": "bring the queen {n} more food",
     "levels": [
         {"price": 25,  "cooldown": 3, "radius": 3, "bonus": 1.25, "text": "Scoops up food near you. A bit more food."},
         {"price": 75,  "cooldown": 2, "radius": 5, "bonus": 1.5,  "text": "Scoops from 5 blocks. Food counts extra."},
         {"price": 180, "cooldown": 1, "radius": 8, "bonus": 2.0,  "text": "Scoops from 8 blocks. Food counts double!"},
     ]},
    # ... the other six, same shape ("damage" and "dig" keys become item components)
]

EARN = {
    "food_delivered":  {"points": 2,  "per_minute": 20, "first": "feed", "text": "Bring the queen food"},
    "mess_cleaned":    {"points": 5,  "first": "mop",  "text": "Mop up a mess"},
    "larva_tended":    {"points": 4,  "first": "baby", "text": "Feed a baby or help it hatch"},
    "job_done":        {"points": 10, "cooldown": 60,  "text": "Finish a nest job"},
    "ant_hatched":     {"points": 10, "text": "A new ant hatches"},
    "raid_won_1":      {"points": 30, "text": "Beat the raiders"},
    "raid_won_2":      {"points": 60},
    "raid_won_3":      {"points": 100},
    "raid_won_4":      {"points": 150},
    "raid_won_5":      {"points": 250},
    "enemy_ant":       {"points": 5,  "first": "win", "text": "Win a fight with a wild ant"},
    "enemy_monster":   {"points": 4,  "first": "win", "text": "Beat a monster"},
    "colony_win":      {"points": 2,  "text": "Your ants win a fight"},
    "colony_helps":    {"points": 1},
}

FIRSTS = {
    "welcome": {"points": 10},
    "climb":   {"points": 5,  "tip": "climb a wall"},
    "power":   {"points": 5,  "tip": "use your ant power"},
    "dig":     {"points": 5,  "tip": "dig a block"},
    "nest":    {"points": 15, "tip": "start a colony"},
    "feed":    {"points": 10, "tip": "give the queen some food"},
    "job":     {"points": 10, "tip": "do a job in your nest"},
    "mop":     {"points": 5,  "tip": "mop up a mess"},
    "baby":    {"points": 5,  "tip": "feed a baby ant"},
    "win":     {"points": 10, "tip": "win a fight"},
    "far_50":  {"points": 5}, "far_150": {"points": 10}, "far_300": {"points": 20},
    # be_<species> (3 each) and spot_<species> (8 each) are added by make_ants.py from species.py
}
```

`make_ants.py` turns each level into an item (name = `TIERS[n-1] + name`; `cooldown` ->
`minecraft:cooldown` with category `ants_tool_<key>`, `damage` -> `minecraft:damage`, `dig` ->
`minecraft:digger` + tags; everything else is just numbers for script) and writes `shop_table.js`:
`export const CURRENCY, SHARE_EARNINGS, TOOLS, TOOL_BY_KEY, EARN, FIRSTS;` where every level also
carries `id` (`"ants:mop_2"`), `level`, `name` and `icon` (`"textures/ants/items/mop_2"`).
Changing a price = edit `shop.py`, run `python tools/make_ants.py`, deploy.

### Functions

```js
// points.js
export function getPoints(player)                  // -> number (0 if never set)
export function addPoints(player, amount, reason)  // this player only; negative allowed, never below 0; toast; returns the new total
export function award(player, eventId, count = 1)  // EARN row x count, respects cooldown / per_minute, shares if SHARE_EARNINGS,
                                                   //   pays the row's "first" prize to `player` the first time.
                                                   //   player may be undefined (a colony event: pays everyone). Returns points paid per player
export function first(player, firstId)             // FIRSTS row, once per player, never shared. Returns true if it paid just now
export function hasFirst(player, firstId)          // -> boolean
export function spend(player, cost)                // -> true and takes the points, or false and takes nothing
export function showSidebar(on)                    // world switch for the scoreboard sidebar

// shop.js
export function ownedLevel(player, key)            // 0-3 from ants:tools (what you paid for)
export function carriedLevel(player, key)          // 0-3, best copy in the inventory right now
export function heldTool(player)                   // { key, level, stats, item } for the main hand, or undefined
export function statsFor(player, key, level)       // that level's numbers from the table (+ species bonus)
export function quote(player, key)                 // { key, name, level, next, cost, points, missing, maxed, tip }
export function buy(player, key)                   // level 0 -> 1
export function upgrade(player, key)               // level n -> n+1
export function buyOrUpgrade(player, key)          // what the Buy button calls
export function claim(player, key)                 // free tools only: own level 1 if not owned, and make sure a copy is in the inventory
export function getBack(player)                    // free copies of every owned tool missing from the inventory -> list of ids given
export function setLevel(player, key, level)       // cheat/test: set the owned level (0 removes) and fix the inventory
export function foodBonus(player)                  // 1 with no basket, else 1.25 / 1.5 / 2
export function colonyLevel(queen, key)            // later (section 5): 0-3 from the queen's ants:colony_up
export function openShop(player)                   // the screens (does nothing useful for simulated players)

// tools.js
export function onToolUse(key, handler)            // handler(player, level, stats, itemStack) -> true if it worked (starts the cooldown)
export function useTool(player, key)               // run a carried tool's handler without clicking (tests, cheats)
```

`buy` / `upgrade` / `buyOrUpgrade` return a plain object, never throw, and never show a form:
`{ ok: true, key, level, cost, points }` or `{ ok: false, reason, missing }` with `reason` one of
`"need_points"`, `"maxed"`, `"already_owned"`, `"not_owned"`, `"unknown_tool"`. Order inside: check
everything, then `spend`, then save `ants:tools`, then change the inventory. The forms are a thin
skin over `quote` + `buyOrUpgrade`, so tests that can't see forms still test everything that matters.

### Toasts

`addPoints` doesn't write to the action bar straight away: it adds to a per-player "pending" sum and
one flush 10 ticks later shows the total, so six messes mopped in one swipe is one message:
`§e+30 Ant Points §7Mop up a mess §8| §f67` (through `util.actionBar`) with sound `random.orb`.
First-time prizes and anything worth 10 or more also get a chat line:
`§e★ First time: climb a wall! +5 Ant Points`.
When another player earned it: `§e+5 Ant Points §7(Dad: Mop up a mess)`.

### What the three files listen to (all stable **[checked]**)

| Event / timer | Used for |
| --- | --- |
| `world.afterEvents.playerSpawn` | copy the wallet to the sidebar score; nothing is given or taken |
| `morph.onBecome(fn)` | `welcome`, `be_<species>` |
| `world.afterEvents.entityDie` | `enemy_ant` (dead `ants:ant` without tag `ants_colony`, and `!util.isFriend(killer, dead)`), `enemy_monster` (dead entity has family `monster`), `colony_win` (killer is an `ants:ant` tagged `ants_colony`: pay its `getComponent("minecraft:tameable").tamedToPlayer` **[checked]**) |
| `world.afterEvents.playerBreakBlock` | `dig` |
| `world.afterEvents.itemUse` | tools: dispatch on `ants:<key>_<n>` to the `onToolUse` handler |
| `world.afterEvents.entityHurt` | Stinger Tip extras |
| `system.runInterval` 5 ticks | Leaf Glider float |
| `system.runInterval` 20 ticks | `climb`, `far_*`; every 2nd run `spot_<species>`; every 60th run `colony_helps` |
| `addCommand("points", ...)`, `addCommand("shop", ...)` | the commands below (the `scriptEventReceive` listener already lives in `commands.js`) |

**[needs a test]** whether the dead entity's families can still be read inside `entityDie`
(`deadEntity.matches({ families: ["monster"] })`). If not: remember "is a monster" by entity id in
the `entityHurt` listener and look it up when it dies.

### Commands (cheats on; from the console add the player's name as the last word, as `commands.js` already allows)

| Command | Does |
| --- | --- |
| `/scriptevent ants:points` (or `ants:points get`) | says your points, points ever earned, owned tools |
| `/scriptevent ants:points add 50` | +50 (negative works too) |
| `/scriptevent ants:points set 200` | exactly 200 |
| `/scriptevent ants:points award mess_cleaned 3` | as if that happened (goes through limits and sharing) |
| `/scriptevent ants:points first climb` | pay a first-time prize (nothing if already paid) |
| `/scriptevent ants:points buy basket` | buy or upgrade one step, paying |
| `/scriptevent ants:points level basket 3` | set a tool's level for free (0 = take it away) |
| `/scriptevent ants:points all 3` | every tool at that level, free |
| `/scriptevent ants:points back` | Get my tools back |
| `/scriptevent ants:points use scent` | use a carried tool right now (no click, no cooldown) |
| `/scriptevent ants:points reset` | points 0, no tools, first-time prizes forgotten, tool items removed |
| `/scriptevent ants:points sidebar off` / `on` | hide / show the sidebar |
| `/scriptevent ants:shop` | open the shop without the guide |

Every `ants:points` command ends with exactly one console line a test can read:
`[ants] points <name> ok=<true|false> reason=<-|need_points|...> points=<n> earned=<n> tools=<mop:2,jaws:1|-> paid=<n>`
and tells the player the same thing in friendly words.

---

## 8. Build order (smallest useful slice first)

1. **Wallet.** `points.js` with `getPoints`, `addPoints`, `spend`, the toast, the sidebar, and the commands `get` / `add` / `set` / `sidebar`. A parent can already hand out points.
2. **One tool end to end, no forms.** `shop.py` with only Digging Jaws (pure JSON), the generator changes (items, icons, `shop_table.js`), `shop.js` with `buy` / `upgrade` / `getBack` / `setLevel`, commands `buy` / `level` / `back` / `reset`.
3. **The screens.** `openShop`, the guide button, `ants:shop`. First hand test with the kid.
4. **Earning without a colony.** `award`, `first`, then `welcome`, `be_*`, `climb`, `power`, `dig`, `enemy_*`, `win`. The loop already works: explore and fight -> points -> jaws.
5. **Tools that need no colony.** `tools.js` with `onToolUse` / `useTool`; Stinger Tip, Leaf Glider, Food Basket scoop.
6. **With the colony** (jobs slices 2-3): `food_delivered`, `nest`, `ant_hatched`, `larva_tended`, `job_done`, `job`, `colony_win`, `colony_helps`, `foodBonus`; Home Trail, `far_*`; Honey Dropper.
7. **With the mop** (jobs slice 4): the three mop items, `claim`, the free mop on the first mess, `mess_cleaned`.
8. **Extras.** `spot_*`, species bonuses; with raids: `raid_won_*` and Alarm Scent; then section 5 (Bigger Nest first).

---

## 9. Where this plugs into other code

| Needed | In | For |
| --- | --- | --- |
| `if (worked) first(player, "power")` | `abilities.js` | `power` prize |
| `nestOf(player)` -> `{ dimension, location }` or undefined; `colonySize(player)` -> number | `colony.js` | Home Trail, `far_*`, `colony_helps` (until they exist: "You have no nest yet!", no trickle) |
| `first(player, "nest")` | nest builder | prize |
| food pile (and feeding the queen): food gained x `foodBonus(player)`, then `award(player, "food_delivered", items)` | `jobs.js` (pile), `colony.js` (queen) | food prizes, Food Basket |
| `onToolUse("mop", ...)` -> `award(player, "mess_cleaned", n)` (a mess broken by hand: n = 1) | `jobs.js` | Ant Mop |
| first mess in the nest: `setLevel(player, "mop", 1)` if `ownedLevel(player, "mop")` is 0; "Get a mop" button: `claim(player, "mop")`; NPC cleaners carry `ants:mop_N` | `jobs.js` | free mop |
| feed or hatch-help by hand: `award(player, "larva_tended")`; every hatch: `award(undefined, "ant_hatched")` | `jobs.js` | baby prizes |
| `onToolUse("dropper", ...)` -> `award(player, "larva_tended", n)`, reading `stats.feed_cost` / `stats.fast` | `jobs.js` | Honey Dropper |
| `award(player, "job_done")` (last mess gone, no baby waiting, store filled); `first(player, "job")` | `jobs.js` | prizes |
| `award(undefined, "raid_won_" + tier)`; nothing per kill (`points.js` pays `colony_win` / `enemy_ant` itself, raiders must not carry the tag `ants_colony`) | raids code | raid prizes |
| `onToolUse("scent", (player, level, stats) => cameCount > 0)` with `stats` = `{ range, seconds, everyone, speed, strength }` | raids code | Alarm Scent (= its Alarm Horn) |
| what the Guard Statue levels do, via `colonyLevel(queen, "statue")` | raids code | later |
| `onArmor(fn)` hook | `morph.js` | Tough Shell (later) |

Jobs and raids code never change the points number themselves: they call `award` / `first`, and the
price of each thing lives in `shop.py`. This is the same list as section 13 of `ant_jobs.md`.

---

## 10. Testing in the test server (simulated player)

Use an existing server folder (each new copy of `bedrock_server.exe` pops a firewall prompt) and a
small test pack like `tools/test_pack_enderite` that spawns simulated players. Forms can't be shown
to them, which is why every step below is a command or a function. Each `ants:points` command
prints one `[ants] points ...` line to read.

1. Spawn `kid`; `ants:become bulldog kid`. Then `ants:points get kid` -> `points=13` (`welcome` 10 + `be_bulldog` 3).
2. `ants:points set 25 kid`, `ants:points buy jaws kid` -> `ok=false reason=need_points`, points still 25, no jaws in the inventory.
3. `ants:points add 5 kid`, `buy jaws` -> `ok=true points=0`, inventory has exactly one `ants:jaws_1`, its `keepOnDeath` is true and its lore has 2 lines.
4. `ants:points set 500 kid`, `buy jaws` -> `ants:jaws_2` in the **same slot**, no `jaws_1` left, `points=410`. Again -> `jaws_3`, `points=190`. Again -> `reason=maxed`, points unchanged.
5. `buy mop` with 0 points -> `ok=true` (free), `ants:mop_1` in the inventory.
6. Clear the inventory -> `get` still says `tools=jaws:3,mop:1`. `ants:points back` -> one `ants:jaws_3` and one `ants:mop_1`, points unchanged. `back` again -> nothing given.
7. Kill the simulated player and respawn it -> tools still there, points unchanged. **[needs a test]** that `keepOnDeath` holds with the keep-inventory game rule off.
8. `award mess_cleaned 3` -> `paid=15`, and the first time also the `mop` prize (+5): check with `get`. `award food_delivered 99` -> `paid=20` (per-minute cap) plus `feed` +10 once; again -> `paid=0`. `award job_done` twice -> `paid=10` then `paid=0`.
9. `first climb` twice -> +5 then +0. Then for real with a fresh player: tag `ants_test_forward` facing a wall (the tag `morph.js` already supports) -> `climb` pays by itself within 2 s.
10. Second simulated player `dad`: `award mess_cleaned kid` -> both +5. `first dig kid` -> only kid. A `buy` by kid doesn't change dad's points.
11. Fights: summon a wild `ants:ant` of another kind next to the bulldog and attack until it dies -> +5, plus `win` +10 the first time. A zombie -> +4. A wild ant of the player's own kind -> nothing. A colony ant (tag `ants_colony`, tamed to kid) kills a zombie -> kid +2.
12. Stinger: bulldog hits a tough mob bare-handed, then holding `ants:stinger_1`: health lost should be 6, then 8. With `stinger_2` the target has Weakness afterwards.
13. Jaws: time `breakBlock` on dirt bare-handed and with `jaws_1` (faster); stone with `jaws_2` drops cobblestone; iron ore with `jaws_3` drops raw iron.
14. Tool use: give `basket_1`, drop an item 2.5 blocks away, `useItemInSlot` -> the item is at the player's feet, `player.getItemCooldown(<category>)` is above 0, a second use during the cooldown moves nothing. Print the category string the cooldown component reports (expected `minecraft:ants_tool_basket`). Same pattern for `leaf_2` (player's y rises by more than 2) and `home_1` (with a debug nest).
15. Leaf float: drop the player 20 blocks holding `leaf_1`, and without: the fall takes clearly longer with it.
16. With jobs code (use a player who already has the one-time prizes, and expect `job_done` +10 on top whenever a step finishes the job): standing on the middle one of 3 messes placed 1 block apart, use `mop_1` -> 1 gone, +5. Use `mop_2` on 3 fresh ones -> all 3 gone, +15, the queen's `ants:dump` rose by 3. A fresh colony's first mess -> `ownedLevel(kid, "mop")` is 1 and a mop is in the inventory. `ants:points use dropper` next to 2 hungry larvae -> both `ants:larva`, food down 4 (`dropper_1`) or 2 (`dropper_2`), +8.
17. Sidebar: from the console, `scoreboard players list kid` shows `ants_points` equal to the wallet after the steps above.

By hand in the real game (can't be automated): the three screens (buy, not enough, best level, free
mop, get my tools back), the star glyphs, that toasts don't hide ability messages for long, the
icons at all three levels, and one **leave and rejoin** to see points and tools come back (simulated
players don't keep saved data across a server restart).

---

## 11. Questions for the kid

1. What should the points be called: **Ant Points**, **Crumbs** or **Honeydew Drops**?
2. Which tool do you want to buy first? Is a tool missing that you wanted (a silk rope? a shield? something else)?
3. If Dad or Mum plays too: is it OK that when one of you earns points, you both get them?
4. What should the very best tools look like: sparkly crystal blue, or gold?
5. The first mop is free. Should any other tool be free at the start?
