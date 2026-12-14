// Ant jobs: guards, food gatherers, nurses and cleaners (design/ant_jobs.md).
//
// The one idea: the ant's own JSON walks it to a BLOCK (a guard post, the trail mark at the door,
// a plant, the food pile, a hungry larva, a mess, the rubbish pile) and fires an event when it
// gets there. This file hears the event, changes the world (adds food, feeds the larva, wipes the
// mess) and tells the ant its next step. One slow "colony tick" every 5 seconds runs the eggs,
// babies and mess timers and un-sticks any ant that got lost. Nothing here runs every tick.
//
// Saved on each worker ant:  ants:jobn (0-4), ants:step (text), ants:step_t (tick the step began),
//   ants:load (food being carried), ants:pin (the player chose this job), ants:prev_job, ants:queen
// Saved on the queen:  ants:brood (JSON list of babies), ants:egg_t, ants:mess, ants:mess_t,
//   ants:spotless_t, ants:dump, ants:auto_jobs, ants:stats (JSON), ants:posts_given, ants:find_t,
//   ants:finds (JSON), ants:told_egg, ants:told_mess
import { world, system, BlockPermutation, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { speciesOf, tell, actionBar, sound, particle, effect, dist } from "./util.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { onTap } from "./taps.js";
import { queenOf, ownerOf, colonyAnts, nestRecord, nestFloorCells, onNestBuilt, spawnWorker, addFood, getFood, foodCap, foodValue, giveHeldFood } from "./colony.js";
import { award, first } from "./points.js";
import { ownedLevel, heldTool, statsFor, claim, setLevel, colonyValue } from "./shop.js";
import { onToolUse } from "./tools.js";

// ---- things you can tune -------------------------------------------------------------
// (seconds are colony seconds: the colony only counts time while a player is near the nest)
export const J = {
  TICK: 100, // the colony thinks once every this many game ticks (100 = 5 seconds)
  NEAR: 64, // the colony only runs while a player is within this many blocks of the queen
  MAX_COLONY: 15, // most ants + babies a colony can have

  // --- eggs and babies
  FIRST_EGG: 20, // seconds until the very first egg
  EGG_COST: 5, // food the queen uses to lay an egg
  EGG_EVERY: 45, // seconds between eggs
  EGG_TIME: 60, // egg -> hungry larva
  LARVA_WAIT: 120, // a hungry larva that nobody feeds helps itself from the store after this long
  FEED_COST: 2, // food a nurse (or an empty-jawed player) takes from the store to feed a larva
  LARVA_TIME: 90, // fed larva -> cocoon
  LARVA_TIME_FAST: 45, // ...when YOU fed it with real food
  PUPA_TIME: 60, // cocoon -> wiggling cocoon
  PUPA_TIME_WEAVER: 45, // ...while a weaver ant is a nurse (weavers spin cocoons)
  PUPA_WAIT: 60, // a wiggling cocoon that nobody helps hatches by itself after this long
  TEND_BONUS: 10, // seconds a "tend" tap takes off a baby's timer
  TEND_EVERY: 5, // ...at most once every this many (real) seconds per baby
  BABY_BOOST: 2, // babies grow this much faster while the colony has fewer than BABY_BOOST_BELOW ants
  BABY_BOOST_BELOW: 3,
  HATCH_MESS_CHANCE: 0.5, // how often a hatching ant leaves its old cocoon lying around (0 - 1)

  // --- mess
  FIRST_MESS: 90, // seconds until the first mess
  MESS_SLOWEST: 120, // seconds between messes for a tiny colony...
  MESS_PER_ANT: 5, // ...minus this for every ant...
  MESS_FASTEST: 40, // ...but never quicker than this
  MESS_CAP: 10, // never more messes than this
  SPOTLESS_AFTER: 60, // seconds with no mess at all before the nest "sparkles"
  TIDY_SPARKLING: 1.25, // how fast babies grow: sparkling nest
  TIDY_OK: 1.0, // 0-2 messes
  TIDY_MESSY: 0.8, // 3-5 messes
  TIDY_FILTHY: 0.6, // 6 or more
  DUMP_FULL: 12, // rubbish in the pile before you can empty it for a prize
  DUMP_OVERFLOW: 16, // the pile empties itself here (no prize)
  DUMP_PRIZE: 3, // brown mushrooms you get for emptying a full pile
  GREEN_ACID: 30, // a green ant cleaner pushes the next mess back this many seconds per mess it mops
  CARPENTER_REACH: 3, // a carpenter ant cleaner mops one more mess within this many blocks

  // --- food
  NECTAR_COST: 2, // food taken from the store for one nectar drop
  GHOST_BONUS: 1, // extra food a ghost ant gatherer brings home each trip
  WATCHDOG_FIND: 1, // food a gatherer brings when it found no plant at all
  FIND_EVERY: 180, // seconds between lucky food finds near the nest
  FIND_MAX: 2, // most lucky finds lying around at once
  FIND_RANGE: 10, // blocks from the nest exit
  FIND_PIECES: 3, // nectar drops you get for biting one

  // --- un-sticking lost ants (real seconds)
  STUCK_OUT: 30, // gatherer cannot reach the exit
  STUCK_SEARCH: 40, // gatherer finds no plant
  STUCK_BACK: 30,
  STUCK_STORE: 30,
  STUCK_DUMP: 40,
  TOO_FAR: 24, // blocks: a nurse or cleaner this far from the queen is brought home
  GUARD_TOO_FAR: 30, // blocks: a guard this far from the nest exit (for 30 s) is brought back

  GUARD_POSTS_EXTRA: 2, // extra guard posts the Jobs page hands out (2 already come with the nest)
};
// what a gatherer brings home from each plant (anything else on its list: 1)
const YIELD = {
  2: ["dandelion", "poppy", "blue_orchid", "allium", "azure_bluet", "red_tulip", "orange_tulip", "white_tulip", "pink_tulip",
    "oxeye_daisy", "cornflower", "lily_of_the_valley", "wildflowers", "pink_petals"],
  3: ["sweet_berry_bush", "wheat", "carrots", "potatoes", "beetroot", "brown_mushroom", "red_mushroom"],
  1: ["short_grass", "tall_grass", "fern", "large_fern", "leaf_litter", "bush", "short_dry_grass"],
};
const FIND_YIELD = 6; // a lucky food find (ants:food_find)
// the mop and the honey dropper, when the shop has no numbers for them (level 1, 2, 3, 4)
const MOP = { 1: { radius: 1.5, max: 1 }, 2: { radius: 2.5, max: 3 }, 3: { radius: 4, max: 6 }, 4: { radius: 30, max: 50 } };
const DROPPER = { 1: { radius: 3, max: 2 }, 2: { radius: 4, max: 4 }, 3: { radius: 6, max: 6 }, 4: { radius: 10, max: 8 } };
// each kind of ant is best at one job (it gets a star in the menu)
const BEST_JOB = { ghost: 2, bulldog: 1, green: 4, army: 1, weaver: 3, dinosaur: 1, trapjaw: 1, bullet: 1, carpenter: 4, honeypot: 3 };
const BEST_WHY = {
  ghost: "Ghost ants are quick and love sweets: +1 food on every trip.",
  green: "Green ant acid kills germs: mess comes back more slowly.",
  weaver: "Weaver ants spin cocoons: babies in cocoons grow faster.",
  dinosaur: "Dinosaur ants get extra strong on guard at night.",
  carpenter: "Carpenter ants mop up two messes at once.",
  honeypot: "Honeypot ants are living pantries: they feed babies for half the food.",
};
// ---------------------------------------------------------------------------------------

// job numbers (also the ants:job property that picks the coloured band)
export const JOB = { FOLLOW: 0, GUARD: 1, GATHER: 2, NURSE: 3, CLEAN: 4 };
const JOB_EVENT = ["follow", "guard", "gather", "nurse", "clean"];
const JOB_LABEL = ["Follow me", "Guard", "Gather food", "Nurse", "Cleaner"];
const JOB_WORD = ["Follower", "Guard", "Gatherer", "Nurse", "Cleaner"];
const FIRST_STEP = ["follow", "guard", "fo_out", "nurse", "cl_seek"];
const BROOD_BLOCKS = ["ants:egg_pile", "ants:larva_hungry", "ants:larva", "ants:pupa", "ants:pupa_ready"];
const STAGE = { EGG: 0, HUNGRY: 1, FED: 2, PUPA: 3, READY: 4 };
// new ants take jobs in this order (F N G C F G F N G C F G F N G from the design)
const AUTO_ORDER = [2, 3, 1, 4, 2, 1, 2, 3, 1, 4, 2, 1, 2, 3, 1];
const PICK_ORDER = [JOB.GATHER, JOB.NURSE, JOB.GUARD, JOB.CLEAN];

let timeScale = 1; // tests speed the colony's clock up with /scriptevent ants:debug fast
const tickHooks = [];
/** fn(queen, seconds, ants, owner) runs once per colony tick for every awake colony (raids use it). */
export const onColonyTick = (fn) => tickHooks.push(fn);

// ---- small helpers ----------------------------------------------------------------------
const key = (p) => `${p.x},${p.y},${p.z}`;
const mid = (p, up = 0) => ({ x: p.x + 0.5, y: p.y + up, z: p.z + 0.5 });
const json = (text, fallback) => {
  try {
    return typeof text === "string" ? JSON.parse(text) : fallback;
  } catch {
    return fallback;
  }
};
const num = (queen, name, fallback) => queen.getDynamicProperty(`ants:${name}`) ?? fallback;
const put = (queen, name, value) => queen.setDynamicProperty(`ants:${name}`, value);
const getBrood = (queen) => json(queen.getDynamicProperty("ants:brood"), []);
const setBrood = (queen, list) => queen.setDynamicProperty("ants:brood", JSON.stringify(list));
const getStats = (queen) => json(queen.getDynamicProperty("ants:stats"), {});
function bump(queen, name, by = 1) {
  const stats = getStats(queen);
  stats[name] = (stats[name] ?? 0) + by;
  queen.setDynamicProperty("ants:stats", JSON.stringify(stats));
}
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
}
const typeAt = (dim, p) => blockAt(dim, p)?.typeId;
function setBlock(dim, p, typeId, states) {
  try {
    const block = dim.getBlock(p);
    if (!block) return false;
    if (states) block.setPermutation(BlockPermutation.resolve(typeId, states));
    else block.setType(typeId);
    return true;
  } catch {
    return false;
  }
}
function puff(dim, id, p, count = 4, spread = 0.35) {
  for (let i = 0; i < count; i++) {
    particle(dim, id, { x: p.x + (Math.random() - 0.5) * 2 * spread, y: p.y + 0.15 + Math.random() * 0.4, z: p.z + (Math.random() - 0.5) * 2 * spread });
  }
}
const held = (player) => player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex);
function give(player, typeId, amount = 1) {
  const left = player.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(typeId, amount));
  if (left) player.dimension.spawnItem(left, player.location);
}

const floors = new Map(); // queen id -> the walkable floor cells of her nest (they never change)
function floorCells(queen, nest) {
  let cells = floors.get(queen.id);
  if (!cells) {
    cells = nestFloorCells(nest).filter((p) => key(p) !== key(nest.exit));
    floors.set(queen.id, cells);
  }
  return cells;
}

/** The queen (colony) an ant works for, if she is loaded. */
export function queenOfAnt(ant) {
  const id = ant.getDynamicProperty("ants:queen");
  if (typeof id !== "string") return undefined;
  try {
    const queen = world.getEntity(id);
    return queen?.isValid ? queen : undefined;
  } catch {
    return undefined;
  }
}

/** The colony whose nest is around this spot: the nearest loaded queen within 28 blocks. */
function queenNear(dim, location) {
  try {
    return dim.getEntities({ type: "ants:queen", location, maxDistance: 28, closest: 1 })[0];
  } catch {
    return undefined;
  }
}

// two things the Ant Shop's "For the colony" page can make better
/** Most ants + babies this colony can have (the Bigger Nest upgrade adds room). */
const maxColony = (queen) => J.MAX_COLONY + colonyValue(queen, "nest_size");
/** Seconds between eggs (Royal Jelly makes the queen quicker). */
const eggEvery = (queen) => J.EGG_EVERY * (colonyValue(queen, "jelly") || 1);

/** The workers of a colony that jobs look after (not the army ant's borrowed swarm). */
const workers = (queen) => colonyAnts(queen).filter((a) => !a.hasTag("ants_swarm"));

// ---- giving an ant a job ------------------------------------------------------------------
/** 0 Follow me, 1 Guard, 2 Gatherer, 3 Nurse, 4 Cleaner; undefined = never given one. */
export const jobOf = (ant) => ant.getDynamicProperty("ants:jobn");

function go(ant, step) {
  ant.triggerEvent(`ants:go_${step}`);
  ant.setDynamicProperty("ants:step", step);
  ant.setDynamicProperty("ants:step_t", system.currentTick);
}

/** Give an ant a job (JOB.GUARD...). pinned true = the player chose it, so "Deal the jobs again" leaves it alone. */
export function setJob(ant, job, pinned) {
  job = Math.max(0, Math.min(4, Math.floor(job) || 0));
  ant.triggerEvent(`ants:set_job_${JOB_EVENT[job]}`);
  ant.setDynamicProperty("ants:jobn", job);
  ant.setDynamicProperty("ants:step", FIRST_STEP[job]);
  ant.setDynamicProperty("ants:step_t", system.currentTick);
  ant.setDynamicProperty("ants:load", undefined);
  if (pinned !== undefined) ant.setDynamicProperty("ants:pin", pinned ? true : undefined);
  return job;
}

/** Put an ant back on its own job from the start (raids call this when the alarm is over). */
export function resumeJob(ant) {
  if (!ant?.isValid || ant.hasTag("ants_swarm")) return;
  const job = jobOf(ant);
  if (job !== undefined) setJob(ant, job); // (an ant that never had a job gets one on the next colony tick)
}

/** How many ants do each job: [follow, guard, gather, nurse, clean]. */
export function jobCounts(queen) {
  const counts = [0, 0, 0, 0, 0];
  for (const ant of workers(queen)) counts[jobOf(ant) ?? 0]++;
  return counts;
}

function autoJob(others) {
  const want = [0, 0, 0, 0, 0];
  for (const j of AUTO_ORDER.slice(0, others.length + 1)) want[j]++;
  const have = [0, 0, 0, 0, 0];
  for (const o of others) have[jobOf(o) ?? 0]++;
  for (const j of PICK_ORDER) if (have[j] < want[j]) return j;
  return JOB.GATHER;
}

const autoOn = (queen) => num(queen, "auto_jobs", true) !== false;

/** A new ant picks its own job (or waits for one when "ants choose their own jobs" is off). Returns the job. */
function firstJob(queen, ant) {
  if (!autoOn(queen)) return setJob(ant, JOB.FOLLOW, false);
  const others = workers(queen).filter((a) => a.id !== ant.id && jobOf(a) !== undefined);
  return setJob(ant, autoJob(others), false);
}

/** Deal the jobs out again to every ant the player did not choose a job for. */
export function dealJobs(queen) {
  const ants = workers(queen);
  const done = ants.filter((a) => a.getDynamicProperty("ants:pin") === true && jobOf(a) !== undefined);
  for (const ant of ants) {
    if (done.includes(ant)) continue;
    ant.setDynamicProperty("ants:prev_job", undefined);
    setJob(ant, autoJob(done), false);
    done.push(ant);
  }
  return ants.length;
}

/** "Everyone follow me!": every ant drops its job and comes along (it remembers the job). */
export function callEveryone(queen) {
  let n = 0;
  for (const ant of workers(queen)) {
    const job = jobOf(ant) ?? 0;
    if (job !== JOB.FOLLOW) ant.setDynamicProperty("ants:prev_job", job);
    setJob(ant, JOB.FOLLOW);
    n++;
  }
  return n;
}

/** "Back to work!": every ant goes back to the job it had. */
export function backToWork(queen) {
  let n = 0;
  for (const ant of workers(queen)) {
    const prev = ant.getDynamicProperty("ants:prev_job");
    if (typeof prev !== "number") continue;
    ant.setDynamicProperty("ants:prev_job", undefined);
    setJob(ant, prev);
    n++;
  }
  return n;
}

// ---- babies ---------------------------------------------------------------------------------
function freeCradle(nest, brood) {
  for (let i = 0; i < nest.cradles.length; i++) if (!brood.some((b) => b.i === i)) return i;
  return -1;
}

/** Make the block in each cradle match its baby (also mends a broken one). */
function showBrood(queen, nest, brood) {
  const dim = queen.dimension;
  nest.cradles.forEach((at, i) => {
    const rec = brood.find((b) => b.i === i);
    const now = typeAt(dim, at);
    if (now === undefined) return; // not loaded
    const want = rec ? BROOD_BLOCKS[rec.s] : undefined;
    if (want && now !== want) setBlock(dim, at, want);
    else if (!want && BROOD_BLOCKS.includes(now)) setBlock(dim, at, "minecraft:air");
  });
}

function messNextTo(queen, nest, at) {
  const dim = queen.dimension;
  const spots = floorCells(queen, nest).filter((p) => p.y === at.y && Math.abs(p.x - at.x) <= 1 && Math.abs(p.z - at.z) <= 1 && typeAt(dim, p) === "minecraft:air");
  if (!spots.length) return false;
  const p = spots[Math.floor(Math.random() * spots.length)];
  return setBlock(dim, p, "ants:mess", { "ants:look": Math.floor(Math.random() * 3) });
}

/** A wiggling cocoon opens: a new worker walks out. helper = the player who helped, if any. */
function hatch(queen, nest, brood, rec, helper) {
  const at = nest.cradles[rec.i];
  const dim = queen.dimension;
  brood.splice(brood.indexOf(rec), 1);
  setBlock(dim, at, "minecraft:air");
  const ant = spawnWorker(queen, mid(at, 0.1));
  const job = firstJob(queen, ant);
  bump(queen, "hatched");
  award(undefined, "ant_hatched");
  puff(dim, "minecraft:heart_particle", mid(at, 0.4), 5);
  sound(ant, "random.pop", { pitch: 1.4 });
  sound(ant, "random.orb", { pitch: 1.2, volume: 0.5 });
  if (Math.random() < J.HATCH_MESS_CHANCE) messNextTo(queen, nest, at);
  const owner = ownerOf(queen);
  if (owner) {
    tell(owner, autoOn(queen)
      ? `§aA new ant hatched!§r She wants to be a §l${JOB_WORD[job]}§r.`
      : "§aA new ant hatched!§r She is coming to you. Tap her to give her a job.");
  }
  return ant;
}

/** Feed a hungry larva. fast = it was real food from a player's jaws. */
function feed(queen, nest, rec, fast) {
  rec.s = STAGE.FED;
  rec.t = 0;
  if (fast) rec.f = 1;
  const at = nest.cradles[rec.i];
  setBlock(queen.dimension, at, BROOD_BLOCKS[STAGE.FED]);
  puff(queen.dimension, "minecraft:villager_happy", mid(at, 0.2), 4);
  sound({ dimension: queen.dimension, location: mid(at) }, "random.eat", { pitch: 1.6, volume: 0.5 });
}

const waiting = (brood) => brood.filter((b) => b.s === STAGE.HUNGRY || b.s === STAGE.READY).length;

/** The best thing a player can do for one baby. Returns "hatch", "feed", "tend", "empty" (no food) or "". */
function careFor(player, queen, nest, brood, rec, { feedCost = J.FEED_COST, fast = false, useHeld = true } = {}) {
  const dim = queen.dimension;
  const at = nest.cradles[rec.i];
  if (rec.s === STAGE.READY) {
    hatch(queen, nest, brood, rec, player);
    return "hatch";
  }
  if (rec.s === STAGE.HUNGRY) {
    const item = useHeld ? held(player) : undefined;
    if (item && foodValue(item)) {
      const inv = player.getComponent("minecraft:inventory").container;
      if (item.amount > 1) {
        item.amount -= 1;
        inv.setItem(player.selectedSlotIndex, item);
      } else inv.setItem(player.selectedSlotIndex, undefined);
      feed(queen, nest, rec, true);
      return "feed";
    }
    if (getFood(queen) >= feedCost) {
      addFood(queen, -feedCost);
      feed(queen, nest, rec, fast);
      return "feed";
    }
    return "empty";
  }
  const now = system.currentTick;
  if (rec.k !== undefined && rec.k <= now && now - rec.k < J.TEND_EVERY * 20) return "";
  rec.k = now;
  rec.t += J.TEND_BONUS;
  puff(dim, "minecraft:villager_happy", mid(at, 0.2), 3);
  sound({ dimension: dim, location: mid(at) }, "random.pop", { pitch: 1.8, volume: 0.4 });
  return "tend";
}

function babyWords(brood) {
  const n = [0, 0, 0, 0, 0];
  for (const b of brood) n[b.s]++;
  const parts = [];
  const say = (count, one, many) => count && parts.push(`${count} ${count === 1 ? one : many}`);
  say(n[0], "egg pile", "egg piles");
  say(n[1], "hungry grub", "hungry grubs");
  say(n[2], "growing grub", "growing grubs");
  say(n[3], "cocoon", "cocoons");
  say(n[4], "wiggling cocoon", "wiggling cocoons");
  return parts.length ? parts.join(", ") : "none yet";
}

// ---- mess -----------------------------------------------------------------------------------
function messCells(queen, nest) {
  const dim = queen.dimension;
  return floorCells(queen, nest).filter((p) => typeAt(dim, p) === "ants:mess");
}

function tidyFactor(mess, spotless) {
  if (mess === 0 && spotless >= J.SPOTLESS_AFTER) return J.TIDY_SPARKLING;
  if (mess <= 2) return J.TIDY_OK;
  if (mess <= 5) return J.TIDY_MESSY;
  return J.TIDY_FILTHY;
}

function tidyWords(mess, spotless) {
  if (mess === 0 && spotless >= J.SPOTLESS_AFTER) return "§bThe nest is sparkling! Babies grow faster.";
  if (mess <= 2) return "§aNice and tidy.";
  if (mess <= 5) return "§eGetting a bit messy.";
  return "§cVery messy! The babies are growing slowly.";
}

/** Wipe one mess away (the block goes, with a splash). */
function wipe(dim, p) {
  if (!setBlock(dim, p, "minecraft:air")) return false;
  puff(dim, "minecraft:water_splash_particle_manual", mid(p), 6);
  sound({ dimension: dim, location: mid(p) }, "mob.slime.small", { pitch: 1.7, volume: 0.6 });
  return true;
}

/**
 * A swipe of the mop: cleans the nearest messes around the player. stats = { radius, max }.
 * Returns how many it cleaned. (tools.js calls this through onToolUse("mop").)
 */
export function mopSwipe(player, stats) {
  const queen = queenNear(player.dimension, player.location);
  const nest = queen && nestRecord(queen);
  if (!nest) return 0;
  const radius = stats?.radius ?? MOP[1].radius;
  const max = stats?.max ?? MOP[1].max;
  const near = messCells(queen, nest)
    .map((p) => [dist(mid(p), player.location), p])
    .filter((row) => row[0] <= radius + 0.5)
    .sort((a, b) => a[0] - b[0])
    .slice(0, max);
  let cleaned = 0;
  for (const [, p] of near) if (wipe(queen.dimension, p)) cleaned++;
  if (cleaned) playerCleaned(player, queen, nest, cleaned);
  return cleaned;
}

function playerCleaned(player, queen, nest, cleaned) {
  put(queen, "dump", num(queen, "dump", 0) + cleaned);
  bump(queen, "mopped", cleaned);
  const left = messCells(queen, nest).length;
  put(queen, "mess", left);
  award(player, "mess_cleaned", cleaned);
  first(player, "job");
  if (left === 0) award(player, "job_done");
  actionBar(player, left ? `§bSqueaky clean!§r ${left} ${left === 1 ? "mess" : "messes"} left` : "§bSqueaky clean! The whole nest is tidy!");
}

// ---- when an ant arrives somewhere (events from its JSON) -----------------------------------
// which event ends each step
const EVENT_OF_STEP = {
  fo_out: "ants:ev_out", fo_search: "ants:ev_forage", fo_back: "ants:ev_back", fo_store: "ants:ev_deliver",
  nurse: "ants:ev_tend", nu_fetch: "ants:ev_deliver", cl_seek: "ants:ev_mop", cl_dump: "ants:ev_dump",
};
const yieldOf = {};
for (const [points, names] of Object.entries(YIELD)) for (const n of names) yieldOf[`minecraft:${n}`] = Number(points);
yieldOf["ants:food_find"] = FIND_YIELD;
const foragers = {};
/**
 * Other files add plants a gatherer can harvest (fruit.js does):
 * addForage("ants:lemon_tree", { points: (block) => food it would bring home, take: (block) => the ant picked it }).
 * (The block must also be on the gatherers' list in tools/ants/jobs_gen.py, or no ant walks to it.)
 */
export const addForage = (typeId, how) => (foragers[typeId] = how);

function forage(ant) {
  // the best plant within 2 blocks of where the ant stands
  const dim = ant.dimension;
  const here = { x: Math.floor(ant.location.x), y: Math.floor(ant.location.y + 0.2), z: Math.floor(ant.location.z) };
  let best = 0;
  let find;
  let picked;
  for (let dy = 0; dy <= 1; dy++) {
    for (let dx = -2; dx <= 2; dx++) {
      for (let dz = -2; dz <= 2; dz++) {
        const p = { x: here.x + dx, y: here.y + dy, z: here.z + dz };
        const block = blockAt(dim, p);
        const type = block?.typeId;
        const special = foragers[type];
        let points = yieldOf[type] ?? 0;
        if (special) {
          try {
            points = special.points(block) ?? 0;
          } catch {
            points = 0;
          }
        }
        if (points > best) {
          best = points;
          find = type === "ants:food_find" ? p : undefined;
          picked = special ? block : undefined;
        }
      }
    }
  }
  if (find) setBlock(dim, find, "minecraft:air"); // a lucky find is carried off whole
  if (picked) {
    try {
      foragers[picked.typeId].take(picked);
    } catch {}
  }
  return best || J.WATCHDOG_FIND;
}

function carryHome(ant, points) {
  if (speciesOf(ant)?.key === "ghost") points += J.GHOST_BONUS;
  ant.setDynamicProperty("ants:load", points);
  ant.setProperty("ants:carry", 1);
  go(ant, "fo_back");
}

function deliver(ant, queen) {
  const load = ant.getDynamicProperty("ants:load") ?? 0;
  if (load > 0) {
    addFood(queen, load);
    bump(queen, "food_in", load);
  }
  ant.setDynamicProperty("ants:load", undefined);
  ant.setProperty("ants:carry", 0);
  go(ant, "fo_out");
}

function dumpRubbish(ant, queen) {
  if (ant.getDynamicProperty("ants:load") === -1) put(queen, "dump", num(queen, "dump", 0) + 1); // (-1 = carrying rubbish)
  ant.setDynamicProperty("ants:load", undefined);
  ant.setProperty("ants:carry", 0);
  go(ant, "cl_seek");
}

// A nurse who is outside the nest walks to the food store first ("fetching nectar"): that uses the
// gatherer's walk to the food pile, and from there she can see the nursery again.
function fetchNectar(ant) {
  ant.triggerEvent("ants:go_fo_store");
  ant.setDynamicProperty("ants:step", "nu_fetch");
  ant.setDynamicProperty("ants:step_t", system.currentTick);
}
function backToNursing(ant) {
  ant.triggerEvent("ants:set_job_nurse");
  ant.setDynamicProperty("ants:step", "nurse");
  ant.setDynamicProperty("ants:step_t", system.currentTick);
}

function antMops(ant, queen, nest) {
  const dim = ant.dimension;
  const near = messCells(queen, nest)
    .map((p) => [dist(mid(p), ant.location), p])
    .filter((row) => row[0] <= 2.5)
    .sort((a, b) => a[0] - b[0]);
  if (!near.length) return; // somebody else got it first; the ant looks for the next one by itself
  const at = near[0][1];
  if (!wipe(dim, at)) return;
  let mopped = 1;
  const kind = speciesOf(ant)?.key;
  if (kind === "carpenter") {
    const more = messCells(queen, nest).find((p) => dist(mid(p), mid(at)) <= J.CARPENTER_REACH);
    if (more && wipe(dim, more)) mopped++;
  }
  if (kind === "green") put(queen, "mess_t", num(queen, "mess_t", J.FIRST_MESS) + J.GREEN_ACID * mopped);
  bump(queen, "mopped", mopped);
  ant.setDynamicProperty("ants:load", -1);
  ant.setProperty("ants:carry", 2);
  go(ant, "cl_dump");
}

function antTends(ant, queen, nest) {
  const brood = getBrood(queen);
  const near = brood
    .filter((b) => b.s === STAGE.HUNGRY || b.s === STAGE.READY)
    .map((b) => [dist(mid(nest.cradles[b.i]), ant.location), b])
    .filter((row) => row[0] <= 2.5)
    .sort((a, b) => a[0] - b[0]);
  if (!near.length) return;
  const rec = near[0][1];
  if (rec.s === STAGE.READY) hatch(queen, nest, brood, rec);
  else {
    const cost = speciesOf(ant)?.key === "honeypot" ? Math.ceil(J.FEED_COST / 2) : J.FEED_COST;
    if (getFood(queen) < cost) return; // nothing in the store: she fusses over it and tries again
    addFood(queen, -cost);
    feed(queen, nest, rec, false);
  }
  setBrood(queen, brood);
}

world.afterEvents.dataDrivenEntityTrigger.subscribe(
  (ev) => {
    const ant = ev.entity;
    try {
      if (!ant?.isValid || ant.hasTag("ants_rally") || ant.hasTag("ants_swarm")) return;
      // (an event can arrive twice, or late: only act when it fits the step the ant is on)
      const step = ant.getDynamicProperty("ants:step");
      if (EVENT_OF_STEP[step] !== ev.eventId) return;
      const queen = queenOfAnt(ant);
      const nest = queen && nestRecord(queen);
      if (!nest) return;
      switch (step) {
        case "fo_out":
          go(ant, "fo_search");
          break;
        case "fo_search":
          carryHome(ant, forage(ant));
          break;
        case "fo_back":
          go(ant, "fo_store");
          break;
        case "fo_store":
          deliver(ant, queen);
          break;
        case "nurse":
          antTends(ant, queen, nest);
          break;
        case "nu_fetch":
          backToNursing(ant);
          break;
        case "cl_seek":
          antMops(ant, queen, nest);
          break;
        case "cl_dump":
          dumpRubbish(ant, queen);
          break;
      }
    } catch (e) {
      console.warn(`[ants] job event ${ev.eventId} failed: ${e}`);
    }
  },
  { entityTypes: ["ants:ant"], eventTypes: [...new Set(Object.values(EVENT_OF_STEP))] },
);

// ---- the colony tick ------------------------------------------------------------------------
function placeMarkers(queen, nest) {
  const dim = queen.dimension;
  const need = [[nest.exit, "ants:trail_mark"], [nest.pile, "ants:food_pile"], [nest.dump, "ants:rubbish_pile"]];
  for (const [p, typeId] of need) {
    const now = typeAt(dim, p);
    if (now !== undefined && now !== typeId) setBlock(dim, p, typeId);
  }
}

function setFill(dim, p, typeId, fill) {
  const block = blockAt(dim, p);
  if (!block || block.typeId !== typeId) return;
  if (block.permutation.getState("ants:fill") !== fill) setBlock(dim, p, typeId, { "ants:fill": fill });
}

function teleportAnt(ant, p) {
  try {
    ant.teleport(mid(p, 0.05));
    return true;
  } catch {
    return false;
  }
}

/** A free floor cell right next to a block (to stand an ant beside a pile). */
function cellBeside(queen, nest, p) {
  const dim = queen.dimension;
  const cells = floorCells(queen, nest).filter((c) => c.y === p.y && Math.abs(c.x - p.x) + Math.abs(c.z - p.z) === 1);
  return cells.find((c) => typeAt(dim, c) === "minecraft:air") ?? cells[0] ?? p;
}

const awayTicks = new Map(); // guard id -> colony ticks spent far from the nest

function watchdog(queen, nest, ants, mess) {
  const now = system.currentTick;
  for (const ant of ants) {
    try {
      if (ant.hasTag("ants_rally")) continue;
      const job = jobOf(ant);
      if (job === undefined || job === JOB.FOLLOW) continue;
      let since = ant.getDynamicProperty("ants:step_t") ?? now;
      if (since > now) {
        ant.setDynamicProperty("ants:step_t", now); // the world was reloaded
        since = now;
      }
      const seconds = (now - since) / 20;
      const step = ant.getDynamicProperty("ants:step");
      if (step === "fo_out" && seconds > J.STUCK_OUT) {
        teleportAnt(ant, nest.exit);
        go(ant, "fo_search");
      } else if (step === "fo_search" && seconds > J.STUCK_SEARCH) {
        carryHome(ant, J.WATCHDOG_FIND);
      } else if (step === "fo_back" && seconds > J.STUCK_BACK) {
        teleportAnt(ant, nest.exit);
        go(ant, "fo_store");
      } else if (step === "fo_store" && seconds > J.STUCK_STORE) {
        teleportAnt(ant, cellBeside(queen, nest, nest.pile));
        deliver(ant, queen);
      } else if (step === "cl_dump" && seconds > J.STUCK_DUMP) {
        teleportAnt(ant, cellBeside(queen, nest, nest.dump));
        dumpRubbish(ant, queen);
      } else if (step === "nu_fetch" && seconds > J.STUCK_STORE) {
        teleportAnt(ant, cellBeside(queen, nest, nest.pile));
        backToNursing(ant);
      } else if ((step === "nurse" || step === "cl_seek") && dist(ant.location, queen.location) > J.TOO_FAR) {
        teleportAnt(ant, cellBeside(queen, nest, step === "nurse" ? nest.cradles[1] : nest.c));
      } else if (step === "nurse" && ant.location.y > nest.c.y + 2.5) {
        fetchNectar(ant); // she is outside or on the stairs: come back in through the food store
      } else if (step === "cl_seek" && ant.location.y > nest.c.y + 2.5 && !mess) {
        go(ant, "cl_dump"); // an idle cleaner outside walks home to the rubbish room
      } else if (job === JOB.GUARD) {
        const far = dist(ant.location, mid(nest.exit)) > J.GUARD_TOO_FAR;
        const count = far ? (awayTicks.get(ant.id) ?? 0) + 1 : 0;
        if (count * J.TICK >= 600) {
          teleportAnt(ant, nest.posts[0]);
          awayTicks.delete(ant.id);
        } else if (count) awayTicks.set(ant.id, count);
        else awayTicks.delete(ant.id);
        // dinosaur ants hunt at night: extra strong on guard in the dark
        if (speciesOf(ant)?.key === "dinosaur" && world.getTimeOfDay() > 13000 && world.getTimeOfDay() < 23000) effect(ant, "strength", J.TICK + 40, 0);
      }
    } catch {}
  }
}

/** One think of one colony. dt = colony seconds that passed. */
function colonyTick(queen, dt) {
  const nest = nestRecord(queen);
  if (!nest) return;
  const dim = queen.dimension;
  const owner = ownerOf(queen);
  const ants = workers(queen);
  placeMarkers(queen, nest);

  // new ants (the first workers, or ants from before jobs existed) get a job
  for (const ant of ants) if (jobOf(ant) === undefined && !ant.hasTag("ants_rally")) firstJob(queen, ant);

  // --- how tidy is the nest?
  let mess = messCells(queen, nest).length;
  let spotless = mess === 0 ? num(queen, "spotless_t", 0) + dt : 0;
  const tidy = tidyFactor(mess, spotless);
  const boost = ants.length < J.BABY_BOOST_BELOW ? J.BABY_BOOST : 1;
  const g = dt * tidy * boost;

  // --- 1. babies grow
  let food = getFood(queen);
  const brood = getBrood(queen);
  const weaverNurse = ants.some((a) => jobOf(a) === JOB.NURSE && speciesOf(a)?.key === "weaver");
  for (const rec of [...brood]) {
    rec.t += g;
    if (rec.s === STAGE.EGG && rec.t >= J.EGG_TIME) {
      rec.s = STAGE.HUNGRY;
      rec.t = 0;
    } else if (rec.s === STAGE.HUNGRY && rec.t >= J.LARVA_WAIT && food >= J.FEED_COST) {
      food = addFood(queen, -J.FEED_COST); // nobody fed it: it helps itself
      rec.s = STAGE.FED;
      rec.t = 0;
    } else if (rec.s === STAGE.FED && rec.t >= (rec.f ? J.LARVA_TIME_FAST : J.LARVA_TIME)) {
      rec.s = STAGE.PUPA;
      rec.t = 0;
      delete rec.f;
    } else if (rec.s === STAGE.PUPA && rec.t >= (weaverNurse ? J.PUPA_TIME_WEAVER : J.PUPA_TIME)) {
      rec.s = STAGE.READY;
      rec.t = 0;
    } else if (rec.s === STAGE.READY && rec.t >= J.PUPA_WAIT) {
      hatch(queen, nest, brood, rec);
    }
  }
  // --- 2. the queen lays an egg (after the babies grew, so a new egg starts at zero)
  const cradle = freeCradle(nest, brood);
  if (food >= J.EGG_COST && cradle >= 0 && workers(queen).length + brood.length < maxColony(queen)) {
    let eggT = num(queen, "egg_t", J.FIRST_EGG) - g;
    if (eggT <= 0) {
      food = addFood(queen, -J.EGG_COST);
      brood.push({ i: cradle, s: STAGE.EGG, t: 0 });
      eggT = eggEvery(queen);
      sound({ dimension: dim, location: mid(nest.cradles[cradle]) }, "random.pop", { pitch: 0.8, volume: 0.5 });
      if (owner && !queen.getDynamicProperty("ants:told_egg")) {
        queen.setDynamicProperty("ants:told_egg", true);
        tell(owner, "§eYour queen laid her first eggs!§r Look in the nursery. Nurses (or you!) can feed the babies when they get hungry.");
      }
    }
    put(queen, "egg_t", eggT);
  }

  setBrood(queen, brood);
  showBrood(queen, nest, brood);
  for (const rec of brood) {
    // a hungry grub and a wiggling cocoon call for attention
    if (rec.s === STAGE.HUNGRY) puff(dim, "minecraft:villager_angry", mid(nest.cradles[rec.i], 0.3), 1, 0.1);
    else if (rec.s === STAGE.READY) puff(dim, "minecraft:villager_happy", mid(nest.cradles[rec.i], 0.2), 2, 0.2);
  }

  // --- 3. mess appears
  let messT = num(queen, "mess_t", J.FIRST_MESS) - dt;
  if (messT <= 0) {
    if (mess < J.MESS_CAP) {
      const free = floorCells(queen, nest).filter((p) => typeAt(dim, p) === "minecraft:air");
      const p = free[Math.floor(Math.random() * free.length)];
      if (p && setBlock(dim, p, "ants:mess", { "ants:look": Math.floor(Math.random() * 3) })) {
        mess++;
        spotless = 0;
        if (owner && !queen.getDynamicProperty("ants:told_mess")) {
          queen.setDynamicProperty("ants:told_mess", true);
          if (ownedLevel(owner, "mop") === 0) setLevel(owner, "mop", 1);
          try {
            owner.onScreenDisplay.setTitle("§bA mess!", { subtitle: "Here is your mop. Swipe it near the crumbs.", fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20 });
          } catch {}
          tell(owner, "§bA mess in the nest!§r Use your §lAnt Mop§r near it (or bite it away), or make an ant a Cleaner. A tidy nest makes babies grow faster.");
        }
      }
    }
    messT = Math.max(J.MESS_FASTEST, J.MESS_SLOWEST - J.MESS_PER_ANT * ants.length);
  }
  put(queen, "mess_t", messT);
  put(queen, "mess", mess);
  put(queen, "spotless_t", spotless);
  if (mess === 0 && spotless >= J.SPOTLESS_AFTER) puff(dim, "minecraft:villager_happy", { x: queen.location.x, y: queen.location.y + 0.6, z: queen.location.z }, 3, 0.6);

  // --- 4. the piles grow and shrink
  const cap = foodCap(queen);
  setFill(dim, nest.pile, "ants:food_pile", Math.min(3, Math.floor((4 * getFood(queen)) / cap)));
  let dump = num(queen, "dump", 0);
  if (dump >= J.DUMP_OVERFLOW) {
    dump = 0; // nobody emptied it: the old rubbish crumbles away
    put(queen, "dump", 0);
  }
  setFill(dim, nest.dump, "ants:rubbish_pile", Math.min(3, Math.floor((4 * dump) / J.DUMP_FULL)));

  // --- 5. lucky food finds outside, lost ants, and anything other files hooked in
  foodFinds(queen, nest, dt);
  watchdog(queen, nest, ants, mess);
  for (const fn of tickHooks) {
    try {
      fn(queen, dt, ants, owner);
    } catch (e) {
      console.warn(`[ants] colony tick hook failed: ${e}`);
    }
  }
}

function awakeQueens() {
  const out = [];
  for (const player of world.getAllPlayers()) {
    try {
      const queen = queenOf(player);
      if (!queen || out.includes(queen)) continue;
      if (queen.dimension.getPlayers({ location: queen.location, maxDistance: J.NEAR }).length) out.push(queen);
    } catch {}
  }
  return out;
}

system.runInterval(() => {
  for (const queen of awakeQueens()) {
    try {
      colonyTick(queen, (J.TICK / 20) * timeScale);
    } catch (e) {
      console.warn(`[ants] colony tick failed: ${e}`);
    }
  }
}, J.TICK);

// a freshly dug nest gets its markers and its first numbers
onNestBuilt((queen, nest) => {
  const dim = queen.dimension;
  setBlock(dim, nest.exit, "ants:trail_mark");
  setBlock(dim, nest.pile, "ants:food_pile");
  setBlock(dim, nest.dump, "ants:rubbish_pile");
  for (const p of nest.posts) setBlock(dim, p, "ants:guard_post");
  put(queen, "egg_t", J.FIRST_EGG);
  put(queen, "mess_t", J.FIRST_MESS);
  setBrood(queen, []);
  for (const ant of workers(queen)) if (jobOf(ant) === undefined) firstJob(queen, ant);
});

// ---- lucky food finds near the nest (bite one for nectar drops; gatherers love them too) -----
function foodFinds(queen, nest, dt) {
  let t = num(queen, "find_t", J.FIND_EVERY) - dt;
  if (t <= 0) {
    t = J.FIND_EVERY;
    const dim = queen.dimension;
    const spots = json(queen.getDynamicProperty("ants:finds"), []).filter((p) => typeAt(dim, p) === "ants:food_find");
    if (spots.length < J.FIND_MAX) {
      for (let tries = 0; tries < 8; tries++) {
        const a = Math.random() * Math.PI * 2;
        const r = 3 + Math.random() * (J.FIND_RANGE - 3);
        const x = Math.floor(nest.exit.x + Math.cos(a) * r);
        const z = Math.floor(nest.exit.z + Math.sin(a) * r);
        let placed = false;
        for (let y = nest.exit.y + 2; y >= nest.exit.y - 2 && !placed; y--) {
          const here = blockAt(dim, { x, y, z });
          const under = blockAt(dim, { x, y: y - 1, z });
          // (on real ground: not on a plant, not on our own blocks, not on the mound round the nest hole)
          const ground = under && !under.isAir && !under.isLiquid && !(under.typeId in yieldOf) && !under.typeId.startsWith("ants:") && under.typeId !== "minecraft:coarse_dirt";
          if (here?.isAir && ground) {
            placed = setBlock(dim, { x, y, z }, "ants:food_find", { "ants:kind": Math.floor(Math.random() * 4) });
            if (placed) spots.push({ x, y, z });
          }
        }
        if (placed) break;
      }
    }
    queen.setDynamicProperty("ants:finds", JSON.stringify(spots));
  }
  put(queen, "find_t", t);
}

// ---- things the player does with their own jaws -----------------------------------------------
function tapFoodPile(player, queen) {
  const item = held(player);
  if (foodValue(item)) {
    const before = getFood(queen);
    const cap = foodCap(queen);
    if (!giveHeldFood(player, queen, player.isSneaking)) return;
    first(player, "job");
    if (before < cap && getFood(queen) >= cap) award(player, "job_done");
    return;
  }
  const food = getFood(queen);
  if (player.isSneaking) {
    if (food < J.NECTAR_COST) {
      actionBar(player, "§eThe food store is empty. Bring food first!");
      return;
    }
    addFood(queen, -J.NECTAR_COST);
    give(player, "ants:nectar_drop");
    actionBar(player, `§6You took a nectar drop.§r Feed it to a hungry grub! §7(${getFood(queen)}/${foodCap(queen)})`);
    return;
  }
  actionBar(player, `§6Food store:§r ${food}/${foodCap(queen)}  §7(hold food and tap to add it; sneak + tap to take a nectar drop)`);
}

function tapRubbishPile(player, queen) {
  const dump = num(queen, "dump", 0);
  if (dump < J.DUMP_FULL) {
    actionBar(player, `§7Rubbish pile: ${dump}/${J.DUMP_FULL}. When it is full, tap it to empty it for a prize.`);
    return;
  }
  put(queen, "dump", 0);
  give(player, "minecraft:brown_mushroom", J.DUMP_PRIZE);
  first(player, "job");
  sound(player, "dig.gravel", { pitch: 1.2 });
  actionBar(player, "§aYou emptied the rubbish pile!§r Mushrooms were growing in it. Yum!");
  const nest = nestRecord(queen);
  if (nest) setFill(queen.dimension, nest.dump, "ants:rubbish_pile", 0);
}

function tapBrood(player, queen, block) {
  const nest = nestRecord(queen);
  if (!nest) return;
  const i = nest.cradles.findIndex((p) => key(p) === key(block.location));
  const brood = getBrood(queen);
  const rec = brood.find((b) => b.i === i);
  if (!rec) return;
  const did = careFor(player, queen, nest, brood, rec);
  setBrood(queen, brood);
  if (did === "hatch" || did === "feed") {
    award(player, "larva_tended");
    first(player, "job");
    if (!waiting(brood)) award(player, "job_done");
    if (did === "feed") actionBar(player, "§aYum! The grub is growing.");
  } else if (did === "empty") {
    actionBar(player, "§eThis grub is hungry, but the food store is empty. Hold some food and tap it!");
  } else if (did === "tend") {
    actionBar(player, ["§aYou licked the eggs clean.", "", "§aYou tucked the grub in.", "§aYou turned the cocoon to the warm side."][rec.s] || "§aGood care!");
  }
}

const BLOCK_TAPS = {
  "ants:food_pile": tapFoodPile,
  "ants:rubbish_pile": tapRubbishPile,
};
for (const id of BROOD_BLOCKS) BLOCK_TAPS[id] = tapBrood;

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const fn = BLOCK_TAPS[ev.block.typeId];
  if (!fn) return;
  const tool = heldTool(ev.player);
  if (tool?.key === "dropper" || tool?.key === "mop") return; // the tool does its own thing
  ev.cancel = true; // (so held food is not eaten or planted)
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      const queen = queenNear(block.dimension, block.location);
      if (queen && player.isValid) fn(player, queen, block);
    } catch (e) {
      console.warn(`[ants] tap on ${block.typeId} failed: ${e}`);
    }
  });
});

// biting a mess away by hand counts as cleaning it; biting a lucky find gives nectar drops
world.afterEvents.playerBreakBlock.subscribe((ev) => {
  const id = ev.brokenBlockPermutation.type.id;
  if (id === "ants:mess") {
    const queen = queenNear(ev.dimension, ev.block.location);
    const nest = queen && nestRecord(queen);
    if (nest) playerCleaned(ev.player, queen, nest, 1);
  } else if (id === "ants:food_find") {
    give(ev.player, "ants:nectar_drop", J.FIND_PIECES);
    actionBar(ev.player, "§6A lucky find!§r Carry the nectar drops home to the food pile.");
  }
});

// ---- the mop and the honey dropper --------------------------------------------------------------
onToolUse("mop", (player, level, stats) => mopSwipe(player, { ...MOP[level], ...stats }) > 0);

/** One squeeze of the honey dropper: looks after the babies near the player. Returns how many. */
export function useDropper(player, stats) {
  const queen = queenNear(player.dimension, player.location);
  const nest = queen && nestRecord(queen);
  if (!nest) return 0;
  const s = { ...DROPPER[1], ...stats };
  const brood = getBrood(queen);
  const order = [STAGE.READY, STAGE.HUNGRY, STAGE.FED, STAGE.PUPA, STAGE.EGG];
  const near = brood
    .filter((b) => dist(mid(nest.cradles[b.i]), player.location) <= s.radius + 0.5)
    .sort((a, b) => order.indexOf(a.s) - order.indexOf(b.s))
    .slice(0, s.max);
  let done = 0;
  let paid = 0;
  for (const rec of near) {
    const did = careFor(player, queen, nest, brood, rec, { feedCost: s.feed_cost ?? J.FEED_COST, fast: s.fast === true, useHeld: false });
    if (did === "hatch" || did === "feed") paid++;
    if (did && did !== "empty") done++;
  }
  setBrood(queen, brood);
  if (paid) {
    award(player, "larva_tended", paid);
    first(player, "job");
    if (!waiting(brood)) award(player, "job_done");
  }
  if (done) actionBar(player, `§6Drip, drip!§r You looked after ${done} ${done === 1 ? "baby" : "babies"}.`);
  return done;
}
onToolUse("dropper", (player, level, stats) => useDropper(player, { ...DROPPER[level], ...stats }) > 0);

// ---- tapping one of your ants: the job menu -----------------------------------------------------
function isMine(player, ant) {
  const queen = queenOf(player);
  return !!queen && ant.getDynamicProperty("ants:queen") === queen.id && !ant.hasTag("ants_swarm");
}

async function jobMenu(player, ant) {
  const kind = speciesOf(ant);
  const job = jobOf(ant) ?? 0;
  const health = ant.getComponent("minecraft:health");
  const best = BEST_JOB[kind?.key];
  let body = `Job: §l${JOB_WORD[job]}§r.  Health ${Math.round(health?.currentValue ?? 0)}/${health?.effectiveMax ?? 0}.`;
  if (best !== undefined) body += `\n\n§6★§r ${kind.name}s make great ${JOB_WORD[best].toLowerCase()}s.` + (BEST_WHY[kind.key] ? ` ${BEST_WHY[kind.key]}` : "");
  body += "\n\nWhat should she do?";
  const form = new ActionFormData().title(`${kind?.name ?? "Ant"} worker`).body(body);
  JOB_LABEL.forEach((label, j) => form.button(label + (j === best ? " §6★" : "") + (j === job ? "\n§8(her job now)" : ""), `textures/ants/items/job_${JOB_EVENT[j]}`));
  const res = await form.show(player);
  if (res.canceled || res.selection === undefined || !ant.isValid) return;
  ant.setDynamicProperty("ants:prev_job", undefined);
  setJob(ant, res.selection, true);
  sound(ant, "random.pop", { pitch: 1.5 });
  actionBar(player, res.selection === JOB.FOLLOW ? "§aShe will follow you." : `§aShe is a ${JOB_WORD[res.selection]} now!`);
}

onTap("ants:ant", (player, ant) => {
  if (!isMine(player, ant)) return;
  const queen = queenOf(player);
  if (player.isSneaking && speciesOf(ant)?.key === "honeypot" && !foodValue(held(player))) {
    // a honeypot ant is a living pantry
    if (getFood(queen) >= J.NECTAR_COST) {
      addFood(queen, -J.NECTAR_COST);
      give(player, "ants:nectar_drop");
      actionBar(player, "§6The honeypot ant shared a nectar drop with you.");
    } else actionBar(player, "§eHer tummy is empty. The colony needs more food!");
    return;
  }
  jobMenu(player, ant).catch((e) => console.warn(`[ants] job menu failed: ${e}`));
});

// ---- the guide's Jobs page ------------------------------------------------------------------------
export function jobsText(queen) {
  const c = jobCounts(queen);
  const mess = num(queen, "mess", 0);
  const stats = getStats(queen);
  return (
    `§lAnts:§r ${c[1]} guard${c[1] === 1 ? "" : "s"}, ${c[2]} gatherer${c[2] === 1 ? "" : "s"}, ${c[3]} nurse${c[3] === 1 ? "" : "s"}, ` +
    `${c[4]} cleaner${c[4] === 1 ? "" : "s"}, ${c[0]} following you\n` +
    `§lFood:§r ${getFood(queen)}/${foodCap(queen)}\n` +
    `§lBabies:§r ${babyWords(getBrood(queen))}\n` +
    `§lMess:§r ${mess}  ${tidyWords(mess, num(queen, "spotless_t", 0))}§r\n\n` +
    `§7So far: ${stats.hatched ?? 0} ants hatched, ${stats.food_in ?? 0} food carried home, ${stats.mopped ?? 0} messes mopped.§r`
  );
}

function getGuardPost(player, queen) {
  const given = num(queen, "posts_given", 0);
  if (given >= J.GUARD_POSTS_EXTRA) {
    tell(player, "§eYou have all your guard posts already (two at the nest and two more). Break one to pick it up and move it.");
    return false;
  }
  put(queen, "posts_given", given + 1);
  give(player, "ants:guard_post");
  tell(player, "§aHere is a guard post.§r Put it where your guards should stand. Break it to pick it up again.");
  return true;
}

async function jobsPage(player) {
  const queen = queenOf(player);
  if (!queen) {
    tell(player, "§eYour nest is too far away. Go home to your queen to hand out jobs.");
    return;
  }
  const auto = autoOn(queen);
  const form = new ActionFormData()
    .title("Jobs")
    .body(jobsText(queen) + "\n\nTap one of your ants to give her a job yourself.")
    .button(`Ants choose their own jobs: ${auto ? "§2ON" : "§4OFF"}`, "textures/ants/items/job_gather")
    .button("Deal the jobs again", "textures/ants/items/job_nurse")
    .button("Everyone follow me!", "textures/ants/items/job_follow")
    .button("Back to work!", "textures/ants/items/job_guard")
    .button("Get a mop", "textures/ants/items/job_clean")
    .button("Get a guard post", "textures/ants/items/job_guard");
  const res = await form.show(player);
  if (res.canceled || res.selection === undefined || !queen.isValid) return;
  switch (res.selection) {
    case 0:
      put(queen, "auto_jobs", !auto);
      tell(player, auto ? "§eNew ants will now come to you for a job." : "§aNew ants will now choose their own jobs.");
      break;
    case 1:
      dealJobs(queen);
      tell(player, "§aThe jobs were dealt out again.§r Ants you gave a job yourself kept it.");
      break;
    case 2:
      tell(player, `§a${callEveryone(queen)} ants are coming with you!§r Say "Back to work!" when you are done.`);
      break;
    case 3:
      tell(player, backToWork(queen) ? "§aEveryone went back to work." : "§7Nobody was waiting to go back to work.");
      break;
    case 4: {
      const res2 = claim(player, "mop");
      if (res2?.ok === false && res2.reason === "unknown_tool") tell(player, "§7The mop is not ready yet.");
      else tell(player, "§bHere is your Ant Mop.§r Swipe it near a mess to mop it up.");
      break;
    }
    case 5:
      getGuardPost(player, queen);
      break;
  }
}

addGuideButton({
  label: "Jobs",
  icon: "textures/ants/items/job_clean",
  show: (player) => typeof player.getDynamicProperty("ants:queen_id") === "string",
  run: (player) => jobsPage(player).catch((e) => console.warn(`[ants] jobs page failed: ${e}`)),
});

// ---- commands -------------------------------------------------------------------------------------
// /scriptevent ants:jobs info | follow | work | deal | auto on|off | post
addCommand("jobs", (player, words) => {
  const queen = queenOf(player);
  if (!queen) {
    tell(player, "Your queen is not near.");
    return;
  }
  if (words[0] === "follow") tell(player, `${callEveryone(queen)} ants follow you.`);
  else if (words[0] === "work") tell(player, `${backToWork(queen)} ants went back to work.`);
  else if (words[0] === "deal") tell(player, `Jobs dealt to ${dealJobs(queen)} ants.`);
  else if (words[0] === "auto") put(queen, "auto_jobs", words[1] !== "off");
  else if (words[0] === "post") getGuardPost(player, queen);
  else tell(player, jobsText(queen));
});

// ---- for tests (/scriptevent ants:debug ...) ------------------------------------------------------
// fast [n]            the colony's clock runs n times faster (default 20; "fast 1" = normal, "fast 0" = clock stopped)
addDebugCommand("fast", (player, words) => {
  const n = Number(words[0] ?? 20);
  timeScale = n >= 0 ? n : 1;
});
// tick [n] [seconds]  run n colony ticks right now (each worth `seconds`, default one normal tick)
addDebugCommand("tick", (player, words) => {
  const queen = queenOf(player);
  if (!queen) return;
  const seconds = words[1] === undefined ? (J.TICK / 20) * timeScale : Number(words[1]) || 0;
  for (let i = 0; i < (Number(words[0]) || 1); i++) colonyTick(queen, seconds);
});
// set <name> <value>  a colony number (food, egg_t, mess_t, spotless_t, dump, auto_jobs ...) or a J.<NAME> constant
addDebugCommand("set", (player, words) => {
  const [name, raw] = words;
  const value = raw === "true" ? true : raw === "false" ? false : Number(raw);
  if (name?.startsWith("J.")) {
    J[name.slice(2)] = value;
    return;
  }
  const queen = queenOf(player);
  if (queen) put(queen, name, value);
});
// job <follow|guard|gather|nurse|clean|none> [ant id | ant number | all] [pin]
addDebugCommand("job", (player, words) => {
  const queen = queenOf(player);
  if (!queen) return;
  const ants = workers(queen);
  const pick = words[1] === undefined || words[1] === "all" ? ants : ants.filter((a, i) => a.id === words[1] || String(i) === words[1]);
  for (const ant of pick) {
    if (words[0] === "none") {
      ant.setDynamicProperty("ants:jobn", undefined);
      ant.setDynamicProperty("ants:pin", undefined);
    } else setJob(ant, JOB_EVENT.indexOf(words[0]), words[2] === "pin");
  }
});
// brood <cradle 0-5> <stage 0-4 | none>   put a baby in a cradle
addDebugCommand("brood", (player, words) => {
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest) return;
  const i = Number(words[0]) || 0;
  const brood = getBrood(queen).filter((b) => b.i !== i);
  if (words[1] !== "none") brood.push({ i, s: Number(words[1]) || 0, t: 0 });
  setBrood(queen, brood);
  showBrood(queen, nest, brood);
});
// mess <n>            put n messes on the first free floor cells (a corner of the royal chamber); "mess 0" clears them all
addDebugCommand("mess", (player, words) => {
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest) return;
  let n = Number(words[0] ?? 1) || 0;
  if (n === 0) for (const p of messCells(queen, nest)) setBlock(queen.dimension, p, "minecraft:air");
  for (const p of floorCells(queen, nest)) {
    if (n <= 0) break;
    if (typeAt(queen.dimension, p) === "minecraft:air" && setBlock(queen.dimension, p, "ants:mess", { "ants:look": n % 3 })) n--;
  }
});
// mop <level> / dropper <level>   what using that tool would do (until the shop's tools call these themselves)
addDebugCommand("mop", (player, words) => {
  const level = Number(words[0]) || 1;
  mopSwipe(player, { ...MOP[level], ...statsFor(player, "mop", level) });
});
addDebugCommand("dropper", (player, words) => {
  const level = Number(words[0]) || 1;
  useDropper(player, { ...DROPPER[level], ...statsFor(player, "dropper", level) });
});
// hatch               a new worker walks out of cradle 0 right now
addDebugCommand("hatch", (player) => {
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest) return;
  const brood = getBrood(queen);
  const rec = { i: Math.max(0, freeCradle(nest, brood)), s: STAGE.READY, t: 0 };
  brood.push(rec);
  hatch(queen, nest, brood, rec);
  setBrood(queen, brood);
});

addDebug("jobs", (player) => {
  const queen = queenOf(player);
  if (!queen) return { loaded: false };
  const nest = nestRecord(queen);
  const mess = num(queen, "mess", 0);
  const spotless = num(queen, "spotless_t", 0);
  return {
    loaded: true, time_scale: timeScale, auto: autoOn(queen), counts: jobCounts(queen),
    ants: workers(queen).map((a) => ({
      id: a.id, job: jobOf(a) ?? null, step: a.getDynamicProperty("ants:step") ?? null, pin: a.getDynamicProperty("ants:pin") === true,
      load: a.getDynamicProperty("ants:load") ?? 0, prev: a.getDynamicProperty("ants:prev_job") ?? null,
    })),
    brood: getBrood(queen), egg_t: num(queen, "egg_t", J.FIRST_EGG), mess, mess_t: num(queen, "mess_t", J.FIRST_MESS), spotless_t: spotless,
    tidy: tidyFactor(mess, spotless), dump: num(queen, "dump", 0), stats: getStats(queen),
    floor: nest ? floorCells(queen, nest).length : 0, mess_at: nest ? messCells(queen, nest) : [],
    mop_level: ownedLevel(player, "mop"), told_mess: queen.getDynamicProperty("ants:told_mess") === true,
    posts_given: num(queen, "posts_given", 0), text: jobsText(queen), max_colony: maxColony(queen), egg_every: eggEvery(queen),
  };
});
