// The colony: founding one (the Queen Egg digs a whole nest), the queen, her food store, and
// the worker ants that belong to her. Jobs, the shop and raids build on what this file exports.
//
// One colony per player. The queen entity IS the colony record (dynamic properties on her):
//   ants:owner (player id), ants:owner_name, ants:food (number), ants:nest (JSON, see buildNest),
//   ants:nest_wall (the block her nest's walls are made of now, when it is not plain packed mud: see setNestWall)
// The player remembers where she is: ants:queen_id, ants:nest_at (JSON {dim, x, y, z}), ants:colony_size.
import { world, system, BlockVolume } from "@minecraft/server";
import { BY_KEY } from "./species.js";
import { antType, speciesOf, tell, actionBar, sound, particle, later, dist } from "./util.js";
import { onBecome, giveItem, hasItem } from "./morph.js";
import { onHoney } from "./abilities.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug } from "./commands.js";
import { onTap } from "./taps.js";
import { award, first, registerColony } from "./points.js";
import { foodBonus } from "./shop.js";

// ---- things you can tune -------------------------------------------------------------
export const START_FOOD = 10;
export const FOOD_CAP = 50; // plus FOOD_CAP_PER_HONEYPOT for every honeypot ant in the colony
export const FOOD_CAP_PER_HONEYPOT = 25;
export const STARTER_WORKERS = 3;
const DEPTH = 6; // how far under the grass the rooms are
const WALL = "minecraft:packed_mud";
const LAMP = "minecraft:ochre_froglight";
const MOUND = "minecraft:coarse_dirt";
// what each food is worth to the colony (anything else you can eat is worth 3)
const FOOD_VALUES = {
  wheat_seeds: 1, beetroot_seeds: 1, melon_seeds: 1, pumpkin_seeds: 1, torchflower_seeds: 1, pitcher_pod: 1,
  sweet_berries: 2, glow_berries: 2, melon_slice: 2, sugar: 2, cookie: 2, brown_mushroom: 2, red_mushroom: 2, "ants:nectar_drop": 2,
  carrot: 3, potato: 3, beetroot: 3, wheat: 3, dried_kelp: 3, sugar_cane: 3,
  apple: 4, beef: 4, porkchop: 4, chicken: 4, mutton: 4, rabbit: 4, cod: 4, salmon: 4, tropical_fish: 4, spider_eye: 4, rotten_flesh: 4, egg: 4,
  bread: 5, baked_potato: 5, honeycomb: 5,
  cooked_beef: 6, cooked_porkchop: 6, cooked_chicken: 6, cooked_mutton: 6, cooked_rabbit: 6, cooked_cod: 6, cooked_salmon: 6, honey_bottle: 6, golden_carrot: 6,
  pumpkin_pie: 8, golden_apple: 10, cake: 14,
};
/** Other files add their own foods: addFoodValues({ "ants:strawberry": 3 }). */
export const addFoodValues = (table) => Object.assign(FOOD_VALUES, table);
// ---------------------------------------------------------------------------------------

// ---- what the nest's walls are made of ---------------------------------------------------
// A nest is dug out of packed mud. A prize can turn a colony's walls into something grander (gold, diamond...:
// scripts/mansion.js). The grander blocks are named here with addNestWallType; the one a colony has now is
// saved on its queen (ants:nest_wall) and every room dug later is built of it (see nestWall).
const WALL_TYPES = new Set([WALL]);
/** Another block a nest's walls may be made of. */
export const addNestWallType = (typeId) => WALL_TYPES.add(typeId);
/** Is this block one of the blocks nests are walled with? */
export const isNestWall = (typeId) => WALL_TYPES.has(typeId);
/** The block this queen's nest is walled with right now (packed mud unless a prize changed it). */
export function nestWall(queen) {
  try {
    const type = queen?.getDynamicProperty("ants:nest_wall");
    return typeof type === "string" && WALL_TYPES.has(type) ? type : WALL;
  } catch {
    return WALL;
  }
}
const shellHooks = [];
/** fn(queen, nest) -> [[corner, corner], ...]: more boxes whose walls belong to the nest (rooms dug later: drinks.js, sleep.js). */
export const addNestShells = (fn) => shellHooks.push(fn);
/**
 * The block this colony's nest walls are made of. THE one place to ask (defenses.js does, before it swaps
 * walls for tougher ones and when it puts them back): anything that gives a colony other walls changes this
 * (the mansion's prize walls: nestWall).
 */
export function wallBlock(queen) {
  return nestWall(queen);
}

const builtHooks = [];
/** fn(queen, nest, owner) runs after a new nest is dug (jobs.js puts its markers in). */
export const onNestBuilt = (fn) => builtHooks.push(fn);
const fedHooks = [];
/** fn(queen, points, player) runs whenever food is added to a colony's store. */
export const onFood = (fn) => fedHooks.push(fn);

// ---- finding things -------------------------------------------------------------------
const json = (text, fallback) => {
  try {
    return typeof text === "string" ? JSON.parse(text) : fallback;
  } catch {
    return fallback;
  }
};

/** The player's queen, if she is loaded right now. */
export function queenOf(player) {
  const id = player.getDynamicProperty("ants:queen_id");
  if (typeof id !== "string") return undefined;
  try {
    const queen = world.getEntity(id);
    return queen?.isValid ? queen : undefined;
  } catch {
    return undefined;
  }
}

export const hasColony = (player) => typeof player.getDynamicProperty("ants:queen_id") === "string";

/** Where the player's nest is: { dimension, location } (the royal chamber), or undefined. Works when far away. */
export function nestOf(player) {
  const at = json(player.getDynamicProperty("ants:nest_at"));
  if (!at) return undefined;
  try {
    return { dimension: world.getDimension(at.dim), location: { x: at.x + 0.5, y: at.y, z: at.z + 0.5 } };
  } catch {
    return undefined;
  }
}

/** The nest record of a queen (positions of rooms and markers; see buildNest). */
export const nestRecord = (queen) => json(queen.getDynamicProperty("ants:nest"));

export function ownerOf(queen) {
  const id = queen.getDynamicProperty("ants:owner");
  return world.getAllPlayers().find((p) => p.id === id);
}

/** Every loaded worker ant of this queen. */
export function colonyAnts(queen) {
  try {
    return queen.dimension
      .getEntities({ type: "ants:ant", tags: ["ants_colony"] })
      .filter((a) => a.getDynamicProperty("ants:queen") === queen.id);
  } catch {
    return [];
  }
}

/** How many worker ants the player's colony has (remembered, so it works when far from the nest). */
export function colonySize(player) {
  const queen = queenOf(player);
  if (queen) {
    const n = colonyAnts(queen).filter((a) => !a.hasTag("ants_swarm")).length;
    player.setDynamicProperty("ants:colony_size", n);
    return n;
  }
  return player.getDynamicProperty("ants:colony_size") ?? 0;
}

// ---- food -----------------------------------------------------------------------------
export const getFood = (queen) => queen.getDynamicProperty("ants:food") ?? 0;

export function foodCap(queen) {
  const honeypots = colonyAnts(queen).filter((a) => antType(a) === BY_KEY.honeypot.id).length;
  return FOOD_CAP + Math.min(100, honeypots * FOOD_CAP_PER_HONEYPOT) + (queen.getDynamicProperty("ants:food_cap_bonus") ?? 0);
}

/** Add (or with a negative number, take) food points. Returns the new amount. */
export function addFood(queen, points, player) {
  const cap = foodCap(queen);
  const now = Math.max(0, Math.min(cap, getFood(queen) + points));
  queen.setDynamicProperty("ants:food", now);
  if (points > 0) {
    const owner = player ?? ownerOf(queen);
    if (owner) actionBar(owner, `§a+${points} food §7(${now}/${cap})`);
    for (const fn of fedHooks) fn(queen, points, player);
  }
  return now;
}

/** How much food an item is worth to the colony (0 = not food). */
export function foodValue(item) {
  if (!item) return 0;
  const id = item.typeId;
  const short = id.replace("minecraft:", "");
  if (short in FOOD_VALUES) return FOOD_VALUES[short];
  if (id in FOOD_VALUES) return FOOD_VALUES[id];
  try {
    if (item.hasTag("minecraft:is_food") || item.getComponent("minecraft:food")) return 3;
  } catch {}
  return 0;
}

/** The player gives the colony the food in their hand (one item, or the whole stack). Returns food points given. */
export function giveHeldFood(player, queen, wholeStack = false) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  const slot = player.selectedSlotIndex;
  const item = inv?.getItem(slot);
  const value = foodValue(item);
  if (!value) return 0;
  const count = wholeStack ? item.amount : 1;
  if (item.amount > count) {
    item.amount -= count;
    inv.setItem(slot, item);
  } else {
    inv.setItem(slot, undefined);
  }
  const plain = value * count;
  addFood(queen, Math.ceil(plain * foodBonus(player)), player);
  award(player, "food_delivered", count); // Ant Points are per item given (the first time also pays the "feed" prize)
  sound(queen, "random.eat", { pitch: 1.3, volume: 0.6 });
  particle(queen.dimension, "minecraft:heart_particle", { x: queen.location.x, y: queen.location.y + 0.8, z: queen.location.z });
  return plain;
}

// ---- workers --------------------------------------------------------------------------
/** A new worker ant for this queen: her kind, tamed to her owner. */
export function spawnWorker(queen, position) {
  // (the queen's kind is also saved as text: her ants:type property only arrives a tick after she appears)
  const kind = BY_KEY[queen.getDynamicProperty("ants:kind")] ?? speciesOf(queen) ?? BY_KEY.carpenter;
  const ant = queen.dimension.spawnEntity("ants:ant", position ?? queen.location, { spawnEvent: `ants:colony_${kind.key}` });
  ant.addTag("ants_colony");
  ant.setDynamicProperty("ants:queen", queen.id);
  later(2, () => {
    const owner = ownerOf(queen);
    if (owner && ant.isValid) ant.getComponent("minecraft:tameable")?.tame(owner);
  });
  return ant;
}

// colony ants whose owner was away when they hatched get their owner as soon as both are around
system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      const queen = queenOf(player);
      if (!queen) continue;
      for (const ant of colonyAnts(queen)) {
        const tame = ant.getComponent("minecraft:tameable");
        if (tame && !tame.isTamed) tame.tame(player);
      }
      colonySize(player);
    } catch {}
  }
}, 100);

// ---- digging the nest -------------------------------------------------------------------
/** Every walkable floor cell of a nest (rooms, doorways and stairs), as {x, y, z}. */
export function nestFloorCells(nest) {
  const cells = [];
  const at = (f, r, up = 0) => ({ x: nest.c.x + f * nest.f.x + r * nest.r.x, y: nest.c.y + up, z: nest.c.z + f * nest.f.z + r * nest.r.z });
  for (let f = -2; f <= 2; f++) for (let r = -2; r <= 2; r++) cells.push(at(f, r)); // royal chamber
  for (let f = -2; f <= 2; f++) for (let r = -8; r <= -4; r++) cells.push(at(f, r)); // nursery
  for (let f = -1; f <= 1; f++) for (let r = 4; r <= 6; r++) cells.push(at(f, r)); // food store
  for (let f = -6; f <= -4; f++) for (let r = -1; r <= 1; r++) cells.push(at(f, r)); // rubbish room
  cells.push(at(0, -3), at(0, 3), at(-3, 0), at(3, 0)); // the four doorways
  for (let k = 1; k <= DEPTH; k++) cells.push(at(3 + k, 0, k)); // stairs
  const taken = new Set([nest.c, nest.pile, nest.dump, ...nest.cradles, ...nest.posts].map((p) => `${p.x},${p.y},${p.z}`));
  return cells.filter((p) => !taken.has(`${p.x},${p.y},${p.z}`));
}

function fill(dim, a, b, type, options) {
  try {
    dim.fillBlocks(new BlockVolume(a, b), type, options);
  } catch (e) {
    console.warn(`[ants] nest fill failed: ${e}`);
  }
}

// the four rooms of a new nest: [f from, f to, r from, r to, how high inside] (the words are explained at buildNest)
const ROOMS = [
  [-2, 2, -2, 2, 3], // royal chamber
  [-2, 2, -8, -4, 3], // nursery
  [-1, 1, 4, 6, 3], // food store
  [-6, -4, -1, 1, 2], // rubbish room
];
/** The solid shells a nest is dug out of: [[corner, corner], ...]. `at` = the nest's own way of counting (see buildNest). */
function shellBoxes(at) {
  const boxes = ROOMS.map(([f0, f1, r0, r1, h]) => [at(f0 - 1, r0 - 1, -1), at(f1 + 1, r1 + 1, h)]);
  for (let k = 1; k <= DEPTH; k++) {
    const top = Math.min(k + 2, DEPTH - 1); // never build walls above the grass
    boxes.push([at(3 + k, -1, k - 1), at(3 + k, 1, top)]);
  }
  return boxes;
}
/** Every box whose walls belong to this queen's nest: the shells it was dug out of and the rooms dug later. */
export function nestShells(queen, nest = nestRecord(queen)) {
  if (!nest) return [];
  const at = (f, r, up = 0) => ({ x: nest.c.x + f * nest.f.x + r * nest.r.x, y: nest.c.y + up, z: nest.c.z + f * nest.f.z + r * nest.r.z });
  const boxes = shellBoxes(at);
  for (const fn of shellHooks) {
    try {
      boxes.push(...(fn(queen, nest) ?? []));
    } catch (e) {
      console.warn(`[ants] nest shell hook failed: ${e}`);
    }
  }
  return boxes;
}

/**
 * Turn the walls of this queen's nest into another block (one named with addNestWallType, or packed mud again).
 * Only blocks that ARE nest wall are swapped, one for one: chests, lamps, floors, the colony's own blocks and
 * anything a player put into a wall stay exactly as they are, and no hole is ever opened.
 * Returns how many blocks were changed, or -1 when part of the nest is not loaded right now (nothing is
 * remembered then: call it again later; blocks already swapped are simply skipped).
 */
export function setNestWall(queen, typeId) {
  if (!WALL_TYPES.has(typeId)) return -1;
  const boxes = nestShells(queen);
  if (!boxes.length) return -1;
  const dim = queen.dimension;
  let changed = 0;
  let missing = 0;
  for (const [a, b] of boxes) {
    for (let x = Math.min(a.x, b.x); x <= Math.max(a.x, b.x); x++) {
      for (let y = Math.min(a.y, b.y); y <= Math.max(a.y, b.y); y++) {
        for (let z = Math.min(a.z, b.z); z <= Math.max(a.z, b.z); z++) {
          let block;
          try {
            block = dim.getBlock({ x, y, z });
          } catch {}
          if (!block) missing++;
          else if (block.typeId !== typeId && WALL_TYPES.has(block.typeId)) {
            block.setType(typeId);
            changed++;
          }
        }
      }
    }
  }
  if (missing) return -1;
  queen.setDynamicProperty("ants:nest_wall", typeId === WALL ? undefined : typeId);
  return changed;
}

/**
 * Dig a nest in front of `start` (a block position on the surface: the block you stand ON), going
 * down in the flat direction `d` ({x, z}, one of the four compass directions).
 *
 * Words used here and in jobs.js: C = the middle floor cell of the royal chamber. F = the direction
 * from C towards the stairs. R = to the right when you stand at C facing F. So the nursery is on
 * the left (R -4..-8), the food store on the right (R 4..6) and the rubbish room at the back (F -4..-6).
 * Returns the nest record that is saved on the queen.
 */
export function buildNest(dim, start, d) {
  const g = start.y; // the grass block
  const f = { x: -d.x, z: -d.z };
  const r = { x: -f.z, z: f.x };
  const exitFlat = { x: start.x + d.x, z: start.z + d.z }; // first cell in front of the player
  const c = { x: exitFlat.x + d.x * 10, y: g - DEPTH, z: exitFlat.z + d.z * 10 };
  const at = (ff, rr, up = 0) => ({ x: c.x + ff * f.x + rr * r.x, y: c.y + up, z: c.z + ff * f.z + rr * r.z });
  // 1. solid mud shells first, so sand, gravel, water and caves can't spill in...
  for (const [a, b] of shellBoxes(at)) fill(dim, a, b, WALL);
  // 2. ...then hollow out the rooms, doorways and stairs
  for (const [f0, f1, r0, r1, h] of ROOMS) fill(dim, at(f0, r0, 0), at(f1, r1, h - 1), "minecraft:air");
  for (const [ff, rr] of [[0, -3], [0, 3], [-3, 0], [3, 0]]) fill(dim, at(ff, rr, 0), at(ff, rr, 1), "minecraft:air");
  for (let k = 1; k <= DEPTH; k++) fill(dim, at(3 + k, 0, k), at(3 + k, 0, k + 1), "minecraft:air");
  // 3. lamps in the ceilings
  for (const p of [at(0, 0, 3), at(0, -6, 3), at(0, 5, 3), at(-5, 0, 2), at(6, 0, 5)]) fill(dim, p, p, LAMP);
  // 4. the way out: a clear, solid spot to step onto, and a little mound around the hole
  const exit = at(10, 0, DEPTH + 1);
  fill(dim, at(10, 0, DEPTH), at(10, 0, DEPTH), MOUND);
  fill(dim, exit, at(10, 0, DEPTH + 2), "minecraft:air");
  for (const [ff, rr] of [[7, -1], [7, 0], [7, 1], [8, -1], [8, 1], [9, -1], [9, 1]]) {
    try {
      const block = dim.getBlock(at(ff, rr, DEPTH + 1));
      if (block && (block.isAir || !block.typeId.includes("ants:"))) block.setType(MOUND);
    } catch {}
  }
  return { dim: dim.id, ...nestPlan(start, d) };
}

/** Where everything of a nest dug at `start` towards `d` is (the same numbers buildNest digs by; nothing is dug). */
export function nestPlan(start, d) {
  const f = { x: -d.x, z: -d.z };
  const r = { x: -f.z, z: f.x };
  const c = { x: start.x + d.x * 11, y: start.y - DEPTH, z: start.z + d.z * 11 };
  const at = (ff, rr, up = 0) => ({ x: c.x + ff * f.x + rr * r.x, y: c.y + up, z: c.z + ff * f.z + rr * r.z });
  return {
    c, f, r, exit: at(10, 0, DEPTH + 1), depth: DEPTH,
    posts: [at(2, 0), at(12, 0, DEPTH + 1)],
    pile: at(0, 5), dump: at(-5, 0),
    cradles: [at(-2, -5), at(0, -5), at(2, -5), at(-2, -7), at(0, -7), at(2, -7)],
  };
}

function compass(player) {
  const yaw = ((player.getRotation().y % 360) + 360) % 360; // 0 = south (+z), 90 = west, 180 = north, 270 = east
  if (yaw >= 45 && yaw < 135) return { x: -1, z: 0 };
  if (yaw >= 135 && yaw < 225) return { x: 0, z: -1 };
  if (yaw >= 225 && yaw < 315) return { x: 1, z: 0 };
  return { x: 0, z: 1 };
}

/** Start the player's colony right here. Returns the queen, or undefined (and tells the player why). */
export function foundColony(player) {
  const kind = speciesOf(player);
  if (!kind) {
    tell(player, "§eOnly an ant can start a colony. Open the Ant Guide and choose an ant first.");
    return undefined;
  }
  if (hasColony(player)) {
    tell(player, "§eYou already have a colony. Your queen is waiting in your nest!");
    return undefined;
  }
  const dim = player.dimension;
  if (dim.id !== "minecraft:overworld") {
    tell(player, "§eQueens only dig nests in the normal world (the Overworld).");
    return undefined;
  }
  const start = { x: Math.floor(player.location.x), y: Math.floor(player.location.y - 0.5), z: Math.floor(player.location.z) };
  if (!player.isOnGround || start.y - DEPTH - 3 < dim.heightRange.min) {
    tell(player, "§eStand on solid ground (not too deep down) to start your colony.");
    return undefined;
  }
  const nest = buildNest(dim, start, compass(player));
  const home = { x: nest.c.x + 0.5, y: nest.c.y, z: nest.c.z + 0.5 };
  const queen = dim.spawnEntity("ants:queen", home);
  queen.triggerEvent(`ants:queen_${kind.key}`);
  queen.nameTag = `${player.name}'s Queen`;
  queen.setDynamicProperty("ants:kind", kind.key);
  queen.setDynamicProperty("ants:owner", player.id);
  queen.setDynamicProperty("ants:owner_name", player.name);
  queen.setDynamicProperty("ants:food", START_FOOD);
  queen.setDynamicProperty("ants:nest", JSON.stringify(nest));
  player.setDynamicProperty("ants:queen_id", queen.id);
  player.setDynamicProperty("ants:nest_at", JSON.stringify({ dim: dim.id, ...nest.c }));
  for (let i = 0; i < STARTER_WORKERS; i++) {
    spawnWorker(queen, { x: home.x + nest.f.x * 1.2 + nest.r.x * (i - 1), y: home.y, z: home.z + nest.f.z * 1.2 + nest.r.z * (i - 1) });
  }
  later(3, () => {
    for (const fn of builtHooks) {
      try {
        fn(queen, nest, player);
      } catch (e) {
        console.warn(`[ants] nest hook failed: ${e}`);
      }
    }
  });
  first(player, "nest");
  sound(player, "dig.gravel", { pitch: 0.8 });
  sound(player, "random.levelup", { pitch: 1.2, volume: 0.6 });
  try {
    player.onScreenDisplay.setTitle("§6Your colony begins!", { subtitle: "Follow the tunnel down to meet your queen", fadeInDuration: 10, stayDuration: 70, fadeOutDuration: 20 });
  } catch {}
  tell(player, "§6Your queen dug a nest!§r The hole is right in front of you. Bring her food (seeds, berries, bread, meat...) to grow the colony.");
  return queen;
}

/** Forget the player's colony (the queen and her ants leave; the tunnels stay). */
export function abandonColony(player) {
  const queen = queenOf(player);
  if (queen) {
    for (const ant of colonyAnts(queen)) ant.remove();
    queen.remove();
  }
  player.setDynamicProperty("ants:queen_id", undefined);
  player.setDynamicProperty("ants:nest_at", undefined);
  player.setDynamicProperty("ants:colony_size", undefined);
}

// ---- the Queen Egg, tapping the queen, the guide page -----------------------------------
world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== "ants:queen_egg") return;
  const player = ev.source;
  if (!foundColony(player)) return;
  const inv = player.getComponent("minecraft:inventory")?.container;
  if (inv?.getItem(player.selectedSlotIndex)?.typeId === "ants:queen_egg") inv.setItem(player.selectedSlotIndex, undefined);
});

export function colonyLine(player, queen) {
  return `Food ${getFood(queen)}/${foodCap(queen)}   Ants ${colonySize(player)}`;
}

onTap("ants:queen", (player, queen) => {
  if (queen.hasTag("ants_rival")) return; // another colony's queen (rivals.js)
  const held = player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex);
  if (foodValue(held)) giveHeldFood(player, queen, player.isSneaking);
  else actionBar(player, `§6${queen.nameTag || "Queen"}§r  ${colonyLine(player, queen)}  §7(bring her food!)`);
});

// a honeypot ant sharing honey next to the queen tops up the store
onHoney((player) => {
  const queen = queenOf(player);
  if (queen && queen.dimension.id === player.dimension.id && dist(queen.location, player.location) <= 6) addFood(queen, 3, player);
});

// your colony is always your own kind: change kind and they change with you
onBecome((player, kind) => {
  if (!kind) return;
  if (!hasColony(player) && !hasItem(player, "ants:queen_egg")) {
    giveItem(player, "ants:queen_egg");
    tell(player, "§eYou got a §lQueen Egg§r§e. Stand on open ground and use it to start your colony!");
  }
  const queen = queenOf(player);
  if (!queen) return;
  queen.triggerEvent(`ants:queen_${kind.key}`);
  queen.setDynamicProperty("ants:kind", kind.key);
  // (an ant rescued from a mansion's cage keeps the kind it is: scripts/mansion.js)
  for (const ant of colonyAnts(queen)) if (!ant.hasTag("ants_swarm") && !ant.hasTag("ants_rescued")) ant.triggerEvent(`ants:colony_${kind.key}`);
});

addGuideButton({
  label: (player) => (hasColony(player) ? "My colony" : "Start a colony"),
  icon: "textures/ants/items/queen_egg",
  show: (player) => antType(player) > 0,
  run: (player) => {
    if (!hasColony(player)) {
      if (!hasItem(player, "ants:queen_egg")) giveItem(player, "ants:queen_egg");
      tell(player, "§eStand on open, flat ground and use the §lQueen Egg§r§e. Your queen digs a nest right in front of you.");
      return;
    }
    const queen = queenOf(player);
    const nest = nestOf(player);
    if (queen) tell(player, `§6Your colony:§r ${colonyLine(player, queen)}`);
    else if (nest) {
      const l = nest.location;
      tell(player, `§6Your nest is far away§r, near x ${Math.floor(l.x)}, z ${Math.floor(l.z)} (${Math.round(dist(l, player.location))} blocks from here).`);
    }
  },
});

// /scriptevent ants:colony found | info | food <n> | abandon
addCommand("colony", (player, words) => {
  const queen = queenOf(player);
  if (words[0] === "found") foundColony(player);
  else if (words[0] === "abandon") {
    abandonColony(player);
    tell(player, "Colony forgotten. Use a Queen Egg to start a new one.");
  } else if (words[0] === "food" && queen) addFood(queen, Number(words[1]) || 0, player);
  else if (queen) tell(player, colonyLine(player, queen));
  else tell(player, hasColony(player) ? "Your queen is too far away to see." : "No colony yet.");
});

addDebug("colony", (player) => {
  const queen = queenOf(player);
  if (!queen) return { has: hasColony(player), loaded: false, size: colonySize(player) };
  return {
    has: true, loaded: true, queen: queen.id, kind: queen.getDynamicProperty("ants:kind"), food: getFood(queen), cap: foodCap(queen),
    size: colonySize(player), nest: nestRecord(queen), wall: nestWall(queen),
  };
});

registerColony({ nestOf, colonySize, queenOf });
