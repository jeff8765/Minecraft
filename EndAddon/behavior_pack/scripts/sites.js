// Remembered End sites (jungles, villages, caves, Void Stone fields, End Plains, End lakes, mountains), saved in the world so the
// End Finder can teleport you instantly. Shared by end_finder.js and end_villages.js.
import { world, BlockVolume } from "@minecraft/server";

const SITES_KEY = "endx:sites";
const SCANNED_KEY = "endx:scanned_patches";
const MAX_PER_KIND = 40;
const MAX_SCANNED = 400;

export const KINDS = ["jungle", "village", "cave", "stone", "plains", "lake", "mountain"];

export function getBlock(dim, x, y, z) {
  try {
    return dim.getBlock({ x, y, z });
  } catch {
    return undefined;
  }
}

// no collision: you can stand in them
const SEE_THROUGH = ["endx:void_vine", "endx:end_grass_tuft", "endx:tall_end_grass", "endx:starbloom"];
const isSolid = (b) => b !== undefined && !b.isAir && !b.isLiquid && !SEE_THROUGH.includes(b.typeId);
const isOpen = (b) => b !== undefined && (b.isAir || SEE_THROUGH.includes(b.typeId));

// A spot where a player can stand: solid floor, two open blocks above.
// With roof=true it must also be underground (something solid overhead).
export function standNear(dim, loc, radius, roof) {
  const offsets = [];
  for (let dx = -radius; dx <= radius; dx++) for (let dz = -radius; dz <= radius; dz++) offsets.push([dx, dz]);
  offsets.sort((a, b) => a[0] ** 2 + a[1] ** 2 - (b[0] ** 2 + b[1] ** 2));
  for (const [dx, dz] of offsets) {
    for (let dy = -3; dy <= 3; dy++) {
      const x = loc.x + dx, y = loc.y + dy, z = loc.z + dz;
      if (!isSolid(getBlock(dim, x, y, z))) continue;
      if (!isOpen(getBlock(dim, x, y + 1, z)) || !isOpen(getBlock(dim, x, y + 2, z))) continue;
      if (roof) {
        let covered = false;
        for (let up = 3; up <= 10 && !covered; up++) covered = isSolid(getBlock(dim, x, y + up, z));
        if (!covered) continue;
      }
      return { x: x + 0.5, y: y + 1, z: z + 0.5 };
    }
  }
  return undefined;
}

// Is this Endurn block the middle of a village square (a 3x3 of Endurn blocks)?
function plazaSpot(dim, loc) {
  for (let dx = -1; dx <= 1; dx++)
    for (let dz = -1; dz <= 1; dz++)
      if (getBlock(dim, loc.x + dx, loc.y, loc.z + dz)?.typeId !== "endx:endurn_block") return undefined;
  return standNear(dim, { x: loc.x, y: loc.y, z: loc.z + 3 }, 4, false);
}

// The highest ground near the middle of a mountain range (m = { x, z } from end_mountain_spots.js),
// or undefined if there's no mountain there (the range would be out over the void).
const MOUNTAIN_MIN_Y = 76; // plain island ground never gets this high
export function mountainSpot(dim, m) {
  let best;
  for (let dx = -24; dx <= 24; dx += 4)
    for (let dz = -24; dz <= 24; dz += 4)
      for (let y = 140; y >= MOUNTAIN_MIN_Y && (!best || y > best.y); y--) {
        const b = getBlock(dim, m.x + dx, y, m.z + dz);
        if (b === undefined) break; // not loaded
        if (b.typeId === "minecraft:end_stone") best = { x: m.x + dx, y, z: m.z + dz };
      }
  return best && standNear(dim, best, 2, false);
}

// What to look for, and how to pick a place to stand next to it.
export const TARGETS = {
  jungle: {
    label: "a Voidwood jungle",
    blocks: ["endx:end_moss"], // the jungle floor
    spot: (dim, loc) => standNear(dim, loc, 0, false),
  },
  village: {
    label: "an End Village",
    blocks: ["endx:endurn_block"], // the 3x3 in the middle of the village square
    spot: plazaSpot,
  },
  cave: {
    label: "an End Cave",
    blocks: ["endx:enderite_ore", "endx:celestial_gem_ore"], // these only grow in caves
    spot: (dim, loc) => standNear(dim, loc, 4, true),
  },
  stone: {
    label: "a Void Stone field",
    blocks: ["endx:void_stone"], // the dark rock itself (Void Crystals also grow on mountains now)
    spot: (dim, loc) => standNear(dim, loc, 3, false),
  },
  mountain: {
    label: "the Endstone Mountains",
    blocks: [], // nothing to search for: end_mountain_spots.js knows where every mountain is
    spot: () => undefined,
  },
  plains: {
    label: "the End Plains",
    blocks: ["endx:end_grass"], // the plains floor
    spot: (dim, loc) => standNear(dim, loc, 0, false),
  },
  lake: {
    label: "an End lake",
    blocks: ["endx:glimmer_sand"], // the beach and bed of every lake (you land on the beach, not in the water)
    spot: (dim, loc) => standNear(dim, loc, 2, false),
  },
};

export function kindOfBlock(typeId) {
  return KINDS.find((k) => TARGETS[k].blocks.includes(typeId));
}

// Is a remembered site still good? (Someone may have chopped the trees or dug it up,
// or a tree may have grown right where we planned to stand.) Returns a place to
// stand at or near the site, or undefined if the site is gone.
export function stillThere(dim, kind, spot) {
  const floor = { x: Math.floor(spot.x), y: Math.floor(spot.y) - 1, z: Math.floor(spot.z) };
  if (kind === "cave") return standNear(dim, floor, 3, true);
  if (kind === "mountain") return floor.y >= MOUNTAIN_MIN_Y - 3 ? standNear(dim, floor, 3, false) : undefined;
  const [blocks, r, check] =
    kind === "jungle"
      ? [["endx:end_moss"], 6, (loc) => standNear(dim, loc, 0, false)]
      : kind === "stone"
      ? [["endx:void_stone"], 8, (loc) => standNear(dim, loc, 1, false)]
      : kind === "plains"
      ? [["endx:end_grass"], 6, (loc) => standNear(dim, loc, 0, false)]
      : kind === "lake"
      ? [["endx:glimmer_sand"], 6, (loc) => standNear(dim, loc, 2, false)]
      : [["endx:endurn_block"], 8, (loc) => plazaSpot(dim, loc)];
  try {
    const vol = new BlockVolume({ x: floor.x - r, y: floor.y - 3, z: floor.z - r }, { x: floor.x + r, y: floor.y + 3, z: floor.z + r });
    for (const loc of dim.getBlocks(vol, { includeTypes: blocks }, true).getBlockLocationIterator()) {
      const s = check(loc);
      if (s) return s;
    }
  } catch {}
  return undefined;
}

// ---- saving and loading ----
function load(key, fallback) {
  try {
    const raw = world.getDynamicProperty(key);
    return typeof raw === "string" ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}
const save = (key, value) => world.setDynamicProperty(key, JSON.stringify(value));

export function getSites(kind) {
  return (load(SITES_KEY, {})[kind] ?? []).map(([x, y, z]) => ({ x, y, z }));
}

const near = (a, b, d) => Math.abs(a.x - b.x) < d && Math.abs(a.z - b.z) < d;

// Remember a site. Ignores ones within 48 blocks of a site we already know (same jungle/village/cave).
export function recordSite(kind, spot) {
  const all = load(SITES_KEY, {});
  const list = all[kind] ?? [];
  if (list.some(([x, , z]) => near({ x, z }, spot, 48))) return false;
  list.push([Math.round(spot.x * 10) / 10, Math.round(spot.y * 10) / 10, Math.round(spot.z * 10) / 10]);
  all[kind] = list.slice(-MAX_PER_KIND);
  save(SITES_KEY, all);
  return true;
}

export function forgetSite(kind, spot) {
  const all = load(SITES_KEY, {});
  all[kind] = (all[kind] ?? []).filter(([x, , z]) => !near({ x, z }, spot, 1));
  save(SITES_KEY, all);
}

export const patchKey = (x0, z0) => `${x0},${z0}`;
export const isScanned = (x0, z0) => load(SCANNED_KEY, []).includes(patchKey(x0, z0));
export function markScanned(x0, z0) {
  const list = load(SCANNED_KEY, []);
  list.push(patchKey(x0, z0));
  save(SCANNED_KEY, list.slice(-MAX_SCANNED));
}

export const warmupEnabled = () => world.getDynamicProperty("endx:warmup") !== false;
export const setWarmup = (on) => world.setDynamicProperty("endx:warmup", on);

// Called when a village wakes up (its Village Heart fires): remember its square.
export function noteVillageNear(dim, loc) {
  if (dim.id !== "minecraft:the_end") return;
  try {
    const vol = new BlockVolume({ x: loc.x - 20, y: loc.y - 4, z: loc.z - 20 }, { x: loc.x + 20, y: loc.y + 4, z: loc.z + 20 });
    for (const l of dim.getBlocks(vol, { includeTypes: ["endx:endurn_block"] }, true).getBlockLocationIterator()) {
      const spot = plazaSpot(dim, l);
      if (spot) {
        recordSite("village", spot);
        return;
      }
    }
  } catch {}
}
