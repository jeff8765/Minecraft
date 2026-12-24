// Small helpers shared by the Trampoline Park scripts.
import { system, world } from "@minecraft/server";

export const OW = () => world.getDimension("overworld");

/** The players in the overworld and where they are, [{ p, l }], looked up once a tick (forty rides ask every tick). */
let seenAt = -1;
let seen = [];
export function playersNow() {
  if (seenAt === system.currentTick) return seen;
  seenAt = system.currentTick;
  seen = [];
  for (const p of world.getAllPlayers()) {
    try {
      if (p.dimension.id === "minecraft:overworld") seen.push({ p, l: p.location });
    } catch {}
  }
  return seen;
}

export function tell(player, text) {
  try {
    player.sendMessage(text);
  } catch {}
}

/** Tell everyone in the world. */
export function tellAll(text) {
  try {
    world.sendMessage(text);
  } catch {}
}

const lastToast = new Map(); // player id -> tick of the last pop-up on the action bar

export function actionBar(player, text) {
  try {
    player.onScreenDisplay.setActionBar(text);
    lastToast.set(player.id, system.currentTick);
  } catch {}
}

/** Did this player get a pop-up on the action bar in the last `ticks` ticks? */
export const recentToast = (player, ticks) => system.currentTick - (lastToast.get(player.id) ?? -1000) < ticks;

/** Big words in the middle of the screen. */
export function title(player, big, small = "", ticks = 40) {
  try {
    player.onScreenDisplay.setTitle(big, { subtitle: small, fadeInDuration: 4, stayDuration: ticks, fadeOutDuration: 8 });
  } catch {}
}

export function sound(entityOrDim, id, location, options) {
  try {
    if (location) entityOrDim.playSound(id, location, options);
    else entityOrDim.dimension.playSound(id, entityOrDim.location, options);
  } catch {}
}

/** A sound only one player hears. */
export function ding(player, id, pitch = 1, volume = 1) {
  try {
    player.playSound(id, { pitch, volume });
  } catch {}
}

export function particle(dimension, id, location) {
  try {
    dimension.spawnParticle(id, location);
  } catch {}
}

export const rand = (lo, hi) => lo + Math.random() * (hi - lo);
export const randInt = (lo, hi) => Math.floor(rand(lo, hi + 1));
export const pick = (list) => list[Math.floor(Math.random() * list.length)];

/** Pick one row from a list by its weight: rows = [[row, weight], ...]. */
export function pickWeighted(rows) {
  const total = rows.reduce((s, r) => s + Math.max(0, r[1]), 0);
  if (total <= 0) return undefined;
  let x = Math.random() * total;
  for (const [row, w] of rows) {
    if (w <= 0) continue;
    x -= w;
    if (x < 0) return row;
  }
  return rows[rows.length - 1][0];
}

export const dist2 = (a, b) => (a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2;
export const flat2 = (a, b) => (a.x - b.x) ** 2 + (a.z - b.z) ** 2;
export const floorV = (v) => ({ x: Math.floor(v.x), y: Math.floor(v.y), z: Math.floor(v.z) });
export const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });

/** The block at a place, or undefined if that place is not loaded. Never throws. */
export function blockAt(dim, pos) {
  try {
    return dim.getBlock(pos);
  } catch {
    return undefined;
  }
}

/** Saved values: JSON in a world dynamic property. */
export function load(key, fallback) {
  // Reading too early (before the world has loaded) throws, and that is let through on purpose: callers cache
  // what they load, and caching the empty fallback would make the next save wipe the real saved game.
  const raw = world.getDynamicProperty(key);
  if (raw === undefined) return fallback;
  try {
    return JSON.parse(raw);
  } catch {
    console.warn(`[bounce] saved ${key} could not be read; starting it fresh`);
    return fallback;
  }
}

export function save(key, value) {
  try {
    world.setDynamicProperty(key, JSON.stringify(value));
  } catch (e) {
    console.warn(`[bounce] could not save ${key}: ${e}`);
  }
}

/** Saved values on one player. */
export function loadP(player, key, fallback) {
  try {
    const raw = player.getDynamicProperty(key);
    return raw === undefined ? fallback : JSON.parse(raw);
  } catch {
    return fallback;
  }
}

export function saveP(player, key, value) {
  try {
    player.setDynamicProperty(key, JSON.stringify(value));
  } catch (e) {
    console.warn(`[bounce] could not save ${key} on ${player.name}: ${e}`);
  }
}

/** Give an item; if the bag is full it drops at the player's feet. */
export function giveItem(player, stack) {
  try {
    const left = player.getComponent("minecraft:inventory").container.addItem(stack);
    if (left) player.dimension.spawnItem(left, player.location);
  } catch {}
}

/** How many of an item a player carries. */
export function countItem(player, id) {
  let n = 0;
  try {
    const c = player.getComponent("minecraft:inventory").container;
    for (let i = 0; i < c.size; i++) {
      const it = c.getItem(i);
      if (it?.typeId === id) n += it.amount;
    }
  } catch {}
  return n;
}

/** Take n of an item out of a player's bag. Returns true if they had that many (nothing is taken otherwise). */
export function takeItem(player, id, n = 1) {
  if (countItem(player, id) < n) return false;
  try {
    const c = player.getComponent("minecraft:inventory").container;
    for (let i = 0; i < c.size && n > 0; i++) {
      const it = c.getItem(i);
      if (it?.typeId !== id) continue;
      const take = Math.min(n, it.amount);
      n -= take;
      if (take >= it.amount) c.setItem(i, undefined);
      else {
        it.amount -= take;
        c.setItem(i, it);
      }
    }
  } catch {
    return false;
  }
  return n === 0;
}

export const heldItem = (player) => {
  try {
    return player.getComponent("minecraft:inventory").container.getItem(player.selectedSlotIndex);
  } catch {
    return undefined;
  }
};

/** Turn a local offset (right, up, out) of a building that faces `facing` into a world offset.
 * facing 0 = the building's "out" points +z (south), 1 = -x (west), 2 = -z (north), 3 = +x (east). */
export function turn(dx, dz, facing) {
  switch (facing & 3) {
    case 0:
      return [dx, dz];
    case 1:
      return [-dz, dx];
    case 2:
      return [-dx, -dz];
    default:
      return [dz, -dx];
  }
}

export const DIRS = ["south", "west", "north", "east"]; // the way "out" points for each facing
