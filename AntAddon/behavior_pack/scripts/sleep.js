// Sleep: the Zz bar, the Resting Room and comfy beds.
//
// Every ant player has a Zz bar (0 to 100). It goes down slowly while you are awake. At zero you are
// too sleepy: you lose half a heart now and then until you sleep (it never takes your last heart).
// Two ways to fill it:
//   - sleep in a bed at night (a night's sleep fills it right up), or
//   - rest on a LEAF BED, any time of day. Leaf beds are in the Resting Room, a colony upgrade in the
//     Ant Shop: when it is bought the ants dig one more room next to the nursery (like the Drink Room).
// "Comfy Beds" (the Ant Shop again, two levels) make you rest faster in every bed, and the leaf beds
// in your Resting Room get a pillow and then a blanket.
//
// The prices are in tools/ants/shop.py (rows "rest_room" and "comfy_bed"), the beds' names and looks in
// tools/ants/sleep.py. Every other number is in the SL block just below.
//
// Other files can ask:  getSleep(player)  addSleep(player, points)  sleepIsOn()
//
// Saved on the player: ants:sleep (the bar), ants:sleep_seen (has had the first hint), ants:rest_room
//   (the id of the queen whose Resting Room they own, so the texts know about it far from the nest)
// Saved on the queen:  ants:rest_room (JSON: where the room is), ants:rest_comfy (how comfy its beds
//   look), ants:rest_stuck
// Saved on the world:  ants:sleep_off (true = nobody gets sleepy in this world)
import { world, system, BlockPermutation, BlockVolume } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { BED, JAR, BEDS, ROOM_KEY, COMFY_KEY } from "./sleep_table.js";
import { CURRENCY, UPGRADE_BY_KEY } from "./shop_table.js";
import { isAnt, actionBar, statusBar, tell, sound, particle, effect } from "./util.js";
import { nestRecord, queenOf, hasColony, nestWall, isNestWall, addNestShells } from "./colony.js";
import { onColonyTick } from "./jobs.js";
import { colonyLevel, ownedLevel, setUpgradeLevel, onUpgrade, openShop, priceFor } from "./shop.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";

// ---- things you can tune ----------------------------------------------------------------
// (seconds are real seconds; a Minecraft day is 20 minutes)
export const SL = {
  FULL: 100, // a full Zz bar
  AWAKE_MINUTES: 50, // minutes from a full bar to an empty one (50 = two and a half Minecraft days)
  SLEEPY: 30, // at this much left: "You're getting sleepy..."
  VERY_SLEEPY: 15, // at this much left: "You are SO sleepy!"
  REMIND_EVERY: 60, // seconds between reminders while you are very sleepy
  // at zero:
  HURT_EVERY: 8, // seconds between the little hurts
  HURT: 1, // how much each one hurts (1 = half a heart)
  HURT_FLOOR: 2, // being sleepy never takes you below this (2 = one heart), so it can't beat you by itself
  SLOW_AT_ZERO: 0, // 1 = also Slowness I while the bar is at zero (0 = no slowness)
  // filling it up (points per second; Comfy Beds multiply both, see shop.py):
  BED_PER_SECOND: 10, // lying in a real bed. When the night is over the bar is full anyway.
  REST_PER_SECOND: 2.5, // on or next to a leaf bed (2.5 = 40 seconds from empty to full)
  AFTER_RESPAWN: 40, // when you come back after being beaten the bar is at least this full
  // "well rested": after a good rest in a comfy bed you get extra hearts for a while
  WELL_RESTED_NEEDS: 30, // the rest must have filled at least this much of the bar
  WELL_RESTED_SECONDS: 60, // comfy level 1: 2 extra hearts for this long; level 2: 4 hearts for twice as long
  SPEED: 1, // how fast this clock runs (tests: 0 stops it)
};
const PIPS = 10; // how many little bars the Zz meter shows
// (the walls are whatever the rest of the nest is walled with right now: nestWall in colony.js)
const FLOOR = "minecraft:moss_block"; // soft and green, so you can see at once that this room is special
// Where the Resting Room may go, best first. Each is a direction out of the NURSERY, in the nest's own
// words (colony.js buildNest): f = towards the stairs, r = to the right. The first spot that has
// nothing of yours in it (no chests, none of the colony's own blocks) is used.
const SPOTS = [
  { f: 0, r: -1 }, // beyond the nursery, away from the queen
  { f: 1, r: 0 }, // on the nursery's stairs side
  { f: -1, r: 0 }, // on the nursery's rubbish-room side
];
// ---------------------------------------------------------------------------------------

let enabled = true; // the switch for the whole world (/scriptevent ants:sleep off)
const TOP_COMFY = BEDS.length - 1;
const states = new Map(); // player id -> what we remember while they are online (see stateOf)

// ---- small helpers ----------------------------------------------------------------------
const json = (text, fallback) => {
  try {
    return typeof text === "string" ? JSON.parse(text) : fallback;
  } catch {
    return fallback;
  }
};
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
}
const clamp = (n) => Math.max(0, Math.min(SL.FULL, n));
const round = (n) => Math.round(n * 1000) / 1000;
const isDay = () => world.getTimeOfDay() < 12000;

function stateOf(player) {
  let st = states.get(player.id);
  if (!st) {
    // band / pip: what the player was last told; resting: "bed", "leaf" or undefined; gained: Zz won in this rest
    st = { band: undefined, pip: undefined, resting: undefined, gained: 0, hurtIn: SL.HURT_EVERY, remindIn: 10, said: [], hits: 0 };
    states.set(player.id, st);
  }
  return st;
}

/** Everything this file tells a player goes through here (the last few lines are kept for the tests). */
function say(player, how, text) {
  const st = stateOf(player);
  st.said.push(text);
  if (st.said.length > 12) st.said.shift();
  if (how === "chat") tell(player, text);
  else if (how === "status") statusBar(player, text);
  else actionBar(player, text);
}

function note(player, pitch) {
  try {
    player.playSound("note.harp", { pitch, volume: 0.7 });
  } catch {}
}

// ---- the bar ------------------------------------------------------------------------------
/** How full the player's Zz bar is: 0 (too sleepy) to SL.FULL (wide awake). */
export function getSleep(player) {
  try {
    const n = player.getDynamicProperty("ants:sleep");
    return typeof n === "number" ? clamp(n) : SL.FULL;
  } catch {
    return SL.FULL;
  }
}

function setSleep(player, value) {
  const now = round(clamp(value));
  try {
    if (player.getDynamicProperty("ants:sleep") !== now) player.setDynamicProperty("ants:sleep", now);
  } catch {}
  return now;
}

/** Add to the player's Zz bar (a negative number makes them sleepier). Returns the new amount. */
export const addSleep = (player, points) => setSleep(player, getSleep(player) + points);

/** Is sleepiness switched on in this world? */
export const sleepIsOn = () => enabled;

/** 3 = fine, 2 = getting sleepy, 1 = very sleepy, 0 = the bar is empty. */
const bandOf = (value) => (value <= 0 ? 0 : value <= SL.VERY_SLEEPY ? 1 : value <= SL.SLEEPY ? 2 : 3);
const pipsOf = (value) => Math.max(0, Math.min(PIPS, Math.ceil((value / SL.FULL) * PIPS - 1e-6)));
const FEEL = ["too sleepy!", "SO sleepy", "getting sleepy"];
/** The bar in words. */
const feel = (value) => FEEL[bandOf(value)] ?? (value >= 70 ? "wide awake" : "a little tired");

/** The little picture of the bar: "Zz ||||||||||" (blue = fine, yellow = sleepy, orange = very sleepy, red = empty). */
export function meter(value) {
  const full = pipsOf(value);
  const colour = ["§c", "§6", "§e", "§b"][bandOf(value)];
  return `§9Zz ${colour}${"|".repeat(full)}§8${"|".repeat(PIPS - full)}§r`;
}

/** Sleepiness is for ants in Survival (and Adventure): not for humans, not in Creative, not for spectators. */
function counts(player) {
  if (!isAnt(player)) return false;
  try {
    const mode = String(player.getGameMode()).toLowerCase();
    return mode !== "creative" && mode !== "spectator";
  } catch {
    return true;
  }
}

// ---- comfy beds ---------------------------------------------------------------------------
/** 0 = plain beds, 1 = Comfy Beds, 2 = Super Comfy Beds (what this player bought in the Ant Shop). */
const comfyLevel = (player) => Math.max(0, Math.min(TOP_COMFY, ownedLevel(player, COMFY_KEY)));
/** How many times faster that level rests (the "value" numbers in shop.py). */
const comfyTimes = (level) => (level > 0 ? (UPGRADE_BY_KEY[COMFY_KEY]?.levels[level - 1]?.value ?? 1) : 1);

/** The leaf bed the player is on or right next to (one block every way, also diagonally), if any. */
function leafBedNear(player) {
  const dim = player.dimension;
  const l = player.location;
  const x = Math.floor(l.x), y = Math.floor(l.y + 0.01), z = Math.floor(l.z);
  for (const dy of [0, -1]) {
    for (let dx = -1; dx <= 1; dx++) {
      for (let dz = -1; dz <= 1; dz++) {
        const block = blockAt(dim, { x: x + dx, y: y + dy, z: z + dz });
        if (block?.typeId === BED) return block;
      }
    }
  }
  return undefined;
}

// ---- does this player have a Resting Room? (for the texts) ----------------------------------
function hasRoom(player) {
  try {
    const queen = queenOf(player);
    if (queen) return colonyLevel(queen, ROOM_KEY) > 0;
    const id = player.getDynamicProperty("ants:queen_id");
    return typeof id === "string" && player.getDynamicProperty("ants:rest_room") === id;
  } catch {
    return false;
  }
}

/** The owner remembers whether THIS queen's Resting Room is bought (the queen may be far away later). */
function remember(player, queen, unlocked) {
  try {
    const now = player.getDynamicProperty("ants:rest_room");
    if (unlocked && now !== queen.id) player.setDynamicProperty("ants:rest_room", queen.id);
    else if (!unlocked && now !== undefined) player.setDynamicProperty("ants:rest_room", undefined);
  } catch {}
}

const price = (key, level = 0) => UPGRADE_BY_KEY[key]?.levels[level]?.price ?? 0;
const whereToRest = (player) =>
  hasRoom(player)
    ? "Rest on a leaf bed in your Resting Room, or sleep in a bed at night."
    : "Sleep in a bed at night. (Or buy a Resting Room in the Ant Shop and rest any time.)";

// ---- one step of the clock for one player ---------------------------------------------------
function wellRested(player, level) {
  if (level <= 0) return;
  const seconds = SL.WELL_RESTED_SECONDS * level;
  effect(player, "absorption", seconds * 20, level - 1);
  say(player, "chat", `§dWell rested!§r Your ${BEDS[level].name} was so cosy that you get ${level * 2} extra hearts for a while.`);
}

function nowFull(player, st, level) {
  note(player, 1.6);
  say(player, "bar", `${meter(SL.FULL)} §aWide awake!`);
  if (st.gained >= SL.WELL_RESTED_NEEDS) wellRested(player, level);
  st.gained = 0;
}

/** The bar is empty: a little hurt, but never below SL.HURT_FLOOR. Returns how much it hurt. */
function hurt(player) {
  try {
    const health = player.getComponent("minecraft:health");
    const before = health.currentValue;
    const amount = Math.min(SL.HURT, before - SL.HURT_FLOOR);
    if (amount <= 0) return 0;
    // ("override": a hard shell or a Resistance drink can't change it, so the numbers above are exact)
    player.applyDamage(amount, { cause: "override" });
    if (health.currentValue > 0 && health.currentValue < SL.HURT_FLOOR) health.setCurrentValue(SL.HURT_FLOOR);
    return before - health.currentValue;
  } catch {
    return 0;
  }
}

/** `dt` seconds pass for this player: they get sleepier, or rest. */
function step(player, dt) {
  const st = stateOf(player);
  if (!enabled || !counts(player)) {
    st.resting = undefined;
    st.band = undefined; // (so nothing is announced the moment it is switched back on)
    return;
  }
  const start = getSleep(player);
  let value = start;
  const level = comfyLevel(player);
  const times = comfyTimes(level);
  const resting = player.isSleeping ? "bed" : leafBedNear(player) ? "leaf" : undefined;
  if (st.band === undefined) {
    st.band = bandOf(value);
    st.pip = pipsOf(value);
  }

  // waking up: if it is morning now you slept the night through, and the bar is full
  const woke = st.resting === "bed" && resting !== "bed";
  if (woke && isDay()) {
    st.gained += SL.FULL - value;
    value = SL.FULL;
  }
  if (resting && !st.resting) {
    st.gained = 0;
    if (value < SL.FULL) say(player, "bar", resting === "bed" ? `${meter(value)} §7Good night...` : `${meter(value)} §7You snuggle into the ${BEDS[level].name}...`);
  }
  st.resting = resting;

  if (resting) {
    const more = Math.min(SL.FULL - value, (resting === "bed" ? SL.BED_PER_SECOND : SL.REST_PER_SECOND) * times * dt);
    value += more;
    st.gained += more;
    if (more > 0 && value < SL.FULL) say(player, "status", `${meter(value)} §7Resting...${times > 1 ? ` §d(${BEDS[level].name}: ${times} times as fast)` : ""}`);
  } else if (!woke) {
    value -= (SL.FULL / (SL.AWAKE_MINUTES * 60)) * dt;
  }
  value = setSleep(player, value);

  if (start < SL.FULL && value >= SL.FULL) nowFull(player, st, level);

  // getting sleepier: a warning when the bar drops into a new colour, a peek at the bar for every bit lost
  const band = bandOf(value), pip = pipsOf(value);
  const warned = band < st.band && !resting;
  if (warned) {
    if (band === 2) {
      note(player, 0.9);
      say(player, "bar", `${meter(value)} §eYou're getting sleepy...`);
      say(player, "chat", `§eYou're getting sleepy...§r ${whereToRest(player)}`);
    } else if (band === 1) {
      note(player, 0.7);
      say(player, "bar", `${meter(value)} §6You are SO sleepy!`);
      say(player, "chat", `§6You are SO sleepy!§r ${whereToRest(player)}`);
    } else {
      note(player, 0.5);
      say(player, "bar", `${meter(value)} §cToo sleepy!`);
      say(player, "chat", `§cYou are too sleepy to go on!§r You lose a little health until you sleep. (Being sleepy never takes your last heart.) ${whereToRest(player)}`);
    }
    st.remindIn = SL.REMIND_EVERY;
  } else if (pip < st.pip && !resting) {
    say(player, "bar", `${meter(value)} §7${feel(value)}`);
    if (!player.getDynamicProperty("ants:sleep_seen")) {
      player.setDynamicProperty("ants:sleep_seen", true);
      say(player, "chat", `§9Zz§r Ants get sleepy too! Your §lZz bar§r goes down slowly while you are awake. ${whereToRest(player)} The Ant Guide has a §lSleep§r page.`);
    }
  }
  st.band = band;
  st.pip = pip;

  // very sleepy: a reminder now and then.  Empty: a little hurt now and then.
  if (band === 1 && !resting && !warned && (st.remindIn -= dt) <= 0) {
    st.remindIn = SL.REMIND_EVERY;
    say(player, "status", `${meter(value)} §6So sleepy... time for bed!`);
  }
  if (band > 0 || resting) {
    st.hurtIn = SL.HURT_EVERY;
    return;
  }
  if (SL.SLOW_AT_ZERO > 0) effect(player, "slowness", 60, SL.SLOW_AT_ZERO - 1);
  if ((st.hurtIn -= dt) > 0) return;
  st.hurtIn = SL.HURT_EVERY;
  if (hurt(player) > 0) st.hits++;
  say(player, "status", `${meter(0)} §cToo sleepy! Go to bed!`);
}

system.runInterval(() => {
  if (SL.SPEED <= 0) return;
  for (const player of world.getAllPlayers()) {
    try {
      step(player, SL.SPEED);
    } catch (e) {
      console.warn(`[ants] sleep step failed: ${e}`);
    }
  }
}, 20);

world.afterEvents.playerSpawn.subscribe((ev) => {
  if (ev.initialSpawn) return;
  // back after being beaten: never straight into "too sleepy" again
  try {
    if (getSleep(ev.player) < SL.AFTER_RESPAWN) setSleep(ev.player, SL.AFTER_RESPAWN);
    const st = stateOf(ev.player);
    st.band = undefined;
    st.resting = undefined;
  } catch {}
});
world.afterEvents.playerLeave.subscribe((ev) => states.delete(ev.playerId));
const readSwitch = () => {
  enabled = world.getDynamicProperty("ants:sleep_off") !== true;
};
world.afterEvents.worldLoad.subscribe(readSwitch);
try {
  readSwitch(); // (when the scripts are loaded again with /reload the world is already there)
} catch {}

// ---- digging the Resting Room ---------------------------------------------------------------
// Words used here: the room hangs on the nursery. T counts cells from the middle of the nursery
// outwards (the middle is 0, the nursery's wall is 3, the room's floor is 4 to 6, its far wall is 7)
// and SIDE counts left and right of that line (-1 to 1 is floor, -2 and 2 are walls).
function cells(nest, spot) {
  const mid = { x: nest.c.x - 6 * nest.r.x, y: nest.c.y, z: nest.c.z - 6 * nest.r.z }; // the middle of the nursery
  const dx = spot.f * nest.f.x + spot.r * nest.r.x;
  const dz = spot.f * nest.f.z + spot.r * nest.r.z;
  return (t, side, up = 0) => ({ x: mid.x + t * dx - side * dz, y: mid.y + up, z: mid.z + t * dz + side * dx });
}

/** "ok", "blocked" (something of yours is in the way) or "wait" (that part of the world is not loaded). */
function look(dim, nest, spot) {
  const at = cells(nest, spot);
  for (const up of [0, 1]) if (!blockAt(dim, at(3, 0, up))) return "wait";
  let found = "ok";
  for (let t = 4; t <= 7; t++) {
    for (let side = -2; side <= 2; side++) {
      for (let up = -1; up <= 3; up++) {
        const block = blockAt(dim, at(t, side, up));
        if (!block) return "wait";
        let mine = block.typeId.startsWith("ants:") && !isNestWall(block.typeId); // (a prize wall of the nest is no reason to stop)
        try {
          if (block.getComponent("minecraft:inventory")) mine = true; // a chest, a barrel, a furnace...
        } catch {}
        if (mine) found = "blocked";
      }
    }
  }
  return found;
}

function fill(dim, a, b, type) {
  dim.fillBlocks(new BlockVolume(a, b), type);
}

/** Dig the room at this spot. The only blocks of the old nest it changes are the two of the doorway. */
function dig(dim, nest, spot, number, wall) {
  const at = cells(nest, spot);
  fill(dim, at(4, -2, -1), at(7, 2, 3), wall); // a solid shell first, so sand, water and caves can't spill in
  fill(dim, at(4, -1, -1), at(6, 1, -1), FLOOR);
  fill(dim, at(4, -1, 0), at(6, 1, 2), "minecraft:air"); // the room
  fill(dim, at(3, 0, 0), at(3, 0, 1), "minecraft:air"); // the doorway, through the nursery's wall
  // four leaf beds along the side walls, and the firefly jar between the two at the back
  return { spot: number, door: at(3, 0), mid: at(5, 0), beds: [at(5, -1), at(5, 1), at(6, -1), at(6, 1)], jar: at(6, 0) };
}

const roomOf = (queen) => json(queen.getDynamicProperty("ants:rest_room"));
// (the room's walls are part of the nest: when the nest's walls turn to gold, these do too)
addNestShells((queen) => {
  const mid = roomOf(queen)?.mid;
  return mid ? [[{ x: mid.x - 2, y: mid.y - 1, z: mid.z - 2 }, { x: mid.x + 2, y: mid.y + 3, z: mid.z + 2 }]] : [];
});

/** Put the beds and the jar where they belong (also puts one back if it went missing) and make the beds look as comfy as `level`. */
function furnish(queen, room, level) {
  const dim = queen.dimension;
  if (typeof level === "number") {
    if (queen.getDynamicProperty("ants:rest_comfy") !== level) queen.setDynamicProperty("ants:rest_comfy", level);
  } else level = queen.getDynamicProperty("ants:rest_comfy") ?? 0; // (the owner is away: as comfy as they were)
  try {
    for (const p of room.beds) {
      const block = blockAt(dim, p);
      if (!block) continue; // not loaded
      if (block.typeId !== BED || block.permutation.getState("ants:comfy") !== level) block.setPermutation(BlockPermutation.resolve(BED, { "ants:comfy": level }));
    }
    const jar = blockAt(dim, room.jar);
    if (jar && jar.typeId !== JAR) jar.setType(JAR);
  } catch (e) {
    console.warn(`[ants] resting room beds: ${e}`);
  }
}

/**
 * The colony's Resting Room: where it is ({door, mid, beds, jar}), digging it first if the colony
 * has none yet. undefined when it can't be dug right now (it is tried again on the next colony tick).
 */
function ensureRoom(queen, owner) {
  let room = roomOf(queen);
  if (!room) {
    const nest = nestRecord(queen);
    if (!nest) return undefined;
    const dim = queen.dimension;
    for (let i = 0; i < SPOTS.length && !room; i++) {
      const state = look(dim, nest, SPOTS[i]);
      if (state === "wait") return undefined;
      if (state !== "ok") continue;
      try {
        room = dig(dim, nest, SPOTS[i], i, nestWall(queen));
      } catch (e) {
        console.warn(`[ants] digging the resting room failed: ${e}`);
        return undefined;
      }
    }
    if (!room) {
      if (owner && !queen.getDynamicProperty("ants:rest_stuck")) {
        queen.setDynamicProperty("ants:rest_stuck", true);
        tell(owner, "§eYour ants can't find a place for the Resting Room.§r Move your chests away from the walls of the nursery (the baby room) and they will try again.");
      }
      return undefined;
    }
    queen.setDynamicProperty("ants:rest_stuck", undefined);
    queen.setDynamicProperty("ants:rest_room", JSON.stringify(room));
    const mid = { x: room.mid.x + 0.5, y: room.mid.y + 0.5, z: room.mid.z + 0.5 };
    sound({ dimension: dim, location: mid }, "dig.gravel", { pitch: 0.8 });
    for (let i = 0; i < 6; i++) particle(dim, "minecraft:villager_happy", { x: mid.x + Math.random() * 2 - 1, y: mid.y + Math.random(), z: mid.z + Math.random() * 2 - 1 });
    if (owner) tell(owner, "§aYour ants dug a Resting Room!§r Walk through the nursery (the baby room) to find it. Stand on a §lleaf bed§r to rest, any time of day.");
  }
  furnish(queen, room, owner ? comfyLevel(owner) : undefined);
  return room;
}

// the moment an upgrade is bought (or set by a command)
onUpgrade((player, key, level) => {
  if (key !== ROOM_KEY && key !== COMFY_KEY) return;
  const queen = queenOf(player);
  if (!queen) return;
  if (key === ROOM_KEY) {
    remember(player, queen, level > 0);
    if (level > 0) ensureRoom(queen, player);
  } else if (colonyLevel(queen, ROOM_KEY) > 0) {
    const room = roomOf(queen);
    if (room) furnish(queen, room, comfyLevel(player)); // the pillows (and blankets) appear at once
  }
});

onColonyTick((queen, dt, ants, owner) => {
  const unlocked = colonyLevel(queen, ROOM_KEY) > 0;
  if (owner) remember(owner, queen, unlocked);
  if (unlocked) ensureRoom(queen, owner); // (also digs the room if buying it could not: the queen was in an unloaded place)
});

// ---- tapping a leaf bed ------------------------------------------------------------------------
function tapBed(player, block) {
  const level = comfyLevel(player);
  try {
    // a leaf bed looks as comfy as the ant who fluffs it up
    if (block.permutation.getState("ants:comfy") !== level) block.setPermutation(BlockPermutation.resolve(BED, { "ants:comfy": level }));
  } catch {}
  const value = getSleep(player);
  const name = BEDS[level].name;
  if (!enabled || !counts(player)) say(player, "bar", `§a${name}§r §7A soft place for sleepy ants.`);
  else if (value >= SL.FULL) say(player, "bar", `${meter(value)} §a${name}:§r you are wide awake.`);
  else say(player, "bar", `${meter(value)} §a${name}:§r stay on it (or right next to it) to rest.`);
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.typeId !== BED) return;
  ev.cancel = true; // (so what you hold is not used on it)
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (player.isValid && block.isValid && block.typeId === BED) tapBed(player, block);
    } catch (e) {
      console.warn(`[ants] tapping a leaf bed failed: ${e}`);
    }
  });
});

// ---- the Ant Guide page ---------------------------------------------------------------------------
async function sleepPage(player) {
  const value = getSleep(player);
  const level = comfyLevel(player);
  const room = hasRoom(player);
  const days = Math.round((SL.AWAKE_MINUTES / 20) * 2) / 2;
  const lines = [];
  if (!enabled) lines.push("§7Nobody gets sleepy in this world right now (it is switched off).§r", "");
  else if (!counts(player)) lines.push("§7You don't get sleepy in Creative.§r", "");
  lines.push(
    `${meter(value)}  ${Math.ceil(value)} of ${SL.FULL}: you are ${feel(value)}`,
    "",
    `Ants get sleepy too! Your §lZz bar§r goes down slowly while you are awake. A full bar lasts about ${SL.AWAKE_MINUTES} minutes (${days} Minecraft days).`,
    "",
    `When it is empty you are too sleepy: you lose ${SL.HURT === 1 ? "half a heart" : `${SL.HURT / 2} hearts`} every ${SL.HURT_EVERY} seconds until you sleep. Being sleepy never takes your last heart.`,
    "",
    "§lHow to fill it§r",
    "- §lSleep in a bed§r at night. A whole night fills the bar.",
    room
      ? "- §lRest on a leaf bed§r in your Resting Room, any time of day. Walk through the nursery (the baby room) to find it. Stand on a bed or right next to it."
      : `- Buy the §lResting Room§r in the Ant Shop (For the colony, ${priceFor(player, price(ROOM_KEY))} ${CURRENCY}). Your ants dig a cosy room with leaf beds, and you can rest there any time of day.`,
    "",
    `§lYour beds:§r ${BEDS[level].name} (${BEDS[level].has}).${level > 0 ? ` You rest ${comfyTimes(level)} times as fast.` : ""}`,
  );
  if (level < TOP_COMFY) {
    lines.push(`Next: §l${BEDS[level + 1].name}§r with ${BEDS[level + 1].has}: you rest ${comfyTimes(level + 1)} times as fast, and a good rest gives you extra hearts. Buy §lComfy Beds§r in the Ant Shop (${priceFor(player, price(COMFY_KEY, level))} ${CURRENCY}).`);
  } else lines.push("The comfiest beds there are! A good rest gives you extra hearts.");
  const form = new ActionFormData().title("Sleep").body(lines.join("\n"));
  const canShop = (!room && hasColony(player)) || level < TOP_COMFY;
  if (canShop) form.button("Open the Ant Shop", "textures/ants/items/shop");
  form.button("OK");
  const res = await form.show(player);
  if (canShop && !res.canceled && res.selection === 0) openShop(player);
}

addGuideButton({
  label: (player) => (enabled && counts(player) ? `Sleep\n§8Zz ${Math.ceil(getSleep(player))} of ${SL.FULL}` : "Sleep"),
  icon: "textures/ants/items/sleep",
  show: (player) => isAnt(player),
  run: (player) => sleepPage(player).catch((e) => console.warn(`[ants] sleep page failed: ${e}`)),
});

// ---- commands ---------------------------------------------------------------------------------------
// /scriptevent ants:sleep status         how sleepy you are (also what you get with no word at all)
// /scriptevent ants:sleep set 5          set your Zz bar (0 to 100)
// /scriptevent ants:sleep fill           a full bar
// /scriptevent ants:sleep off | on       switch sleepiness off (or on again) for the whole world
// /scriptevent ants:sleep room           the Resting Room for free (stand near your queen); "room off" takes the unlock away
// /scriptevent ants:sleep comfy 2        set your Comfy Beds level (0, 1 or 2) for free
addCommand("sleep", (player, words) => {
  const [what, arg] = words;
  if (what === "set" && Number.isFinite(Number(arg))) {
    say(player, "chat", `§7${meter(setSleep(player, Number(arg)))} ${getSleep(player)} of ${SL.FULL}.`);
  } else if (what === "fill") {
    setSleep(player, SL.FULL);
    stateOf(player).band = undefined;
    say(player, "chat", `§7${meter(SL.FULL)} Wide awake.`);
  } else if (what === "off" || what === "on") {
    enabled = what === "on";
    world.setDynamicProperty("ants:sleep_off", !enabled);
    tell(player, enabled ? "Sleepiness is on: ants get sleepy in this world." : "Sleepiness is off: nobody gets sleepy in this world.");
  } else if (what === "room") {
    const result = setUpgradeLevel(player, ROOM_KEY, arg === "off" ? 0 : 1);
    if (!result.ok) tell(player, "§cGo home to your queen first.");
    else tell(player, arg === "off" ? "§7The Resting Room is locked again (the room stays)." : "§7The Resting Room is unlocked.");
  } else if (what === "comfy") {
    const result = setUpgradeLevel(player, COMFY_KEY, arg ?? TOP_COMFY);
    tell(player, `§7Your beds: ${BEDS[Math.min(TOP_COMFY, result.level ?? 0)].name}.`);
  } else if (!what || what === "status") {
    const value = getSleep(player);
    const level = comfyLevel(player);
    const why = !enabled ? " §7(switched off in this world)" : !counts(player) ? " §7(not counting: you are a human or in Creative)" : "";
    say(player, "chat", `${meter(value)} ${Math.ceil(value)} of ${SL.FULL}: ${feel(value)}${why}. Beds: ${BEDS[level].name}. Resting Room: ${hasRoom(player) ? "yes" : "no"}.`);
  } else {
    tell(player, "sleep: status | set <0-100> | fill | off | on | room [off] | comfy <0-2>");
  }
});

// for tests: /scriptevent ants:debug sleepset AWAKE_MINUTES 2      (any number of the SL block)
addDebugCommand("sleepset", (player, words) => {
  const [name, raw] = words;
  if (name in SL && Number.isFinite(Number(raw))) SL[name] = Number(raw);
});
// for tests: /scriptevent ants:debug sleeptick [n] [seconds]    n steps of the sleep clock right now, each worth `seconds` (default 1)
addDebugCommand("sleeptick", (player, words) => {
  const seconds = words[1] === undefined ? 1 : Number(words[1]) || 0;
  for (let i = 0; i < (Number(words[0]) || 1); i++) step(player, seconds);
});
// for tests: /scriptevent ants:debug sroom forget    the colony forgets where its Resting Room is (the hole stays)
addDebugCommand("sroom", (player, words) => {
  const queen = queenOf(player);
  if (!queen || words[0] !== "forget") return;
  for (const name of ["rest_room", "rest_stuck", "rest_comfy"]) queen.setDynamicProperty(`ants:${name}`, undefined);
});
addDebug("sleep", (player) => {
  const st = stateOf(player);
  const value = getSleep(player);
  const level = comfyLevel(player);
  const queen = queenOf(player);
  const out = {
    on: enabled, counts: counts(player), value, band: bandOf(value), pips: pipsOf(value), meter: meter(value),
    resting: st.resting ?? null, gained: round(st.gained), hurt_in: round(st.hurtIn), hits: st.hits,
    comfy: level, times: comfyTimes(level), bed: BEDS[level].name, has_room: hasRoom(player),
    seen: player.getDynamicProperty("ants:sleep_seen") === true, said: st.said.slice(-8),
    prices: { room: price(ROOM_KEY), comfy: [price(COMFY_KEY, 0), price(COMFY_KEY, 1)] }, SL,
  };
  if (!queen) return { ...out, loaded: false };
  return {
    ...out, loaded: true, unlocked: colonyLevel(queen, ROOM_KEY) > 0, room: roomOf(queen) ?? null,
    stuck: queen.getDynamicProperty("ants:rest_stuck") === true, room_comfy: queen.getDynamicProperty("ants:rest_comfy") ?? null,
  };
});
