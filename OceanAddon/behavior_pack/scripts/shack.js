// The Fishing Shack: where it goes, building it, and welcoming players to it.
//
// A new world: the first player who joins is welcomed, and the game looks for the sea. First right around them; if
// there is no good spot there it looks farther and farther out (rings of probes, up to S.FAR blocks): far-away land
// is loaded for a moment with ticking areas, a few chunks at a time. Where a probe sees the sea, the coast between
// there and the player is found and checked for a good spot. The shack is built there on stilts over the water
// (with its own Boat Port, and a cleared yard on the land by the bridge), everyone who has been welcomed is brought
// inside, and it becomes the world's spawn. Only if there is no sea anywhere near, they get a Fishing Shack Kit:
// walk to the sea and use it at the water's edge.
// The plan is tools/ocean/shack.py (-> shack_table.js). Upgrades build more PARTS (the Bunk Room, the Lighthouse).
//
// Cheats (and tests):  /scriptevent ocean:shack here        build it at the best place near you
//                      /scriptevent ocean:shack tp          go to the shack
//                      /scriptevent ocean:shack repair      put back the Tool Stand, Fish Crate and Shack Desk
//                      /scriptevent ocean:shack auto off    don't build one by itself for new players
//                      /scriptevent ocean:shack far 300     look for the sea at most 300 blocks away (0: only nearby)
import { world, system, BlockPermutation, BlockVolume, ItemStack } from "@minecraft/server";
import { SPECS, PARTS, STILTS, FOOTPRINT, OPEN_SEA, BRIDGE, YARD, BOAT_PORT, SPOTS } from "./shack_table.js";
import { state, saveState, me, saveMe, upgradeLevel, showBoard } from "./state.js";
import { OW, tell, title, ding, giveItem, turn, blockAt, countItem, isSeaAt, actionBar } from "./util.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";
import { buildPortAt, onPortsChanged } from "./boat.js";

export const S = {
  NEAR: 34, // the shack's corner may be this far from where you look (around you, or around a coast far away)
  FAR: 1000, // how far out the search for the sea may go (blocks)
  RING: 128, // the probes go out in rings this far apart (and about this far apart along a ring)
  PROBES: 6, // probe areas loaded at once
  BUILD_PER_TICK: 6, // boxes placed per tick while building
  WELCOME_DELAY: 80, // ticks after joining before the welcome (lets the land around the player load)
  LAND_NEAR: 10, // the land must be this close to the deck's back edge (the bridge)
  RAY_TOP: 112, // looking for the sea, rays start at this height (the sea is at about 62)
};

// ------------------------------------------------------------------------------- where things are
/** The shack's place: {x, y, z, facing} (x, z = its corner 0,0; y = the deck's height), or null. */
export const shackSite = () => state().shack;
export const isShackBuilt = () => !!state().shack?.built;

/** A spot of the plan in the world (block corner). */
export function at(site, lx, ly, lz) {
  const [dx, dz] = turn(lx, lz, site.facing);
  return { x: site.x + dx, y: site.y + ly, z: site.z + dz };
}
/** A spot from SPOTS, as the middle of its block (ready to stand on / teleport to). */
export function spot(name) {
  const site = shackSite();
  const s = SPOTS[name];
  if (!site || !s) return undefined;
  const p = at(site, s[0], s[1], s[2]);
  return { x: p.x + 0.5, y: p.y, z: p.z + 0.5 };
}
const VEC = { "+x": [1, 0], "-x": [-1, 0], "+z": [0, 1], "-z": [0, -1] };
/** Which way (north/south/east/west) a direction of the plan points in the world. */
export function worldDir(site, local) {
  const [a, b] = VEC[local];
  const [dx, dz] = turn(a, b, site.facing);
  return dx === 1 ? "east" : dx === -1 ? "west" : dz === 1 ? "south" : "north";
}
const YAW = { south: 0, west: 90, north: 180, east: -90 };
/** Where hired workers fish: [{x, y, z, yaw}] (the first `n`, or all). */
export function fishingSpots() {
  const site = shackSite();
  if (!site) return [];
  return SPOTS.fishing.map(([x, y, z, look]) => {
    const p = at(site, x, y, z);
    return { x: p.x + 0.5, y: p.y, z: p.z + 0.5, yaw: YAW[worldDir(site, look)] };
  });
}
/** The ground the shack covers in the world, with the bridge and the yard: {x0, x1, z0, z1, y} (y = standing height). */
export function shackBounds(site = shackSite()) {
  const [x0, x1, , z1] = FOOTPRINT;
  const back = BRIDGE.longest + YARD.deep + 1;
  const a = at(site, x0 - 1, 1, -back);
  const b = at(site, x1 + 1, 1, z1 + 1);
  return { x0: Math.min(a.x, b.x), x1: Math.max(a.x, b.x), z0: Math.min(a.z, b.z), z1: Math.max(a.z, b.z), y: a.y };
}

// ------------------------------------------------------------------------------- ticking areas
// Far-away land is only there while something keeps it loaded: the search loads it with ticking areas (our own
// names; a world may have 10 at most), waits until the chunks are there, looks, and takes the area away again.
const AREA = "ocean_shack_";
const AREAS = ["p0", "p1", "p2", "p3", "p4", "p5", "b0", "b1", "b2", "b3", "site", "build"];

const areaLog = []; // the last few ticking areas asked for (for tests)
function addArea(name, box) {
  const cmd = `tickingarea add ${box.x0} 0 ${box.z0} ${box.x1} 0 ${box.z1} ${AREA}${name}`;
  let ok = false;
  try {
    ok = OW().runCommand(cmd).successCount > 0;
    if (!ok) {
      removeArea(name); // (one left over with the same name?)
      ok = OW().runCommand(cmd).successCount > 0;
    }
  } catch (e) {
    areaLog.push(`${name} ERR ${e}`);
  }
  if (name[0] !== "p") areaLog.push(`${system.currentTick} add ${name} ${box.x0},${box.z0} ${ok}`);
  if (areaLog.length > 40) areaLog.shift();
  return ok;
}
function removeArea(name) {
  try {
    OW().runCommand(`tickingarea remove ${AREA}${name}`);
  } catch {}
}
const removeAllAreas = () => AREAS.forEach(removeArea);

/** Is this chunk there, land and all? (A chunk that is still being made is all air: look at its very bottom.) */
function chunkReady(dim, x, z) {
  const b = blockAt(dim, { x, y: dim.heightRange.min, z });
  return !!b && !b.isAir;
}
/** Is every chunk of a box there? */
function isLoaded(dim, box) {
  for (let x = box.x0 + 8; x <= box.x1 + 15; x += 16) {
    for (let z = box.z0 + 8; z <= box.z1 + 15; z += 16) {
      if (!chunkReady(dim, Math.min(x, box.x1), Math.min(z, box.z1))) return false;
    }
  }
  return true;
}

/** Keep a box loaded and wait (up to `ticks`) until it is. -> true if it is all there */
async function loadArea(dim, name, box, ticks) {
  if (isLoaded(dim, box)) {
    addArea(name, box); // (keep it so while we work there)
    return true;
  }
  if (!addArea(name, box)) return false;
  // wait until every chunk is there; if a few never come (it happens far away), go on without them after a while
  let best = 0,
    since = 0;
  for (let t = 0; t < ticks; t += 5) {
    await system.waitTicks(5);
    const n = countReady(dim, box);
    if (n.ready === n.all) return true;
    if (n.ready > best) [best, since] = [n.ready, t];
    else if (t - since > 200 && n.ready >= n.all * 0.8) break;
  }
  const n = countReady(dim, box);
  areaLog.push(`${system.currentTick} ${name} not all loaded: ${n.ready}/${n.all} missing ${n.missing.slice(0, 12).join(" ")}`);
  return false;
}
function countReady(dim, box) {
  let ready = 0,
    all = 0;
  const missing = [];
  for (let x = box.x0 + 8; x <= box.x1 + 7; x += 16) {
    for (let z = box.z0 + 8; z <= box.z1 + 7; z += 16) {
      all++;
      if (chunkReady(dim, Math.min(x, box.x1), Math.min(z, box.z1))) ready++;
      else missing.push(`${x >> 4},${z >> 4}${blockAt(dim, { x: Math.min(x, box.x1), y: 0, z: Math.min(z, box.z1) }) ? "a" : "u"}`);
    }
  }
  return { ready, all, missing };
}

/** The chunk a spot is in. */
const chunkBox = (x, z) => {
  const x0 = Math.floor(x / 16) * 16,
    z0 = Math.floor(z / 16) * 16;
  return { x0, z0, x1: x0 + 15, z1: z0 + 15 };
};
/** 10 x 10 chunks (the most one ticking area may have) with (x, z) about in the middle. */
const tileAround = (x, z) => {
  const x0 = (Math.floor(x / 16) - 4) * 16,
    z0 = (Math.floor(z / 16) - 4) * 16;
  return { x0, z0, x1: x0 + 159, z1: z0 + 159 };
};

// ------------------------------------------------------------------------------- building
const STAIRS = { east: 0, west: 1, south: 2, north: 3 }; // weirdo_direction = the HIGH side
const FACING = { north: 2, south: 3, west: 4, east: 5 }; // facing_direction of ladders and wall signs
const BED = { south: 0, west: 1, north: 2, east: 3 }; // bed direction = where the pillow end is

function permutation(site, spec) {
  const d = spec.dir ? worldDir(site, spec.dir) : undefined;
  switch (spec.k) {
    case "stairs":
      return BlockPermutation.resolve(spec.id, { weirdo_direction: STAIRS[d], upside_down_bit: !!spec.top });
    case "face":
      return BlockPermutation.resolve(spec.id, { "minecraft:cardinal_direction": d });
    case "log":
      return BlockPermutation.resolve(spec.id, { pillar_axis: spec.axis === "y" ? "y" : (spec.axis === "x") === (site.facing % 2 === 0) ? "x" : "z" });
    case "slab":
      return BlockPermutation.resolve(spec.id, { "minecraft:vertical_half": spec.top ? "top" : "bottom" });
    case "lantern":
      return BlockPermutation.resolve(spec.id, { hanging: !!spec.hanging });
    case "ladder":
    case "sign":
      return BlockPermutation.resolve(spec.id, { facing_direction: FACING[d] });
    case "barrel":
      return BlockPermutation.resolve(spec.id, { facing_direction: 1, open_bit: false });
    default:
      return BlockPermutation.resolve(spec.id);
  }
}

/** One half of a closed door. (Doors name their way with "minecraft:cardinal_direction"; older games used "direction".) */
function doorPermutation(id, dir, upper) {
  try {
    return BlockPermutation.resolve(id, { "minecraft:cardinal_direction": dir, upper_block_bit: upper, open_bit: false });
  } catch {
    return BlockPermutation.resolve(id, { direction: { east: 0, south: 1, west: 2, north: 3 }[dir], upper_block_bit: upper, open_bit: false });
  }
}

function placeBox(dim, site, spec, box) {
  const [x0, y0, z0, x1, y1, z1] = box;
  const a = at(site, x0, y0, z0);
  if (spec.k === "bed") {
    const [vx, vz] = VEC[spec.dir];
    const h = at(site, x0 + vx, y0, z0 + vz);
    const dir = BED[worldDir(site, spec.dir)];
    dim.getBlock(a)?.setPermutation(BlockPermutation.resolve("minecraft:bed", { direction: dir, head_piece_bit: false }));
    dim.getBlock(h)?.setPermutation(BlockPermutation.resolve("minecraft:bed", { direction: dir, head_piece_bit: true }));
    return;
  }
  if (spec.k === "door") {
    const dir = worldDir(site, spec.dir);
    dim.getBlock(a)?.setPermutation(doorPermutation(spec.id, dir, false));
    dim.getBlock({ x: a.x, y: a.y + 1, z: a.z })?.setPermutation(doorPermutation(spec.id, dir, true));
    return;
  }
  const perm = permutation(site, spec);
  const b = at(site, x1, y1, z1);
  if (a.x === b.x && a.y === b.y && a.z === b.z) dim.getBlock(a)?.setPermutation(perm);
  else dim.fillBlocks(new BlockVolume(a, b), perm);
  if (spec.k === "sign") {
    try {
      const sign = dim.getBlock(a)?.getComponent("minecraft:sign");
      sign?.setText(spec.text);
      sign?.setWaxed(true);
    } catch {}
  }
}

const SOFT = /water|air|seagrass|kelp|sea_pickle|bubble_column|coral|lily|vine/;
/** A post from under the deck down to the sea floor. */
function stilt(dim, site, lx, lz) {
  const top = at(site, lx, -1, lz);
  for (let y = top.y; y > top.y - 48 && y > dim.heightRange.min; y--) {
    const b = blockAt(dim, { x: top.x, y, z: top.z });
    if (!b || !SOFT.test(b.typeId)) break;
    b.setPermutation(BlockPermutation.resolve("minecraft:spruce_log"));
  }
}

/** The walkway from the deck to the land. -> how long it is */
function bridge(dim, site) {
  const planks = BlockPermutation.resolve("minecraft:spruce_planks");
  const air = BlockPermutation.resolve("minecraft:air");
  for (let d = 1; d <= BRIDGE.longest; d++) {
    const mid = at(site, 0, -1, -d);
    const below = blockAt(dim, mid);
    if (!below || !SOFT.test(below.typeId) || below.typeId === "minecraft:air") return d - 1; // land
    for (let x = -BRIDGE.half_width; x <= BRIDGE.half_width; x++) {
      const p = at(site, x, 0, -d);
      const here = blockAt(dim, p);
      if (here && SOFT.test(here.typeId)) here.setPermutation(planks);
      for (let up = 1; up <= 2; up++) {
        const above = blockAt(dim, { x: p.x, y: p.y + up, z: p.z });
        if (above && SOFT.test(above.typeId) && above.typeId !== "minecraft:air") above.setPermutation(air);
      }
    }
    if (d % 3 === 0) {
      stilt(dim, site, -BRIDGE.half_width, -d);
      stilt(dim, site, BRIDGE.half_width, -d);
    }
  }
  return BRIDGE.longest;
}

// ---- the yard: the land where the bridge comes ashore, cleared and made flat at the deck's height
// taken away: trees and plants (and snow);  ground: dug down or filled up;  anything else (water, something built,
// a big hill or a deep hole) and that column is left as it is
const PLANT = /log|leaves|_wood|grass$|fern|flower|bush|vine|mushroom|bamboo|cactus|sugar_cane|reeds|snow_layer|sapling|propagule|azalea|dandelion|poppy|orchid|allium|tulip|daisy|cornflower|lily_of_the_valley|rose|peony|lilac|sunflower|berry|pumpkin|melon|bee_nest|moss_carpet|petals|leaf_litter|cocoa|hanging_roots|torchflower|pitcher|lichen|wildflowers|cactus_flower|web/;
const GROUND = /dirt|grass_block|podzol|mycelium|sand|gravel|clay|stone|andesite|diorite|granite|deepslate|tuff|calcite|terracotta|mud$|moss_block|snow$|ice$|_ore|bedrock|basalt|magma/;
const BUILT = /brick|slab|stairs|wall|polished|chiseled|smooth|cut_|cobble|path|farmland/;
const WET = /water|lava|bubble_column|kelp|seagrass/;
const SHALLOW = /^minecraft:(water|flowing_water|kelp|seagrass|tall_seagrass)$/;

function* yardJob(dim, site) {
  const top = dim.heightRange.max - 1;
  const ray = { includeLiquidBlocks: true, includePassableBlocks: true, maxDistance: top - dim.heightRange.min };
  const down = { x: 0, y: -1, z: 0 };
  const air = BlockPermutation.resolve("minecraft:air");
  const dirt = BlockPermutation.resolve("minecraft:dirt");
  const sand = BlockPermutation.resolve("minecraft:sand");
  const grass = BlockPermutation.resolve("minecraft:grass_block");
  const level = site.y; // the yard's top block is level with the deck's planks
  const start = (site.bridge ?? 0) + 1;
  let done = 0;
  for (let lz = -start; lz > -start - YARD.deep; lz--) {
    for (let lx = -YARD.half; lx <= YARD.half; lx++) {
      try {
        const c = at(site, lx, 0, lz);
        const hit = dim.getBlockFromRay({ x: c.x + 0.5, y: top, z: c.z + 0.5 }, down, ray)?.block;
        if (!hit) continue;
        const high = hit.location.y;
        // right where the bridge comes ashore, shallow water is filled in too (the bridge stops where its middle
        // reaches land, and its sides may still be over water)
        const landing = lz >= -start - 2 && Math.abs(lx) <= BRIDGE.half_width + 1;
        let ground, groundId, wet = false;
        for (let y = high; y >= level - YARD.fill - 1; y--) {
          const b = blockAt(dim, { x: c.x, y, z: c.z });
          if (!b) break;
          const id = b.typeId;
          if (b.isAir || PLANT.test(id)) continue;
          if (landing && SHALLOW.test(id)) {
            wet = true;
            continue;
          }
          if (!WET.test(id) && GROUND.test(id) && !BUILT.test(id)) [ground, groundId] = [y, id];
          break; // water, or something built: leave it
        }
        if (ground === undefined || ground > level + YARD.cut) continue;
        const sandy = wet || /sand|gravel/.test(groundId);
        if (high > level) dim.fillBlocks(new BlockVolume({ x: c.x, y: level + 1, z: c.z }, { x: c.x, y: high, z: c.z }), air);
        if (ground < level - 1) dim.fillBlocks(new BlockVolume({ x: c.x, y: ground + 1, z: c.z }, { x: c.x, y: level - 1, z: c.z }), sandy ? sand : dirt);
        dim.getBlock({ x: c.x, y: level, z: c.z })?.setPermutation(sandy ? sand : grass);
        done++;
      } catch (e) {
        console.warn(`[ocean] yard: ${e}`);
      }
      yield;
    }
  }
  return done;
}

/** The shack's own Boat Port, off the side of the dock (built by boat.js: old boards, the post, the Old Boat). */
function boatPort(dim, site) {
  const base = at(site, BOAT_PORT.x, 0, BOAT_PORT.z);
  const f = { south: 0, west: 1, north: 2, east: 3 }[worldDir(site, BOAT_PORT.out)];
  return buildPortAt(dim, base, f, BOAT_PORT.long, site.y - 1);
}

function* partJob(dim, site, name) {
  let n = 0;
  for (const [si, ...box] of PARTS[name] ?? []) {
    try {
      placeBox(dim, site, SPECS[si], box);
    } catch (e) {
      console.warn(`[ocean] shack part ${name}: ${e}`);
    }
    if (++n % S.BUILD_PER_TICK === 0) yield;
  }
  for (const [x, z] of STILTS[name] ?? []) {
    try {
      stilt(dim, site, x, z);
    } catch {}
    yield;
  }
}

const building = new Set();
/** Build parts of the shack (in the background); then() is called when done. */
export function buildParts(names, then) {
  const site = shackSite();
  if (!site) return false;
  const dim = OW();
  const key = names.join(",");
  if (building.has(key)) return false;
  building.add(key);
  system.runJob(
    (function* () {
      for (const name of names) yield* partJob(dim, site, name);
      if (names.includes("base")) {
        try {
          site.bridge = bridge(dim, site);
        } catch (e) {
          console.warn(`[ocean] bridge: ${e}`);
        }
        site.yard = yield* yardJob(dim, site);
        try {
          site.port = boatPort(dim, site)?.id ?? null;
        } catch (e) {
          console.warn(`[ocean] the shack's boat port: ${e}`);
        }
      }
      building.delete(key);
      site.built = true;
      saveState();
      try {
        then?.();
      } catch (e) {
        console.warn(`[ocean] after building: ${e}`);
      }
      for (const fn of builtHooks) fn(names);
    })()
  );
  return true;
}
const builtHooks = [];
/** onShackBuilt((parts) => ...) - after the shack (or an upgrade part) has been built. */
export const onShackBuilt = (fn) => builtHooks.push(fn);

/** The parts the shack should have, from the upgrades bought. */
export function partsWanted() {
  const out = ["base", "ladders"]; // the ladders hang on the base's stilts, so they come after it
  const bunks = upgradeLevel("bunks"); // (not sold any more: only worlds that bought the Bunk Room have it)
  if (bunks > 0) out.push("bunks");
  for (let i = 1; i <= bunks; i++) out.push(`bunk_bed_${i}`);
  if (upgradeLevel("lighthouse") > 0) out.push("lighthouse");
  if (upgradeLevel("restaurant") > 0) out.push("restaurant");
  if (upgradeLevel("aquarium") > 0) out.push("aquarium");
  for (const fn of wantedHooks) out.push(...fn());
  return out;
}
const wantedHooks = [];
/** addPartsWanted(() => [part names]) - more parts the shack should have (the aquarium's own upgrades). */
export const addPartsWanted = (fn) => wantedHooks.push(fn);

/** After buying an upgrade: build what it adds to the shack. */
export function buildUpgrade(key, level) {
  if (key === "bunks") return buildParts(level === 1 ? ["bunks", "bunk_bed_1"] : [`bunk_bed_${level}`]);
  if (key === "lighthouse") return buildParts(["lighthouse"]);
  if (key === "restaurant") return buildParts(["restaurant"]);
  if (key === "aquarium") return buildParts(["aquarium"]);
  return false;
}

// ------------------------------------------------------------------------------- finding a place by the sea
const WATERY = /^minecraft:(water|flowing_water|kelp|seagrass|tall_seagrass|sea_pickle|bubble_column)$/;
// every square that must be open sea (from OPEN_SEA), the ones near the land first (they fail first)
const SEA_CELLS = (() => {
  const seen = new Set();
  const out = [];
  for (const [x0, x1, z0, z1] of OPEN_SEA) {
    for (let x = x0; x <= x1; x++) {
      for (let z = z0; z <= z1; z++) {
        if (!seen.has(`${x},${z}`)) {
          seen.add(`${x},${z}`);
          out.push([x, z]);
        }
      }
    }
  }
  return out.sort((a, b) => a[1] - b[1] || Math.abs(a[0]) - Math.abs(b[0]));
})();
let lastFind = null; // how the last look for a place went (for tests and grown-ups)
// ...and where it must be the sea, not a river or a lake (out past the dock)
const SEA_BIOME_AT = [
  [0, FOOTPRINT[3] - 12],
  [-6, FOOTPRINT[3]],
  [6, FOOTPRINT[3]],
];

/** Look for open sea with land close by: the shack's corner within `radius` of (x, z), everything it needs inside
 * `box` (default: what the radius needs). -> Promise of a site {x, y, z, facing, land} or null. Spread over ticks. */
export function findSite(dim, { x: cx, z: cz, radius, box }) {
  const reach = Math.max(...FOOTPRINT.map(Math.abs)) + 1;
  box ??= { x0: cx - radius - reach, z0: cz - radius - reach, x1: cx + radius + reach, z1: cz + radius + reach };
  const st = (lastFind = { at: [cx, cz], t0: system.currentTick, scan: 0, check: 0, cands: 0, noLand: 0, notSea: 0, notBiome: 0 });
  return new Promise((resolve) => {
    const done = (site) => {
      st.check = system.currentTick - st.t0 - st.scan;
      st.site = site;
      resolve(site);
    };
    system.runJob(
      (function* () {
        const W = box.x1 - box.x0 + 1,
          H = box.z1 - box.z0 + 1;
        const kind = new Int8Array(W * H); // 0 unknown, 1 water, 2 land
        const high = new Int16Array(W * H);
        // (getTopmostBlock skips water, so look straight down instead: the ray stops at the surface. The sea is at
        // about y 62, so the rays start not far above it: short rays are much quicker; hills above that count as land.)
        const sky = Math.min(dim.heightRange.max - 1, S.RAY_TOP);
        const ray = { includeLiquidBlocks: true, includePassableBlocks: true, maxDistance: sky - dim.heightRange.min };
        const down = { x: 0, y: -1, z: 0 };
        let n = 0;
        for (let i = 0; i < W; i++) {
          for (let j = 0; j < H; j++) {
            try {
              const b = dim.getBlockFromRay({ x: box.x0 + i + 0.5, y: sky, z: box.z0 + j + 0.5 }, down, ray)?.block;
              if (b) {
                kind[i * H + j] = WATERY.test(b.typeId) ? 1 : 2;
                high[i * H + j] = b.location.y;
                st[kind[i * H + j] === 1 ? "water" : "land"] = (st[kind[i * H + j] === 1 ? "water" : "land"] ?? 0) + 1;
              } else st.miss = (st.miss ?? 0) + 1;
            } catch (e) {
              st.err = (st.err ?? 0) + 1;
              st.lastErr = `${e}`.slice(0, 120);
            }
            if (++n % 300 === 0) yield;
          }
        }
        const cell = (x, z) => {
          const i = x - box.x0,
            j = z - box.z0;
          return i < 0 || j < 0 || i >= W || j >= H ? -1 : i * H + j;
        };
        // candidates nearest first
        const order = [];
        for (let x = cx - radius; x <= cx + radius; x += 2) {
          for (let z = cz - radius; z <= cz + radius; z += 2) {
            const c = cell(x, z);
            if (c >= 0 && kind[c] === 1 && (x - cx) ** 2 + (z - cz) ** 2 <= radius * radius) order.push([x, z, (x - cx) ** 2 + (z - cz) ** 2]);
          }
        }
        order.sort((a, b) => a[2] - b[2]);
        st.scan = system.currentTick - st.t0;
        st.cands = order.length;
        let tried = 0;
        for (const [ox, oz] of order) {
          const wy = high[cell(ox, oz)];
          for (let f = 0; f < 4; f++) {
            // land behind the deck, not too far and not a cliff
            let land = 0;
            for (let d = 1; d <= S.LAND_NEAR; d++) {
              const [dx, dz] = turn(0, -d, f);
              const c = cell(ox + dx, oz + dz);
              if (c < 0 || kind[c] === 0) break;
              if (kind[c] === 2) {
                if (high[c] >= wy && high[c] <= wy + 3) land = d;
                break;
              }
            }
            if (land < 2) {
              st.noLand++;
              continue;
            }
            // open sea, all at one height, under everything the shack may ever cover and out in front of it
            let ok = true;
            for (const [lx, lz] of SEA_CELLS) {
              const [dx, dz] = turn(lx, lz, f);
              const c = cell(ox + dx, oz + dz);
              if (c < 0 || kind[c] !== 1 || high[c] !== wy) {
                ok = false;
                break;
              }
            }
            if (!ok) {
              st.notSea++;
              continue;
            }
            // ...and it must be the sea, not a river or a lake
            ok = SEA_BIOME_AT.every(([lx, lz]) => {
              const [dx, dz] = turn(lx, lz, f);
              return isSeaAt(dim, { x: ox + dx, y: wy, z: oz + dz });
            });
            if (!ok) st.notBiome++;
            else {
              done({ x: ox, y: wy + 1, z: oz, facing: f, land });
              return;
            }
          }
          if (++tried % 25 === 0) yield;
        }
        done(null);
      })()
    );
  });
}

/** Load the land around (x, z) (or around `tileAt`) and look for a place there. -> site or null */
async function lookHere(dim, x, z, tileAt = { x, z }) {
  const box = tileAround(tileAt.x, tileAt.z);
  const t0 = system.currentTick;
  const loaded = await loadArea(dim, "site", box, 1200);
  const loadTicks = system.currentTick - t0;
  if (!loaded && !isLoaded(dim, chunkBox(x, z))) {
    removeArea("site");
    return null;
  }
  const site = await findSite(dim, { x, z, radius: S.NEAR, box }); // (what is there, if not all of it)
  if (lastFind) Object.assign(lastFind, { load: loadTicks, loaded });
  if (!site) removeArea("site");
  return site;
}

// ------------------------------------------------------------------------------- looking for the sea far away
let search = null; // the search that is running: {x, z, r, phase, t0, probes, coasts}
let lastSearch = null; // how the last one went (for tests and grown-ups)

/** Where the probes go: rings round (cx, cz), nearest first. */
function ringPoints(cx, cz, far) {
  const out = [];
  for (let k = 1; ; k++) {
    const r = Math.min(k * S.RING, far);
    const n = Math.max(6, Math.ceil((2 * Math.PI * r) / S.RING));
    for (let i = 0; i < n; i++) {
      const a = ((i + (k % 2) * 0.5) / n) * 2 * Math.PI;
      out.push({ x: Math.round(cx + Math.cos(a) * r), z: Math.round(cz + Math.sin(a) * r), r });
    }
    if (r >= far) return out;
  }
}

/** What a loaded chunk shows: {sea, land} - is there sea water (in a sea biome) and is there land? */
function lookAtChunk(dim, box) {
  const sky = Math.min(dim.heightRange.max - 1, S.RAY_TOP);
  const ray = { includeLiquidBlocks: true, includePassableBlocks: true, maxDistance: sky - dim.heightRange.min };
  let sea = 0,
    land = 0;
  for (const dx of [2, 8, 14]) {
    for (const dz of [2, 8, 14]) {
      try {
        const b = dim.getBlockFromRay({ x: box.x0 + dx + 0.5, y: sky, z: box.z0 + dz + 0.5 }, { x: 0, y: -1, z: 0 }, ray)?.block;
        if (!b) continue;
        if (WATERY.test(b.typeId) && /ocean|beach|shore/.test(dim.getBiome(b.location)?.id ?? "")) sea++;
        else if (!WATERY.test(b.typeId)) land++;
      } catch {}
    }
  }
  return { sea: sea > 0, land: land > 0 };
}

/** Load a few chunks at once (names b0..), look at each. -> [{sea, land} or null if it didn't load]
 * (Their areas stay until dropChunks(): land that was let go of and is asked for again at once can be slow to come back.) */
async function lookAtChunks(dim, points) {
  const boxes = points.map((p) => chunkBox(p.x, p.z));
  const ok = boxes.map((b, i) => addArea(`b${i}`, b));
  for (let t = 0; t < 600 && boxes.some((b, i) => ok[i] && !isLoaded(dim, b)); t += 5) await system.waitTicks(5);
  return boxes.map((b, i) => (ok[i] && isLoaded(dim, b) ? lookAtChunk(dim, b) : null));
}
const dropChunks = () => ["b0", "b1", "b2", "b3"].forEach(removeArea);

/** A probe saw the sea: find the coast between it and where we started, and look for a place there. */
async function tryCoast(dim, cx, cz, probe, tried) {
  const d = Math.hypot(probe.x - cx, probe.z - cz) || 1;
  const ux = (probe.x - cx) / d,
    uz = (probe.z - cz) / d;
  let coast;
  if (probe.look.land) coast = { x: probe.x, z: probe.z }; // land and sea in the same chunk: the coast is right here
  else {
    // four looks back toward the start: the coast is where the sea stops
    const back = Math.min(S.RING, d);
    const pts = [1, 2, 3, 4].map((k) => ({ x: Math.round(probe.x - ux * back * (k / 4)), z: Math.round(probe.z - uz * back * (k / 4)) }));
    if (search) search.phase = "coast";
    const looks = await lookAtChunks(dim, pts);
    coast = pts[3];
    let prev = probe;
    for (let k = 0; k < 4; k++) {
      const l = looks[k];
      if (l && l.sea && l.land) {
        coast = pts[k];
        break;
      }
      if (!l || !l.sea) {
        coast = { x: Math.round((prev.x + pts[k].x) / 2), z: Math.round((prev.z + pts[k].z) / 2) };
        break;
      }
      prev = pts[k];
    }
  }
  if (!search || tried.some((t) => (t.x - coast.x) ** 2 + (t.z - coast.z) ** 2 < 48 * 48)) {
    dropChunks();
    return null;
  }
  tried.push(coast);
  search.coasts++;
  search.phase = "beach";
  // the land loaded round the coast, a bit more of it out to sea (the shack and its open water go that way)
  const site = await lookHere(dim, coast.x, coast.z, { x: coast.x + ux * 24, z: coast.z + uz * 24 });
  dropChunks();
  return site;
}

/** Look for the sea farther and farther out from (cx, cz). -> site or null */
async function searchRings(dim, cx, cz, far) {
  const queue = ringPoints(cx, cz, far);
  const slots = new Array(S.PROBES).fill(null);
  const tried = [];
  let qi = 0,
    stuck = 0;
  let seas = [];
  while (search && (qi < queue.length || slots.some(Boolean) || seas.length)) {
    // send probes out (not while sea that was seen waits to be looked at)
    let added = 0;
    for (let i = 0; i < slots.length && !seas.length; i++) {
      if (slots[i] || qi >= queue.length) continue;
      const p = queue[qi];
      const box = chunkBox(p.x, p.z);
      if (!addArea(`p${i}`, box)) break; // too many ticking areas in the world: try again in a moment
      qi++;
      added++;
      slots[i] = { p, box, since: system.currentTick };
      search.r = Math.max(search.r, p.r);
      search.probes++;
    }
    if (!added && !slots.some(Boolean) && !seas.length) {
      if (++stuck > 60) {
        console.warn("[ocean] the sea search can't make ticking areas (the world has too many?)");
        return null;
      }
    } else stuck = 0;
    await system.waitTicks(5);
    // probes that are there: look, and take their areas away
    for (let i = 0; i < slots.length; i++) {
      const s = slots[i];
      if (!s) continue;
      const ready = isLoaded(dim, s.box);
      if (!ready && system.currentTick - s.since < 600) continue;
      if (ready) {
        const look = lookAtChunk(dim, s.box);
        if (look.sea) seas.push({ ...s.p, look });
      }
      removeArea(`p${i}`);
      slots[i] = null;
    }
    // sea seen, and every probe back: look along those coasts, nearest first
    if (seas.length && !slots.some(Boolean)) {
      seas.sort((a, b) => (a.x - cx) ** 2 + (a.z - cz) ** 2 - ((b.x - cx) ** 2 + (b.z - cz) ** 2));
      for (const probe of seas) {
        if (!search) return null;
        const site = await tryCoast(dim, cx, cz, probe, tried);
        if (site) return site;
      }
      seas = [];
      if (search) search.phase = "rings";
    }
  }
  return null;
}

/** The whole search: right here first, then farther out. -> site or null */
async function findSea(cx, cz) {
  const dim = OW();
  removeAllAreas();
  const site = await lookHere(dim, cx, cz);
  if (site || !search) return site;
  const far = state().far ?? S.FAR;
  if (far <= 0) return null;
  search.phase = "rings";
  return searchRings(dim, cx, cz, far);
}

const welcomedPlayers = () => world.getAllPlayers().filter((p) => me(p).welcomed);

/** Start looking for the sea around (x, z), and build the shack where it is found. One search at a time. */
function startSearch(x, z) {
  if (search) return;
  const st = state();
  st.search = { x: Math.floor(x), z: Math.floor(z) };
  saveState();
  search = { x: st.search.x, z: st.search.z, r: 0, phase: "near", t0: system.currentTick, probes: 0, coasts: 0 };
  for (const p of welcomedPlayers()) title(p, "§bLooking for the sea...", "§fYour Fishing Shack is on its way!", 60);
  const ticker = system.runInterval(() => {
    if (!search) return;
    const text =
      search.phase === "near"
        ? "§bLooking for the sea nearby..."
        : search.phase === "rings"
        ? `§bLooking for the sea... §f${search.r} blocks out`
        : search.phase === "coast"
        ? "§bThere's the sea! §fFinding the beach..."
        : search.phase === "beach"
        ? "§bFound a beach! §fIs there room for the shack?"
        : "§aFound a spot! §fBuilding your Fishing Shack...";
    for (const p of welcomedPlayers()) actionBar(p, text);
  }, 20);
  const s = search;
  findSea(s.x, s.z)
    .catch((e) => {
      console.warn(`[ocean] looking for the sea: ${e}`);
      return null;
    })
    .then((site) => {
      lastSearch = { ticks: system.currentTick - s.t0, probes: s.probes, coasts: s.coasts, r: s.r, found: site ?? null };
      if (site) {
        s.phase = "build";
        makeShack(site, () => {
          system.clearRun(ticker);
          search = null;
          st.search = null;
          saveState();
          for (const pl of welcomedPlayers()) bringHome(pl);
        });
      } else {
        system.clearRun(ticker);
        search = null;
        removeAllAreas();
        st.search = null;
        if (st.shack) return saveState(); // (a kit was used meanwhile)
        st.noSea = true;
        saveState();
        for (const pl of welcomedPlayers()) giveKit(pl);
      }
    });
}

// ------------------------------------------------------------------------------- making the shack
/** Build the shack at a site (the land there is kept loaded while it is built). Everyone who has been welcomed
 * but not yet been to a shack is brought here by then(). */
export function makeShack(site, then) {
  const s = state();
  s.shack = { x: site.x, y: site.y, z: site.z, facing: site.facing, built: false };
  saveState();
  const dim = OW();
  const b = shackBounds(s.shack);
  loadArea(dim, "build", b, 1200)
    .catch(() => false)
    .then(() => {
      buildParts(partsWanted(), () => {
        const arrive = spot("arrive");
        try {
          world.setDefaultSpawnLocation({ x: Math.floor(arrive.x), y: arrive.y, z: Math.floor(arrive.z) });
        } catch {}
        then?.();
        system.runTimeout(removeAllAreas, 200); // the players are there now: they keep it loaded
      });
    });
}

/** Take a player to the shack and make it their home (where they wake up). */
export function bringHome(player, quiet = false) {
  const arrive = spot("arrive");
  if (!arrive) return false;
  try {
    const out = spot("dock_end");
    player.teleport(arrive, { dimension: OW(), facingLocation: { x: out.x, y: out.y + 1, z: out.z } });
    player.setSpawnPoint({ x: Math.floor(arrive.x), y: arrive.y, z: Math.floor(arrive.z), dimension: OW() });
  } catch (e) {
    console.warn(`[ocean] bringHome: ${e}`);
    return false;
  }
  if (!quiet) {
    title(player, "§bFishing Shack", "§fCatch every fish in the sea!", 80);
    ding(player, "random.levelup", 0.8);
    tell(player, "§b~ Welcome to your Fishing Shack! ~§r Take a rod from the §lTool Stand§r, sell fish at the §lFish Crate§r, and buy upgrades at the §lShack Desk§r. Your §lCatch Book§r shows every fish you have found. Your §lOld Boat§r is waiting at the Boat Port on the dock!");
  }
  return true;
}

function giveStarterBook(player) {
  if (countItem(player, "ocean:catch_book") === 0) giveItem(player, new ItemStack("ocean:catch_book", 1));
}

function welcome(player) {
  if (!player?.isValid) return;
  const rec = me(player);
  if (rec.welcomed) return;
  rec.welcomed = true;
  saveMe(player, rec);
  giveStarterBook(player);
  showBoard();
  if (isShackBuilt()) {
    bringHome(player);
    return;
  }
  if (!state().autoShack && state().autoShack !== undefined) return;
  if (state().shack) return; // one is being built: they will be brought there
  if (search) {
    tell(player, "§bEveryone is looking for the sea together.§r Hold on, your Fishing Shack is coming!");
    return;
  }
  if (state().noSea) {
    giveKit(player);
    return;
  }
  const p = player.location;
  startSearch(p.x, p.z);
}

/** After the world was closed in the middle of it: go on looking, or go on building. */
function carryOn() {
  const st = state();
  if (search || building.size) return;
  if (st.shack && !st.shack.built) {
    makeShack(st.shack, () => welcomedPlayers().forEach((pl) => bringHome(pl)));
  } else if (!st.shack && st.search) {
    startSearch(st.search.x, st.search.z);
  }
}

function giveKit(player) {
  if (countItem(player, "ocean:shack_kit") === 0) giveItem(player, new ItemStack("ocean:shack_kit", 1));
  title(player, "§bFind the sea!", "§fThen use your Fishing Shack Kit", 80);
  tell(player, "§bThere is no sea close by.§r Walk to the ocean, stand on the beach looking out over the water, and §luse the Fishing Shack Kit§r. Your shack will be built right there!");
}

world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  const player = ev.player;
  system.runTimeout(() => {
    try {
      if (me(player).welcomed) carryOn();
      else welcome(player);
    } catch (e) {
      console.warn(`[ocean] welcome: ${e}`);
    }
  }, S.WELCOME_DELAY);
});

// The Shack Kit
const kitBusy = new Set();
world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== "ocean:shack_kit") return;
  const player = ev.source;
  if (isShackBuilt() || state().shack) {
    const s = shackSite();
    tell(player, `§bYou already have a Fishing Shack§r, at ${s.x}, ${s.z}. Follow your map (or use the Catch Book) to get back there.`);
    return;
  }
  if (player.dimension.id !== "minecraft:overworld") {
    tell(player, "§cThe shack has to be built by the sea in the Overworld.");
    return;
  }
  if (search) {
    tell(player, "§bHold on, the game is still looking for the sea for you!");
    return;
  }
  if (kitBusy.size) return;
  kitBusy.add(player.id);
  tell(player, "§7Looking for a good spot by the sea...");
  const p = player.location;
  const v = player.getViewDirection();
  const h = Math.hypot(v.x, v.z) || 1;
  lookHere(OW(), Math.floor(p.x), Math.floor(p.z), { x: p.x + (v.x / h) * 24, z: p.z + (v.z / h) * 24 })
    .catch(() => null)
    .then((site) => {
      kitBusy.delete(player.id);
      if (!player.isValid) return removeArea("site");
      if (!site || state().shack) {
        removeArea("site");
        tell(player, "§cNo room for the shack here.§r It needs the open sea in front of you (about 34 blocks wide and 45 out, not a river or a lake), with the beach close behind. Try another beach!");
        return;
      }
      // use up the kit
      try {
        const c = player.getComponent("minecraft:inventory").container;
        for (let i = 0; i < c.size; i++) {
          if (c.getItem(i)?.typeId === "ocean:shack_kit") {
            c.setItem(i, undefined);
            break;
          }
        }
      } catch {}
      tell(player, "§bBuilding your Fishing Shack...");
      makeShack(site, () => {
        for (const pl of welcomedPlayers()) bringHome(pl, pl.id !== player.id);
      });
    });
});

// ------------------------------------------------------------------------------- the doors
// The doors keep drowned and zombies out. On Hard they can break a wooden door, so a door that is gone (and was
// not broken by a player) is put back by itself a moment later.
const playerBrokeDoor = new Set(); // "x,y,z" of shack doors a player took away on purpose
const doorKey = (p) => `${p.x},${p.y},${p.z}`;

/** The shack's doors as they should be: [{spec, box}] for the parts that are built. */
function shackDoors() {
  const out = [];
  for (const name of partsWanted()) {
    for (const [si, ...box] of PARTS[name] ?? []) if (SPECS[si].k === "door") out.push({ spec: SPECS[si], box });
  }
  return out;
}

world.afterEvents.playerBreakBlock.subscribe((ev) => {
  if (!ev.brokenBlockPermutation.type.id.endsWith("_door")) return;
  const site = shackSite();
  if (!site?.built) return;
  const l = ev.block.location;
  for (const { box } of shackDoors()) {
    const a = at(site, box[0], box[1], box[2]);
    if (a.x === l.x && a.z === l.z && (a.y === l.y || a.y + 1 === l.y)) playerBrokeDoor.add(doorKey(a));
  }
});

let doorsPutBack = 0;
system.runInterval(() => {
  const site = shackSite();
  if (!site?.built || building.size) return;
  const dim = OW();
  for (const { spec, box } of shackDoors()) {
    const a = at(site, box[0], box[1], box[2]);
    if (playerBrokeDoor.has(doorKey(a))) continue;
    const low = blockAt(dim, a);
    const high = blockAt(dim, { x: a.x, y: a.y + 1, z: a.z });
    if (!low?.isAir || !high?.isAir) continue; // still there (or something else was put there, or not loaded)
    try {
      placeBox(dim, site, spec, box);
      doorsPutBack++;
    } catch {}
  }
}, 40);

// ------------------------------------------------------------------------------- the dock's ladders
/** Hang the shack dock's ladders (plan part "ladders") wherever one is missing, there is room for it (air, water or
 * a water plant: nothing a player built is touched) and there is something to hang on. A shack built before the
 * dock had ladders gets them this way, and so does one whose ladder was knocked off.
 * -> how many were hung, or -1 if the dock is not loaded */
export function fitLadders() {
  const site = shackSite();
  if (!site?.built) return -1;
  const dim = OW();
  const room = /^minecraft:(air|water|flowing_water|seagrass|kelp)$/;
  let hung = 0;
  for (const [si, x0, y0, z0, x1, y1, z1] of PARTS.ladders ?? []) {
    const spec = SPECS[si];
    if (spec.k !== "ladder") continue;
    const perm = permutation(site, spec);
    const [vx, vz] = VEC[spec.dir]; // the way the ladder looks: away from what it hangs on
    for (let x = x0; x <= x1; x++) {
      for (let y = y0; y <= y1; y++) {
        for (let z = z0; z <= z1; z++) {
          const here = blockAt(dim, at(site, x, y, z));
          const behind = blockAt(dim, at(site, x - vx, y, z - vz));
          if (!here || !behind) return -1;
          if (!room.test(here.typeId)) continue;
          if (behind.isAir || behind.isLiquid || SOFT.test(behind.typeId) || behind.typeId.endsWith("_slab")) continue;
          here.setPermutation(perm);
          hung++;
        }
      }
    }
  }
  return hung;
}

// Once for every shack (site.ladders): a shack from before the dock had ladders gets them when it is loaded.
// And again whenever a Boat Port changes (Fix Up the Old Boat): dock upgrades always leave the ladders in place.
let laddersHung = null;
function seeToLadders() {
  if (building.size) return;
  const n = fitLadders();
  if (n < 0) return;
  laddersHung = { tick: system.currentTick, hung: n };
  const site = shackSite();
  if (!site.ladders) {
    site.ladders = 1;
    saveState();
  }
}
onPortsChanged(() => system.run(seeToLadders));
system.runInterval(() => {
  const site = shackSite();
  if (site?.built && !site.ladders) seeToLadders();
}, 100);

// ------------------------------------------------------------------------------- repair
/** Put back the Tool Stand, Fish Crate and Shack Desk if one has gone missing. Returns how many. */
export function repairShack() {
  const site = shackSite();
  if (!site) return 0;
  let fixed = 0;
  const dim = OW();
  for (const [si, ...box] of PARTS.base) {
    const spec = SPECS[si];
    if (spec.k !== "face" || !spec.id.startsWith("ocean:")) continue;
    const b = blockAt(dim, at(site, box[0], box[1], box[2]));
    if (b && b.typeId !== spec.id) {
      placeBox(dim, site, spec, box);
      fixed++;
    }
  }
  return fixed;
}

// ------------------------------------------------------------------------------- commands
addCommand("shack", (player, words) => {
  const w = words[0] ?? "";
  const s = state();
  if (w === "auto") {
    s.autoShack = words[1] !== "off";
    saveState();
    return;
  }
  if (w === "far") {
    s.far = Math.max(0, Number(words[1]) || 0);
    saveState();
    return reply(s.far);
  }
  if (w === "forget") {
    s.shack = null;
    s.noSea = false;
    saveState();
    return;
  }
  if (w === "look") {
    // look x z [tx tz]: load the land round x z (or tx tz) and look for a place there (tests: how long, and why not)
    const [x, z, tx, tz] = words.slice(1).map(Number);
    lookHere(OW(), x, z, tx === undefined ? { x, z } : { x: tx, z: tz }).then(() => {
      removeArea("site");
      reply(lastFind);
    });
    return;
  }
  if (w === "stop") {
    search = null; // the running search gives up at its next step
    return reply(true);
  }
  if (!player) return;
  if (w === "tp") bringHome(player, true);
  else if (w === "repair") tell(player, `Repaired ${repairShack()} thing(s).`);
  else if (w === "part") buildParts([words[1]]);
  else if (w === "find" || w === "here") {
    const p = player.location;
    lookHere(OW(), Math.floor(p.x), Math.floor(p.z)).then((site) => {
      if (w === "find") {
        removeArea("site");
        return reply(site);
      }
      if (!site) return tell(player, "§cNo open sea with a beach close by here.");
      makeShack(site, () => bringHome(player));
    });
  } else if (w === "at") {
    // at x y z facing   (y = the deck's height)
    const [x, y, z, f] = words.slice(1).map(Number);
    makeShack({ x, y, z, facing: f & 3 }, () => reply({ built: true }));
  }
});
addDebugCommand("welcome", (player) => welcome(player));
addDebug("shack", () => ({
  site: shackSite(),
  parts: partsWanted(),
  doors: { putBack: doorsPutBack, playerBroke: [...playerBrokeDoor] },
  ladders: laddersHung,
  search: search && { x: search.x, z: search.z, r: search.r, phase: search.phase, ticks: system.currentTick - search.t0, probes: search.probes, coasts: search.coasts },
  lastSearch,
  lastFind,
  areaLog,
  noSea: !!state().noSea,
  spots: shackSite()
    ? { arrive: spot("arrive"), stand: spot("tool_stand"), crate: spot("fish_crate"), desk: spot("shack_desk"), dock_end: spot("dock_end"), fishing: fishingSpots() }
    : null,
}));

// Ticking areas left over from a search when the world was closed in the middle of it.
world.afterEvents.worldLoad.subscribe(() => {
  if (!search && !building.size) removeAllAreas();
});
