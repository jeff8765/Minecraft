# Ant Colony: the four ant jobs (design)

Guard, Food Gatherer, Nurse, Cleaner (with the ant mop). Written to be built from directly.
Nothing here is implemented yet. Anything not confirmed from the game's own files is tagged
**[TEST n]** and listed with its fallback in section 11.

## 0. The one idea everything hangs on

**JSON moves the ant, script decides what happens when it arrives.**

- Every place a working ant needs to go is a **block**: a guard post, the nest exit mark, a plant,
  the food pile, a hungry larva, a mess, the rubbish pile.
- Each job step is one component group holding one `minecraft:behavior.move_to_block` aimed at
  that block type. This is exactly how the vanilla bee finds flowers and its hive
  (`bee.json` 1.26.10: `target_blocks`, `search_range` up to 16, `search_height` up to 10,
  `goal_radius`, `stay_duration`, `target_selection_method`, `on_reach`, `on_stay_completed`).
- When the ant arrives, the behavior fires an entity event. Script hears it with
  `world.afterEvents.dataDrivenEntityTrigger`, changes the world (take food, feed larva, remove mess),
  and calls `ant.triggerEvent("ants:go_...")` to switch to the next step's group.
- One slow **colony tick** (every 100 ticks) runs the timers (eggs, brood, mess) and a
  watchdog that un-sticks ants. No per-tick script work. With 15 ants this is about 15 property
  reads every 5 seconds plus a handful of event callbacks.

Rejected: `transport_items` (copper golem; only works with real container blocks),
`pickup_items`/`go_and_give_items_to_owner` (allay; no event to script, needs loose item entities),
`go_home` (needs `minecraft:home`, and when the home point gets set is unclear; kept as fallback F2),
lure entities (not something vanilla does; more moving parts).

## 1. Stored numbers

### On each `ants:ant` (entity properties, in `description.properties`)
| Property | Type | Sync | Meaning |
| --- | --- | --- | --- |
| `ants:job` | int 0-4, default 0 | client_sync | 0 Follow me, 1 Guard, 2 Gatherer, 3 Nurse, 4 Cleaner. Drives the coloured band. |
| `ants:task` | int 0-4, default 0 | no | Step inside the job (tables below). Only for tests/watchdog. |
| `ants:carry` | int 0-2, default 0 | client_sync | 0 nothing, 1 food, 2 rubbish. |
| `ants:working` | bool, default false | client_sync | True while chewing/feeding/mopping; plays a head-bob animation. |

Dynamic properties on each ant: `ants:step_t` (tick the current step began), `ants:load`
(food points being carried), `ants:pin` (bool: job was chosen by the player),
`ants:prev_job` (job to go back to after "Call everyone"), `ants:queen` (queen entity id).
Every colony ant also has the tag `ants_colony`.

### On the queen (dynamic properties) = the colony record
| Name | Type | Start | Meaning |
| --- | --- | --- | --- |
| `ants:food` | number | 10 | Food points in the store. Feeding the queen by hand adds to this same number. |
| `ants:brood` | string (JSON) | `[]` | One record per cradle in use: `{"i":slot,"s":stage,"t":seconds,"w":waited}`. Stage: 0 egg, 1 hungry larva, 2 fed larva, 3 pupa, 4 pupa ready. |
| `ants:egg_t` | number | 20 | Seconds until the next egg. |
| `ants:mess` | number | 0 | Mess blocks counted in the nest on the last tick (display + tests). |
| `ants:mess_t` | number | 90 | Seconds until the next mess appears. |
| `ants:spotless_t` | number | 0 | Seconds the nest has had zero mess. |
| `ants:dump` | number | 0 | Rubbish carried to the pile. |
| `ants:auto_jobs` | bool | true | New ants pick their own job. |
| `ants:stats` | string (JSON) | `{}` | `hatched`, `food_in`, `mopped` for the guide book. |
| `ants:nest` | string (JSON) | set by nest builder | Positions listed in section 2. |

The colony only runs while the queen is loaded and a player is within 64 blocks. Away = paused.
Nothing ever drains: ants do not eat the store, brood never dies, mess never hurts.

## 2. Rooms the nest builder must add

Frame: **C** = centre floor air cell of the royal chamber. **F** = one step from C toward the wall
the stair tunnel comes in through. **R** = one step to the right when standing at C facing F.
**L** = -R, **B** = -F. I assume the chamber's *inside* is 5x5x3 (cells -2..+2). All rooms share the
chamber's floor height and are lined with packed mud; each connects through a doorway 1 wide,
2 high cut in the shared wall (the wall cell at distance 3).

| Room | Inside size | Inside cells | Contents |
| --- | --- | --- | --- |
| Nursery | 5x5x3 | 4L..8L by -2F..+2F | 6 cradles at 5L and 7L, each at -2F, 0, +2F (order: `cradles[0..5]`) |
| Food store | 3x3x3 | 4R..6R by -1F..+1F | `ants:food_pile` at C+5R |
| Rubbish room | 3x3x2 | 4B..6B by -1R..+1R | `ants:rubbish_pile` at C+5B |
| (existing) royal chamber | 5x5x3 | | `ants:guard_post` at C+2F (just inside the stair door) |
| (existing) surface | | | `ants:trail_mark` in the first walkable cell outside the entrance slot; `ants:guard_post` 2 cells further out |

Everything is within 13 blocks sideways and 7 up of everything else an ant walks between in one
step, inside the 16 / 10 search the bee uses.

`ants:nest` JSON the jobs code reads (absolute block positions): `c`, `f` (unit vector), `exit`
(trail mark), `posts` (array), `pile`, `dump`, `cradles` (array of 6), and `floor` (array of every
walkable floor air cell in rooms, corridors and stairs, leaving out the cells that hold a marker, a
pile or a cradle; about 75 cells; used
for placing and counting mess). If storing `floor` is too long for one property, give me a function
`nestFloorCells(nest)` that rebuilds it.

## 3. New content

### Blocks (all script-placed, so no worldgen tick problems)
| Id | Collision | What it is | Art (16 px) |
| --- | --- | --- | --- |
| `ants:trail_mark` | none | Scent mark at the nest exit. Not breakable in survival. | Flat decal, 1 px high: a few pale yellow dots in a curved line. |
| `ants:guard_post` | none | Where guards stand. Player can place/pick up (instant break, drops itself). | Flat ring of 6 grey pebbles with a tiny red flag on a 1x4x1 twig. |
| `ants:food_pile` | 16x4x16 | The food store. State `ants:fill` 0-3. | Mound of seeds, crumbs and a berry; 2, 4, 7, 10 px high as it fills. |
| `ants:rubbish_pile` | 16x4x16 | The rubbish heap. State `ants:fill` 0-3. | Brown-grey heap of husks and dirt bits; same heights. |
| `ants:egg_pile` | none | Brood stage 0. | Five white 2x2x3 ovals in a cluster. |
| `ants:larva_hungry` | none | Brood stage 1. | White grub 3x3x6 with segment lines, mouth end lifted, and a flipbook texture that wiggles. |
| `ants:larva` | none | Brood stage 2 (fed, growing). | Same grub, fatter (4x4x7), lying flat, pale yellow tummy. |
| `ants:pupa` | none | Brood stage 3. | Tan cocoon 4x4x7, silk criss-cross lines. |
| `ants:pupa_ready` | none | Brood stage 4. | Same cocoon with a dark crack and flipbook wiggle. |
| `ants:mess` | none | Tunnel mess. Breaks by hand in 1 s, drops nothing. | Flat scatter 1 px high: brown crumbs, a husk, a grey dust smear. 3 random texture variants. |
| `ants:food_find` (slice 6) | none | A lucky find on the surface. State `ants:kind` 0-3. | Cookie crumb / dead beetle / fallen berry / seed heap, about 6 px. |

Brood blocks are **blocks, not entities**, because `move_to_block` can aim at them, they cost
nothing per tick, they cannot wander or be hit, and a test can read them with `getBlock`. Each
stage has its own identifier (not one block with states) so a nurse's `target_blocks` can list only
the stages that need help. Passable blocks need a `minecraft:selection_box` so the player can tap
them. Brood and trail-mark blocks: `"minecraft:destructible_by_mining": false`.

### Items
| Id | What | Art |
| --- | --- | --- |
| `ants:mop_1`, `mop_2`, `mop_3` | The Ant Mop and its two upgrades. Item, prices and art are defined in `ant_points.md`; this design only says what a swipe does to mess. | (see `ant_points.md`: twig with a moss blob) |
| `ants:nectar_drop` | What nurses carry; also food worth 2. | Round golden drop with a white shine pixel. |
| `ants:rubbish` | What a cleaner carries to the pile. Not obtainable by the player. | Small brown-grey lump with a husk. |
| `ants:job_guard`, `job_gather`, `job_nurse`, `job_clean`, `job_follow` | Menu icons only (texture, no item needed). | Shield / seed / baby grub / mop / footprints. |

### How an ant shows its job
1. **Coloured band**: add four small bones to `tools/ants/model.py` as children of `thorax`:
   `band_guard` (red `d23b2f`), `band_gather` (green `4caf50`), `band_nurse` (pink `f29bc1`),
   `band_clean` (blue `3d8bd9`). Each is one cube 2 px long wrapped around the back of the thorax,
   0.5 px bigger than it on each side, painted its flat colour in every species skin. The render
   controller shows one with `part_visibility`:
   `{"band_guard": "q.property('ants:job') == 1"}` and so on. No extra textures.
2. **Carried item** in the jaws (`rightItem`): cleaner holds the mop, nurse holds a nectar drop,
   a loaded gatherer holds the food it found, a loaded cleaner holds rubbish, guards hold nothing.
   A cleaner's mop is `ants:mop_N` with N = the owner's mop level (at least 1); looks only.
   Set from script with `ant.runCommand("replaceitem entity @s slot.weapon.mainhand 0 <item>")`
   **[TEST 3]**. Add `"minecraft:equipment": {"slot_drop_chance": [{"slot": "slot.weapon.mainhand",
   "drop_chance": 0}]}` so a dead ant does not drop a mop (copper golem uses this component the same way).
3. Tests read `ants:job` / `ants:carry`, never the equipment slot.

## 4. Entity JSON for `ants:ant`

### Priorities
0 `float`; 1 `owner_hurt_by_target`, `hurt_by_target`; 2 `melee_box_attack`;
4 `follow_owner` (**only** inside `ants:job_follow`, otherwise it beats the job **[TEST 6]**);
5 `move_to_block` (job groups); 7 `random_stroll` (`xz_dist` 4, `y_dist` 2, `interval` 80);
8 `look_at_player`; 9 `random_look_around`.

### Job / task groups (exactly one active at a time)
| Group | `ants:job`/`task` | `target_blocks` | range / height | goal_radius | stay | pick | Fires |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `ants:job_follow` | 0/0 | (no move_to_block; `follow_owner` start 6, stop 2) | | | | | |
| `ants:job_guard` | 1/1 | `ants:guard_post` | 16 / 10 | 1.0 | 12 s | random | nothing needed |
| `ants:task_fo_out` | 2/1 | `ants:trail_mark` | 16 / 10 | 1.5 | - | nearest | `on_reach` -> `ants:ev_out` |
| `ants:task_fo_search` | 2/2 | plant list below | 10 / 3 | 1.5 | 3 s | random | `on_reach` -> `ants:ev_work_on`, `on_stay_completed` -> `ants:ev_forage` |
| `ants:task_fo_back` | 2/3 | `ants:trail_mark` | 16 / 6 | 1.5 | - | nearest | `on_reach` -> `ants:ev_back` |
| `ants:task_fo_store` | 2/4 | `ants:food_pile` | 16 / 10 | 1.5 | - | nearest | `on_reach` -> `ants:ev_deliver` |
| `ants:task_nurse` | 3/1 | `ants:larva_hungry`, `ants:pupa_ready` | 12 / 4 | 1.5 | 2 s | nearest | `ants:ev_work_on`, then `ants:ev_tend` |
| `ants:task_cl_seek` | 4/1 | `ants:mess` | 16 / 10 | 1.2 | 2 s | nearest | `ants:ev_work_on`, then `ants:ev_mop` |
| `ants:task_cl_dump` | 4/2 | `ants:rubbish_pile` | 16 / 10 | 1.5 | - | nearest | `on_reach` -> `ants:ev_dump` |

All use `"priority": 5, "tick_interval": 20, "speed_multiplier": 1.0`. When no target block is in
range the behavior simply does not start and `random_stroll` takes over, so an idle nurse or
cleaner potters about until work appears, with no script involved.

Example group (the others differ only in the table values):
```json
"ants:task_cl_seek": {
  "minecraft:behavior.move_to_block": {
    "priority": 5, "tick_interval": 20, "speed_multiplier": 1.0,
    "search_range": 16, "search_height": 10, "goal_radius": 1.2,
    "stay_duration": 2.0, "target_selection_method": "nearest",
    "target_blocks": ["ants:mess"],
    "on_reach": [{"event": "ants:ev_work_on", "target": "self"}],
    "on_stay_completed": [{"event": "ants:ev_mop", "target": "self"}]
  }
}
```

Gatherer plant list (all passable, so the ant can stand in the block's cell): `short_grass`,
`tall_grass`, `fern`, `large_fern`, `dandelion`, `poppy`, `blue_orchid`, `allium`, `azure_bluet`,
the four tulips, `oxeye_daisy`, `cornflower`, `lily_of_the_valley`, `wildflowers`, `pink_petals`,
`sweet_berry_bush`, `wheat`, `carrots`, `potatoes`, `beetroot`, `brown_mushroom`, `red_mushroom`,
`leaf_litter`, `bush`, `short_dry_grass`, `ants:food_find`. Gathering never changes the plant.

Extra in `ants:job_guard` only:
```json
"minecraft:follow_range": {"value": 16},
"minecraft:behavior.nearest_attackable_target": {
  "priority": 2, "must_see": true, "reselect_targets": true, "within_radius": 12,
  "entity_types": [{"max_dist": 12, "filters": {"any_of": [
    {"all_of": [{"test": "is_family", "subject": "other", "value": "ant"},
                {"test": "has_component", "subject": "other", "operator": "!=", "value": "minecraft:is_tamed"}]},
    {"test": "is_family", "subject": "other", "value": "spider"},
    {"test": "is_family", "subject": "other", "value": "silverfish"},
    {"test": "is_family", "subject": "other", "value": "endermite"}
  ]}}]
}
```
(`has_component != minecraft:is_tamed` is a filter vanilla uses.) Guards deliberately do not go
after zombies, creepers and other big monsters; they only fight bug-sized things and whatever
hurts them or their owner. Other players' tamed ants are never targets. **[TEST 7]**

### Events
- `ants:set_job_follow | guard | gather | nurse | clean`: remove all nine groups, add the job's
  first group, `set_property` `ants:job`, `ants:task`, `ants:carry` 0, `ants:working` false.
- `ants:go_fo_out | fo_search | fo_back | fo_store | cl_seek | cl_dump`: remove all nine groups,
  add that one, set `ants:task`, `ants:working` false.
- `ants:ev_work_on`: `set_property` `ants:working` true.
- `ants:ev_out`, `ev_forage`, `ev_back`, `ev_deliver`, `ev_tend`, `ev_mop`, `ev_dump`: bodies that
  only `set_property` `ants:working` false. They exist so script can hear them. **[TEST 1]**

## 5. Script (`scripts/jobs.js`)

### Event handlers (one subscription, filtered to `entityTypes: ["ants:ant"]`)
| Event heard | Script does |
| --- | --- |
| `ants:ev_out` | `go(ant, "fo_search")` |
| `ants:ev_forage` | Find the nearest listed plant within 2 blocks, look up its yield (section 7). `ants:load` = points, `ants:carry` = 1, put the matching item in the jaws, `go(ant, "fo_back")`. No plant found: still give 1 point. |
| `ants:ev_back` | `go(ant, "fo_store")` |
| `ants:ev_deliver` | `addFood(queen, load)`; clear load, carry and jaws; `go(ant, "fo_out")` |
| `ants:ev_tend` | Find the nearest `larva_hungry` or `pupa_ready` cradle within 2.5 blocks. Hungry and food >= 2: food -= 2, stage 2. Ready: hatch. Nothing there (another nurse got it first): do nothing; the behavior will pick the next one itself. |
| `ants:ev_mop` | Find the nearest `ants:mess` within 2.5 blocks. Found: set it to air, splash particles, `ants:carry` = 2, rubbish in jaws, `go(ant, "cl_dump")`. Not found: do nothing. |
| `ants:ev_dump` | `ants:dump` += 1, carry 0, mop back in jaws, `go(ant, "cl_seek")` |

`go(ant, step)` = `ant.triggerEvent("ants:go_" + step)` and stamp `ants:step_t = system.currentTick`.
`setJob(ant, job, pinned)` = trigger `ants:set_job_*`, clear load, set the job's resting jaw item
(mop / nectar drop / nothing), stamp `ants:step_t`, set `ants:pin`.

### Colony tick (`system.runInterval`, 100 ticks), per loaded queen with a player within 64 blocks
```
dt    = 5 s * TIME_SCALE                 (TIME_SCALE = 1; tests set 20 with /scriptevent ants:debug fast)
ants  = getEntities({type:"ants:ant", tags:["ants_colony"], location: queen, maxDistance: 64})
          filtered to ants:queen == queen.id
mess  = number of nest.floor cells holding ants:mess          (store in ants:mess)
tidy  = mess == 0 and spotless_t >= 60 ? 1.25 : mess <= 2 ? 1.0 : mess <= 5 ? 0.8 : 0.6
boost = ants.length < 3 ? 2 : 1          (the first babies grow fast)
g     = dt * tidy * boost
1. Eggs:  if food >= 5 and a cradle is free and ants + brood < 15: egg_t -= g;
          at <= 0: food -= 5, add brood record stage 0, egg_t = 45.
2. Brood: for each record (stage timers in section 7): t += g, move stages, auto-feed, auto-hatch;
          then make each cradle's block match its record (also repairs a broken block).
3. Mess:  mess_t -= dt; at <= 0 and mess < 10: put ants:mess on a random free nest.floor cell;
          mess_t = max(40, 120 - 5 * ants.length).
4. Looks: set ants:fill on the food pile (food / cap) and rubbish pile (dump) if the level changed.
5. Watchdog (table below).
```

### Watchdog (keeps every ant un-stuck; this is the "short teleport hop" fallback)
| Ant is in | For longer than | Script does |
| --- | --- | --- |
| `fo_out` | 30 s | teleport to `nest.exit`, `go fo_search` |
| `fo_search` | 40 s | give a small find (1 point, seeds in jaws), `go fo_back` |
| `fo_back` | 30 s | teleport to `nest.exit`, `go fo_store` |
| `fo_store` | 30 s | teleport next to `nest.pile`, run the deliver handler |
| `cl_dump` | 40 s | teleport next to `nest.dump`, run the dump handler |
| nurse / cleaner | more than 24 blocks from the queen | teleport into its room |
| guard, no target | more than 24 blocks from every post for 30 s | teleport to `posts[0]` |

If `ants:step_t` is greater than the current tick (world was reloaded), reset it to now.

**Rally rule:** every event handler and the watchdog skip any ant that has the tag `ants_rally`
(the raids design pulls ants off their jobs with it). `resumeJob(ant)` = `setJob` with the ant's
current `ants:job` and its existing pin; raids call it when they let an ant go.

### Things I call that the rest of the add-on owns
`addFood(queen, points)` (clamps to the cap, shows `+3 food (23/50)` on the owner's action bar),
`spawnWorker(queen, position)` (spawn, tame to the owner, tag, set `ants:queen`), the tap handler
that opens my job menu, and the nest builder.

## 6. The four jobs

### 6.1 Guard
**Kid words:** Guards stand at the door and march up and down the stairs. If a strange ant or a
spider comes near, they bite it. **Real ants:** some ants have soldiers with big heads whose whole
job is to block the door; ants tell friend from stranger by smell.

**Player does it:**
- Place `ants:guard_post` markers to decide where the guards stand (2 come with the nest; the
  guide's Jobs page hands out 2 more, 4 per colony).
- Fight the enemy ants that come to the nest. Raids are designed in `ant_raids.md`, not here.

**NPC states:** one state. `ants:job_guard` picks a random post within 16 / 10, walks there,
stands 12 s, picks again. That is the patrol; with the two default posts guards walk the stairs.
The target selector (priority 2) interrupts the walk; when the enemy is dead or further than 16
blocks the walk resumes by itself. No script.

**Raids:** see `ant_raids.md`. From this design raids get: the `ants:trail_mark` block at the exit
(raiders can walk to it with the same `move_to_block`), the guard posts, the rally rule and
`resumeJob` in section 5, and the rule that guards attack any untamed ant within 12 blocks.

### 6.2 Food Gatherer
**Kid words:** Gatherers run outside, find seeds and sweet nectar, and carry them home in their
jaws to the food pile. **Real ants:** a gatherer that finds food leaves a smell trail so her sisters
can follow it; ants can carry many times their own weight.

**Player does it:**
- Hold any food and tap the `ants:food_pile`: one item goes in (sneak = the whole stack), the
  action bar shows `+5 food (23/50)`, and the pile grows. Feeding the queen does the same.
  The food gained is multiplied by `foodBonus(player)` (Food Basket), then
  `award(player, "food_delivered", items)`.
- Empty jaws + tap the pile: shows how full it is. Sneak + empty jaws: take out one
  `ants:nectar_drop` (-2 food) for hand-feeding a larva.
- Slice 6: `ants:food_find` blocks appear near the nest (at most 2, one new every 180 s, within
  10 blocks of the exit). Bite one (break it) to get 3 pieces worth 2 each to carry home.
- Optional extra: `ants:aphid`, a tiny green bug on plants near the nest. Tap it for an
  `ants:nectar_drop` every 60 s. Real ants keep aphids like cows.

**NPC states:**
| Step | Group | Leaves when | Next |
| --- | --- | --- | --- |
| 1 Out | `task_fo_out` | reaches the trail mark | 2 |
| 2 Search | `task_fo_search` | has stood 3 s on a plant (or 40 s watchdog) | 3, carrying food |
| 3 Back | `task_fo_back` | reaches the trail mark | 4 |
| 4 Store | `task_fo_store` | reaches the food pile | food added, back to 1 |

A round trip is about 35-45 s. Gatherers stay within about 12 blocks of the exit, which is inside
the guards' reach.

### 6.3 Nurse
**Kid words:** Nurses look after the babies. They feed the hungry grubs and help new ants climb
out of their cocoons. **Real ants:** nurses lick the eggs clean, carry the babies to the warmest
room, and feed larvae mouth to mouth. Young ants are usually the nurses.

**The babies:** the queen lays an egg pile in a free cradle -> hungry larva -> (fed) growing larva
-> pupa -> wiggling pupa -> a new worker ant walks out.

**Player does it** (block custom component `ants:brood_care`, `onPlayerInteract`) **[TEST 5]**:
- Tap any brood with empty jaws = **tend**: sparkle particles, 10 s off its timer (once per 5 s
  per cradle).
- Tap a hungry larva while holding any food = **feed by hand**: uses one item, costs the store
  nothing, and that larva grows twice as fast. Holding nothing: uses 2 food from the store.
- Tap a wiggling pupa = **help it hatch**: the new ant appears with hearts.
- Honey Dropper (`ants:dropper_N`, from `ant_points.md`): one use does the best thing for up to
  `max` babies within `radius`: hatch a ready pupa, else feed a hungry larva (2 food each from
  the store), else tend. Registered with `onToolUse("dropper", ...)`.
- Points: each feed or hatch-help by the player = `award(player, "larva_tended")`. Plain tend
  taps pay nothing (they can be repeated every 5 s).
- Optional extra: sneak + tap to pick a baby up as an item and put it in another cradle.

**NPC states:** one state, `ants:task_nurse`. Walks to the nearest hungry larva or ready pupa,
bobs for 2 s, script feeds or hatches. With nothing to do she strolls. Nurses are not required:
after waiting, a larva feeds itself from the store and a pupa hatches alone; nurses and the player
just make it much quicker (under 4 minutes per ant instead of 6.5).

**Hatching:** `spawnWorker` at the cradle, hearts, message to the owner ("A new ant hatched! She
wants to be a Gatherer."), `hatched` + 1, `award(undefined, "ant_hatched")`, 50% chance of an `ants:mess` (the empty cocoon) on a
free cell next to the cradle, then auto job (section 8).

### 6.4 Cleaner and the ant mop
**Kid words:** Cleaners mop up the crumbs and old cocoons and carry the rubbish to the rubbish
room, so the nest sparkles. **Real ants:** ants really have rubbish rooms, and some workers do
nothing but carry rubbish. Ants also wash each other with their mouths.

**The mop:** `ants:mop_1` / `mop_2` / `mop_3` from `ant_points.md`. Level 1 is free: the first time
a mess appears in the nest the owner is given one (`setLevel(player, "mop", 1)` if `ownedLevel`
is 0, with the title "A mess! Here is your mop."), and the guide's Jobs page has "Get a mop".
Upgrades cost points.

**Player does it:**
- Use the mop (a swipe; no aiming at the small mess): jobs code registers
  `onToolUse("mop", (player, level, stats) => ...)`. It removes the nearest `ants:mess` blocks
  within `stats.radius` of the player, at most `stats.max` (1.5 / 2.5 / 4 blocks and 1 / 3 / 6
  messes by level), found by checking the `nest.floor` cells in range. For each: splash and
  squeak, `ants:dump` + 1, `mopped` + 1. Then `award(player, "mess_cleaned", n)` and the action
  bar says "Squeaky clean! 2 messes left". Returns true only if something was cleaned.
  The mess block itself has no tap action, so it never swallows the mop's use.
- If that swipe removed the last mess in the nest: `award(player, "job_done")`.
- No mop: breaking a mess by hand (1 s) also counts as one mess cleaned.
- When the rubbish pile is full (`ants:dump` >= 12), tap it: it empties and gives 3 brown mushrooms
  (2 food each). Left alone it empties itself at 16, no reward.

**What mess does:** it only changes the speed of eggs and babies.
| Mess in the nest | Speed | Guide book says |
| --- | --- | --- |
| 0 for 60 s | x1.25 | "The nest is sparkling! Babies grow faster." (queen gives off happy particles) |
| 0-2 | x1.0 | "Nice and tidy." |
| 3-5 | x0.8 | "Getting a bit messy." |
| 6-10 (cap) | x0.6 | "Very messy! The babies are growing slowly." |

**NPC states:**
| Step | Group | Leaves when | Next |
| --- | --- | --- | --- |
| 1 Seek | `task_cl_seek` (mop in jaws) | has mopped 2 s on a mess and script removed it | 2, carrying rubbish |
| 2 Dump | `task_cl_dump` | reaches the rubbish pile | mop back in jaws, 1 |

One cleaner clears a mess about every 20 s; mess appears every 45-105 s, so a single cleaner keeps
the nest sparkling. For slice 4a skip step 2 (the mop just wipes the mess away).

## 7. Numbers (all in one `J` constants object)
| What | Value |
| --- | --- |
| Colony tick | 100 ticks |
| Colony size cap (ants + brood) | 15 |
| Starting food / food cap | 10 / 50 (+25 per honeypot ant, at most +100) |
| Egg cost / time between eggs | 5 food / 45 s |
| Egg -> hungry larva | 60 s |
| Hungry larva feeds itself after | 120 s (needs 2 food; with less it just waits) |
| Feed cost (nurse or empty-jawed player) | 2 food |
| Fed larva -> pupa | 90 s (45 s if hand-fed with an item) |
| Pupa -> ready | 60 s |
| Ready pupa hatches by itself after | 60 s |
| Player "tend" tap | -10 s, once per 5 s per cradle |
| First-babies boost | x2 while the colony has fewer than 3 ants |
| Mess interval / cap | `max(40, 120 - 5 * ants)` s / 10 |
| Rubbish pile full / self-empties | 12 / 16 |
| Gatherer yield | grass, fern, leaf litter, bushes: 1 (shows wheat seeds). Flowers, petals: 2 (nectar drop). Berry bush, crops, mushrooms: 3 (shows that item). `ants:food_find`: 6. Watchdog find: 1. |
| Food value of items the player brings | seeds 1; berries, melon slice, sugar, cookie, nectar drop, mushrooms 2; carrot, potato, beetroot 3; apple, raw meat or fish 4; bread 5; cooked meat, honey bottle 6; pumpkin pie 8; cake 14; anything else with tag `minecraft:is_food`: 3 |

## 8. Giving out jobs
- **Tap a colony ant** (empty jaws or guide book) -> `ActionFormData`. Title: "Green Ant worker".
  Body: "Job: Nurse. Health 14/18." Buttons with icons: Follow me, Guard, Gather food, Nurse,
  Cleaner. The species' best job gets a star (section 9). Choosing sets `ants:pin`.
  This replaces the planned follow / guard-the-nest toggle: "Follow me" is job 0, "Guard" is job 1.
- **Guide book -> Jobs page:** body lists counts per job, food `23/50`, babies
  ("2 eggs, 1 hungry grub, 1 cocoon"), and the mess line from 6.4. Buttons:
  "Ants choose their own jobs: ON/OFF", "Deal the jobs again" (re-deals every un-pinned ant),
  "Everyone follow me!" (stores `ants:prev_job`, sets all to job 0), "Back to work!" (restores),
  "Get a mop", "Get a guard post".
- **A freshly hatched ant** (and the starter workers), with auto ON: gets the first job in the
  order Gatherer, Nurse, Guard, Cleaner whose current count is below its count in the first
  `n + 1` entries of `[F, N, G, C, F, G, F, N, G, C, F, G, F, N, G]` (n = ants already in the colony).
  That gives 2 F, 1 N, 2 G, 1 C at six ants and 5 F, 3 N, 5 G, 2 C at fifteen, and refills gaps
  when an ant is lost. Auto never changes an ant that already has a job. With auto OFF the new ant
  gets job 0 and walks to the player to be given one.

## 9. Species flavour (looked up by `ants:type`; all script-side numbers)
| Species | Best job (starred in the menu) | Perk | Build? |
| --- | --- | --- | --- |
| Ghost | Gatherer | +1 food on every trip (quick and loves sweets) | cheap |
| Bulldog | Guard | none needed: biggest bite and health already | - |
| Green | Cleaner | Acid kills germs: each mess it mops pushes the next mess back 30 s | cheap |
| Army | Guard | none here; `ant_raids.md` may give army ants a raid perk | - |
| Weaver | Nurse | Spins cocoons: while the colony has a weaver nurse, the pupa stage is 45 s instead of 60 s | cheap |
| Dinosaur | Guard | Strength I at night while on guard (refreshed each colony tick) | optional |
| Trap-jaw | Guard | none needed: knockback bite already | - |
| Bullet | Guard | none needed: tough already | - |
| Carpenter | Cleaner | Mops two at once: when it mops a mess, one more mess within 3 blocks goes too | cheap |
| Honeypot | Nurse | Living pantry: +25 food cap each; feeds a larva for 1 food instead of 2; sneak-tap one with empty jaws for a nectar drop (-2 food) | cheap |

## 10. Build plan (smallest useful slice first) and how to test each

Tests run in the throw-away GameTest world with a simulated player `p` as the owner. Add two debug
hooks: `/scriptevent ants:debug fast` (TIME_SCALE 20) and `/scriptevent ants:debug set <name> <value>`
(writes a colony number). Every check below reads a property, a dynamic property, a block type or
a position.

**Slice 0: spikes (do these before writing the real thing)** - [TEST 1] to [TEST 6] in section 11.

**Slice 1: jobs plumbing + Guard.** Properties, nine groups, events, `setJob`, tap menu, bands,
two guard posts, target filter, "Everyone follow me / Back to work".
1. `setJob(ant, 1)`: `ants:job` == 1 and `ants:task` == 1.
2. Put the ant 10 blocks from a post; within 15 s its distance to a post is < 1.5.
3. With two posts 8 apart, within 60 s the ant has been within 1.5 of both.
4. Spawn an untamed `ants:ant` of another species 6 blocks from the post: it is dead or damaged
   within 20 s; a tamed one spawned the same way is unhurt after 20 s.
5. "Everyone follow me": every ant has job 0 and `ants:prev_job` set; move `p` 12 blocks, ants end
   within 6 of `p`. "Back to work": jobs equal the saved ones.

**Slice 2: food + Gatherer.** Colony record, `ants:food_pile`, player deposit, the four steps.
1. `p` holds bread, `p.interactWithBlock(pile)`: `ants:food` rises by 5 and the stack shrinks by 1.
2. Flat grass world, gatherer set at the pile: `ants:task` goes 1 -> 2 -> 3 -> 4 -> 1 and
   `ants:food` has risen within 90 s; `ants:carry` == 1 during steps 3 and 4 and 0 after.
3. Bare stone world (no plants): food still rises by 1 within 120 s (watchdog find).
4. Set food to the cap: a delivery leaves it at the cap, and the pile's `ants:fill` == 3.

**Slice 3: babies + Nurse.** Brood blocks, queen laying, timers, player tend/feed/hatch, nurse.
1. Fast mode, food 30, no ants: `ants:brood` gains a record, `getBlock(cradles[0])` is
   `ants:egg_pile`, food dropped by 5.
2. No nurse: the cradle block goes egg -> larva_hungry -> larva -> pupa -> pupa_ready -> air and
   the colony ant count rises by 1 (self-feed and self-hatch paths).
3. Food 0 at the hungry stage: it stays `ants:larva_hungry` and nothing dies; set food 10: it moves on.
4. `p` holding an apple taps a hungry larva: block becomes `ants:larva`, apple count -1, food unchanged.
5. `p` taps `ants:pupa_ready`: a new tamed ant exists within 2 blocks and the cradle is air.
6. One nurse, normal speed, a hungry larva placed by debug: it is `ants:larva` within 20 s and food
   fell by 2.
7. Break a brood block as an operator: it is back after one colony tick.
8. 15 ants + brood: no new egg is laid.

**Slice 4: mess + mop + Cleaner.** 4a: mess, mop, tidy factor, cleaner wipes. 4b: rubbish pile leg.
1. Fast mode: `ants:mess` rises and stops at 10; every mess block is on a `nest.floor` cell.
2. Debug-place 6 messes: next tick's growth step is 0.6 of the tidy one (compare `t` on a brood record).
3. `p` holds `ants:mop_1` 1 block from a mess and uses the item: block is air, `ants:mess` falls
   after the tick, `mopped` == 1. With two messes in reach, level 1 removes one and level 2 both.
   Tapping a mess with empty jaws leaves it.
4. One cleaner, 3 messes: all gone within 90 s; (4b) `ants:dump` == 3 and `ants:carry` returned to 0.
5. Zero mess for 60 s (colony time): tidy factor 1.25.
6. Fresh colony, owner has no mop: when the first mess appears, `ownedLevel(p, "mop")` == 1.

**Slice 5: auto jobs, Jobs page, species perks.**
1. Hatch six ants with auto ON: job counts are 2 gatherers, 1 nurse, 2 guards, 1 cleaner.
2. Pin one ant as cleaner, "Deal the jobs again": that ant is still a cleaner.
3. Honeypot colony of 2: food cap reads 100.

**Slice 6 (optional): food finds, aphids, mushrooms from the rubbish pile.** Raids are built from
`ant_raids.md`.

If the mop is what the kid wants to see first, slice 4a only needs slice 1 plus the nest floor list.

## 11. Things that need a test, with fallbacks
| # | Not yet proven | Fallback if it fails |
| --- | --- | --- |
| TEST 1 | `move_to_block` works on a **walking** mob aimed at a passable custom block (the bee flies), and `on_reach` / `on_stay_completed` both reach script through `dataDrivenEntityTrigger`, including events whose body only sets a property. | F1: aim at the solid floor block under the marker with `target_offset [0,1,0]`. F2: `minecraft:home` + `go_home` for the trips back. F3: watchdog teleports only (ants pop between stations; works but looks worse). |
| TEST 2 | A 16 / 10 search with `tick_interval` 20 on 15 ants costs no visible lag. | Drop to 12 / 8 (rooms already fit) and raise `tick_interval` to 40. |
| TEST 3 | `replaceitem entity @s slot.weapon.mainhand` works on `ants:ant`, the item shows at `rightItem`, and `slot_drop_chance` 0 stops drops. | Show cargo with model bones (`carry_food`, `carry_rubbish`, `mop`) toggled by `ants:carry` / `ants:job`. |
| TEST 4 | Swapping task groups in the middle of a walk cancels the old walk cleanly, and the search starts again after a stay finishes without a new event. | Have the handler trigger the same `ants:go_*` again to restart it. |
| TEST 5 | A block's `onPlayerInteract` fires while the player holds food, and the food is not eaten. | Use `world.beforeEvents.playerInteractWithBlock` (already used in EndAddon) and cancel it. |
| TEST 6 | A tamed ant with no `follow_owner` in its active group stays at its job when the owner walks away. | Make sure `follow_owner` and `teleport_to_owner` exist only in `ants:job_follow`. |
| TEST 7 | The guard filter tells tamed colony ants from wild ones with `has_component != minecraft:is_tamed`. | Filter on a family that only wild ants have (`ant_wild`), swapped on taming. |
| TEST 8 | Small ants path up a 1-wide, 2-high stair and through 1-wide doorways. | Widen the doors to 2, or rely on the watchdog. |
| TEST 9 | A partly solid pile block (4 px collision) can be reached within `goal_radius` 1.5. | Give the piles no collision. |
| TEST 10 | What happens to a job group's `move_to_block` when another active group (a raid rally) carries the same component and is then removed. | Does not matter if raids always call `resumeJob(ant)` afterwards (section 13). |

Confirmed from the game's files: the `move_to_block` field names and the 16 / 10 ranges (bee),
`minecraft:equipment` with only `slot_drop_chance` (copper golem), the `is_tamed` filter,
`client_sync` properties, `owner_hurt_by_target` / `follow_owner` on tamed mobs (wolf).

## 12. What I assumed about the rest of the add-on (tell me if wrong)
1. The royal chamber's 5x5x3 is its inside size.
2. New workers are the colony's species and are spawned and tamed by your code (`spawnWorker`).
3. The queen cannot be hurt.
4. Tapping an ant reaches script; I only supply the menu and `setJob`.
5. A colony ant that dies is simply gone; the queen replaces it through the normal egg loop.

## 13. How this plugs into the points and raids designs

**Points (`ant_points.md`).** Jobs code never changes the points number. It calls:
| Call | Where in this design | How often a child can do it |
| --- | --- | --- |
| `award(player, "mess_cleaned", n)` | mop swipe, or a mess broken by hand | A new mess every 40-105 s, at most 10 waiting; NPC cleaners usually get there first. About 1 a minute. |
| `award(player, "larva_tended")` | player feeds a larva or helps a pupa hatch (by hand or dropper) | At most about 2-3 a minute with all six cradles busy. |
| `award(player, "food_delivered", items)` | player puts food in the pile | Limited only by what they carry. |
| `award(undefined, "ant_hatched")` | any hatch | About one every 1-4 minutes. |
| `award(player, "job_done")` | a swipe that removes the last mess; a feed or hatch-help that leaves no baby waiting; a pile deposit that fills the store to its cap | A few times per 10 minutes. |
| `first(player, "job")` | first time the player does any of the above | once |

NPC workers never call `award` (five gatherers would pay out about 7 times a minute); the points
design's own `colony_helps` trickle covers them. Tools used here: `onToolUse("mop")`,
`onToolUse("dropper")`, `foodBonus`, `ownedLevel`, `setLevel`.

**Raids (`ant_raids.md`).** Raids own everything about enemy attacks. They may add their own
`ants:rally` group and `ants:rallying` flag on top of an ant's job. Because every job group holds a
`minecraft:behavior.move_to_block`, a rally group that also uses that component replaces the job's
walk while it is active, and removing the rally group probably does not bring the job's copy back
**[TEST 10]**. So: tag the ant `ants_rally` while it is rallied (jobs code then leaves it alone),
and call `resumeJob(ant)` afterwards instead of firing a job event directly; that also resets the
carried item and step timer.
