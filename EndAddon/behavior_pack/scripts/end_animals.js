// End Animals: Void Boars, Chorus Hens and Ender Chickens.
// - Herds graze on the End Moss of the Voidwood jungles (and village moss). The game's own
//   spawn rules won't use our moss block, so this script places moss herds near players.
//   The spawn rules (spawn_rules/*.json) add a few more on plain End stone.
// - End Skeletons also appear in the jungles now and then (not on Peaceful).
// - Chorus Hens and Ender Chickens flutter down slowly like chickens.
// - Ender Chickens (black, purple square eyes) live on plain End stone, not in the moss herds.
//   This script places one or two near players now and then (never more than a few nearby).
//   When something hurts one it blinks a few blocks away, like a tiny enderman.
// - Animals that spawn on their own near the main dragon island are removed again,
//   so they only live out on the outer islands. Spawn eggs and /summon still work there.
import { world, system } from "@minecraft/server";

const BOAR = "endx:void_boar";
const HEN = "endx:chorus_hen";
const ENDER_CHICKEN = "endx:ender_chicken";
const ANIMALS = new Set([BOAR, HEN, ENDER_CHICKEN]);
ANIMALS.add("endx:void_cow"); // Void Cows keep to the outer islands too (the rest of the cow is in void_cow.js)
const MAIN_ISLAND_RADIUS = 600; // no natural spawns closer than this to 0,0 in The End
// The game spawns animals 24+ blocks from a player but never far from all players, so a spawn
// with no player within PLAYER_NEAR but one within PLAYER_FAR is a natural one (not an egg/summon).
const PLAYER_NEAR = 16;
const PLAYER_FAR = 128;
const DIMENSIONS = ["overworld", "nether", "the_end"];

// Moss herds
const HERD_EVERY = 400; // ticks between tries (20 seconds, like the game's own animal spawning)
const HERD_CHANCE = 1; // chance each try actually looks for a spot
const HERD_MIN_DIST = 24; // blocks from the player (never right next to them)
const HERD_MAX_DIST = 44;
const HERD_CAP = 10; // no new moss herds if this many moss-herd animals are already within CAP_RANGE
const CAP_RANGE = 64;
const HERD_SIZE = [2, 4];
const HERD_TAG = "endx_moss_herd";
// Blocks a herd may stand under (the canopy) on the way down to the moss.
const SEE_THROUGH = new Set([
  "minecraft:air", "endx:voidwood_leaves", "endx:void_vine", "endx:voidwood_log",
]);

const isValid = (e) => (typeof e.isValid === "function" ? e.isValid() : e.isValid);
const randInt = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));

function blockAt(dim, x, y, z) {
  try {
    return dim.getBlock({ x, y, z });
  } catch {
    return undefined; // unloaded or outside the world
  }
}

// Room for an animal: two open blocks above the moss.
function isOpen(dim, x, y, z) {
  const b = blockAt(dim, x, y, z);
  return b !== undefined && (b.isAir || b.typeId === "endx:void_vine");
}

// The y of the moss an animal could stand on in column x,z (looking down through the canopy), or undefined.
function mossFloor(dim, x, z) {
  let top;
  try {
    top = dim.getTopmostBlock({ x, z });
  } catch {
    return undefined;
  }
  if (!top) return undefined;
  for (let y = top.location.y; y > top.location.y - 48 && y > 0; y--) {
    const b = blockAt(dim, x, y, z);
    if (!b) return undefined;
    if (b.typeId === "endx:end_moss") {
      return isOpen(dim, x, y + 1, z) && isOpen(dim, x, y + 2, z) ? y : undefined;
    }
    if (!SEE_THROUGH.has(b.typeId)) return undefined;
  }
  return undefined;
}

// A player flying high above (or falling far below) the ground gets no new mobs there. The
// "how many are already nearby" counts are taken at the ground's height, not the player's:
// counted from way up in the sky nothing looks nearby, and mobs would be added forever.
const MAX_HEIGHT_GAP = 40;
const tooFarUpOrDown = (p, groundY) => Math.abs(p.y - groundY) > MAX_HEIGHT_GAP;

function tryMossHerd(player) {
  const dim = player.dimension;
  const p = player.location;
  if (p.x * p.x + p.z * p.z < MAIN_ISLAND_RADIUS * MAIN_ISLAND_RADIUS) return;
  for (let tries = 0; tries < 8; tries++) {
    const angle = Math.random() * Math.PI * 2;
    const dist = HERD_MIN_DIST + Math.random() * (HERD_MAX_DIST - HERD_MIN_DIST);
    const x = Math.floor(p.x + Math.cos(angle) * dist);
    const z = Math.floor(p.z + Math.sin(angle) * dist);
    const y = mossFloor(dim, x, z);
    if (y === undefined) continue;
    if (tooFarUpOrDown(p, y)) return;
    const around = dim.getEntities({ location: { x: p.x, y, z: p.z }, maxDistance: CAP_RANGE, tags: [HERD_TAG] });
    if (around.length >= HERD_CAP) return;
    const type = Math.random() < 0.5 ? BOAR : HEN;
    const size = randInt(HERD_SIZE[0], HERD_SIZE[1]);
    let placed = 0;
    for (let i = 0; i < size * 3 && placed < size; i++) {
      const hx = x + randInt(-2, 2);
      const hz = z + randInt(-2, 2);
      if (mossFloor(dim, hx, hz) !== y) continue; // same patch of moss, same height
      dim.spawnEntity(type, { x: hx + 0.5, y: y + 1, z: hz + 0.5 }).addTag(HERD_TAG);
      placed++;
    }
    if (placed > 0) return;
  }
}

// End Skeletons lurk in the jungle too (their spawn rule can't use our moss either):
// now and then one appears near a player, on moss or anywhere under the Voidwood canopy,
// then climbs up to hide in the leaves.
const SKELETON = "endx:end_skeleton";
const SKELETON_CHANCE = 0.5; // per player per try
const SKELETON_CAP = 4; // no more if this many are already within CAP_RANGE
const SKELETON_TRIES = 24; // random spots looked at per try
// Closer than the herds: a skeleton hides in the canopy as soon as it appears, and one that
// hangs more than 56 blocks from every player despawns (see entities/end_skeleton.json).
const SKELETON_MIN_DIST = 18;
const SKELETON_MAX_DIST = 36;
const CANOPY = new Set(["endx:voidwood_leaves", "endx:voidwood_log", "endx:void_vine"]);
const JUNGLE_GROUND = new Set(["endx:end_moss", "minecraft:end_stone", "endx:void_stone"]);

// The y of the ground a skeleton could stand on in column x,z: End Moss, or any jungle
// ground with Voidwood canopy overhead. undefined if there is none.
function skeletonFloor(dim, x, z) {
  let top;
  try {
    top = dim.getTopmostBlock({ x, z });
  } catch {
    return undefined;
  }
  if (!top) return undefined;
  let canopy = false;
  for (let y = top.location.y; y > top.location.y - 48 && y > 0; y--) {
    const b = blockAt(dim, x, y, z);
    if (!b) return undefined;
    if (CANOPY.has(b.typeId)) {
      canopy = true;
      continue;
    }
    if (b.isAir) continue;
    const ok = b.typeId === "endx:end_moss" || (canopy && JUNGLE_GROUND.has(b.typeId));
    return ok && isOpen(dim, x, y + 1, z) && isOpen(dim, x, y + 2, z) ? y : undefined;
  }
  return undefined;
}

function isPeaceful() {
  try {
    return String(world.getDifficulty()).toLowerCase() === "peaceful";
  } catch {
    return false;
  }
}

function tryMossSkeleton(player) {
  const dim = player.dimension;
  const p = player.location;
  if (p.x * p.x + p.z * p.z < MAIN_ISLAND_RADIUS * MAIN_ISLAND_RADIUS) return;
  for (let tries = 0; tries < SKELETON_TRIES; tries++) {
    const angle = Math.random() * Math.PI * 2;
    const dist = SKELETON_MIN_DIST + Math.random() * (SKELETON_MAX_DIST - SKELETON_MIN_DIST);
    const x = Math.floor(p.x + Math.cos(angle) * dist);
    const z = Math.floor(p.z + Math.sin(angle) * dist);
    const y = skeletonFloor(dim, x, z);
    if (y === undefined) continue;
    if (tooFarUpOrDown(p, y)) return;
    if (dim.getEntities({ location: { x: p.x, y, z: p.z }, maxDistance: CAP_RANGE, type: SKELETON }).length >= SKELETON_CAP) return;
    dim.spawnEntity(SKELETON, { x: x + 0.5, y: y + 1, z: z + 0.5 });
    return;
  }
}

system.runInterval(() => {
  let players;
  try {
    players = world.getDimension("the_end").getPlayers();
  } catch {
    return;
  }
  const peaceful = isPeaceful();
  for (const player of players) {
    try {
      if (Math.random() < HERD_CHANCE) tryMossHerd(player);
      if (!peaceful && Math.random() < SKELETON_CHANCE) tryMossSkeleton(player);
    } catch {
      // player left, or the area isn't loaded
    }
  }
}, HERD_EVERY);

// Ender Chickens live on plain End stone out in the open (where the endermen walk), on the
// outer islands only. Now and then one or two appear near a player, never more than
// CHICKEN_CAP nearby. (The game's own spawning was too hit-and-miss for them: some places got
// three in five minutes and some got none, and it stops once the moss herds fill the island.)
const CHICKEN_EVERY = 400; // ticks between tries (20 seconds, like the herds)
const CHICKEN_CHANCE = 0.5; // chance each try actually looks for a spot
const CHICKEN_CAP = 3; // no more if this many Ender Chickens are already within CAP_RANGE
const CHICKEN_GROUP = [1, 2]; // they come alone or in pairs
const CHICKEN_TRIES = 8; // random spots looked at per try
const CHICKEN_MIN_DIST = 24; // blocks from the player (never right next to them)
const CHICKEN_MAX_DIST = 44;
const CHICKEN_MAX_HEIGHT = 40; // the ground must be this close above or below the player

// How many Ender Chickens are within `range` blocks of a spot, measured flat along the ground.
// (Height doesn't count, so a player flying high up or falling still "sees" the chickens below
// and no extra ones get added.)
function chickensAround(dim, p, range) {
  let count = 0;
  for (const chicken of dim.getEntities({ type: ENDER_CHICKEN })) {
    const dx = chicken.location.x - p.x;
    const dz = chicken.location.z - p.z;
    if (dx * dx + dz * dz <= range * range) count++;
  }
  return count;
}

// The y of the End stone in column x,z if it is the top block there (open sky above), or undefined.
function openStone(dim, x, z) {
  if (x * x + z * z < MAIN_ISLAND_RADIUS * MAIN_ISLAND_RADIUS) return undefined;
  let top;
  try {
    top = dim.getTopmostBlock({ x, z });
  } catch {
    return undefined;
  }
  return top && top.typeId === "minecraft:end_stone" ? top.location.y : undefined;
}

function tryEnderChickens(player) {
  const dim = player.dimension;
  const p = player.location;
  if (p.x * p.x + p.z * p.z < MAIN_ISLAND_RADIUS * MAIN_ISLAND_RADIUS) return;
  const around = chickensAround(dim, p, CAP_RANGE);
  if (around >= CHICKEN_CAP) return;
  for (let tries = 0; tries < CHICKEN_TRIES; tries++) {
    const angle = Math.random() * Math.PI * 2;
    const dist = CHICKEN_MIN_DIST + Math.random() * (CHICKEN_MAX_DIST - CHICKEN_MIN_DIST);
    const x = Math.floor(p.x + Math.cos(angle) * dist);
    const z = Math.floor(p.z + Math.sin(angle) * dist);
    const y = openStone(dim, x, z);
    if (y === undefined || Math.abs(y - p.y) > CHICKEN_MAX_HEIGHT) continue;
    dim.spawnEntity(ENDER_CHICKEN, { x: x + 0.5, y: y + 1, z: z + 0.5 });
    // maybe a friend right next to it, if there is room under the cap
    const friends = Math.min(randInt(CHICKEN_GROUP[0], CHICKEN_GROUP[1]), CHICKEN_CAP - around) - 1;
    for (let i = 0, placed = 0; i < 6 && placed < friends; i++) {
      const fx = x + randInt(-2, 2);
      const fz = z + randInt(-2, 2);
      if ((fx === x && fz === z) || openStone(dim, fx, fz) !== y) continue; // same flat bit of End stone
      dim.spawnEntity(ENDER_CHICKEN, { x: fx + 0.5, y: y + 1, z: fz + 0.5 });
      placed++;
    }
    return;
  }
}

system.runInterval(() => {
  let players;
  try {
    players = world.getDimension("the_end").getPlayers();
  } catch {
    return;
  }
  for (const player of players) {
    try {
      if (Math.random() < CHICKEN_CHANCE) tryEnderChickens(player);
    } catch {
      // player left, or the area isn't loaded
    }
  }
}, CHICKEN_EVERY);

// Chorus Hens and Ender Chickens flutter down like chickens: their falling speed is capped every tick.
const HEN_MAX_FALL = 0.15; // blocks per tick (a chicken falls about 0.19)
const FLUTTERERS = [HEN, ENDER_CHICKEN];
system.runInterval(() => {
  for (const id of DIMENSIONS) {
    for (const type of FLUTTERERS) {
      let hens;
      try {
        hens = world.getDimension(id).getEntities({ type });
      } catch {
        continue;
      }
      for (const hen of hens) {
        try {
          const vy = hen.getVelocity().y;
          if (vy < -HEN_MAX_FALL && !hen.isOnGround) {
            hen.applyImpulse({ x: 0, y: -HEN_MAX_FALL - vy, z: 0 });
          }
        } catch {
          // the bird just unloaded or died
        }
      }
    }
  }
}, 1);

// Ender Chickens blink a few blocks away when something hurts them, like a tiny enderman.
// The hops are short and always land on solid ground (never off the edge of an island),
// so you can still catch one. A chicken on a lead stays put.
const BLINK_MIN = 3; // blocks
const BLINK_MAX = 6;
const BLINK_REST = 30; // ticks before the same chicken can blink again (1.5 seconds)
const BLINK_TRIES = 12; // random spots looked at per blink
const BLINK_HEIGHTS = [0, 1, -1, 2, -2, 3, -3]; // landing spots up to 3 blocks higher or lower
const lastBlink = new Map(); // chicken id -> the tick it last blinked

// The y a chicken could stand at in column x,z near height y: ground under its feet and
// two open blocks for the chicken. undefined if there is no such spot.
function blinkFloor(dim, x, y, z) {
  for (const dy of BLINK_HEIGHTS) {
    const ground = blockAt(dim, x, y + dy - 1, z);
    if (!ground || ground.isAir || ground.isLiquid) continue;
    if (blockAt(dim, x, y + dy, z)?.isAir && blockAt(dim, x, y + dy + 1, z)?.isAir) return y + dy;
  }
  return undefined;
}

// A little puff of purple enderman sparkles and the enderman "vwoop" sound.
function blinkPuff(dim, at) {
  try {
    dim.playSound("mob.endermen.portal", at, { volume: 0.6, pitch: 1.5 });
    for (let i = 0; i < 8; i++) {
      dim.spawnParticle("minecraft:mob_portal", {
        x: at.x + Math.random() - 0.5,
        y: at.y + Math.random() * 0.8,
        z: at.z + Math.random() - 0.5,
      });
    }
  } catch {
    // nobody close enough to see or hear it
  }
}

world.afterEvents.entityHurt.subscribe(
  (ev) => {
    const chicken = ev.hurtEntity;
    try {
      if (!isValid(chicken) || chicken.typeId !== ENDER_CHICKEN) return;
      if (!(chicken.getComponent("minecraft:health")?.currentValue > 0)) return; // that hit finished it
      if (chicken.getComponent("minecraft:leashable")?.isLeashed) return;
      const now = system.currentTick;
      if (now - (lastBlink.get(chicken.id) ?? -BLINK_REST) < BLINK_REST) return;
      const dim = chicken.dimension;
      const from = chicken.location;
      for (let tries = 0; tries < BLINK_TRIES; tries++) {
        const angle = Math.random() * Math.PI * 2;
        const dist = BLINK_MIN + Math.random() * (BLINK_MAX - BLINK_MIN);
        const x = Math.floor(from.x + Math.cos(angle) * dist);
        const z = Math.floor(from.z + Math.sin(angle) * dist);
        const y = blinkFloor(dim, x, Math.floor(from.y), z);
        if (y === undefined) continue;
        const to = { x: x + 0.5, y, z: z + 0.5 };
        chicken.teleport(to);
        if (lastBlink.size > 200) lastBlink.clear(); // don't remember chickens forever
        lastBlink.set(chicken.id, now);
        blinkPuff(dim, from);
        blinkPuff(dim, to);
        return;
      }
    } catch {
      // the chicken just unloaded or died
    }
  },
  { entityTypes: [ENDER_CHICKEN] }
);

// Main dragon island: remove natural spawns there, so animals only live on the outer islands.
world.afterEvents.entitySpawn.subscribe((ev) => {
  const e = ev.entity;
  if (ev.cause !== "Spawned" || !isValid(e) || !ANIMALS.has(e.typeId)) return;
  if (e.dimension.id !== "minecraft:the_end") return;
  const { x, z } = e.location;
  if (x * x + z * z >= MAIN_ISLAND_RADIUS * MAIN_ISLAND_RADIUS) return;
  const dim = e.dimension;
  if (dim.getPlayers({ location: e.location, maxDistance: PLAYER_NEAR }).length > 0) return; // egg or /summon
  if (dim.getPlayers({ location: e.location, maxDistance: PLAYER_FAR }).length === 0) return; // /summon far from everyone
  e.remove();
});
