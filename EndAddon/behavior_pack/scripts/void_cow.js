// Void Cows: drinking Void Milk, and the herds that graze on the End Plains.
// - Milking is in entities/void_cow.json (an empty bucket on a grown-up cow gives a Bucket of
//   Void Milk). Drinking it and getting the bucket back is in items/void_milk_bucket.json.
// - This script adds what the milk DOES: it washes away every effect, like normal milk, and
//   then makes you light as a feather for a little while (Slow Falling).
// - Herds graze on the End Grass of the End Plains. The game's own spawn rules won't use our
//   grass block, so this script places those herds near players. The spawn rule
//   (spawn_rules/void_cow.json) adds a few more on plain End stone.
import { world, system } from "@minecraft/server";

const COW = "endx:void_cow";
const MILK = "endx:void_milk_bucket";

// ---- Void Milk
const FLOAT_SECONDS = 30; // how long the Slow Falling lasts (0 = plain milk, no floating)

world.afterEvents.itemCompleteUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== MILK) return;
  const player = ev.source;
  try {
    for (const effect of player.getEffects()) player.removeEffect(effect.typeId);
    if (FLOAT_SECONDS > 0) player.addEffect("slow_falling", FLOAT_SECONDS * 20);
  } catch {
    // the player left just as they finished drinking
  }
});

// ---- Herds on the End Plains
const MAIN_ISLAND_RADIUS = 600; // no herds closer than this to 0,0 (same as end_animals.js)
const HERD_EVERY = 400; // ticks between tries (20 seconds, like the game's own animal spawning)
const HERD_CHANCE = 0.5; // chance each try actually looks for a spot
const HERD_MIN_DIST = 24; // blocks from the player (never right next to them)
const HERD_MAX_DIST = 44;
const HERD_CAP = 5; // no new herds if this many plains-herd cows are already within CAP_RANGE
const CAP_RANGE = 64;
const HERD_SIZE = [2, 3];
const HERD_TAG = "endx_plains_herd";
const GRASS = "endx:end_grass";
// Plants a cow can stand in (they grow on top of the grass).
const PLANTS = new Set(["endx:end_grass_tuft", "endx:tall_end_grass", "endx:starbloom"]);

const randInt = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));

function blockAt(dim, x, y, z) {
  try {
    return dim.getBlock({ x, y, z });
  } catch {
    return undefined; // unloaded or outside the world
  }
}

function isOpen(dim, x, y, z) {
  const b = blockAt(dim, x, y, z);
  return b !== undefined && (b.isAir || PLANTS.has(b.typeId));
}

// The y of the End Grass a cow could stand on in column x,z (out in the open), or undefined.
function grassFloor(dim, x, z) {
  let top;
  try {
    top = dim.getTopmostBlock({ x, z });
  } catch {
    return undefined;
  }
  if (!top) return undefined;
  let y = top.location.y;
  for (let i = 0; i < 3 && PLANTS.has(blockAt(dim, x, y, z)?.typeId); i++) y--; // look under the plants
  if (blockAt(dim, x, y, z)?.typeId !== GRASS) return undefined;
  return isOpen(dim, x, y + 1, z) && isOpen(dim, x, y + 2, z) ? y : undefined;
}

function tryPlainsHerd(player) {
  const dim = player.dimension;
  const p = player.location;
  if (p.x * p.x + p.z * p.z < MAIN_ISLAND_RADIUS * MAIN_ISLAND_RADIUS) return;
  for (let tries = 0; tries < 8; tries++) {
    const angle = Math.random() * Math.PI * 2;
    const dist = HERD_MIN_DIST + Math.random() * (HERD_MAX_DIST - HERD_MIN_DIST);
    const x = Math.floor(p.x + Math.cos(angle) * dist);
    const z = Math.floor(p.z + Math.sin(angle) * dist);
    const y = grassFloor(dim, x, z);
    if (y === undefined) continue;
    // No herds for a player flying far above (or falling far below) the plain, and count the
    // cows already nearby at the ground's height: from way up nothing would look nearby.
    if (Math.abs(p.y - y) > 40) return;
    const around = dim.getEntities({ location: { x: p.x, y, z: p.z }, maxDistance: CAP_RANGE, tags: [HERD_TAG] });
    if (around.length >= HERD_CAP) return;
    const size = randInt(HERD_SIZE[0], HERD_SIZE[1]);
    let placed = 0;
    for (let i = 0; i < size * 3 && placed < size; i++) {
      const hx = x + randInt(-2, 2);
      const hz = z + randInt(-2, 2);
      if (grassFloor(dim, hx, hz) !== y) continue; // same bit of plain, same height
      dim.spawnEntity(COW, { x: hx + 0.5, y: y + 1, z: hz + 0.5 }).addTag(HERD_TAG);
      placed++;
    }
    if (placed > 0) return;
  }
}

// Herds follow the world's "Mob Spawning" setting: switch it off and no new herds appear.
function mobSpawningOn() {
  try {
    return world.gameRules.doMobSpawning !== false;
  } catch {
    return true;
  }
}

system.runInterval(() => {
  if (!mobSpawningOn()) return;
  let players;
  try {
    players = world.getDimension("the_end").getPlayers();
  } catch {
    return;
  }
  for (const player of players) {
    try {
      if (Math.random() < HERD_CHANCE) tryPlainsHerd(player);
    } catch {
      // player left, or the area isn't loaded
    }
  }
}, HERD_EVERY);
