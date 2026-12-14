# Ant Colony: raids that all ants must come to fight (design)

Nothing here is implemented. Written against the files that exist today (`tools/ants/entities.py`,
`scripts/util.js`, `abilities.js`, `commands.js`, `menu.js`) and the two sibling designs
(`ant_jobs.md`, `ant_points.md`). **Raids live only here:** the jobs design dropped its own small raid
section and points here; this design owns `ants:raid_t`, `ants:raids_on`, the `ants_raider` tag and the
`Automatic raids` switch. It uses jobs' `ants:trail_mark`, guard posts, `ants_rally` rule and `resumeJob`,
and points' `award(undefined, "raid_won_<n>")`, Alarm Scent tool and Guard Statue (both designers confirmed these names).

Marks: **[vanilla]** = read in the installed game's own entity files (1.26.x) while writing this.
**[R n]** = needs a test; the fallback is in section 10.

## 0. Decisions at a glance

| Question | Choice | Why (one line) |
| --- | --- | --- |
| Who are the raiders? | Rival ants = `ants:ant` in a new **raider** faction; vanilla spiders as they are; 2 new bosses (antlion, anteater) | Rival ants cost no art. Vanilla spiders need no files. Bosses are the only new models |
| How do ants get to the fight? | Same trick as jobs: `move_to_block` to `ants:trail_mark` (the nest door), plus `follow_owner` for ants far from the nest | One steering mechanism in the whole add-on; jobs TEST 1 proves or fixes both |
| How do defenders pick targets? | A second selector, `nearest_prioritized_attackable_target`, inside one `ants:rally` group | Different component name, so it never overwrites the colony/guard selector **[vanilla: fox, piglin brute]** |
| How do raiders get inside? | Walk to the trail mark, then target the queen through walls (`must_see: false`) **[vanilla: zombie -> villager]**; plus a script "dig in" rule that always works | Pathing down a 1-wide stair is the riskiest part, so it has a certain fallback |
| Can the queen be lost? | No. At 40% health the raid ends, she is shielded and healed, the colony loses a little food | Young child |
| Ants that fall in a raid | Come back after the raid ("resting in the nursery"); a switch makes it permanent | Named and pinned ants are friends, not ammo |
| Progress display | Action-bar line (testable). Boss bar only on the two bosses | A server test cannot see a boss bar |
| Calling the player | Compass arrow on the action bar + automatic "tunnel home" on respawn + guide button | Automatic raids only start when the player is already near home |
| New item | None. The points shop's **Alarm Scent** (`ants:scent_1/2/3`) is the hand-held alarm and raids code owns what it does; Home Trail gets a raid extra | The points designer and I agreed on one "call my ants" item |

## 1. The idea

**Kid words:** Sometimes enemies attack your nest! An alarm sounds, every ant in your colony drops
what it is doing and runs to the nest door, and you all fight side by side until the last wave is
beaten. Win and you get Ant Points, food and a trophy. Your queen is never lost.

**Real ants** (for guide-book fact lines):
- Ant colonies really go to war over land and food. Pavement ants have huge sidewalk battles.
- An ant that smells danger lets out an **alarm scent**. Every sister that smells it rushes over with open jaws.
- **Army ants** march in columns of thousands. Other ants grab their babies and run.
- **Kidnapper ants** (Amazon ants) raid other nests and carry off the cocoons; some ants only steal food.
- An **antlion** is a baby bug that digs a sand pit and waits at the bottom with giant jaws. It flicks sand at ants so they slide in.
- A **giant anteater** eats about 30,000 ants a day with a tongue as long as your arm, but only stays about a minute at each nest because the soldiers bite its nose.
- Some ants (door-keeper ants) plug the nest door with their own flat heads.

## 2. Raid types

Six raids, unlocked in order. `S` = colony worker ants alive when the raid starts (4-15; swarm
soldiers from the Army power are not counted).

**Scaling:** `k = 0.5 + S / 10` (0.9 at 4 ants, 1.3 at 8, 2.0 at 15). Raider count = `max(1, round(base * k * mercy))`,
`mercy = 0.7` after two losses in a row, else 1. **Caps:** at most 16 raider ants alive at once (the
rest wait in a queue and appear one per 10 ticks as others fall), at most 4 spiders + 4 cave spiders,
at most 3 antlions, 1 anteater. Never more than 20 raiders alive.

| Tier | key | Name | Raiders (entity) | Waves (base counts at k = 1) | They want | Can be lost? |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `scouts` | Trap-Jaw Scouts | `ants:ant` raider, species `trapjaw` (colony is trap-jaw: `bulldog`) | 3, then 4 | reach the queen and bite her | queen at 40% |
| 2 | `spiders` | Spider Attack | `minecraft:spider`, `minecraft:cave_spider` (unchanged vanilla) | 1 spider; 1 spider + 2 cave; 2 spiders + 2 cave (spiders use `min(k, 1.5)`) | hunt ants at the door | no |
| 3 | `thieves` | Ghost Ant Thieves | `ants:ant` raider, species `ghost` (colony is ghost: `green`) | 4, 5, 6 | steal food from the food pile and run | too much food stolen |
| 4 | `army` | Army Ant March | `ants:ant` raider, species `army` (colony is army: `bullet`) | 5, 7, 8, 6 + a Captain | reach the queen | queen at 40% |
| 5 | `antlion` | Antlion Trap | `ants:antlion` (new) | 1; then 2 (3 if S >= 12) | drag ants into its jaws | no |
| 6 | `anteater` | The Anteater | `ants:anteater` (new) | 1 | slurp up the food store | too much food slurped |

Veteran variant (no new content): at threat level 5+, `scouts` becomes **Bullet Ant Strike Team**:
species `bullet`, counts x 0.75, each raider has Resistance I.

Raider ants use the normal NPC numbers from `ants:sp_<k>` (half the species health and bite), so one
raider is an even match for one worker. Difficulty comes from counts only. Never pick the colony's own
species (same-species ants are "friends" in `util.isFriend` and in the wild-ant filter).

### Where they appear
- `exit` = `nest.exit` (the `ants:trail_mark`, from the `ants:nest` record in jobs section 2).
- One random compass bearing per raid ("they come from over there"). Each wave gets 3 spots on an arc
  +-25 degrees around that bearing, **12-15 blocks** from `exit` (inside the 16-block `move_to_block`
  search). The army uses one spot only and appears single file, one ant per 8 ticks: a marching column.
- Spot finder `raidSpot(dim, exit, angle, dist)`: `getBlockFromRay({x, y: exit.y + 10, z}, down, {maxDistance: 20,
  includePassableBlocks: false, includeLiquidBlocks: true})`; reject liquid, a top more than 5 blocks
  above/below `exit`, or no 2 blocks of air above. Try 8 angles and distances down to 8; last resort: 4 blocks from `exit`. Never fails.
- During the warning each spot puffs `minecraft:campfire_smoke_particle` every second so the child sees where trouble is coming from.
- Antlions appear 8-10 blocks from `exit`; the anteater 14-15 blocks.
- Wave spacing: next wave 10 s after the last raider of a wave is gone (the "lull").

### What each raid does (mechanics beyond "fight")
**Scouts / Army / Strike Team (assault).** Walk to the door, go for the queen, bite whoever is in the way. The army's
last wave has a **Captain**: name tag `Army Ant Captain`, Resistance I + Strength I (script effects). Beating it is not required separately.

**Spiders.** Script spawns them, tags them, done. Vanilla spiders only hunt players and whoever bit them
**[vanilla: `spider.json` targets `player`/golems, neutral in light, `hurt_by_target` -> `become_angry`]**, so the
defenders start every fight (rally selector, section 7). A spider is 1.4 wide and cannot enter the
tunnel; cave spiders can but only chase the player. The queen is never in danger: a safe second raid.
Automatic spider raids are only picked at night (`world.getTimeOfDay()` 13000-23000); skipped on Peaceful.

**Thieves.** Three steps, same pattern as the gatherer in jobs (one `move_to_block` group per step, script switches on arrival):

| Step | Group | Target block | On reach (script) | Stuck longer than 25 s |
| --- | --- | --- | --- | --- |
| in | `ants:thief_in` | `ants:trail_mark` | `go thief_pile` | teleport to `exit`, next step |
| pile | `ants:thief_pile` | `ants:food_pile` | take `n = min(2, food - 5)` food into the thief (`ants:carry` = 1 shows it in the jaws), `stolen += n`, `go thief_out`. Store at 5 or less: takes nothing, still leaves | teleport beside the pile, run the handler |
| out | `ants:thief_out` | `ants:trail_mark` | escaped: puff, removed; its loot is gone for good | teleport to `exit`, run the handler |

A thief that dies while carrying gives the food straight back (`addFood`, "Got it back! +2 food") and `stolen` goes down again. Thieves
have no target selector; they only bite back when bitten. Lost when `stolen >= limit`,
`limit = clamp(floor(foodAtStart * 0.3), 4, 12)`. No food store room yet: use the queen's cell as the "pile" (script checks distance < 3 instead of `on_reach`).

**Antlion.** Does not move. Every 3 s script "flicks sand" at up to 2 defenders (colony ants or ant players) 3-12 blocks
away: sand particles along the line, 1 damage credited to the antlion (so the victim's `hurt_by_target` picks it),
Slowness II for 2 s, and `applyKnockback` 1.3 toward the antlion. Anything within reach gets bitten (4 damage).
No terrain is changed (no real pit: nothing to restore next to a child's builds). Boss bar. Wave limit 180 s, then it burrows away: result `escaped`.

**Anteater.** Walks to the door (`move_to_block` -> trail mark) and lashes ants with its tongue (long reach). Every 12 s
script triggers a **claw swipe** (`knockback_roar`, section 7). While it stands within 5 blocks of `exit`, every 5 s it
**slurps**: store -1 food, `stolen += 1`, `random.drink` then `random.burp`. `limit = clamp(floor(foodAtStart * 0.3), 4, 12)`,
never below 5 in the store. It leaves by itself after 120 s at the door (real anteaters do): result `escaped`.
At 15% health it "has had enough": puff, removed, counts as beaten (it runs away rather than dies; see question 3). Boss bar.

### Rewards
| Raid | Points: `award(undefined, "raid_won_" + n)` | Food straight into the store (`addFood`) | First-win trophy block |
| --- | --- | --- | --- |
| scouts | `raid_won_1` = 30 | 8 | `ants:trophy_scouts` Trap-Jaw Trophy |
| spiders | `raid_won_1` = 30 | 8 | `ants:trophy_spiders` Spider Fang |
| thieves | `raid_won_2` = 60 | 12 | `ants:trophy_thieves` Ghost Flag |
| army | `raid_won_3` = 100 | 16 | `ants:trophy_army` Army Banner |
| antlion | `raid_won_4` = 150 | 16 | `ants:trophy_antlion` Antlion Jaws |
| anteater | `raid_won_5` = 250 | 24 | `ants:trophy_anteater` Anteater Claw |

- The five `raid_won_<n>` rows (30 / 60 / 100 / 150 / 250) are already in the points design's `EARN` table. Six raids share five rows: the two easy ones both pay row 1. `award(undefined, ...)` pays every player online, so a helping parent is paid without extra code. There is no extra first-win points prize: the trophy and the next raid are the first-win prize.
- Raids code pays nothing per kill: `points.js` already pays `enemy_ant` 5, `colony_win` 2 and `enemy_monster` 4 from `entityDie` (a raider counts because it is an `ants:ant` without the tag `ants_colony`). A full army raid is roughly 100 + 80 kill points. If raids turn out too rich, lower `colony_win`, not the raid rows; the points designer's rule of thumb is "fine while raids are 10+ minutes apart", which the 600 s minimum keeps.
- Trophies: plain cube blocks, one painted emblem each (16x16, same painter style as the icons); given as an item, once per colony. The guide's Raids page lists them with a tick.
- Unlock: the first win of tier `n` sets threat level `n + 1` (opens the next raid) and adds 1 to `ants:raid_log.won[key]`. Food goes straight into the store with a `+8 food` toast; a dropped `ants:bug_meat` item to carry home would be nicer but needs an item and a row in jobs' food-value table, so it is a later extra.
- **Guard Statue** (points shop section 5, colony upgrade `statue`, 100 / 250 / 500; raids code reads `colonyLevel(queen, "statue")`): level 1 = warning 15 s -> 25 s; level 2 = also Strength I on every rallied ant for the whole raid; level 3 = also Resistance I on them. The statue itself is one block the nest builder puts beside the trail mark (later).

## 3. The alarm: "all ants must come"

### At raid start (state `warning`, 15 s; 8 s when started on purpose)
| When | What |
| --- | --- |
| t = 0 | `raid.horn` at `exit` and straight to every player within 48 blocks (`player.playSound`). Title `§cRAID!`, subtitle `§eTrap-Jaw Scouts are coming! Get to the nest!` (`fadeIn 5, stay 60, fadeOut 10`). Queen healed to full. Roster saved (section 6). |
| t = 0 | Every loaded colony ant of this queen (jobs: `ants:queen == queen.id`, tag `ants_colony`; swarm soldiers too): `triggerEvent("ants:rally_start")`, tag `ants_rally`, jaws emptied (`ants:carry` 0). Red `minecraft:villager_angry` puffs over the trail mark every second for the whole raid: that is the alarm scent, and where to stand. |
| t = 2, 4, 6 s | `block.bell.hit` at `exit` |
| every 1 s | Action bar (below) |
| every 5 s, whole raid | **Sweep:** any colony ant without tag `ants_rally` (just hatched, just loaded) is rallied. Any rallied ant more than 24 blocks from `exit` **and** more than 16 from its owner is teleported to a free cell in a ring 2-3 blocks around the trail mark (pop sound `random.pop`). At most 15 ants: trivial. |
| t = 15 s | wave 1 appears; `mob.ravager.roar` for bosses, `mob.spider.say` for spiders, a second `raid.horn` (pitch 0.8) for ants |

### What moves the defenders (groups `ants:rally` + `ants:rally_door`, section 7)
1. Raider within 24 blocks, walls or not: attack it (rally selector, priority 1; base `melee_attack` walks there).
2. Else a trail mark within 16 / 10: walk to it and wait there (`move_to_block`, priority 5). This empties every room in the nest onto the doorstep.
3. Else (the ant was out with the player): `follow_owner` with teleport (priority 6). Followers arrive with the player.

Guards are not special in a raid: everybody goes. (This replaces the "army ants become guards during a raid" perk in jobs section 9: the alarm already does it for all.)

### Calling the player
- **Compass line** (picked over a particle trail: 10 lines of script, always visible, works underground). While a raid is on, every 20 ticks:
  `§cRaid §f· wave 2/3 · 5 left · §eQueen 80%` (thieves / anteater: `§eStolen 4/9`; bosses: `Antlion 64%`) and, when the player is more than 10 blocks from `exit`, `§e ↗ nest 23`.
  Arrow = 8 steps from `a = atan2(look.x * to.z - look.z * to.x, look.x * to.x + look.z * to.z)` (0 = ahead, positive = right), `look = util.flatLook(player)`; glyphs `↑ ↗ → ↘ ↓ ↙ ← ↖`.
- **Tunnel home** = teleport to the first free cell beside the trail mark, `dig.gravel` sound, the player's followers within 12 blocks come too. It happens:
  automatically when the owner **respawns** during their raid (`playerSpawn`, `initialSpawn` false); from the guide's Raids page button `Tunnel home!` (only shown during a raid); and with the Home Trail tool, whose cooldown is skipped while `raidActive(player)`.
- Automatic raids only start with the owner within 40 blocks, so in the normal case the arrow is all a child needs.
- Action-bar clash: points and food toasts use the same bar. Add to `util.js`: `actionBar` stamps `lastToast[player.id] = system.currentTick`; new `statusBar(player, text)` (used only for this raid line) does nothing for 40 ticks after a toast.

### Rallying by hand: the Alarm Scent
The hand-held alarm is the points shop's **Alarm Scent** tool (`ants:scent_1/2/3`, 40 / 100 / 250 points). Raids code registers
`onToolUse("scent", (player, level, stats) => soundAlarm(player, stats) > 0)`; `stats` = `{range 16/32/48, seconds 15/15/20,
everyone false/false/true, speed 0/1/2, strength 0/0/1}` and the cooldown (20 / 15 / 10 s) is on the item. One function, `soundAlarm(player, stats)`, returns how many ants came:
- **No raid running:** the player's guards (`ants:job` 1; every ant when `stats.everyone`) within `stats.range` get `ants:rally_me` for `stats.seconds` (tag `ants_rally`), plus Speed / Strength from `stats`, then `ants:rally_end` + `resumeJob`. They run to the player (`follow_owner`, teleporting if stuck) and bite raiders, spiders and other bugs near them: "To me!". Sound `raid.horn` pitch 1.6.
- **Raid running** (everyone is rallied already, whatever the level): the 5 s sweep runs right now (stragglers pop to the door) and every rallied ant gets Speed `max(1, stats.speed)` and Strength `stats.strength` for `stats.seconds`: "Charge!".
- Nothing free is needed: the alarm at the start of a raid is automatic, and the Jobs page already has the free `Everyone follow me!` button. `/scriptevent ants:raid alarm` runs `soundAlarm` with the level-3 numbers for tests.

## 4. When raids happen

| Rule | Value |
| --- | --- |
| Clock | `ants:raid_t` on the queen, seconds of **colony time**, counted down by `raidTick(queen, dt, ants)`, which the jobs colony tick calls once per pass (that tick only runs while the queen is loaded and a player is within 64 blocks). Offline or far away = paused for free. `/scriptevent ants:debug fast` speeds it up like every other timer |
| First raid | `ants:raid_t` starts at 600 s; it only counts down once the colony has 4+ ants |
| Between raids | after a win 600-900 s (random); after a loss or an `escaped` 900 s; after a cancel 180 s. Raids started on purpose obey a 300 s rest (`Your ants are resting (3 min)`) |
| Start check (timer at 0) | owner online, alive, same dimension, within 40 blocks sideways and 20 up/down of `exit` for 10 s in a row; 4+ ants; `ants:raids_on`; no other raid whose `exit` is within 64 blocks. Not met: nothing happens, check again next colony tick. No warning is shown until it really starts |
| "Far" during a raid | owner more than 80 blocks from `exit`, or offline, for 30 s: the raid is **cancelled** (raiders leave, nothing won, nothing lost, message `The raiders gave up and went home.`) |
| Which raid | random among unlocked tiers, weight 3 for the newest unlocked, 1 for the others; `spiders` only at night and not on Peaceful; after a loss, the next automatic raid is one tier lower than the lost one (minimum 1) |
| Threat level | `ants:raid_level` 1-6 = highest tier unlocked. Starts at 1 |
| On purpose | Guide -> **Raids** page (`addGuideButton`): one button per unlocked raid (`Start: Army Ant March`), locked ones shown as `???`, trophies ticked. Needs the same start check minus the timer. Pays the same rewards |
| Off switch | `ants:raids_on` (default true), button `Automatic raids: ON/OFF` on the guide's Raids page. Off = no automatic raids; raids on purpose still work. Parent command below |
| Revenge (later, optional) | `provoke(queen, speciesKey)`: next automatic raid is `scouts` with that species, due in 120 s. For "you stole from a wild nest" if wild nests ever exist |

## 5. Winning and losing

**Win** = every wave cleared without a lose condition. Fireworks sound (`firework.launch`, `firework.twinkle`), `random.levelup`,
title `§aYou saved the nest!`, subtitle `§fAll 26 raiders beaten`, rewards from the table, hearts over the queen.

**A wave that drags on:** 90 s into a wave, raider ants more than 16 blocks from `exit` are teleported to 6 blocks from it.
At 150 s the leftover raider ants "run away" (puff, removed, no kill points) and the wave counts as cleared. Spider waves the same at 120 s.
So an ant raid can never hang. Boss waves end as `escaped` instead (kill points only, no trophy, no penalty, message `It got away! Next time!`).

**Lose** (all three kinds end the same gentle way):
| Trigger | Checked by |
| --- | --- |
| Queen at or below 40% health (32 of 80) in an assault raid | `entityHurt` after-event filtered to `ants:queen`, plus the 10-tick raid step |
| `stolen >= limit` in thieves / anteater | the grab and slurp handlers |

What happens: 1) queen gets Resistance 255 + Regeneration II for 30 s and is set to 60% health at once (`random.totem` sound, `minecraft:totem_particle`);
2) every raider is removed with a puff (thieves' loot goes with them); 3) assault raids take food: `min(ceil(food * 0.25), 8)`, never leaving less than 5
(5 = one egg, so the colony can always grow again); thieves / anteater keep what they took; 4) title `§6The queen is safe!`, subtitle `§7The raiders ran off with 4 food. Try again!`;
5) no ants, brood, rooms or points are lost; 6) next raid is at least 900 s away and one tier easier; two losses in a row: `mercy` 0.7.

**The queen can never be lost.** Three layers: the 40% rule (raider bites are 1-3 damage, so there are 30 health of margin);
the shield effects; and a last net in colony code: if an `ants:queen` ever dies, respawn her at `nest.c` with all dynamic
properties copied and tell the owner `A new queen has been crowned!`. Raiders of someone else's raid cannot hurt a queen: script heals that damage straight back.
**Open decision for the builder:** `ant_jobs.md` still assumes "the queen cannot be hurt" and its designer suggests keeping that. Today's `queen.json`
already lets non-players damage her, and I recommend keeping her biteable: "protect the queen" is what makes the assault raids exciting, and the three layers
above make it safe. If you would rather she is untouchable (`damage_sensor` all off), nothing else changes except the assault lose rule: a raider that stands
within 2 blocks of the queen for 3 s takes 2 food and runs (reuse the thief `out` step), and those raids are lost on `stolen >= limit` like the thieves.

**Ants that fall during a raid** (default `ants:raid_gentle` = true): the roster taken at the alarm remembers each ant's species,
job, pin and name. `entityDie` marks roster entries dead. 10 s after the raid ends (any result) each one comes back in the nursery
(or beside the queen): `spawnWorker`, same name and job, half health, heart particles, one message `3 hurt ants are back on their feet.`
With `ants:raid_gentle` false they stay gone and the egg loop replaces them (the jobs default). Swarm soldiers never come back.

**Player dies:** normal respawn, then the automatic tunnel home. The raid goes on.

## 6. State machine and data

```
idle --timer / guide / command--> warning (15 s) --> wave 1
wave n --all gone, queue empty--> n < waves ? lull (10 s) --> wave n+1 : finish(won)
wave n --lose trigger--> finish(lost)        wave n --boss timeout--> finish(escaped)
any   --owner far or offline 30 s, script restart, /scriptevent stop--> finish(cancelled)
finish(x): remove raiders, end rally, bring back the fallen (10 s later), pay, set ants:raid_t --> idle
```

One `system.runInterval(step, 10)` drives every active raid; with none active it returns at once.

| Where | Name | Type | Meaning |
| --- | --- | --- | --- |
| queen | `ants:raid` | string (JSON), `""` = idle | `{state, type, sp, wave, waves, age, k, queue, killed, fled, stolen, limit, foodStart, bearing, spots, roster, by}`. `age` = 10-tick steps in this state (never a tick number, so a restart cannot confuse it). `roster` = `[{id, type, job, pin, name, dead}]`. `by` = `auto` / `guide` / `cmd` |
| queen | `ants:raid_t` | number, starts 600 | seconds of colony time until the next automatic raid |
| queen | `ants:raids_on` | bool, default true | automatic raids |
| queen | `ants:raid_level` | number 1-6 | highest tier unlocked |
| queen | `ants:raid_log` | string (JSON) | `{won: {scouts: 2, ...}, lost: 1, streak: -1, trophies: ["scouts"]}` (`streak` < 0 = losses in a row) |
| queen | `ants:raid_gentle` | bool, default true | fallen ants come back |
| raider | tag `ants_raider`; `ants:raid_of` | string | the queen's entity id |
| raider (thief) | `ants:r_step`, `ants:r_t`, `ants:r_loot` | numbers | step, steps waited, food carried |
| colony ant | tag `ants_rally` | | rallied right now (jobs watchdog must skip these) |
| memory only | `Map<queenId, runtime>` | | entity handles, arrival ticks for the dig-in rule, last status text |

- **Counting:** alive = `dim.getEntities({tags: ["ants_raider"], location: exit, maxDistance: 96})` filtered by `ants:raid_of`. Kills come from `entityDie` (tag check).
- **Dig-in rule** (always on; this is what guarantees pressure on the queen): a raider ant that reached the trail mark (`ants:ev_raider_door`) and is still above ground (`y >= exit.y - 1`, within 5 blocks of `exit`) 10 s later is teleported to the indoor guard post (`nest.c + 2 * nest.f`), `dig.gravel`, message `A raider dug into the nest!`. At most one per 3 s. 15 s for `scouts`. A blocked door (leaf bridge, planks) therefore slows raiders but cannot stall a raid.
- **Leftovers:** every 200 ticks, any entity tagged `ants_raider` whose `ants:raid_of` has no runtime is removed (covers crashes, unloaded chunks, `/kill` of the queen).
- **Save and quit mid-raid:** on the next colony tick the queen has `ants:raid` set but there is no runtime -> `finish(cancelled)`. Simplest thing that cannot go wrong; the child loses nothing.
- **Multiplayer:** one raid per queen, keyed by queen id. Two nests within 64 blocks never raid at the same time (start check). Raiders bite any colony ant or player near them, so a neighbour's ants may join in; only the raided queen's health counts. Everyone within 48 blocks of `exit` gets the titles and the status line; points are shared by `award`; the trophy goes to the owner and the food to the raided colony. Raider counts do not grow with helpers.
- **Script cost:** active raid = one tag query per 10 ticks, one colony-ant query per 100, a few event callbacks. Idle = nothing beyond the jobs colony tick.

### Commands (`addCommand("raid", ...)`; cheats on; console: add the player name last)
| `/scriptevent ants:raid ...` | Does |
| --- | --- |
| `start [key]` | start now (skips timer, rest time and the "4 ants" rule; default `scouts`) |
| `stop` | cancel cleanly |
| `wave` | remove this wave's raiders, go to the next wave |
| `win` / `lose` | jump to that ending (tests rewards and the gentle loss) |
| `due` | `ants:raid_t = 0`: tests the automatic path with all its checks |
| `level 4` / `on` / `off` / `gentle on|off` | set threat level / automatic raids / fallen-ants rule |
| `alarm` | `soundAlarm` only |
| `clear` | remove every raider in the world, all raid state to idle |
| `status` | the line below |

Every `ants:raid` command ends with one console line:
`[ants] raid <owner> state=<idle|warning|wave|lull> type=<key|-> wave=<n>/<m> alive=<n> queued=<n> killed=<n> fled=<n> stolen=<n>/<limit> queen=<hp>/<max> rallied=<n> fallen=<n> timer=<s> level=<n> last=<-|won|lost|escaped|cancelled>`

## 7. Entity requirements

### 7.1 `ants:ant` (all generated in `entities.py`; add the raider groups to `side_groups` so `become()` removes them)

**Raider faction, per species** (`ants:raider_<k>`, event `ants:raider_<k>` = the existing `become("raider")` pattern):
```json
"ants:raider_trapjaw": {
  "minecraft:type_family": {"family": ["ant", "ant_raider", "ant_trapjaw", "mob"]},
  "minecraft:follow_range": {"value": 32, "max": 32},
  "minecraft:behavior.nearest_attackable_target": {
    "priority": 3, "reselect_targets": true, "must_see": false, "within_radius": 16.0,
    "entity_types": [
      {"max_dist": 8, "must_see": true, "filters": {"any_of": [
        {"test": "is_family", "subject": "other", "value": "ant_colony"},
        {"test": "is_family", "subject": "other", "value": "player"}]}},
      {"max_dist": 14, "must_see": false,
       "filters": {"test": "is_family", "subject": "other", "value": "ant_queen"}}]},
  "minecraft:behavior.move_to_block": {
    "priority": 5, "tick_interval": 20, "speed_multiplier": 1.0, "search_range": 16, "search_height": 10,
    "goal_radius": 2.0, "target_selection_method": "nearest", "target_blocks": ["ants:trail_mark"],
    "on_reach": [{"event": "ants:ev_raider_door", "target": "self"}]},
  "minecraft:persistent": {}
}
```
- No `ant_wild` family and no `minecraft:despawn`. The plain selector picks the nearest match: a defender in sight within 8, else the queen within 14 (she is about 11 from the trail mark in today's nest; raise 14 if the nest gets deeper), else it keeps marching.
- `ants:ev_raider_door` has an empty body; script listens (`dataDrivenEntityTrigger`, `entityTypes: ["ants:ant"]`).
- Spawning: `spawnEntity("ants:ant", spot)`, `triggerEvent("ants:raider_<k>")`, tag, `ants:raid_of`; 2 ticks later check `getProperty("ants:type")` and re-fire if the random wild spawn event won the race.

**Thief steps** (shared by all species): `ants:thief_in`, `ants:thief_pile`, `ants:thief_out`. Each holds
`"minecraft:type_family": {"family": ["ant", "ant_raider", "mob"]}`, `"minecraft:persistent": {}` and one `move_to_block`
(16 / 10, `goal_radius` 1.5, `speed_multiplier` 1.2) to `ants:trail_mark` / `ants:food_pile` / `ants:trail_mark` with `on_reach`
`ants:ev_thief_door` / `ants:ev_thief_grab` / `ants:ev_thief_gone`. Each event `ants:go_thief_in|pile|out` removes every `ants:raider_*` group and the
other two thief groups, then adds its own. A thief is spawned with `ants:raider_<k>` first (that sets its species looks and stats), then `ants:go_thief_in`.

**Rally** (three small groups for all species: who to bite, and two ways of getting there):
```json
"ants:rally": {
  "minecraft:follow_range": {"value": 32, "max": 32},
  "minecraft:behavior.nearest_prioritized_attackable_target": {
    "priority": 1, "reselect_targets": true, "must_see": false, "within_radius": 24, "persist_time": 2,
    "entity_types": [
      {"priority": 0, "max_dist": 24, "must_see": false,
       "filters": {"test": "is_family", "subject": "other", "value": "ant_raider"}},
      {"priority": 1, "max_dist": 16, "must_see": false, "filters": {"all_of": [
        {"test": "is_family", "subject": "other", "value": "monster"},
        {"test": "is_family", "subject": "other", "value": "arthropod"}]}}]}
},
"ants:rally_door": {
  "minecraft:behavior.move_to_block": {
    "priority": 5, "tick_interval": 20, "speed_multiplier": 1.3, "search_range": 16, "search_height": 10,
    "goal_radius": 3.0, "stay_duration": 4.0, "target_selection_method": "nearest",
    "target_blocks": ["ants:trail_mark"]},
  "minecraft:behavior.follow_owner": {
    "priority": 6, "speed_multiplier": 1.3, "start_distance": 12, "stop_distance": 4, "can_teleport": true}
},
"ants:rally_me": {
  "minecraft:behavior.follow_owner": {
    "priority": 4, "speed_multiplier": 1.4, "start_distance": 6, "stop_distance": 3, "can_teleport": true}
}
```
```json
"ants:rally_start": {"sequence": [
  {"remove": {"component_groups": ["ants:job_follow", "ants:job_guard", "ants:task_fo_out", "ants:task_fo_search",
     "ants:task_fo_back", "ants:task_fo_store", "ants:task_nurse", "ants:task_cl_seek", "ants:task_cl_dump",
     "ants:follow", "ants:rally_me"]}},
  {"add": {"component_groups": ["ants:rally", "ants:rally_door"]}},
  {"set_property": {"ants:working": false, "ants:carry": 0}}]},
"ants:rally_me": {"sequence": [
  {"remove": {"component_groups": ["...the same nine job groups...", "ants:follow", "ants:rally_door"]}},
  {"add": {"component_groups": ["ants:rally", "ants:rally_me"]}},
  {"set_property": {"ants:working": false, "ants:carry": 0}}]},
"ants:rally_end": {"remove": {"component_groups": ["ants:rally", "ants:rally_door", "ants:rally_me"]}}
```
- A raid uses `ants:rally_start` (hold the door). The alarm scent **outside** a raid uses `ants:rally_me` (come to the player).
- `monster` + `arthropod` = spider, cave spider (family `cavespider`, not `spider`), silverfish, endermite **[vanilla]**. Zombies and creepers are left alone on purpose.
- `ants:job` is never touched by a rally, so the band colour stays and no job needs saving. After `ants:rally_end` script calls one new jobs export, `resumeJob(ant)` = fire `ants:set_job_<name>` for the ant's current `ants:job`, restore the jaw item, stamp `ants:step_t`, leave `ants:pin` alone. Swarm soldiers (tag `ants_swarm`) get `ants:follow` again instead.
- Jobs watchdog and the colony tick's job logic skip ants tagged `ants_rally`.

**Two small script fixes:** `util.isFriend`: `if (entity.hasTag("ants_raider")) return false;` before the species check.
The Honeypot hook (`onHoney`): during a raid also heal the queen 10.

### 7.2 `ants:queen`
No JSON change needed: 80 health, cannot move, players cannot hurt her. Script does the 40% rule, the shield (effects) and the heal.
Optional hardening **[R 9]**: `damage_sensor` triggers in this order: raiders allowed
(`on_damage` filter `is_family other ant_raider`), then `{"cause": "all", "deals_damage": false}`.

### 7.3 Vanilla spiders
No files. Script: spawn, `addTag("ants_raider")`, `ants:raid_of`. They are family `monster`, so `points.js` pays `enemy_monster` for them.

### 7.4 `ants:antlion` (new)
| | |
| --- | --- |
| Families | `antlion`, `ant_raider`, `monster`, `mob` (spawn category `creature`, so Peaceful does not delete it; not spawnable, summonable) |
| Box / scale | collision 1.0 x 0.5, scale 1 (about 3 ants long) |
| Health | groups `ants:size_1` 60, `ants:size_2` 90, `ants:size_3` 130; script fires `ants:size_n` (1: S < 7, 2: S < 12, 3: else) |
| Stats | `movement` 0, `knockback_resistance` 1, `pushable` off, `attack` 4, `persistent`, `damage_sensor` no fall |
| AI | `nearest_attackable_target` (colony ants + players, `max_dist` 4, must see), `look_at_target`, `delayed_attack` `{"priority": 2, "reach_multiplier": 2.0, "attack_duration": 0.8, "hit_delay_pct": 0.5, "track_target": false, "require_complete_path": false}` **[vanilla: ravager]** **[R 7]** |
| Boss bar | `"minecraft:boss": {"hud_range": 40, "should_darken_sky": false, "name": "Antlion"}` **[vanilla: wither, ender dragon]** **[R 6]** |
| Script | sand flick + pull every 60 ticks (section 2) |
| Drops | nothing (rewards come from the raid) |

**Model (16 px = 1 block), nearly free from `model.build()`** with shape `head (6,3,4)`, `thorax (8,4,4)`, `abdomen (12,5,11)`,
`mandible 9`, `mandible_angle -20`, `femur 2`, `antenna 0`, `stinger 0`. Needs two small generator changes: a per-shape `hip_y` (3 here,
6 for ants) and "no antennae when 0". Add by hand: each jaw gets a second box (1x1x4, turned 35 degrees inward) to make a sickle, and a flat
`sand_skirt` box 16x1x16 under the body painted as sand ripples (the "pit"). Colours: body `c9b27a`, spots `7a6845`, jaws `3a2616`.
Animations: reuse `ants_idle`; jaws snap with the existing `bite_mob`.

### 7.5 `ants:anteater` (new; the one real art job)
| | |
| --- | --- |
| Families | `anteater`, `ant_raider`, `monster`, `mob` (category `creature`) |
| Box / scale | collision 1.2 x 1.1, scale 1 (a normal animal: a giant to an ant) |
| Health | `ants:size_1` 160, `ants:size_2` 240, `ants:size_3` 320 |
| Stats | `movement` 0.2, `knockback_resistance` 1, `attack` 5, `follow_range` 32, `persistent`, no fall damage, `navigation.walk`, `jump.static` |
| AI | `nearest_attackable_target` priority 2 (colony ants + players, `max_dist` 6, `must_see` true); `delayed_attack` priority 3 `{"reach_multiplier": 2.2, "attack_duration": 0.8, "hit_delay_pct": 0.5, "track_target": true, "require_complete_path": false}`; `move_to_block` priority 5 -> `ants:trail_mark` (16 / 10, `goal_radius` 3, `stay_duration` 6); `random_stroll` 7 |
| Swipe | group `ants:swipe`: `"minecraft:behavior.knockback_roar": {"priority": 1, "duration": 1, "attack_time": 0.5, "knockback_damage": 3, "knockback_horizontal_strength": 2, "knockback_vertical_strength": 1.5, "knockback_range": 4, "knockback_filters": {"test": "is_family", "subject": "other", "operator": "!=", "value": "ant_raider"}, "damage_filters": {"test": "is_family", "subject": "other", "operator": "!=", "value": "ant_raider"}, "on_roar_end": {"event": "ants:swipe_done"}, "cooldown_time": 0.1}` **[vanilla: ravager]** **[R 8]**. Events `ants:swipe` (add) / `ants:swipe_done` (remove). Script fires `ants:swipe` every 12 s |
| Boss bar | as the antlion, name `Anteater` |
| Script | slurp timer, 120 s leave timer, "had enough" at 15% health |

**Model boxes** (new function, about 16 boxes, own 64x64 skin):
`body` 10 w x 9 h x 18 l, belly 8 px off the ground · `neck` 6x6x4 · `head` 5x5x5 · `snout1` 3x3x6 · `snout2` 2x2x5 tipped 10 degrees down ·
`tongue` 1x1x10 pink, hidden in the snout, slides out while `q.is_delayed_attacking` · `ear_r/l` 1x2x1 · four legs 3x8x3 ·
three claws 1x1x2 on each front foot · `tail` 4 w x 10 h x 14 l, drooping 15 degrees (the big bushy fan).
Skin: coarse grey-brown fur `6e665c`; a black stripe `1d1b19` with a thin white edge `e6e0d2` from throat to shoulder; pale front legs `cfc8b8` with a black wrist band; dark tail `3b362f`.
Animations: 4-leg walk, tongue flick, rear-up for the swipe (`q.is_roaring`), snout bob when idle. Sounds: `mob.ravager.roar` pitch 1.4 on arrival, `random.drink` / `random.burp` for slurps.

### 7.6 Mechanism summary (who is moved by what)
| Actor | Gets there by | Picks targets by | Status |
| --- | --- | --- | --- |
| Colony ant, rallied | `move_to_block` -> trail mark; `follow_owner` (teleports); base `melee_attack`; 5 s sweep teleport | rally `nearest_prioritized_attackable_target`; base `hurt_by_target`, `owner_hurt_*` | components **[vanilla: bee, wolf, fox]**; walking mob + custom passable block = jobs TEST 1; through-wall acquire at 24 = **[R 3]** |
| Raider ant | `move_to_block` -> trail mark, then `melee_attack` toward its target; dig-in teleport | raider `nearest_attackable_target` (defender in sight within 8, queen through walls within 14) | per-type `must_see: false` **[vanilla: zombie]**; stair pathing **[R 2]** |
| Thief | three `move_to_block` steps; watchdog teleports | none (bites back only) | same as jobs gatherer |
| Spider / cave spider | its own AI | its own AI (players; whoever bit it) | **[vanilla]**, nothing to build |
| Antlion | does not move | selector within 4; script flick pulls victims in | **[R 7]** |
| Anteater | `move_to_block` -> trail mark; `delayed_attack` | selector within 6 | **[vanilla: ravager]**, **[R 8]** |
| Queen | does not move | none | built |
| Player | compass arrow, tunnel home | | script only |

## 8. How each kind of ant shines (existing powers; "code" = the only extras worth adding)
| Species | In a raid | Code |
| --- | --- | --- |
| Ghost | Ghost Fade: raiders only notice defenders they can see, so an invisible ghost walks through the column and bites the Captain from behind | none |
| Bulldog | Leap from the doorway onto a spider or boss, then two Strength bites | none |
| Green | Acid Spray is a cone: the army comes single file, so one spray down the column hits many | none |
| Army | Call the Swarm: 5 extra soldiers; the sweep rallies them like everyone else | optional: `player.startItemCooldown("ants_army", 0)` at the alarm, so the first move of every raid is "call the swarm" |
| Weaver | Sneak-use glues a boss or the Captain in place for 8 s; a leaf bridge across the tunnel makes a door (raiders must dig in, 10 s each) | none |
| Dinosaur | Ancient Roar in the royal chamber throws every raider off the queen and leaves them weak | none |
| Trap-jaw | Jaw Snap launches a thief away from the pile, or a raider out of the tunnel | a thief hit by a **player** drops its loot at once (food back, thief still leaves) - true for every species, the snap just does it from range |
| Bullet | Bullet Sting (16) drops any raider ant in one hit and takes a big bite out of a boss | none |
| Carpenter | Fastest digger: plug the tunnel with planks before the wave, chew back out in a second (door-keeper ants are carpenter ant cousins) | none |
| Honeypot | Honey Share by the queen: the medic | queen +10 health through the `onHoney` hook |

## 9. Build plan and how to test each stage

Tests use the throw-away GameTest world, a simulated player `kid` (owner; put it in creative inside a glass box unless the test needs it bitten),
a nest built by the nest builder, and workers from `spawnWorker`. Every check reads the `status` line, a tag count
(`testfor @e[tag=ants_raider]`, `@e[family=ant_raider]`), a position, or a dynamic property.

**Stage 1: one raid end to end by command (smallest useful slice).** Raider groups + events, `raids.js` with `start` / `stop` / `status` / `clear`,
one wave of `scouts`, the raider selector, win when all are gone, leftovers sweep. No alarm, no rewards.
1. `ants:raid start scouts kid`: after 16 s `state=wave alive=3`; every raider is 12-15 blocks from `nest.exit`, on solid ground, has family `ant_raider`, `ants:type` 7 (2 if the colony is trap-jaw).
2. Within 30 s at least one raider is within 3 blocks of the trail mark **[R 1]**; within 60 s the queen's health has dropped or a raider is within 3 blocks of her **[R 2]**.
3. Spawn two workers at the door: within 20 s a raider or a worker has lost health (they fight each other).
4. `kill @e[tag=ants_raider]`: next step `state=idle last=won killed=3`.
5. `start`, then `stop`: no entity with tag `ants_raider` is left, `last=cancelled`.
6. Summon an `ants:ant`, tag it `ants_raider` by hand: gone within 10 s (leftovers).

**Stage 2: the alarm.** `ants:rally` group, `rally_start` / `rally_end`, sweep, `resumeJob`, `soundAlarm`, title and sounds, status bar, compass.
1. Six workers with jobs (2 gatherers out, 1 nurse, 2 guards, 1 cleaner). `ants:raid start scouts kid`: during the warning `rallied=6`; within 20 s all six are within 5 blocks of the trail mark; their `ants:job` values are unchanged.
2. One worker 40 blocks away with `kid` 60 blocks away from it: after one sweep it is within 4 of the trail mark (teleport).
3. No raid, `kid` 12 blocks from the door, `alarm`: workers within 48 blocks end within 6 of `kid` (`ants:rally_me`), not at the door. With `ants:points use scent` at level 1 only the guards come.
4. 20 s later (and after a real raid ends): `rallied=0`, no ant has tag `ants_rally`, each ant is back in its job's first group (`ants:task` as after `setJob`), and the gatherer delivers food again within 90 s.
5. Rallied worker, raider summoned 20 blocks away behind a wall: one of them is hurt within 30 s **[R 3]**.
6. Print the status-bar text into the status line for one tick with `kid` facing north and the nest to the east: it contains `→`.

**Stage 3: waves, losing gently, fallen ants, rewards.** Lull, queue and caps, dig-in rule, 40% rule, shield, food loss, roster, `award`, food prize, trophy item, `ants:raid_t`.
1. `start scouts`, `wave`: `wave=2/2` after 10 s. `wave` again: `last=won`; points +30 (`ants:points get`), food +8, one `ants:trophy_scouts` in `kid`'s inventory, `ants:raid_level` 2, `ants:raid_log` has `won.scouts` 1. Win again: +30 and +8 food, no second trophy.
2. Block the tunnel with dirt, `start`: within 30 s a raider is within 4 of the queen (dig-in), and the status shows it happened at most once per 3 s.
3. `start`, `damage @e[type=ants:queen] 50`: next step `last=lost`, zero raiders, queen health 48+, food fell by `min(ceil(25%), 8)` and is not below 5, `timer` >= 900.
4. `start`, `/kill` two workers, `win`: after 12 s the colony has the same number of ants, with the same names and `ants:job`; with `gentle off` it has two fewer.
5. `start army` with 15 workers: `alive` never above 16 while `queued` drains to 0.
6. `start`, stop the server, start it again: first colony tick gives `state=idle last=cancelled`, no raiders, no `ants_rally` tags.

**Stage 4: automatic raids and the guide page.** Timer hookup in the colony tick, start check, raid picker, mercy rule, Raids page, `on` / `off`, tunnel home.
1. `due` with `kid` 60 blocks away: stays `idle`. Move `kid` to the door: `warning` within 15 s.
2. `off`, `due`: stays idle. Colony of 3 ants, `on`, `due`: stays idle.
3. `lose` twice: the next `due` picks tier 1 and (compare `alive` to a normal run) about 0.7 of the count.
4. Kill `kid` during a wave: after respawn `kid` is within 4 blocks of the trail mark.
5. `kid` walks 100 blocks away for 35 s: `last=cancelled`.
6. By hand in the real game: the Raids page, `Start`, `Tunnel home!`, the resting message.

**Stage 5: thieves, the army column, spiders.**
1. `start thieves` with food 30: `stolen` rises in steps of 2; a thief carrying loot has `ants:carry` 1; kill it: food goes back up by 2.
2. Let them run: `last=lost` when `stolen>=9`, food is never below 5. With food 5 at the start: `stolen` stays 0 and the raid ends `won`.
3. `start army`: the first 5 raiders appear at one spot, 8 ticks apart. The last wave has one entity named `Army Ant Captain` with Resistance.
4. `start spiders` at night: 1 `minecraft:spider` tagged `ants_raider`; rallied workers hurt it within 30 s; queen health never changes. Leave it: wave ends at 120 s. On Peaceful: the picker never chooses `spiders` and `start spiders` answers "not on Peaceful".

**Stage 6: bosses, then polish.** Antlion (generator tweak), anteater (new model), boss bars, trophy blocks, multiplayer.
1. `start antlion`: one `ants:antlion` 8-10 blocks from the door, health 60/90/130 for S = 4/8/14; a worker 8 blocks away gets closer to it and loses 1 health every 3 s or so; the antlion never moves.
2. `start anteater`: it is within 5 of the trail mark within 40 s; `stolen` then rises by 1 every 5 s; workers get thrown (a worker's position jumps more than 2 blocks) about every 12 s; at 15% health it is removed and `last=won`; left alone, `last=escaped` after 120 s at the door.
3. Two simulated players with nests 40 blocks apart: `due` on both: only one raid runs at a time; a raider bite on the other queen is healed back by the next step.
4. By hand: both boss bars, the anteater's tongue and swipe, sounds, the trophy blocks.

## 10. Things that need a test, with fallbacks
| # | Not yet proven | Fallback |
| --- | --- | --- |
| R 1 | A raider reaches the trail mark with `move_to_block` (same question as jobs TEST 1) | Spawn the ring at 6-8 blocks and start the dig-in clock from the spawn tick instead of from `ev_raider_door` |
| R 2 | A raider targeting the queen through walls walks down the 1-wide stair to her | The dig-in rule already covers it; if pathing is hopeless, shorten it to 5 s |
| R 3 | `nearest_prioritized_attackable_target` works beside the plain selector on one mob, with per-type `must_see: false`, at 24 blocks | Add the `ant_raider` entry (`max_dist` 24, `must_see` false) to the plain selectors in `ants:colony_<k>` and `ants:job_guard` instead; it costs nothing outside raids because raiders only exist in raids |
| R 4 | Removing `ants:rally` leaves the ant's other selector and `follow_range` working | After `rally_end`, also fire `ants:colony_<k>` before `resumeJob` |
| R 5 | On Peaceful: do "creature" raider ants still hurt players? | Either answer is fine; if they do nothing, say `Raids need Easy or harder` in the guide |
| R 6 | `minecraft:boss` on a custom entity shows a bar (needs eyes; a server cannot see it) | The status line already shows `Antlion 64%` |
| R 7 | `delayed_attack` hits from a mob with `movement` 0 | Script bite: every 30 ticks, 4 damage to the nearest defender within 2.5 |
| R 8 | `knockback_roar` starts when its group is added to a custom mob | Script ring knockback, same code shape as the Dinosaur roar in `abilities.js` |
| R 9 | `damage_sensor` trigger order (first match wins) for the optional queen hardening | Skip it; script already heals stray damage |
| R 10 | Tags and dynamic properties of the dead entity can still be read inside `entityDie` (points design asks the same) | Keep `id -> raid` in the runtime map from spawn time |
| R 11 | Sound and particle ids used here all exist (`raid.horn` is already used in `abilities.js`; an unknown id is silent, not an error) | Swap for any id that plays; listen once in the game |
| R 12 | Optional later: a hidden helper entity with `minecraft:boss`, its health set by script, as a wave progress bar | Not needed; the status line is the display |

## 11. What this needs from other code
| Needed | From |
| --- | --- |
| `nest.exit`, `nest.c`, `nest.f`, `nest.pile` (the `ants:nest` record), `ants:trail_mark` and `ants:food_pile` blocks | nest builder / jobs slice 1-2. Until the food store exists, thieves use the queen's cell |
| `colonyAnts(queen)`, `ownerOf(queen)`, `queenOf(player)`, `spawnWorker(queen, pos)`, `addFood(queen, n)` (negative allowed), `getFood(queen)` | colony.js |
| `resumeJob(ant)` (already in the jobs design, section 5); its handlers and watchdog skip tag `ants_rally` (already there); the colony tick calls `raidTick(queen, dt, ants)` once per pass; guard filter: add family `cavespider` | jobs.js |
| `raid_won_1..5` rows, `award`, `onToolUse("scent", ...)`, `colonyLevel(queen, "statue")` (all already in the points design); Home Trail skips its cooldown while `raidActive(player)` (export of `raids.js`) | shop.py / points.js / tools.js |
| `statusBar` + toast stamp; `isFriend` raider check | util.js |
| Raider, thief and rally groups; antlion and anteater files; six trophy blocks; `hip_y` and "no antennae" in `model.py` | entities.py / make_ants.py |
| Respawn the queen if she ever dies | colony.js |

## 12. Questions for the kid
1. Which enemies do you want most? (trap-jaw scouts, spiders, ghost ant thieves, the army ant march, the antlion, the anteater.) Is one missing: a bird, a beetle, a wasp?
2. When one of your ants gets knocked out in a raid, should she come back afterwards (resting in the nursery), or is she gone and the queen has to lay a new egg?
3. When you beat the anteater, does it run away or does it die?
4. What should the alarm sound like: a horn, a bell, or drums?
5. Should raids come by themselves as a surprise, or only when you ask for one in the Ant Guide? (Either way a grown-up can switch surprises off.)
6. What should the trophies look like, and where do they go: on a shelf in the queen's room?
