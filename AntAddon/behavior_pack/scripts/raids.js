// Raids: enemies attack the nest and every ant comes to fight (design/ant_raids.md).
//
// One raid per colony at a time. A raid goes:  alarm (warning) -> wave 1 -> lull -> wave 2 ... -> the end.
// The end is one of: "won" (prizes), "lost" (gentle: the queen is shielded, a little food is gone),
// "escaped" (a boss left by itself) or "cancelled" (you went far away, or the game was closed).
// The queen can never be lost, and ants that fall in a raid come back afterwards.
//
// A running raid lives in memory (the `raids` map). Saved on the queen:
//   ants:raid (text, only while a raid runs), ants:raid_t (colony seconds until the next surprise raid),
//   ants:raid_rest, ants:raids_on, ants:raid_level (1-7), ants:raid_log (JSON), ants:raid_gentle,
//   ants:raid_fallen (JSON: ants to bring back), ants:raid_ver (2 = saved after Beetle Bash came in as raid 5)
// On a raider: tag ants_raider, ants:raid_of (the queen's id). On a rallied colony ant: tag ants_rally.
import { world, system, ItemStack, EntityDamageCause, EntityTypes } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { isAnt, speciesOf, tell, actionBar, statusBar, sound, particle, effect, dist, flatLook, later } from "./util.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { queenOf, ownerOf, colonyAnts, nestRecord, spawnWorker, addFood, getFood } from "./colony.js";
import { onColonyTick, resumeJob, jobOf, setJob, JOB } from "./jobs.js";
import { award, registerColony } from "./points.js";
import { colonyLevel } from "./shop.js";
import { onToolUse } from "./tools.js";
import { onHoney } from "./abilities.js";

// ---- things you can tune -------------------------------------------------------------
// (seconds; "colony seconds" only count while a player is near the nest)
export const R = {
  WARNING: 15, // the alarm sounds this long before the first wave of a surprise raid
  WARNING_STATUE: 25, // ...with a Guard Statue
  WARNING_ASKED: 8, // ...when you started the raid yourself
  LULL: 10, // quiet time between waves

  FIRST_RAID: 600, // colony seconds until the very first surprise raid
  AFTER_WIN_MIN: 600, // after a win the next surprise raid is this far away...
  AFTER_WIN_MAX: 900, // ...at most
  AFTER_LOSS: 900,
  AFTER_CANCEL: 180,
  REST_ASKED: 300, // after a raid you asked for, your ants rest this long before you can ask again
  MIN_ANTS: 4, // no raids for a colony smaller than this

  OWNER_NEAR: 40, // a surprise raid only starts while you are this close to the nest door (sideways)...
  OWNER_NEAR_UP: 20, // ...and this close up/down
  OWNER_FAR: 80, // this far from the door (or offline)...
  OWNER_FAR_SECONDS: 30, // ...for this long: the raiders give up
  OTHER_RAID: 64, // never two raids closer together than this
  HEAR: 48, // players this close to the door get the titles and the raid line

  MAX_ANTS_AT_ONCE: 16, // raider ants alive at once (the rest wait their turn)
  MAX_SPIDERS: 4,
  MAX_CAVE_SPIDERS: 4,
  MAX_ALIVE: 20,
  MAX_BEETLES: 5, // beetles in one Beetle Bash wave (not counting the Beetle King)
  BEETLE_WAVE_END: 180, // beetles are slow: a Beetle Bash wave nobody beats ends after this long (they lumber off)
  SPOT_NEAR: 12, // raiders appear between this many...
  SPOT_FAR: 15, // ...and this many blocks from the door
  MERCY: 0.7, // after two losses in a row raids are this much smaller

  QUEEN_SAFE: 0.4, // the raid ends (lost) when the queen is down to this part of her health
  QUEEN_AFTER: 0.6, // ...and she is healed to this part at once
  LOSS_FOOD_PART: 0.25, // a lost fight costs this part of the food store...
  LOSS_FOOD_MAX: 8, // ...at most this much...
  FOOD_FLOOR: 5, // ...and nobody ever takes the store below this (one egg's worth)

  STEAL: 2, // food one thief carries off
  STEAL_PART: 0.3, // thieves and the anteater win when they got this part of the store...
  STEAL_MIN: 4, // ...but at least this much...
  STEAL_MAX: 12, // ...and at most this much
  THIEF_STUCK: 25, // a thief that cannot get on for this long is helped along

  DIG_IN: 10, // a raider that stands idle at the door this long digs itself into the nest
  DIG_IN_SCOUTS: 15, // ...scouts are slower
  DIG_IN_EVERY: 3, // at most one raider digs in per this many seconds
  DIG_IN_LOST: 30, // a raider that never found the door counts as "at the door" after this long
  WAVE_NUDGE: 90, // this long into a wave, raiders that wandered off are put back near the door
  WAVE_END: 150, // this long into a wave the last raider ants run away (the wave counts as beaten)
  SPIDER_WAVE_END: 120,

  SWEEP: 5, // the alarm is repeated this often for ants that missed it
  SWEEP_FAR: 24, // a rallied ant this far from the door...
  SWEEP_FAR_OWNER: 16, // ...and this far from you is popped to the door
  FALLEN_BACK: 10, // ants that fell in the raid are back this long after it
  BRAVE: 1, // the alarm makes your ants brave: Strength of this level while a raid is on (0 = none)

  ANTLION_TIME: 180, // an antlion wave nobody beats ends after this long (it burrows away)
  FLICK_EVERY: 3, // the antlion flicks sand this often...
  FLICK_RANGE: 12, // ...at up to 2 defenders this close...
  FLICK_PULL: 1.3, // ...and it pulls them this hard
  ANTEATER_STAY: 120, // the anteater leaves by itself after this long at the door
  ANTEATER_TIME: 300, // ...or this long after it appeared
  ANTEATER_ENOUGH: 0.15, // ...and it runs away when it is down to this part of its health
  SWIPE_EVERY: 12, // claw swipes
  SLURP_EVERY: 5, // it slurps 1 food this often while it is...
  SLURP_RANGE: 5, // ...this close to the door
};

// The seven raids, easiest first. waves = how many raiders come in each wave for a colony of 5 ants
// (bigger colonies get more). spiders: [spiders, cave spiders].
// prize = which "raid_won_<n>" row of the Ant Points table it pays; food goes straight into the store.
// tough = how much of a normal ant's health these raider ants have (1 = as tough as one of your workers).
const RAIDS = [
  { key: "scouts", tier: 1, name: "Trap-Jaw Scouts", kind: "assault", sp: "trapjaw", alt: "bulldog", waves: [3, 4], tough: 0.7, prize: 1, food: 8,
    trophy: "Trap-Jaw Trophy", coming: "Trap-Jaw Scouts are coming!", fact: "Ant colonies really go to war over land and food." },
  { key: "spiders", tier: 2, name: "Spider Attack", kind: "spiders", waves: [[1, 0], [1, 2], [2, 2]], prize: 1, food: 8,
    trophy: "Spider Fang", coming: "Spiders are coming!", fact: "An ant that smells danger lets out an alarm scent, and all her sisters come running." },
  { key: "thieves", tier: 3, name: "Ghost Ant Thieves", kind: "thieves", sp: "ghost", alt: "green", waves: [4, 5, 6], prize: 2, food: 12,
    trophy: "Ghost Flag", coming: "Ghost ant thieves are coming!", fact: "Some ants sneak into other nests just to steal food." },
  { key: "army", tier: 4, name: "Army Ant March", kind: "assault", sp: "army", alt: "bullet", waves: [5, 7, 8, 6], tough: 0.8, captain: true, column: true,
    prize: 3, food: 16, trophy: "Army Banner", coming: "The army ants are marching!", fact: "Army ants march in columns of thousands." },
  { key: "beetles", tier: 5, name: "Beetle Bash", kind: "beetles", waves: [2, 3, 3], king: true, prize: 3, food: 16,
    trophy: "Golden Horn", coming: "Beetles are coming to bash your nest!", fact: "A rhinoceros beetle can lift hundreds of times its own weight with its horn." },
  { key: "antlion", tier: 6, name: "Antlion Trap", kind: "antlion", waves: [1, 2], prize: 4, food: 16,
    trophy: "Antlion Jaws", coming: "An antlion is digging in!", fact: "An antlion is a baby bug that flicks sand at ants so they slide into its jaws." },
  { key: "anteater", tier: 7, name: "The Anteater", kind: "anteater", waves: [1], prize: 5, food: 24,
    trophy: "Anteater Claw", coming: "The Anteater is coming!", fact: "A giant anteater eats about 30,000 ants a day, but soldiers biting its nose soon chase it off." },
];
// When your colony is strong (the Antlion Trap unlocked), the scouts are a Bullet Ant Strike Team instead.
const STRIKE = { name: "Bullet Ant Strike Team", coming: "A Bullet Ant Strike Team is coming!", sp: "bullet", alt: "bulldog", size: 0.75, tough: 1 };
// ---------------------------------------------------------------------------------------

const RAID_BY_KEY = Object.fromEntries(RAIDS.map((r) => [r.key, r]));
const ARROWS = ["↑", "↗", "→", "↘", "↓", "↙", "←", "↖"];
const STEP = 10; // ticks between two thinks of a running raid
const PER_S = 20 / STEP; // thinks per second

const raids = new Map(); // queen id -> the running raid
const raidOfRaider = new Map(); // raider entity id -> its raid
const called = new Map(); // colony ant id -> tick until which it answers the Alarm Scent (outside raids)
const nearThinks = new Map(); // queen id -> colony thinks in a row with the owner near and a raid due

// ---- [defenses hook] nest doors and walls (scripts/defenses.js) ----------------------------------
// defenses.js fills these in with setRaidDefenses. With no door and no walls bought every answer is
// "no change" (as below), and raids run exactly as they always did.
//   doorShut(queen)           a door stands at the bottom of the tunnel (so raiders cannot walk in)
//   digSlow(queen)            raiders need this many times longer to dig themselves into the nest
//   sendToDoor(queen, raider) true = the walls are too hard: it put the raider in front of the door instead
//   line(queen)               words for the end of the raid line (" · Door 60%")
const defenses = { doorShut: () => false, digSlow: () => 1, sendToDoor: () => false, line: () => "" };
export const setRaidDefenses = (fns) => Object.assign(defenses, fns);

// ---- small helpers ----------------------------------------------------------------------
const mid = (p, up = 0) => ({ x: p.x + 0.5, y: p.y + up, z: p.z + 0.5 });
const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n));
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const num = (queen, name, fallback) => queen.getDynamicProperty(`ants:${name}`) ?? fallback;
const put = (queen, name, value) => queen.setDynamicProperty(`ants:${name}`, value);
const json = (text, fallback) => {
  try {
    return typeof text === "string" ? JSON.parse(text) : fallback;
  } catch {
    return fallback;
  }
};
function entity(id) {
  try {
    const e = world.getEntity(id);
    return e?.isValid ? e : undefined;
  } catch {
    return undefined;
  }
}
function health(e) {
  try {
    const h = e.getComponent("minecraft:health");
    return h ? { now: h.currentValue, max: h.effectiveMax, part: h.currentValue / (h.effectiveMax || 1), set: (v) => h.setCurrentValue(v) } : undefined;
  } catch {
    return undefined;
  }
}
function puff(dim, id, p, count = 6, spread = 0.4) {
  for (let i = 0; i < count; i++) {
    particle(dim, id, { x: p.x + (Math.random() - 0.5) * 2 * spread, y: p.y + 0.2 + Math.random() * 0.6, z: p.z + (Math.random() - 0.5) * 2 * spread });
  }
}
function title(player, text, subtitle, stay = 60) {
  try {
    player.onScreenDisplay.setTitle(text, { subtitle, fadeInDuration: 5, stayDuration: stay, fadeOutDuration: 10 });
  } catch {}
}
function hear(player, id, options) {
  try {
    player.playSound(id, options);
  } catch {}
}
function peaceful() {
  try {
    return String(world.getDifficulty()).toLowerCase() === "peaceful";
  } catch {
    return false;
  }
}
const night = () => world.getTimeOfDay() > 13000 && world.getTimeOfDay() < 23000;
function exists(typeId) {
  try {
    return !!EntityTypes.get(typeId);
  } catch {
    return true;
  }
}

const getLog = (queen) => ({ won: {}, lost: 0, streak: 0, trophies: [], ...json(queen.getDynamicProperty("ants:raid_log"), {}) });
const setLog = (queen, log) => queen.setDynamicProperty("ants:raid_log", JSON.stringify(log));
/** Beetle Bash came in as raid 5, so a colony saved before that with raid 5 or 6 (antlion, anteater) unlocked moves one up. */
function upgradeSave(queen) {
  if ((queen.getDynamicProperty("ants:raid_ver") ?? 1) >= 2) return;
  const old = queen.getDynamicProperty("ants:raid_level");
  if (typeof old === "number" && old >= 5) queen.setDynamicProperty("ants:raid_level", old + 1);
  queen.setDynamicProperty("ants:raid_ver", 2);
}
const raidLevel = (queen) => {
  upgradeSave(queen);
  return clamp(Math.floor(num(queen, "raid_level", 1)), 1, RAIDS.length);
};
const strikeLevel = () => RAID_BY_KEY.antlion.tier;
const raidsOn = (queen) => num(queen, "raids_on", true) !== false;
const gentle = (queen) => num(queen, "raid_gentle", true) !== false;

/** Has this colony won this raid at least once (it has the trophy)? */
export function raidWon(queen, key) {
  return !!queen?.isValid && getLog(queen).trophies.includes(key);
}

// Bonus raids from other files (the Ultimate Bug Rumble, scripts/rumble.js) get a button on the Raids page:
// addBonusRaid({ label: (player, queen) => text, unlocked: (player, queen) => bool, locked: "why", run: (player, queen) => {} })
const bonusRaids = [];
export const addBonusRaid = (entry) => bonusRaids.push(entry);

/** Is this player's nest being raided right now? (The Home Trail tool asks.) */
export function raidActive(player) {
  const queen = queenOf(player);
  return !!queen && raids.has(queen.id);
}

/** Everybody who should see and hear this raid: players near the door, and always the owner. */
function audience(rt) {
  const owner = ownerOf(rt.queen);
  const out = rt.dim.getPlayers({ location: rt.exitMid, maxDistance: R.HEAR });
  if (owner && owner.dimension.id === rt.dim.id && !out.some((p) => p.id === owner.id)) out.push(owner);
  return out;
}

// ---- where raiders appear ---------------------------------------------------------------
/** Solid ground with room above it, `distance` blocks from the door in direction `angle`. */
function raidSpot(dim, exit, angle, distance) {
  const x = Math.floor(exit.x + 0.5 + Math.cos(angle) * distance) + 0.5;
  const z = Math.floor(exit.z + 0.5 + Math.sin(angle) * distance) + 0.5;
  try {
    const hit = dim.getBlockFromRay({ x, y: exit.y + 10, z }, { x: 0, y: -1, z: 0 }, { maxDistance: 20, includePassableBlocks: false, includeLiquidBlocks: true });
    const ground = hit?.block;
    if (!ground || ground.isLiquid || ground.typeId.startsWith("ants:")) return undefined;
    if (Math.abs(ground.y + 1 - exit.y) > 5) return undefined;
    for (const up of [1, 2]) {
      const b = ground.above(up);
      if (!b || b.isLiquid || (!b.isAir && b.isSolid !== false)) return undefined;
    }
    return { x, y: ground.y + 1, z };
  } catch {
    return undefined;
  }
}

/** Three spots on an arc around the raid's direction. Never fails: the last resort is right by the door. */
function pickSpots(rt, near = R.SPOT_NEAR, far = R.SPOT_FAR) {
  const exit = rt.nest.exit;
  // first make sure "over there" is somewhere raiders can stand at all
  for (let turn = 0; turn < 8 && !raidSpot(rt.dim, exit, rt.bearing, near); turn++) rt.bearing += Math.PI / 4;
  const out = [];
  for (const offset of [0, -25, 25]) {
    const angle = rt.bearing + (offset * Math.PI) / 180;
    let spot;
    for (const d of [near + Math.random() * (far - near), near, 10, 8]) {
      for (const twist of [0, 0.3, -0.3, 0.6, -0.6]) {
        spot = raidSpot(rt.dim, exit, angle + twist, d);
        if (spot) break;
      }
      if (spot) break;
    }
    out.push(spot ?? { x: exit.x + 0.5 + Math.cos(angle) * 4, y: exit.y, z: exit.z + 0.5 + Math.sin(angle) * 4 });
  }
  return out;
}

// ---- the alarm: every ant comes ----------------------------------------------------------
function rallyAnt(ant) {
  try {
    called.delete(ant.id);
    ant.triggerEvent("ants:rally_start");
    ant.addTag("ants_rally");
    return true;
  } catch {
    return false;
  }
}

function standDown(ant) {
  try {
    ant.removeTag("ants_rally");
    ant.triggerEvent("ants:rally_end");
    // (a moment later, so "the alarm is over" has landed before the ant is told its job again)
    later(2, () => {
      if (!ant.isValid) return;
      if (ant.hasTag("ants_swarm")) ant.triggerEvent("ants:follow");
      else resumeJob(ant);
    });
  } catch {}
}

/** Free spots on the far side of the door (the near side is the mound around the hole). */
function doorCells(rt) {
  const { exit, f, r } = rt.nest;
  const out = [];
  for (const [ff, rr] of [[1, 0], [1, -1], [1, 1], [2, -1], [2, 1], [3, 0], [2, -2], [2, 2], [3, -1], [3, 1]]) {
    const p = { x: exit.x + ff * f.x + rr * r.x, y: exit.y, z: exit.z + ff * f.z + rr * r.z };
    try {
      if (rt.dim.getBlock(p)?.isAir) out.push(p);
    } catch {}
  }
  return out.length ? out : [exit];
}

/** Rally the ants that missed the alarm, and pop the ones that are far away to the door. Returns how many are rallied. */
function sweep(rt) {
  const owner = ownerOf(rt.queen);
  const statue = colonyLevel(rt.queen, "statue");
  const cells = doorCells(rt);
  let n = 0;
  for (const ant of colonyAnts(rt.queen)) {
    try {
      if (!ant.hasTag("ants_rally")) rallyAnt(ant);
      n++;
      if (dist(ant.location, rt.exitMid) > R.SWEEP_FAR && (!owner || owner.dimension.id !== rt.dim.id || dist(ant.location, owner.location) > R.SWEEP_FAR_OWNER)) {
        ant.teleport(mid(cells[n % cells.length], 0.05));
        sound(ant, "random.pop", { pitch: 1.4, volume: 0.5 });
      }
      // the alarm scent makes them brave, and a Guard Statue braver still
      const strength = R.BRAVE + (statue >= 2 ? 1 : 0);
      if (strength > 0) effect(ant, "strength", R.SWEEP * 20 + 60, strength - 1);
      if (statue >= 3) effect(ant, "resistance", R.SWEEP * 20 + 60, 0);
    } catch {}
  }
  rt.rallied = n;
  return n;
}

/** Bring the player to the nest door (and the ants standing around them). */
function tunnelHome(player, rt) {
  const cells = doorCells(rt);
  const from = { ...player.location };
  const friends = player.dimension.id === rt.dim.id ? colonyAnts(rt.queen).filter((a) => dist(a.location, from) <= 12) : [];
  try {
    player.teleport(mid(cells[0]), { dimension: rt.dim, keepVelocity: false });
  } catch {
    return false;
  }
  later(4, () => {
    friends.forEach((ant, i) => {
      try {
        if (ant.isValid) ant.teleport(mid(cells[(i + 1) % cells.length], 0.05));
      } catch {}
    });
    sound(player, "dig.gravel", { pitch: 0.9 });
  });
  actionBar(player, "§aYou tunnel home to the nest door!");
  return true;
}

/**
 * The Alarm Scent tool. In a raid: stragglers pop to the door and every defender charges (speed, strength).
 * Outside a raid: your guards (every ant with the best scent) run to YOU and fight beside you for a while.
 * Returns how many ants answered.
 */
export function soundAlarm(player, stats) {
  const queen = queenOf(player);
  if (!queen) {
    actionBar(player, "§eYour ants are too far away to smell the alarm.");
    return 0;
  }
  const ticks = Math.round((stats.seconds ?? 15) * 20);
  const rt = raids.get(queen.id);
  let n = 0;
  if (rt) {
    sweep(rt);
    for (const ant of colonyAnts(queen)) {
      effect(ant, "speed", ticks, Math.max(1, stats.speed ?? 0) - 1);
      if (stats.strength > 0) effect(ant, "strength", ticks, stats.strength - 1);
      n++;
    }
    sound(player, "raid.horn", { pitch: 1.3, volume: 0.6 });
    actionBar(player, `§cCharge! §f${n} ants fight harder.`);
    return n;
  }
  const until = system.currentTick + ticks;
  for (const ant of colonyAnts(queen)) {
    try {
      if (ant.hasTag("ants_swarm")) continue; // the swarm is with you anyway
      if (ant.dimension.id !== player.dimension.id || dist(ant.location, player.location) > (stats.range ?? 16)) continue;
      if (!stats.everyone && jobOf(ant) !== JOB.GUARD) continue;
      ant.triggerEvent("ants:rally_me");
      ant.addTag("ants_rally");
      called.set(ant.id, until);
      if (stats.speed > 0) effect(ant, "speed", ticks, stats.speed - 1);
      if (stats.strength > 0) effect(ant, "strength", ticks, stats.strength - 1);
      n++;
    } catch {}
  }
  sound(player, "raid.horn", { pitch: 1.6, volume: 0.5 });
  if (n) actionBar(player, `§6To me! §f${n} ant${n > 1 ? "s are" : " is"} coming.`);
  else actionBar(player, stats.everyone ? "§7No ants close enough to smell it." : "§7No guards close enough to smell it. (Make an ant a Guard!)");
  return n;
}
onToolUse("scent", (player, level, stats) => soundAlarm(player, stats) > 0);

// ---- starting a raid ----------------------------------------------------------------------
function ownerNear(owner, nest, dim) {
  if (!owner || !owner.isValid || owner.dimension.id !== dim.id) return false;
  const exit = nest.exit;
  try {
    if (health(owner)?.now <= 0) return false;
  } catch {}
  return flat(owner.location, mid(exit)) <= R.OWNER_NEAR && Math.abs(owner.location.y - exit.y) <= R.OWNER_NEAR_UP;
}

/** Which raid comes next by itself: any unlocked one, most likely the newest. */
function pickRaid(queen) {
  const log = getLog(queen);
  let top = raidLevel(queen);
  if (log.easier) top = Math.min(top, log.easier); // after a loss: one step easier
  const can = RAIDS.filter((r) => r.tier <= top && available(r, true) === undefined);
  if (!can.length) return undefined;
  const newest = Math.max(...can.map((r) => r.tier));
  const bag = [];
  for (const r of can) for (let i = 0; i < (r.tier === newest ? 3 : 1); i++) bag.push(r);
  return bag[Math.floor(Math.random() * bag.length)].key;
}

/** Why this raid cannot run right now (undefined = it can). */
function available(row, automatic) {
  if (row.kind === "spiders") {
    if (peaceful()) return "Spiders stay away on Peaceful.";
    if (automatic && !night()) return "Spiders only come at night.";
  }
  if (row.kind === "beetles") {
    if (peaceful()) return "Beetles stay away on Peaceful.";
    if (!exists("ants:beetle")) return "Beetles are not in this world yet.";
  }
  if (row.kind === "antlion" && !exists("ants:antlion")) return "The antlion is not in this world yet.";
  if (row.kind === "anteater" && !exists("ants:anteater")) return "The anteater is not in this world yet.";
  return undefined;
}

/**
 * Start a raid on this queen's nest. by = "auto" (the surprise timer), "guide" (the player asked) or "cmd".
 * Returns { ok: true } or { ok: false, why: "words for the player" }.
 */
export function startRaid(queen, key, by = "cmd") {
  const row = RAID_BY_KEY[key];
  const nest = queen?.isValid && nestRecord(queen);
  if (!row) return { ok: false, why: `No raid called "${key}".` };
  if (!nest) return { ok: false, why: "No nest here." };
  if (raids.has(queen.id)) return { ok: false, why: "A raid is already going on!" };
  const why = available(row, by === "auto");
  if (why) return { ok: false, why };
  const dim = queen.dimension;
  const owner = ownerOf(queen);
  const workers = colonyAnts(queen).filter((a) => !a.hasTag("ants_swarm"));
  if (by !== "cmd") {
    if (!ownerNear(owner, nest, dim)) return { ok: false, why: "Stand near your nest door first." };
    if (workers.length < R.MIN_ANTS) return { ok: false, why: `Your colony needs ${R.MIN_ANTS} ants before raiders dare to come.` };
    if (row.tier > raidLevel(queen)) return { ok: false, why: "You have not met these raiders yet." };
  }
  if (by === "guide") {
    const rest = num(queen, "raid_rest", 0);
    if (rest > 0) return { ok: false, why: `Your ants are resting (${Math.ceil(rest / 60)} min).` };
  }
  for (const other of raids.values()) {
    if (other.dim.id === dim.id && dist(other.exitMid, mid(nest.exit)) < R.OTHER_RAID) return { ok: false, why: "Another nest close by is being raided." };
  }

  const log = getLog(queen);
  const size = clamp(workers.length, R.MIN_ANTS, 15);
  const strike = row.key === "scouts" && raidLevel(queen) >= strikeLevel();
  const mine = queen.getDynamicProperty("ants:kind") ?? speciesOf(queen)?.key;
  const pick = strike ? STRIKE : row;
  const statue = colonyLevel(queen, "statue");
  const rt = {
    queen, queenId: queen.id, dim, nest, exitMid: mid(nest.exit), row, by, strike,
    name: pick.name, coming: pick.coming,
    sp: pick.sp === mine ? pick.alt : pick.sp, // never your own kind: those are friends
    state: "warning", age: 0, total: 0, wave: 0, waves: row.waves.length,
    warning: by === "auto" ? (statue >= 1 ? R.WARNING_STATUE : R.WARNING) : R.WARNING_ASKED,
    size, k: 0.5 + size / 10, mercy: log.streak <= -2 ? R.MERCY : 1,
    queue: [], ids: new Map(), bearing: Math.random() * Math.PI * 2, spots: [],
    killed: 0, fled: 0, stolen: 0, dug: 0, lastDig: -999, farSteps: 0, rallied: 0, atDoor: 0, status: "",
    foodStart: getFood(queen), limit: clamp(Math.floor(getFood(queen) * R.STEAL_PART), R.STEAL_MIN, R.STEAL_MAX),
    roster: new Map(),
  };
  rt.spots = pickSpots(rt);
  raids.set(queen.id, rt);
  put(queen, "raid", JSON.stringify({ type: key, by }));
  bringBack(queen); // (ants still on their way back from the last raid are back right now)
  nearThinks.delete(queen.id);

  // --- the alarm
  health(queen)?.set(health(queen).max);
  for (const ant of workers) {
    rt.roster.set(ant.id, { job: jobOf(ant) ?? 0, pin: ant.getDynamicProperty("ants:pin") === true, name: ant.nameTag || "", dead: false });
  }
  sweep(rt);
  sound({ dimension: dim, location: rt.exitMid }, "raid.horn", { volume: 1 });
  for (const p of audience(rt)) {
    hear(p, "raid.horn", { volume: 0.8 });
    title(p, "§cRAID!", `§e${rt.coming} Get to the nest!`);
  }
  if (owner) {
    tell(owner, `§c§lRaid!§r §e${rt.name}§r: all your ants are running to the nest door. §7${row.fact}`);
    try {
      owner.startItemCooldown("ants_army", 0); // an army ant can call the swarm at once
    } catch {}
  }
  return { ok: true };
}

// ---- raiders ---------------------------------------------------------------------------------
function buildWave(rt, n) {
  const row = rt.row;
  const base = row.waves[n - 1];
  const out = [];
  if (row.kind === "assault" || row.kind === "thieves") {
    const count = Math.max(1, Math.round(base * rt.k * rt.mercy * (rt.strike ? STRIKE.size : 1)));
    for (let i = 0; i < count; i++) out.push({ kind: "ant", sp: rt.sp, thief: row.kind === "thieves", strike: rt.strike, tough: (rt.strike ? STRIKE.tough : row.tough) ?? 1, spot: row.column ? 0 : i % 3 });
    if (row.captain && n === rt.waves) out.push({ kind: "ant", sp: rt.sp, captain: true, spot: 0 });
  } else if (row.kind === "spiders") {
    const k = Math.min(rt.k, 1.5) * rt.mercy;
    const spiders = base[0] ? clamp(Math.round(base[0] * k), 1, R.MAX_SPIDERS) : 0;
    const cave = base[1] ? clamp(Math.round(base[1] * k), 1, R.MAX_CAVE_SPIDERS) : 0;
    for (let i = 0; i < spiders; i++) out.push({ kind: "spider", spot: i % 3 });
    for (let i = 0; i < cave; i++) out.push({ kind: "cave", spot: (i + 1) % 3 });
  } else if (row.kind === "beetles") {
    const count = clamp(Math.round(base * Math.min(rt.k, 1.5) * rt.mercy), 1, R.MAX_BEETLES);
    for (let i = 0; i < count; i++) out.push({ kind: "beetle", spot: i % 3 });
    if (row.king && n === rt.waves) out.push({ kind: "beetle", king: true, spot: 0 });
  } else if (row.kind === "antlion") {
    const count = n === 1 ? 1 : rt.size >= 12 ? 3 : 2;
    for (let i = 0; i < count; i++) out.push({ kind: "antlion", spot: i % 3 });
  } else out.push({ kind: "anteater", spot: 0 });
  return out;
}

function startWave(rt, n) {
  rt.state = "wave";
  rt.wave = n;
  rt.age = 0;
  rt.atDoor = 0;
  if (rt.row.kind === "antlion") rt.spots = pickSpots(rt, 8, 10);
  else if (rt.row.kind === "anteater") rt.spots = pickSpots(rt, 14, 15);
  else if (n > 1) rt.spots = pickSpots(rt);
  rt.queue = buildWave(rt, n);
  const kind = rt.row.kind;
  const at = { dimension: rt.dim, location: rt.exitMid };
  if (kind === "antlion" || kind === "anteater") sound(at, "mob.ravager.roar", { pitch: kind === "anteater" ? 1.4 : 0.8, volume: 1 });
  else if (kind === "spiders") sound(at, "mob.spider.say", { volume: 1 });
  else if (kind === "beetles") sound(at, "mob.irongolem.walk", { pitch: 0.5, volume: 1 });
  else sound(at, "raid.horn", { pitch: 0.8, volume: 1 });
  for (const p of audience(rt)) actionBar(p, `§cWave ${n} of ${rt.waves}!`);
}

const SIZE_OF = (rt) => (rt.size < 7 ? 1 : rt.size < 12 ? 2 : 3);

function spawnRaider(rt, what) {
  const base = rt.spots[what.spot] ?? rt.spots[0];
  const spot = { x: base.x + (Math.random() - 0.5) * 0.8, y: base.y + 0.1, z: base.z + (Math.random() - 0.5) * 0.8 };
  let e;
  if (what.kind === "ant") e = rt.dim.spawnEntity("ants:ant", spot, { spawnEvent: `ants:raider_${what.sp}` });
  else if (what.kind === "spider") e = rt.dim.spawnEntity("minecraft:spider", spot);
  else if (what.kind === "cave") e = rt.dim.spawnEntity("minecraft:cave_spider", spot);
  else if (what.kind === "beetle") e = rt.dim.spawnEntity("ants:beetle", spot, { spawnEvent: what.king ? "ants:king" : "ants:raider" });
  else e = rt.dim.spawnEntity(`ants:${what.kind}`, base, { spawnEvent: `ants:size_${SIZE_OF(rt)}` });
  e.addTag("ants_raider");
  e.setDynamicProperty("ants:raid_of", rt.queenId);
  const rec = { ...what, born: rt.total, door: undefined, busy: -999, step: what.thief ? "in" : undefined, t: 0, loot: 0, next: rt.total };
  rt.ids.set(e.id, rec);
  raidOfRaider.set(e.id, rt);
  if (what.thief) later(2, () => e.triggerEvent("ants:go_thief_in"));
  if (what.captain) {
    e.nameTag = "Army Ant Captain";
    effect(e, "resistance", 12000, 0);
    effect(e, "strength", 12000, 0);
  }
  if (what.strike) effect(e, "resistance", 12000, 0);
  if (what.king) e.nameTag = "Beetle King";
  if (what.kind === "ant" && what.tough < 1 && !what.captain) {
    // (a few ticks later, and once more for a slow game: a new ant only gets its kind's health after it appears)
    for (const wait of [3, 12]) {
      later(wait, () => {
        const h = health(e);
        const most = h && Math.max(2, Math.round(h.max * what.tough));
        if (h && h.now > most) h.set(most);
      });
    }
  }
  puff(rt.dim, "minecraft:large_explosion", spot, 1, 0.1);
  return e;
}

/** The raiders of this raid that are around right now: [[entity, record], ...]. Forgets the ones that are gone. */
function alive(rt) {
  const out = [];
  for (const [id, rec] of rt.ids) {
    const e = entity(id);
    if (e) out.push([e, rec]);
    else forget(rt, id);
  }
  return out;
}

function forget(rt, id) {
  rt.ids.delete(id);
  raidOfRaider.delete(id);
}

/** A raider leaves in a puff (it is not beaten: no kill points). */
function leave(rt, e) {
  try {
    puff(e.dimension, "minecraft:basic_smoke_particle", e.location, 6, 0.3);
    forget(rt, e.id);
    e.remove();
  } catch {}
}

// ---- thieves ----------------------------------------------------------------------------------
function thiefStep(rt, e, rec, step) {
  rec.step = step;
  rec.t = 0;
  e.triggerEvent(`ants:go_thief_${step}`);
}

function thiefGrabs(rt, e, rec) {
  const take = clamp(getFood(rt.queen) - R.FOOD_FLOOR, 0, R.STEAL);
  if (take > 0) {
    addFood(rt.queen, -take);
    rec.loot = take;
    rt.stolen += take;
    try {
      e.setProperty("ants:carry", 1);
    } catch {}
    sound(e, "random.pop", { pitch: 0.7, volume: 0.6 });
  }
  thiefStep(rt, e, rec, "out");
  if (rt.stolen >= rt.limit) finish(rt, "lost");
}

/** A thief drops what it carries (it was bitten by a player, or beaten). The food goes back into the store. */
function thiefDrops(rt, e, rec) {
  if (!rec.loot) return;
  const back = rec.loot;
  rec.loot = 0;
  rt.stolen = Math.max(0, rt.stolen - back);
  addFood(rt.queen, back);
  const owner = ownerOf(rt.queen);
  if (owner) actionBar(owner, `§aGot it back! +${back} food`);
  try {
    if (e?.isValid) e.setProperty("ants:carry", 0);
  } catch {}
}

function thiefThink(rt, e, rec) {
  // [defenses hook] a thief that cannot reach the food digs through the wall: tough walls make that slower
  if (++rec.t < R.THIEF_STUCK * PER_S * (rec.step === "pile" ? defenses.digSlow(rt.queen) : 1)) return;
  // it cannot get on: help it along
  const { nest } = rt;
  try {
    if (rec.step === "in") {
      e.teleport(mid(nest.exit, 0.05));
      thiefStep(rt, e, rec, "pile");
    } else if (rec.step === "pile") {
      if (defenses.sendToDoor(rt.queen, e)) {
        rec.t = 0; // [defenses hook] (walls nobody digs through: back to the door with it)
        return;
      }
      e.teleport(mid({ x: nest.pile.x + nest.f.x, y: nest.pile.y, z: nest.pile.z + nest.f.z }, 0.05));
      thiefGrabs(rt, e, rec);
    } else {
      rt.fled++;
      leave(rt, e);
    }
  } catch {}
}

world.afterEvents.dataDrivenEntityTrigger.subscribe(
  (ev) => {
    try {
      const e = ev.entity;
      const rt = e?.isValid && raidOfRaider.get(e.id);
      const rec = rt && rt.ids.get(e.id);
      if (!rec) return;
      if (ev.eventId === "ants:ev_raider_door") rec.door ??= rt.total;
      else if (ev.eventId === "ants:ev_thief_door" && rec.step === "in") thiefStep(rt, e, rec, "pile");
      else if (ev.eventId === "ants:ev_thief_grab" && rec.step === "pile") thiefGrabs(rt, e, rec);
      else if (ev.eventId === "ants:ev_thief_gone" && rec.step === "out") {
        rt.fled++; // it got away with its loot
        leave(rt, e);
      }
    } catch (e) {
      console.warn(`[ants] raid event ${ev.eventId} failed: ${e}`);
    }
  },
  { entityTypes: ["ants:ant"], eventTypes: ["ants:ev_raider_door", "ants:ev_thief_door", "ants:ev_thief_grab", "ants:ev_thief_gone"] },
);

// ---- the bosses ---------------------------------------------------------------------------------
function defendersNear(rt, at, range) {
  const out = [];
  try {
    for (const ant of rt.dim.getEntities({ type: "ants:ant", tags: ["ants_colony"], location: at, maxDistance: range })) out.push(ant);
    for (const p of rt.dim.getPlayers({ location: at, maxDistance: range })) {
      if (isAnt(p) && String(p.getGameMode()).toLowerCase() !== "creative" && String(p.getGameMode()).toLowerCase() !== "spectator") out.push(p);
    }
  } catch {}
  return out;
}

/** The antlion flicks sand at up to two defenders: a little hurt, slow feet, and a tug towards its jaws. */
function sandFlick(rt, lion) {
  const from = lion.location;
  const targets = defendersNear(rt, from, R.FLICK_RANGE).filter((d) => dist(d.location, from) >= 3);
  for (let i = targets.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [targets[i], targets[j]] = [targets[j], targets[i]];
  }
  for (const victim of targets.slice(0, 2)) {
    try {
      const to = victim.location;
      const d = flat(to, from) || 1;
      for (let s = 1; s <= 6; s++) {
        particle(rt.dim, "minecraft:basic_crit_particle", { x: from.x + ((to.x - from.x) * s) / 6, y: from.y + 0.5 + Math.sin((s / 6) * Math.PI), z: from.z + ((to.z - from.z) * s) / 6 });
      }
      victim.applyDamage(1, { cause: EntityDamageCause.entityAttack, damagingEntity: lion });
      effect(victim, "slowness", 40, 1);
      victim.applyKnockback({ x: ((from.x - to.x) / d) * R.FLICK_PULL, z: ((from.z - to.z) / d) * R.FLICK_PULL }, 0.25);
    } catch {}
  }
  if (targets.length) sound(lion, "dig.sand", { pitch: 0.7, volume: 1 });
}

function bossThink(rt, e, rec) {
  if (rec.kind === "antlion") {
    if (rt.age % (R.FLICK_EVERY * PER_S) === 0) sandFlick(rt, e);
    return;
  }
  // the anteater
  const h = health(e);
  if (h && h.part <= R.ANTEATER_ENOUGH) {
    // it has had enough: it runs away, and that counts as beaten
    rt.killed++;
    sound(e, "mob.ravager.hurt", { pitch: 1.5, volume: 1 });
    leave(rt, e);
    return;
  }
  if (rt.age % (R.SWIPE_EVERY * PER_S) === 0 && rt.age > 0) {
    try {
      e.triggerEvent("ants:swipe");
    } catch {}
  }
  if (dist(e.location, rt.exitMid) <= R.SLURP_RANGE) {
    rt.atDoor++;
    if (rt.atDoor % (R.SLURP_EVERY * PER_S) === 0 && getFood(rt.queen) > R.FOOD_FLOOR) {
      addFood(rt.queen, -1);
      rt.stolen++;
      sound(e, "random.drink", { pitch: 0.8, volume: 1 });
      later(12, () => sound(e, "random.burp", { pitch: 0.8, volume: 1 }));
    }
  }
}

// ---- one think of one raid (twice a second) ------------------------------------------------------
function statusLine(rt, raiders) {
  const kind = rt.row.kind;
  if (rt.state === "warning") return `§cRaid! §f${rt.name} §7in ${Math.max(0, Math.ceil(rt.warning - rt.age / PER_S))}s`;
  if (rt.state === "lull") return `§cRaid §f· wave ${rt.wave}/${rt.waves} beaten! §7Next wave in ${Math.max(0, Math.ceil(R.LULL - rt.age / PER_S))}s`;
  let line = `§cRaid §f· wave ${rt.wave}/${rt.waves} · ${raiders.length + rt.queue.length} left`;
  if (kind === "assault") line += ` · §eQueen ${Math.round((health(rt.queen)?.part ?? 1) * 100)}%`;
  else if (kind === "thieves" || kind === "anteater") line += ` · §eStolen ${rt.stolen}/${rt.limit}`;
  if (kind === "antlion" || kind === "anteater") {
    const boss = raiders[0] && health(raiders[0][0]);
    if (boss) line += ` · §6${kind === "antlion" ? "Antlion" : "Anteater"} ${Math.round(boss.part * 100)}%`;
  }
  const king = raiders.find(([, rec]) => rec.king);
  if (king && health(king[0])) line += ` · §6Beetle King ${Math.round(health(king[0]).part * 100)}%`;
  return line + defenses.line(rt.queen); // [defenses hook]
}

function compass(player, rt) {
  const to = { x: rt.exitMid.x - player.location.x, z: rt.exitMid.z - player.location.z };
  const far = Math.hypot(to.x, to.z);
  if (far <= 10) return "";
  const look = flatLook(player);
  const a = Math.atan2(look.x * to.z - look.z * to.x, look.x * to.x + look.z * to.z); // 0 = straight ahead, positive = to your right
  return ` §e${ARROWS[((Math.round(a / (Math.PI / 4)) % 8) + 8) % 8]} nest ${Math.round(far)}`;
}

function digIn(rt, raiders) {
  if (rt.total - rt.lastDig < R.DIG_IN_EVERY * PER_S) return;
  // [defenses hook] tough walls: digging in takes longer. A shut door: raiders that cannot walk in wander off
  // (they stand on the grass above the queen), so those dig too, wherever they are.
  const shut = defenses.doorShut(rt.queen);
  const wait = (rt.row.key === "scouts" ? R.DIG_IN_SCOUTS : R.DIG_IN) * PER_S * defenses.digSlow(rt.queen);
  const { nest } = rt;
  for (const [e, rec] of raiders) {
    if (rec.kind !== "ant" || rec.thief) continue;
    const since = rec.door ?? rec.born + R.DIG_IN_LOST * PER_S; // (never found the door: counts as there after a while)
    if (rt.total - since < wait) continue;
    if (rt.total - rec.busy < 6 * PER_S) continue; // it is in a fight: leave it there
    if (e.location.y < nest.exit.y - 1) continue; // already inside
    if (rec.door !== undefined && !shut && dist(e.location, rt.exitMid) > 5) continue; // went off to chase somebody
    if (defenses.sendToDoor(rt.queen, e)) {
      // [defenses hook] walls nobody digs through: it goes down the tunnel and chews on the door instead
      rec.door = rt.total;
      rt.lastDig = rt.total;
      return;
    }
    try {
      e.teleport(mid({ x: nest.c.x + 2 * nest.f.x, y: nest.c.y, z: nest.c.z + 2 * nest.f.z }, 0.05));
    } catch {
      continue;
    }
    rec.door = rt.total + 9999; // once is enough
    rt.lastDig = rt.total;
    rt.dug++;
    sound({ dimension: rt.dim, location: rt.exitMid }, "dig.gravel", { pitch: 0.8, volume: 1 });
    const owner = ownerOf(rt.queen);
    if (owner) tell(owner, "§cA raider dug into the nest!§r Protect the queen!");
    return;
  }
}

function queenInDanger(rt) {
  if (rt.row.kind !== "assault") return false;
  const h = health(rt.queen);
  return !!h && h.part <= R.QUEEN_SAFE;
}

function think(rt) {
  const queen = rt.queen;
  if (!queen.isValid) {
    finish(rt, "cancelled");
    return;
  }
  rt.age++;
  rt.total++;
  const owner = ownerOf(queen);
  const far = !owner || owner.dimension.id !== rt.dim.id || flat(owner.location, rt.exitMid) > R.OWNER_FAR;
  rt.farSteps = far ? rt.farSteps + 1 : 0;
  if (rt.farSteps >= R.OWNER_FAR_SECONDS * PER_S) {
    finish(rt, "cancelled");
    return;
  }
  const raiders = alive(rt);
  const seconds = rt.age / PER_S;
  const kind = rt.row.kind;

  if (rt.state === "warning") {
    if (rt.age % PER_S === 0) for (const s of rt.spots) puff(rt.dim, "minecraft:campfire_smoke_particle", s, 2, 0.3);
    if ([2, 4, 6].includes(seconds)) sound({ dimension: rt.dim, location: rt.exitMid }, "block.bell.hit", { volume: 1 });
    if (seconds >= rt.warning) startWave(rt, 1);
  } else if (rt.state === "lull") {
    if (seconds >= R.LULL) startWave(rt, rt.wave + 1);
  } else {
    // --- the next raider steps out (one per think, never too many at once)
    if (rt.queue.length && raiders.length < R.MAX_ALIVE) {
      const ants = raiders.filter(([, rec]) => rec.kind === "ant").length;
      if (rt.queue[0].kind !== "ant" || ants < R.MAX_ANTS_AT_ONCE) {
        const what = rt.queue.shift();
        try {
          const e = spawnRaider(rt, what);
          raiders.push([e, rt.ids.get(e.id)]);
        } catch (e) {
          console.warn(`[ants] raid: could not make a ${what.kind}: ${e}`);
        }
      }
    }
    // --- what each kind of raider does
    for (const [e, rec] of raiders) {
      try {
        if (rec.thief) thiefThink(rt, e, rec);
        else if (rec.kind === "antlion" || rec.kind === "anteater") bossThink(rt, e, rec);
      } catch {}
    }
    if (!raids.has(rt.queenId)) return; // (a thief just won the raid for the raiders)
    if (kind === "assault") digIn(rt, raiders);
    if (queenInDanger(rt) || ((kind === "thieves" || kind === "anteater") && rt.stolen >= rt.limit)) {
      finish(rt, "lost");
      return;
    }
    // --- a wave that drags on
    const left = alive(rt);
    if (kind === "antlion" && seconds >= R.ANTLION_TIME && left.length) {
      finish(rt, "escaped");
      return;
    }
    if (kind === "anteater" && left.length && (rt.atDoor >= R.ANTEATER_STAY * PER_S || seconds >= R.ANTEATER_TIME)) {
      finish(rt, "escaped");
      return;
    }
    if (kind === "assault" || kind === "thieves" || kind === "spiders" || kind === "beetles") {
      if (rt.age === R.WAVE_NUDGE * PER_S) {
        for (const [e, rec] of left) {
          if ((rec.kind !== "ant" && rec.kind !== "beetle") || dist(e.location, rt.exitMid) <= 16) continue;
          const spot = raidSpot(rt.dim, rt.nest.exit, rt.bearing, 6) ?? rt.exitMid;
          try {
            e.teleport(spot);
          } catch {}
        }
      }
      if (seconds >= (kind === "spiders" ? R.SPIDER_WAVE_END : kind === "beetles" ? R.BEETLE_WAVE_END : R.WAVE_END)) {
        for (const [e] of left) {
          rt.fled++;
          leave(rt, e);
        }
        rt.queue = [];
      }
    }
    // --- is the wave beaten?
    if (!rt.queue.length && alive(rt).length === 0) {
      if (rt.wave >= rt.waves) {
        finish(rt, "won");
        return;
      }
      rt.state = "lull";
      rt.age = 0;
      for (const p of audience(rt)) hear(p, "random.orb", { pitch: 0.8 });
    }
  }

  // --- once a second: the alarm scent over the door, and the raid line on everybody's screen
  if (rt.total % PER_S === 0) {
    puff(rt.dim, "minecraft:villager_angry", { x: rt.exitMid.x, y: rt.exitMid.y + 0.6, z: rt.exitMid.z }, 2, 0.5);
    const line = statusLine(rt, alive(rt));
    rt.status = line;
    for (const p of audience(rt)) statusBar(p, line + compass(p, rt));
  }
  if (rt.total % (R.SWEEP * PER_S) === 0) sweep(rt);
}

// ---- the end of a raid ------------------------------------------------------------------------
function finish(rt, result) {
  if (!raids.delete(rt.queenId)) return;
  const queen = rt.queen;
  for (const [e] of alive(rt)) leave(rt, e);
  for (const id of [...rt.ids.keys()]) forget(rt, id);
  if (!queen.isValid) return;
  for (const ant of colonyAnts(queen)) if (ant.hasTag("ants_rally")) standDown(ant);
  put(queen, "raid", undefined);

  const row = rt.row;
  const owner = ownerOf(queen);
  const log = getLog(queen);
  const people = audience(rt);
  const at = { dimension: rt.dim, location: rt.exitMid };
  let next = R.AFTER_CANCEL;
  delete log.easier;
  if (result === "won") {
    next = R.AFTER_WIN_MIN + Math.random() * (R.AFTER_WIN_MAX - R.AFTER_WIN_MIN);
    log.won[row.key] = (log.won[row.key] ?? 0) + 1;
    log.streak = Math.max(1, log.streak + 1);
    award(undefined, `raid_won_${row.prize}`);
    addFood(queen, row.food, owner);
    const newTrophy = !log.trophies.includes(row.key);
    if (newTrophy) {
      log.trophies.push(row.key);
      if (owner) {
        try {
          const left = owner.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(`ants:trophy_${row.key}`, 1));
          if (left) owner.dimension.spawnItem(left, owner.location);
        } catch {}
        tell(owner, `§6You won a trophy: §l${row.trophy}§r§6!§r Put it somewhere in your nest.`);
      }
    }
    const level = raidLevel(queen);
    if (row.tier + 1 > level && row.tier < RAIDS.length) {
      put(queen, "raid_level", row.tier + 1);
      if (owner) tell(owner, `§eNew raiders have heard of your colony: §l${RAIDS[row.tier].name}§r§e!`);
    }
    for (const p of people) {
      title(p, "§aYou saved the nest!", `§fAll ${rt.killed + rt.fled} raiders beaten`, 70);
      hear(p, "random.levelup", { pitch: 1.1 });
    }
    sound(at, "firework.launch", { volume: 1 });
    later(15, () => sound(at, "firework.twinkle", { volume: 1 }));
    puff(rt.dim, "minecraft:heart_particle", { x: queen.location.x, y: queen.location.y + 0.8, z: queen.location.z }, 6, 0.6);
  } else if (result === "lost") {
    next = R.AFTER_LOSS;
    log.lost++;
    log.streak = Math.min(-1, log.streak - 1);
    log.easier = Math.max(1, row.tier - 1);
    // the queen is shielded and healed at once
    effect(queen, "resistance", 600, 255);
    effect(queen, "regeneration", 600, 1);
    const h = health(queen);
    if (h && h.part < R.QUEEN_AFTER) h.set(Math.ceil(h.max * R.QUEEN_AFTER));
    sound(queen, "random.totem", { volume: 0.8 });
    puff(rt.dim, "minecraft:totem_particle", queen.location, 12, 0.8);
    let gone = rt.stolen;
    if (row.kind === "assault") {
      const food = getFood(queen);
      gone = clamp(Math.min(Math.ceil(food * R.LOSS_FOOD_PART), R.LOSS_FOOD_MAX), 0, Math.max(0, food - R.FOOD_FLOOR));
      if (gone > 0) addFood(queen, -gone);
    }
    for (const p of people) title(p, "§6The queen is safe!", `§7The raiders ran off with ${gone} food. Try again!`, 70);
  } else if (result === "escaped") {
    next = R.AFTER_LOSS;
    for (const p of people) title(p, "§eIt got away!", "§7Next time!", 50);
  } else {
    for (const p of people) actionBar(p, "§7The raiders gave up and went home.");
  }
  log.last = result;
  setLog(queen, log);
  put(queen, "raid_t", Math.round(next));
  if (rt.by === "guide") put(queen, "raid_rest", R.REST_ASKED);

  // ants that fell in the fight are back on their feet a little later
  saveFallen(queen, rt);
  later(R.FALLEN_BACK * 20, () => bringBack(queen));
}

function saveFallen(queen, rt) {
  const fallen = [...rt.roster.values()].filter((a) => a.dead).map((a) => ({ job: a.job, pin: a.pin, name: a.name }));
  put(queen, "raid_fallen", fallen.length ? JSON.stringify(fallen) : undefined);
}

function bringBack(queen) {
  if (!queen.isValid) return;
  const fallen = json(queen.getDynamicProperty("ants:raid_fallen"), []);
  put(queen, "raid_fallen", undefined);
  if (!fallen.length || !gentle(queen)) return;
  const nest = nestRecord(queen);
  if (!nest) return;
  fallen.forEach((rec, i) => {
    try {
      const r = (i % 3) - 1;
      const f = 1.2 - Math.floor(i / 3) * 0.8;
      const ant = spawnWorker(queen, { x: nest.c.x + 0.5 + nest.f.x * f + nest.r.x * r, y: nest.c.y, z: nest.c.z + 0.5 + nest.f.z * f + nest.r.z * r });
      if (rec.name) ant.nameTag = rec.name;
      later(5, () => {
        setJob(ant, rec.job, rec.pin);
        const h = health(ant);
        if (h) h.set(Math.max(1, Math.ceil(h.max / 2)));
        puff(ant.dimension, "minecraft:heart_particle", ant.location, 3, 0.3);
      });
    } catch (e) {
      console.warn(`[ants] raid: could not bring an ant back: ${e}`);
    }
  });
  const owner = ownerOf(queen);
  if (owner) tell(owner, `§a${fallen.length} hurt ant${fallen.length > 1 ? "s are" : " is"} back on ${fallen.length > 1 ? "their" : "her"} feet.`);
}

/** The game was closed (or the scripts restarted) in the middle of a raid: tidy up, nothing won, nothing lost. */
function afterRestart(queen) {
  put(queen, "raid", undefined);
  for (const ant of colonyAnts(queen)) if (ant.hasTag("ants_rally")) standDown(ant);
  const log = getLog(queen);
  log.last = "cancelled";
  setLog(queen, log);
  put(queen, "raid_t", R.AFTER_CANCEL);
  bringBack(queen);
}

// ---- things that happen to raiders, defenders and the queen ---------------------------------------
world.afterEvents.entityDie.subscribe((ev) => {
  try {
    const dead = ev.deadEntity;
    if (!dead) return;
    const rt = raidOfRaider.get(dead.id);
    if (rt) {
      const rec = rt.ids.get(dead.id);
      if (rec?.loot) thiefDrops(rt, undefined, rec);
      rt.killed++;
      forget(rt, dead.id);
      return;
    }
    if (dead.typeId !== "ants:ant" || !raids.size) return;
    for (const other of raids.values()) {
      const mine = other.roster.get(dead.id);
      if (!mine) continue;
      mine.dead = true;
      saveFallen(other.queen, other); // (saved at once, so closing the game cannot lose her)
    }
  } catch (e) {
    console.warn(`[ants] raid: a death went wrong: ${e}`);
  }
});

world.afterEvents.entityHurt.subscribe((ev) => {
  if (!raids.size) return;
  try {
    const hurt = ev.hurtEntity;
    const by = ev.damageSource?.damagingEntity;
    if (hurt.typeId === "ants:queen") {
      const rt = raids.get(hurt.id);
      if (rt && queenInDanger(rt)) finish(rt, "lost");
      return;
    }
    // a raider that is fighting stays where it is (see digIn)
    for (const e of [hurt, by]) {
      const rt = e && raidOfRaider.get(e.id);
      const rec = rt?.ids.get(e.id);
      if (rec) rec.busy = rt.total;
    }
    // a thief bitten by a player drops what it carries at once
    const rt = raidOfRaider.get(hurt.id);
    const rec = rt?.ids.get(hurt.id);
    if (rec?.loot && by?.typeId === "minecraft:player") thiefDrops(rt, hurt, rec);
  } catch {}
});

// you fell in the fight: back to the nest door when you wake up
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (ev.initialSpawn || !raids.size) return;
  later(10, () => {
    const queen = queenOf(ev.player);
    const rt = queen && raids.get(queen.id);
    if (rt) tunnelHome(ev.player, rt);
  });
});

// honey shared next to the queen during a raid heals her too
onHoney((player) => {
  const queen = queenOf(player);
  if (!queen || !raids.has(queen.id) || queen.dimension.id !== player.dimension.id || dist(queen.location, player.location) > 8) return;
  const h = health(queen);
  if (h) h.set(Math.min(h.max, h.now + 10));
});

// ---- the clocks -----------------------------------------------------------------------------------
system.runInterval(() => {
  if (raids.size) {
    for (const rt of [...raids.values()]) {
      try {
        think(rt);
      } catch (e) {
        console.warn(`[ants] raid think failed: ${e} ${e?.stack ?? ""}`);
      }
    }
  }
  if (called.size) {
    // ants that came for the Alarm Scent go back to work
    const now = system.currentTick;
    for (const [id, until] of [...called]) {
      if (now < until) continue;
      called.delete(id);
      const ant = entity(id);
      if (ant?.hasTag("ants_rally")) standDown(ant);
    }
  }
}, STEP);

// raiders that lost their raid (a crash, a queen that is gone) do not hang around
system.runInterval(() => {
  try {
    for (const e of world.getDimension("overworld").getEntities({ tags: ["ants_raider"] })) {
      if (!raidOfRaider.has(e.id)) e.remove();
    }
  } catch {}
}, 200);

// The surprise-raid timer: counted in colony seconds by the jobs code's slow colony think.
onColonyTick((queen, dt, ants, owner) => {
  if (raids.has(queen.id)) return;
  if (queen.getDynamicProperty("ants:raid")) {
    afterRestart(queen);
    return;
  }
  const rest = num(queen, "raid_rest", 0);
  if (rest > 0) put(queen, "raid_rest", Math.max(0, rest - dt));
  if (!raidsOn(queen) || ants.length < R.MIN_ANTS) return;
  const t = num(queen, "raid_t", R.FIRST_RAID) - dt;
  if (t > 0) {
    put(queen, "raid_t", t);
    return;
  }
  put(queen, "raid_t", 0);
  // due: it starts once the owner has been near the door for two thinks in a row
  const nest = nestRecord(queen);
  if (!nest || !ownerNear(owner, nest, queen.dimension)) {
    nearThinks.delete(queen.id);
    return;
  }
  const n = (nearThinks.get(queen.id) ?? 0) + 1;
  nearThinks.set(queen.id, n);
  if (n < 2) return;
  nearThinks.delete(queen.id);
  const key = pickRaid(queen);
  if (key) startRaid(queen, key, "auto");
});

registerColony({ raidActive });

// ---- the guide's Raids page -------------------------------------------------------------------------
async function raidsPage(player) {
  const queen = queenOf(player);
  if (!queen) {
    tell(player, "§eYour nest is too far away. Go home to your queen first.");
    return;
  }
  const rt = raids.get(queen.id);
  const log = getLog(queen);
  const level = raidLevel(queen);
  const on = raidsOn(queen);
  const wins = Object.values(log.won).reduce((a, b) => a + b, 0);
  let body = rt ? `§c§lRaid now: ${rt.name}!§r\n\n` : "";
  body +=
    "Sometimes enemies attack your nest. The alarm sounds and §levery ant§r runs to the nest door. Beat every wave to win Ant Points, food and a trophy.\n" +
    "Your queen is never lost, and ants that fall come back after the raid.\n\n" +
    `§lRaids won:§r ${wins}   §lTrophies:§r ${log.trophies.length}/${RAIDS.length}\n`;
  if (!rt && on) {
    const t = num(queen, "raid_t", R.FIRST_RAID);
    body += colonyAnts(queen).filter((a) => !a.hasTag("ants_swarm")).length < R.MIN_ANTS ? `§7Raiders leave a colony with fewer than ${R.MIN_ANTS} ants alone.§r\n` : t <= 60 ? "§7Your guards smell trouble coming...§r\n" : "§7All quiet for now.§r\n";
  }
  const form = new ActionFormData().title("Raids").body(body);
  const actions = [];
  if (rt) {
    form.button("Tunnel home!", "textures/ants/items/job_follow");
    actions.push(() => tunnelHome(player, rt));
  }
  for (const row of RAIDS) {
    if (row.tier > level) {
      form.button("§8???");
      actions.push(() => tell(player, "§7Win the raid before this one to find out who comes next."));
      continue;
    }
    const name = row.key === "scouts" && level >= strikeLevel() ? STRIKE.name : row.name;
    form.button(`Start: ${name}${log.trophies.includes(row.key) ? " §6★" : ""}\n§8won ${log.won[row.key] ?? 0} time${(log.won[row.key] ?? 0) === 1 ? "" : "s"}`, "textures/ants/items/job_guard");
    actions.push(() => {
      const res = startRaid(queen, row.key, "guide");
      if (!res.ok) tell(player, `§e${res.why}`);
    });
  }
  for (const bonus of bonusRaids) {
    if (!bonus.unlocked(player, queen)) {
      form.button("§8??? (bonus)");
      actions.push(() => tell(player, `§7${bonus.locked}`));
      continue;
    }
    form.button(bonus.label(player, queen), "textures/ants/items/job_guard");
    actions.push(() => bonus.run(player, queen));
  }
  form.button(`Surprise raids: ${on ? "§2ON" : "§4OFF"}`);
  actions.push(() => {
    put(queen, "raids_on", !on);
    tell(player, on ? "§eNo more surprise raids. You can still start one from this page." : "§aRaiders may now turn up by surprise (only while you are near your nest).");
  });
  const res = await form.show(player);
  if (res.canceled || res.selection === undefined || !queen.isValid) return;
  actions[res.selection]?.();
}

addGuideButton({
  label: (player) => (raidActive(player) ? "§cRaids (RAID NOW!)" : "Raids"),
  icon: "textures/ants/items/job_guard",
  show: (player) => typeof player.getDynamicProperty("ants:queen_id") === "string",
  run: (player) => raidsPage(player).catch((e) => console.warn(`[ants] raids page failed: ${e}`)),
});

// ---- commands ---------------------------------------------------------------------------------------
function facts(queen, player) {
  const rt = raids.get(queen.id);
  const h = health(queen);
  const log = getLog(queen);
  const ants = colonyAnts(queen);
  return {
    state: rt ? rt.state : "idle", type: rt ? rt.row.key : null, name: rt?.name ?? null, sp: rt?.sp ?? null, by: rt?.by ?? null,
    wave: rt?.wave ?? 0, waves: rt?.waves ?? 0, alive: rt ? alive(rt).length : 0, queued: rt?.queue.length ?? 0,
    killed: rt?.killed ?? 0, fled: rt?.fled ?? 0, stolen: rt?.stolen ?? 0, limit: rt?.limit ?? 0, dug: rt?.dug ?? 0,
    queen: h?.now ?? 0, queen_max: h?.max ?? 0, rallied: ants.filter((a) => a.hasTag("ants_rally")).length,
    fallen: rt ? [...rt.roster.values()].filter((a) => a.dead).length : json(queen.getDynamicProperty("ants:raid_fallen"), []).length,
    timer: Math.round(num(queen, "raid_t", R.FIRST_RAID)), rest: Math.round(num(queen, "raid_rest", 0)), level: raidLevel(queen),
    last: log.last ?? null, on: raidsOn(queen), gentle: gentle(queen), log, mercy: rt?.mercy ?? null, k: rt?.k ?? null,
    status: rt?.status ?? "", spots: rt ? rt.spots.map((s) => [Math.round(s.x * 10) / 10, s.y, Math.round(s.z * 10) / 10]) : [],
    raiders: rt ? alive(rt).map(([e, rec]) => ({ id: e.id, kind: rec.kind, step: rec.step ?? null, loot: rec.loot, door: rec.door !== undefined, spot: rec.spot })) : [],
    called: called.size, compass: rt && player ? compass(player, rt) : "",
  };
}

// /scriptevent ants:raid start [scouts|spiders|thieves|army|beetles|antlion|anteater] | stop | wave | win | lose | due
//                        | level <1-7> | on | off | gentle on|off | alarm | clear | status
addCommand("raid", (player, words) => {
  const queen = queenOf(player);
  if (!queen) {
    tell(player, "Your queen is not near.");
    return;
  }
  const rt = raids.get(queen.id);
  const [what, arg] = words;
  if (what === "start") {
    const res = startRaid(queen, arg ?? "scouts", "cmd");
    if (!res.ok) tell(player, res.why);
  } else if (what === "stop") {
    if (rt) finish(rt, "cancelled");
  } else if (what === "wave") {
    if (rt?.state === "wave") {
      for (const [e] of alive(rt)) leave(rt, e);
      rt.queue = [];
    } else if (rt) rt.age = 99999; // skip the waiting
  } else if (what === "win" || what === "lose") {
    if (rt) finish(rt, what === "win" ? "won" : "lost");
  } else if (what === "due") put(queen, "raid_t", 0);
  else if (what === "level") {
    upgradeSave(queen);
    put(queen, "raid_level", clamp(Number(arg) || 1, 1, RAIDS.length));
  } else if (what === "oldsave") {
    // (tests) pretend this colony was saved before Beetle Bash came in, with raid level <arg> (1-6)
    put(queen, "raid_ver", undefined);
    put(queen, "raid_level", clamp(Number(arg) || 1, 1, 6));
  } else if (what === "trophy") {
    // (tests) count a raid as won once without fighting it: its trophy, and the next raid unlocked
    const row = RAID_BY_KEY[arg];
    if (row) {
      const log = getLog(queen);
      if (!log.trophies.includes(row.key)) log.trophies.push(row.key);
      log.won[row.key] = (log.won[row.key] ?? 0) + 1;
      setLog(queen, log);
      if (row.tier + 1 > raidLevel(queen) && row.tier < RAIDS.length) put(queen, "raid_level", row.tier + 1);
    }
  }
  else if (what === "on" || what === "off") put(queen, "raids_on", what === "on");
  else if (what === "gentle") put(queen, "raid_gentle", arg !== "off");
  else if (what === "alarm") soundAlarm(player, { range: 48, seconds: 20, everyone: true, speed: 2, strength: 1 });
  else if (what === "home") {
    if (rt) tunnelHome(player, rt);
  } else if (what === "clear") {
    if (rt) finish(rt, "cancelled");
    try {
      for (const e of queen.dimension.getEntities({ tags: ["ants_raider"] })) e.remove();
    } catch {}
    put(queen, "raid_rest", 0);
  }
  const f = facts(queen);
  tell(player, `§7raid: ${f.state}${f.type ? ` ${f.type} wave ${f.wave}/${f.waves}, ${f.alive} here + ${f.queued} waiting` : ""} · level ${f.level} · next surprise in ${f.timer}s${f.on ? "" : " (off)"} · last: ${f.last ?? "-"}`);
});

// /scriptevent ants:debug rset WARNING 3   change one of the R numbers until the world is closed (tests)
addDebugCommand("rset", (player, words) => {
  if (words[0] in R) R[words[0]] = Number(words[1]);
});

addDebug("raid", (player) => {
  const queen = queenOf(player);
  return queen ? { loaded: true, ...facts(queen, player) } : { loaded: false };
});
