// The deep sea: the add-on makes the sea MUCH deeper than the game's own.
//
// The game's sea is about 17 blocks deep (a "deep ocean" about 30). This file digs the sea floor down, one chunk
// (16 x 16 blocks) at a time, in the sea around the players - in old worlds and new ones alike:
//   - the shallows stay as they are (water up to DS.SHALLOW blocks deep: beaches, the shelf by the shore);
//   - past them the floor drops: every block of depth becomes 1 + DS.FACTOR blocks, down to DS.MOST blocks lower
//     (an ordinary sea ends up about 45 deep, a deep ocean 80);
//   - the floor keeps its shape and its top (sand stays sand, gravel stays gravel) and its seagrass and kelp;
//   - whatever is not plain sea floor is left standing, with the floor sloping down around it: the Fishing Shack
//     and its yard, docks and anything else built in the water, shipwrecks, ruins, monuments, coral reefs - and
//     river mouths and beaches (only "ocean" biomes are dug).
// A chunk is dug once and remembered (a bit in a world property), so nothing is ever dug twice.
// It is slow work on purpose: the game needs about 25 millionths of a second for every block of water it puts in
// (and far longer per block when thousands go in at once), so the water goes in a few hundred blocks a tick -
// a chunk of deep sea takes about a second - nearest the players first.
// Numbers: DS below. Switch: /scriptevent ocean:deepsea off | on | status. Design notes: design/deep_sea.md.
import { world, system, ListBlockVolume } from "@minecraft/server";
import { OW, tell, blockAt } from "./util.js";
import { shackSite, shackBounds } from "./shack.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

export const DS = {
  SEA: 62, // y of the sea's top water block
  SHALLOW: 5, // water this deep or less (blocks) is left alone
  FACTOR: 2.5, // each block of depth past SHALLOW is dug this many blocks deeper
  MOST: 52, // ...but never more than this many blocks
  BOTTOM: -30, // and never below this height
  SMOOTH: 2, // the depth is averaged over this many blocks each way, so bumps in the floor stay small
  SLOPE: 3.5, // next to something that stays, the floor may drop this many blocks for every block away from it
  REACH: 16, // ...looked for this far (blocks) around every place
  SHACK_MARGIN: 8, // blocks around the shack, its bridge and its yard that stay as they are
  RADIUS: 5, // chunks around each player that are looked at
  TICK_MS: 10, // about how long (milliseconds) each tick may be spent on all this
  BATCH: [60, 300, 1500], // blocks of water put in at once: fewest, at the start, most (it finds its own pace)
  FRESH: 200, // ticks after which a chunk that is not dug yet is measured again before the digging (somebody may have built there)
  PLUG: 2, // blocks under the new floor where holes into caves are filled in (so the sea doesn't pour into them)
};

const ID = (names) => new Set(names.split(/\s+/).filter(Boolean).map((n) => "minecraft:" + n));
// plain sea floor and what is under it: this may be dug away
// (NOT moss or coarse dirt: the beds and paths of a wild sea garden are made of them, and nature never puts them
//  on a sea floor)
const ORES = "coal iron copper gold redstone lit_redstone lapis diamond emerald";
const NATURAL = ID(
  "stone granite diorite andesite deepslate tuff calcite smooth_basalt sand red_sand gravel dirt rooted_dirt " +
    "clay mud sandstone red_sandstone grass_block podzol mycelium magma dripstone_block pointed_dripstone " +
    "amethyst_block budding_amethyst obsidian bedrock raw_iron_block raw_copper_block infested_stone infested_deepslate " +
    ORES.split(" ").map((o) => `${o}_ore deepslate_${o}_ore`).join(" ") +
    " lit_deepslate_redstone_ore"
);
// floating on the sea or sitting on its floor without being part of it: looked through
const FLOATING = ID("ice packed_ice blue_ice frosted_ice snow snow_layer powder_snow sea_pickle");
// what grows on the floor (taken away with the old floor; seagrass and kelp are planted again on the new one)
const PLANTS = ["minecraft:kelp", "minecraft:seagrass", "minecraft:sea_pickle", "minecraft:bubble_column"];
const HOLES = ["minecraft:air", "minecraft:water", "minecraft:flowing_water", "minecraft:lava", "minecraft:flowing_lava"];
const OCEAN = /ocean/;

// what a column (one x, z) is
const SEAFLOOR = 0, // plain sea floor under sea water: may be dug
  LAND = 1, // dry land (or a dry hollow)
  KEEP = 2, // something that is not plain sea floor (a build, a wreck, coral...): stays, and the floor slopes away from it
  SHORE = 3; // sea floor that is not in an ocean biome (a river mouth, a beach): stays too

// ------------------------------------------------------------------------------- on / off
const SWITCH = "ocean:deepsea";
let enabled; // (read on first use: world properties can't be read before the world has loaded)
export function deepSeaOn() {
  if (enabled === undefined) enabled = world.getDynamicProperty(SWITCH) !== "off";
  return enabled;
}
function setOn(on) {
  enabled = !!on;
  world.setDynamicProperty(SWITCH, on ? undefined : "off");
}

// ------------------------------------------------------------------------------- which chunks are done (saved)
// One world property for every 32 x 32 chunks: 1024 bits as 256 hex digits.
const regions = new Map(); // "<name>:<rx>,<rz>" -> Uint8Array(128)
function regionOf(name, cx, cz, make) {
  const key = `ocean:sea_${name}:${cx >> 5},${cz >> 5}`;
  let r = regions.get(key);
  if (!r) {
    const raw = world.getDynamicProperty(key);
    if (typeof raw !== "string" && !make) return undefined;
    r = new Uint8Array(128);
    if (typeof raw === "string") for (let i = 0; i < 128; i++) r[i] = parseInt(raw.substr(i * 2, 2), 16) || 0;
    regions.set(key, r);
  }
  return r;
}
const bitOf = (cx, cz) => (cx & 31) + (cz & 31) * 32;
function hasBit(name, cx, cz) {
  const r = regionOf(name, cx, cz, false);
  const b = bitOf(cx, cz);
  return !!r && (r[b >> 3] & (1 << (b & 7))) !== 0;
}
function setBit(name, cx, cz) {
  const r = regionOf(name, cx, cz, true);
  const b = bitOf(cx, cz);
  r[b >> 3] |= 1 << (b & 7);
  let hex = "";
  for (let i = 0; i < 128; i++) hex += (r[i] < 16 ? "0" : "") + r[i].toString(16);
  world.setDynamicProperty(`ocean:sea_${name}:${cx >> 5},${cz >> 5}`, hex);
}
/** Has this chunk been dug (or looked at and found to need no digging)? */
export const chunkDone = (cx, cz) => hasBit("done", cx, cz);

// ------------------------------------------------------------------------------- measuring a chunk
const DOWN = { x: 0, y: -1, z: 0 };
const RAY = { includeLiquidBlocks: false, includePassableBlocks: false, maxDistance: 120 };
const scans = new Map(); // "cx,cz" -> { floor, kind, top, above, sea, dug, partial, orig, tick }
// Chunks that are partly dug, saved after every batch so a game that stops half-way (or a player who sails off
// while a chunk is being dug) goes on where it was: "cx,cz,next;..." - every column of that chunk before `next`
// (0..255, row by row) has been dug already.
const JOBS = "ocean:sea_jobs";
let jobs; // "cx,cz" -> next
function partDug() {
  if (!jobs) {
    jobs = new Map();
    const raw = world.getDynamicProperty(JOBS);
    for (const part of typeof raw === "string" ? raw.split(";") : []) {
      const [cx, cz, next] = part.split(",").map(Number);
      if (Number.isFinite(next)) jobs.set(`${cx},${cz}`, next);
    }
  }
  return jobs;
}
function saveJob(cx, cz, next) {
  const m = partDug();
  if (next === undefined) m.delete(`${cx},${cz}`);
  else m.set(`${cx},${cz}`, next);
  world.setDynamicProperty(JOBS, m.size ? [...m].map(([k, n]) => `${k},${n}`).join(";") : undefined);
}
const stats = { scanned: 0, dug: 0, columns: 0, blocks: 0, skipped: 0, digMs: 0, batchMax: 0, workMs: 0, tickMax: 0, gardens: 0, errors: 0 };
const key = (cx, cz) => `${cx},${cz}`;

const chunkLoaded = (dim, cx, cz) => !!blockAt(dim, { x: cx * 16 + 8, y: 0, z: cz * 16 + 8 });

/** Measure every column of a chunk: where its floor is and what kind of place it is. undefined = not loaded.
 * (A generator: it pauses every 2 rows, so the work loop can share it out over ticks. scanChunk does it in one go.) */
function* scanSteps(dim, cx, cz) {
  if (!chunkLoaded(dim, cx, cz)) return undefined;
  const floor = new Int16Array(256); // y of the top solid block
  const kind = new Uint8Array(256);
  const top = new Array(256); // the floor's top block (SEAFLOOR columns)
  const above = new Uint8Array(256); // what grows on it: 0 nothing, 1 seagrass, 2 kelp, 3 something else
  let sea = 0;
  const ocean = new Int8Array(16).fill(-1); // is it an ocean biome? asked once for every 4 x 4 blocks
  for (let i = 0; i < 256; i++) {
    if (i && (i & 31) === 0) {
      yield;
      if (!chunkLoaded(dim, cx, cz)) return undefined;
    }
    const x = cx * 16 + (i & 15),
      z = cz * 16 + (i >> 4);
    let b = dim.getBlockFromRay({ x: x + 0.5, y: DS.SEA + 2.5, z: z + 0.5 }, DOWN, RAY)?.block;
    // ice (or a sea pickle): look below it
    for (let n = 0; n < 24 && b && FLOATING.has(b.typeId) && b.y <= DS.SEA; n++) {
      const under = b.below();
      if (under && (under.isLiquid || under.isAir || PLANTS.includes(under.typeId)))
        b = dim.getBlockFromRay({ x: x + 0.5, y: under.y + 0.99, z: z + 0.5 }, DOWN, RAY)?.block;
      else b = under;
    }
    if (!b || (b.y > DS.SEA && FLOATING.has(b.typeId))) {
      kind[i] = LAND; // (snow on the land is land)
      floor[i] = DS.SEA + 1;
      continue;
    }
    floor[i] = b.y;
    const id = b.typeId;
    if (!NATURAL.has(id)) kind[i] = KEEP;
    else if (b.y >= DS.SEA) kind[i] = LAND;
    else {
      const up = b.above();
      const upId = up?.typeId;
      if (upId === "minecraft:water" || upId === "minecraft:flowing_water") above[i] = 0;
      else if (upId === "minecraft:seagrass") above[i] = 1;
      else if (upId === "minecraft:kelp") above[i] = 2;
      else if (up?.isWaterlogged || upId === "minecraft:bubble_column" || FLOATING.has(upId)) above[i] = 3;
      else {
        kind[i] = LAND; // dry: a hollow below sea level
        continue;
      }
      top[i] = id;
      kind[i] = SEAFLOOR;
      if (DS.SEA - b.y > DS.SHALLOW) {
        const cell = ((i & 15) >> 2) + ((i >> 6) << 2);
        if (ocean[cell] < 0) {
          let biome = "";
          try {
            biome = dim.getBiome({ x: (x & ~3) + 2, y: DS.SEA, z: (z & ~3) + 2 })?.id ?? "";
          } catch {}
          ocean[cell] = OCEAN.test(biome) ? 1 : 0;
        }
        if (!ocean[cell]) kind[i] = SHORE;
        else sea++;
      }
    }
  }
  stats.scanned++;
  const partial = partDug().get(key(cx, cz)) ?? 0;
  const e = { floor, kind, top, above, sea, dug: chunkDone(cx, cz), partial, orig: undefined, tick: system.currentTick };
  const old = scans.get(key(cx, cz));
  if (old?.orig && (e.dug || partial)) e.orig = old.orig; // (measured again: how deep it was before the digging is kept)
  scans.set(key(cx, cz), e);
  if (scans.size > 500) for (const k of scans.keys()) if (scans.size > 400) scans.delete(k);
  return e;
}
function scanChunk(dim, cx, cz) {
  const steps = scanSteps(dim, cx, cz);
  for (;;) {
    const r = steps.next();
    if (r.done) return r.value;
  }
}

/** How deep the water was at a column before any digging (blocks), as well as we know. */
function depthOf(e, i) {
  if (e.kind[i] === LAND) return 0;
  const d = Math.max(0, DS.SEA - e.floor[i]);
  if (e.orig) return e.orig[i];
  // a chunk dug in an earlier session: work the old depth out from the new one
  if ((e.dug || i < e.partial) && e.kind[i] === SEAFLOOR && d > DS.SHALLOW) return DS.SHALLOW + (d - DS.SHALLOW) / (1 + DS.FACTOR);
  return d;
}

/** The part of the world (x0..x1, z0..z1) that stays as it is round the Fishing Shack, or undefined. */
function shackBox() {
  try {
    const site = shackSite();
    if (!site) return undefined;
    const b = shackBounds(site);
    const m = DS.SHACK_MARGIN;
    return { x0: b.x0 - m, x1: b.x1 + m, z0: b.z0 - m, z1: b.z1 + m };
  } catch {
    return undefined;
  }
}

/** Work out the new floor of every column of a chunk. Needs the chunk and its 8 neighbours measured.
 * -> { cols: [[i, newFloor], ...], deepest } or undefined (a neighbour is missing). */
function planChunk(cx, cz) {
  const steps = planSteps(cx, cz);
  for (;;) {
    const r = steps.next();
    if (r.done) return r.value;
  }
}
/** (planChunk as a generator: it pauses every 4 rows, so the work loop can share it out over ticks) */
function* planSteps(cx, cz) {
  const around = [];
  for (let dz = -1; dz <= 1; dz++)
    for (let dx = -1; dx <= 1; dx++) {
      const e = scans.get(key(cx + dx, cz + dz));
      if (!e) return undefined;
      around.push(e);
    }
  const me = around[4];
  // the 48 x 48 blocks around: depths, and the places that stay
  const W = 48;
  const depth = new Float32Array(W * W);
  const stays = new Uint8Array(W * W);
  for (let c = 0; c < 9; c++) {
    const e = around[c];
    const ox = (c % 3) * 16,
      oz = Math.floor(c / 3) * 16;
    for (let i = 0; i < 256; i++) {
      const at = ox + (i & 15) + (oz + (i >> 4)) * W;
      depth[at] = depthOf(e, i);
      if (e.kind[i] === KEEP || e.kind[i] === SHORE) stays[at] = 1;
    }
  }
  // (only the edge of what stays matters - the nearest staying place is always on the edge - and that keeps the
  //  list short: a whole chunk of river mouth would be 256 places to measure every column against)
  const keepX = [],
    keepZ = [];
  for (let z = 0; z < W; z++)
    for (let x = 0; x < W; x++) {
      const at = x + z * W;
      if (!stays[at]) continue;
      if ((x > 0 && !stays[at - 1]) || (x < W - 1 && !stays[at + 1]) || (z > 0 && !stays[at - W]) || (z < W - 1 && !stays[at + W])) {
        keepX.push(x);
        keepZ.push(z);
      }
    }
  const box = shackBox();
  const bx = cx * 16 - 16,
    bz = cz * 16 - 16; // world x, z of the window's corner
  const cols = [];
  let deepest = 0;
  const R = DS.SMOOTH,
    N = (2 * R + 1) ** 2;
  yield;
  for (let i = 0; i < 256; i++) {
    if (i && (i & 63) === 0) yield;
    if (me.kind[i] !== SEAFLOOR) continue;
    const x = 16 + (i & 15),
      z = 16 + (i >> 4);
    let sum = 0;
    for (let dz = -R; dz <= R; dz++) for (let dx = -R; dx <= R; dx++) sum += depth[x + dx + (z + dz) * W];
    let extra = Math.min(DS.MOST, Math.round(DS.FACTOR * (sum / N - DS.SHALLOW)));
    if (extra <= 0) continue;
    // near something that stays: only as deep as the slope away from it allows
    if (box) {
      const wx = bx + x,
        wz = bz + z;
      const ddx = Math.max(box.x0 - wx, 0, wx - box.x1),
        ddz = Math.max(box.z0 - wz, 0, wz - box.z1);
      const d = Math.hypot(ddx, ddz);
      if (d < DS.REACH) extra = Math.min(extra, Math.floor(DS.SLOPE * d));
    }
    for (let k = 0; k < keepX.length && extra > 0; k++) {
      const ddx = keepX[k] - x,
        ddz = keepZ[k] - z;
      if (ddx > DS.REACH || ddx < -DS.REACH || ddz > DS.REACH || ddz < -DS.REACH) continue;
      const d = Math.hypot(ddx, ddz);
      if (d < DS.REACH) extra = Math.min(extra, Math.floor(DS.SLOPE * (d - 1)));
    }
    const to = Math.max(DS.BOTTOM, me.floor[i] - extra);
    if (to >= me.floor[i]) continue;
    cols.push([i, to]);
    deepest = Math.max(deepest, me.floor[i] - to);
  }
  return { cols, deepest };
}

// ------------------------------------------------------------------------------- digging a chunk
/** Dig some columns of a plan (cols[from .. to - 1]). Returns how many blocks of rock became water.
 * (Each kind of change is ONE fill of a list of places.) */
function digColumns(dim, cx, cz, cols, from, to) {
  const me = scans.get(key(cx, cz));
  const weeds = [], // the old floor's plants, up to the surface
    water = [], // the rock that goes
    plugStone = [], // under the new floor: holes into caves are filled in
    plugDeep = [],
    grass = [],
    kelp = [];
  const tops = new Map(); // the new floor: block -> places
  for (let n = from; n < to; n++) {
    const [i, newFloor] = cols[n];
    const x = cx * 16 + (i & 15),
      z = cz * 16 + (i >> 4);
    const old = me.floor[i];
    if (me.above[i]) for (let y = old + 1; y <= DS.SEA; y++) weeds.push({ x, y, z });
    for (let y = newFloor + 1; y <= old; y++) water.push({ x, y, z });
    for (let y = newFloor - DS.PLUG; y < newFloor; y++) (newFloor < 2 ? plugDeep : plugStone).push({ x, y, z });
    let list = tops.get(me.top[i]);
    if (!list) tops.set(me.top[i], (list = []));
    list.push({ x, y: newFloor, z });
    // seagrass and kelp grow on the new floor too
    const room = DS.SEA - newFloor - 1;
    if (me.above[i] === 1 && room > 0) grass.push({ x, y: newFloor + 1, z });
    else if (me.above[i] === 2 && room > 2) {
      const tall = Math.min(room - 1, 2 + Math.floor(Math.random() * 12));
      for (let y = newFloor + 1; y <= newFloor + tall; y++) kelp.push({ x, y, z });
    }
    me.floor[i] = newFloor;
  }
  const fill = (places, block, only) => {
    if (!places.length) return;
    try {
      dim.fillBlocks(new ListBlockVolume(places), block, only ? { blockFilter: { includeTypes: only } } : undefined);
    } catch (e) {
      stats.errors++;
      if (stats.errors < 5) console.warn(`[ocean] deep sea ${cx},${cz} ${block}: ${e}`);
    }
  };
  fill(weeds, "minecraft:water", PLANTS);
  fill(water, "minecraft:water");
  fill(plugStone, "minecraft:stone", HOLES);
  fill(plugDeep, "minecraft:deepslate", HOLES);
  for (const [block, places] of tops) fill(places, block);
  fill(grass, "minecraft:seagrass");
  fill(kelp, "minecraft:kelp");
  return water.length;
}

let batch = DS.BATCH[1]; // blocks of water a batch aims for (it finds its own pace: see digSteps)

/** Dig a chunk batch by batch (a generator: it yields "tick" after each batch - the rest waits for the next tick).
 * Needs the chunk and its 8 neighbours measured. Returns what was done. */
function* digSteps(dim, cx, cz) {
  const plan = yield* planSteps(cx, cz);
  if (!plan) return { waiting: true };
  const me = scans.get(key(cx, cz));
  me.orig ??= Float32Array.from({ length: 256 }, (_, i) => depthOf(me, i)); // (remembered while the game runs)
  const cols = plan.cols.filter(([i]) => i >= me.partial); // (a chunk left half-dug: the rest of it)
  yield "tick"; // (planning took its time too)
  let n = 0,
    blocks = 0,
    ms = 0;
  while (n < cols.length) {
    if (!chunkLoaded(dim, cx, cz)) return { unloaded: true }; // (it is saved as partly dug, and goes on when it is loaded again)
    let to = n,
      count = 0;
    while (to < cols.length && count < batch) {
      count += me.floor[cols[to][0]] - cols[to][1];
      to++;
    }
    const next = to < cols.length ? cols[to][0] : 256;
    saveJob(cx, cz, next); // (saved first: a column dug twice would be far worse than one not dug)
    const t0 = Date.now();
    blocks += digColumns(dim, cx, cz, cols, n, to);
    const took = Date.now() - t0;
    me.partial = next;
    ms += took;
    stats.batchMax = Math.max(stats.batchMax, took);
    // find the pace: a batch should take a good half of the tick's time
    if (took > DS.TICK_MS * 0.85) batch = Math.max(DS.BATCH[0], Math.round(batch * 0.8));
    else if (took < DS.TICK_MS * 0.55) batch = Math.min(DS.BATCH[2], Math.round(batch * 1.15));
    n = to;
    yield "tick";
  }
  if (cols.length) {
    stats.dug++;
    stats.columns += cols.length;
    stats.blocks += blocks;
    stats.digMs += ms;
  } else stats.skipped++;
  saveJob(cx, cz, undefined);
  finish(dim, cx, cz);
  return { columns: cols.length, blocks, deepest: plan.deepest, ms };
}

// Other files may build things on the sea floor (wild sea gardens). They are asked about every chunk BEFORE it or
// any chunk next to it is dug: what they build there is not plain sea floor, so it stays - the digging leaves it
// standing on a hill of the old floor, with the deep sea all round. (Afterwards would be too late: the old floor
// is flat and 12-17 blocks down, the new one is steep or far below.)
const seaHooks = [];
/** onSeaChunk((dim, cx, cz) => ...) - called once for every loaded chunk near a player, before any digging in or
 * next to it. A hook that answers false is not ready (the chunk is offered again later); {built: true} = it built. */
export const onSeaChunk = (fn) => seaHooks.push(fn);

/** Offer a (loaded) chunk to the hooks - once only ("offered" is remembered). -> true if something was built */
function offer(dim, x, z) {
  if (hasBit("offered", x, z)) return false;
  let later = false,
    built = false;
  for (const fn of seaHooks) {
    try {
      const r = fn(dim, x, z);
      if (r === false) later = true;
      else if (r?.built) built = true;
    } catch (e) {
      console.warn(`[ocean] deep sea, offering ${x},${z}: ${e}`);
    }
  }
  if (!later) setBit("offered", x, z);
  if (built) {
    stats.gardens++;
    const e = scans.get(key(x, z));
    if (e) e.tick = -1e9; // (measure it again: there is something new on its floor)
  }
  return built;
}

/** Is a (done) chunk settled now: it and the 8 chunks around it done? */
function settle(dim, x, z) {
  if (hasBit("settled", x, z)) return true;
  if (!chunkLoaded(dim, x, z)) return false;
  for (let az = -1; az <= 1; az++) for (let ax = -1; ax <= 1; ax++) if (!chunkDone(x + ax, z + az)) return false;
  setBit("settled", x, z);
  return true;
}

/** With the digging switched off the hooks are still asked about every loaded chunk near a player (the wild sea
 * gardens still grow). One garden a tick. */
function* offerNear(dim) {
  for (const p of world.getAllPlayers()) {
    if (!p.isValid || p.dimension.id !== dim.id) continue;
    const pcx = Math.floor(p.location.x / 16),
      pcz = Math.floor(p.location.z / 16);
    const R = DS.RADIUS - 1;
    for (let dz = -R; dz <= R; dz++)
      for (let dx = -R; dx <= R; dx++) {
        const cx = pcx + dx,
          cz = pcz + dz;
        if (hasBit("offered", cx, cz)) continue;
        let loaded = true;
        for (let az = -1; az <= 1 && loaded; az++) for (let ax = -1; ax <= 1 && loaded; ax++) loaded = chunkLoaded(dim, cx + ax, cz + az);
        if (!loaded) continue;
        if (offer(dim, cx, cz)) yield "tick";
      }
  }
}

function finish(dim, cx, cz) {
  setBit("done", cx, cz);
  const e = scans.get(key(cx, cz));
  if (e) {
    e.dug = true;
    e.partial = 0;
  }
  for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) if (chunkDone(cx + dx, cz + dz)) settle(dim, cx + dx, cz + dz);
}

/** Measure what is needed and dig one chunk now, all at once (tests). -> what happened */
function doChunk(dim, cx, cz) {
  if (chunkDone(cx, cz)) return { done: true };
  for (let dz = -1; dz <= 1; dz++)
    for (let dx = -1; dx <= 1; dx++) if (!scans.has(key(cx + dx, cz + dz)) && !scanChunk(dim, cx + dx, cz + dz)) return { waiting: [cx + dx, cz + dz] };
  const steps = digSteps(dim, cx, cz);
  for (;;) {
    const r = steps.next();
    if (r.done) return r.value;
  }
}

// ------------------------------------------------------------------------------- the work loop
let queue = []; // chunks to look at, nearest to a player first: [cx, cz, distance]
let queueTick = -1000;
const TOLD = "ocean:deepsea_told";

function fillQueue(dim) {
  const seen = new Map();
  for (const k of partDug().keys()) {
    const [cx, cz] = k.split(",").map(Number);
    if (!chunkDone(cx, cz) && chunkLoaded(dim, cx, cz)) seen.set(k, [cx, cz, -1]); // partly dug chunks come first
  }
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== dim.id) continue;
    const pcx = Math.floor(p.location.x / 16),
      pcz = Math.floor(p.location.z / 16);
    for (let dz = -DS.RADIUS; dz <= DS.RADIUS; dz++)
      for (let dx = -DS.RADIUS; dx <= DS.RADIUS; dx++) {
        const cx = pcx + dx,
          cz = pcz + dz;
        if (chunkDone(cx, cz)) {
          settle(dim, cx, cz); // (one that was not loaded when its last neighbour was finished)
          continue;
        }
        const d = dx * dx + dz * dz;
        const k = key(cx, cz);
        if (!seen.has(k) || seen.get(k)[2] > d) seen.set(k, [cx, cz, d]);
      }
  }
  queue = [...seen.values()].sort((a, b) => a[2] - b[2]);
}

// A measurement is used again while it is fresh; one of a chunk that is not dug yet goes stale (a player may have
// built something there since - and what is built must be seen, or the floor under it would be dug away).
const stale = (e, fresh = DS.FRESH) => !e || (!e.dug && system.currentTick - e.tick > fresh);
// a block a player puts down is seen at once: that chunk is measured again before anything near it is dug
world.afterEvents.playerPlaceBlock.subscribe((ev) => {
  try {
    const e = scans.get(key(Math.floor(ev.block.x / 16), Math.floor(ev.block.z / 16)));
    if (e && !e.dug) e.tick = -1e9;
  } catch {}
});

/** The work, as one endless generator. It yields undefined where it may go straight on if the tick has time left,
 * "tick" when the rest must wait for the next tick, and "idle" when there is nothing to do for a while. */
function* worker() {
  for (;;) {
    if (!world.getAllPlayers().length) {
      yield "idle";
      continue;
    }
    const dim = OW();
    if (!deepSeaOn()) {
      if (seaHooks.length) yield* offerNear(dim);
      yield "idle";
      continue;
    }
    if (system.currentTick - queueTick >= 40) {
      queueTick = system.currentTick;
      fillQueue(dim);
      yield;
    }
    // the nearest chunk that can be worked on: loaded, with all 8 chunks around it loaded
    let did = false;
    for (let q = 0; q < queue.length && !did; q++) {
      const [cx, cz] = queue[q];
      if (chunkDone(cx, cz)) continue;
      // (first the cheap question: a chunk at the edge of what is loaded is not measured over and over)
      let ready = true;
      for (let dz = -1; dz <= 1 && ready; dz++) for (let dx = -1; dx <= 1 && ready; dx++) ready = chunkLoaded(dim, cx + dx, cz + dz);
      if (!ready) continue; // it or a neighbour is not loaded: try a nearer or later one
      let me = scans.get(key(cx, cz));
      if (stale(me, 20)) {
        // (the chunk that is dug is always measured just before: the floor under a new build must never go)
        me = yield* scanSteps(dim, cx, cz);
        yield;
        if (!me) continue; // not loaded
      }
      if (!me.sea) {
        stats.skipped++; // no sea in it: finished at once
        finish(dim, cx, cz);
        continue;
      }
      // first the wild sea gardens (and whatever else wants a place) in these 9 chunks, then the digging round them
      for (let dz = -1; dz <= 1; dz++)
        for (let dx = -1; dx <= 1; dx++) if (!chunkDone(cx + dx, cz + dz) && offer(dim, cx + dx, cz + dz)) yield "tick";
      for (let dz = -1; dz <= 1 && ready; dz++)
        for (let dx = -1; dx <= 1 && ready; dx++) {
          if (!stale(scans.get(key(cx + dx, cz + dz)))) continue;
          ready = !!(yield* scanSteps(dim, cx + dx, cz + dz));
          yield;
        }
      if (!ready) continue; // a neighbour is not loaded: try a nearer or later one
      if (stale(me, 20)) me = yield* scanSteps(dim, cx, cz); // (measuring the neighbours took a while)
      if (!me) continue;
      const r = yield* digSteps(dim, cx, cz);
      if (r.unloaded || r.waiting) continue; // its players sailed away: it stays saved as partly dug
      did = true;
      if (r.columns && !world.getDynamicProperty(TOLD)) {
        world.setDynamicProperty(TOLD, true);
        for (const p of world.getAllPlayers())
          tell(p, "§b§lThe sea is getting deeper!§r Past the shallows the sea floor now drops far, far down. Take your Diving Gear - who knows what swims down there?");
      }
    }
    if (!did) {
      // nothing could be done: wait for the players to move on (the queue is made again then)
      queue = [];
      yield "idle";
    } else yield;
  }
}

let job = worker();
let idleUntil = 0;
system.runInterval(() => {
  if (system.currentTick < idleUntil) return;
  const t0 = Date.now();
  try {
    do {
      const step = job.next().value;
      if (step === "idle") idleUntil = system.currentTick + 20;
      if (step) break;
    } while (Date.now() - t0 < DS.TICK_MS);
  } catch (e) {
    stats.errors++;
    if (stats.errors < 5) console.warn(`[ocean] deep sea: ${e} ${e?.stack ?? ""}`);
    job = worker(); // (start again; whatever was half-done is in the saved job)
    idleUntil = system.currentTick + 40;
  }
  const took = Date.now() - t0;
  stats.workMs += took;
  stats.tickMax = Math.max(stats.tickMax, took);
}, 1);

// ------------------------------------------------------------------------------- cheats and tests
// /scriptevent ocean:deepsea off      stop making the sea deeper (what is dug stays dug)
// /scriptevent ocean:deepsea on       go on again
// /scriptevent ocean:deepsea status   how much has been dug
addCommand("deepsea", (player, words) => {
  const what = words[0] ?? "status";
  if (what === "on" || what === "off") {
    setOn(what === "on");
    if (player) tell(player, what === "on" ? "§bThe sea goes on getting deeper as you explore." : "§7The sea stays as deep as it is now. (ocean:deepsea on to go on)");
    return reply(deepSeaOn());
  }
  if (player)
    tell(player, `Deep sea: ${deepSeaOn() ? "on" : "off"}. Dug since the game started: ${stats.dug} chunks, ${stats.blocks} blocks. Waiting: ${queue.length} chunks near players.`);
  return reply({ on: deepSeaOn(), stats, queue: queue.length });
});

// /scriptevent ocean:debug deepsea <what> ...
//   chunk <cx> <cz>     measure and dig one chunk now, all at once
//   column <x> <z>      what the measuring says about one column
//   plan <cx> <cz> [row0 row1]   (with rows: the columns of those rows too, as [i, floor, new floor, plant])
//   plan <cx> <cz>      what would be dug in a chunk (nothing is changed)
//   part <cx> <cz> <n>  dig only the first n batches of a chunk and leave it partly dug
//   kinds <cx> <cz>     what each of a chunk's 256 columns is (0 sea floor, 1 land, 2 keep, 3 shore), row by row
//   settled <cx> <cz>   is a chunk done, and settled (it and the 8 around it done)?
//   set <NAME> <n>      change a number in DS
addDebugCommand("deepsea", (player, words) => {
  const [what, a, b] = words;
  const dim = OW();
  if (what === "chunk") return reply(doChunk(dim, Number(a), Number(b)));
  if (what === "column") {
    const x = Number(a),
      z = Number(b);
    const cx = Math.floor(x / 16),
      cz = Math.floor(z / 16);
    const e = scanChunk(dim, cx, cz);
    if (!e) return reply(null);
    const i = (x & 15) + (z & 15) * 16;
    return reply({ floor: e.floor[i], kind: e.kind[i], top: e.top[i] ?? null, above: e.above[i], done: chunkDone(cx, cz), depth: depthOf(e, i) });
  }
  if (what === "plan") {
    const cx = Number(a),
      cz = Number(b);
    for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) if (!scanChunk(dim, cx + dx, cz + dz)) return reply({ waiting: [cx + dx, cz + dz] });
    const plan = planChunk(cx, cz);
    const me = scans.get(key(cx, cz));
    const sum = { columns: plan.cols.length, deepest: plan.deepest, sea: me.sea, blocks: plan.cols.reduce((n, [i, to]) => n + me.floor[i] - to, 0) };
    if (words[3] === undefined) return reply(sum);
    // (a long answer gets lost: the columns come a few rows at a time)
    const [r0, r1] = [Number(words[3]), Number(words[4])];
    return reply({ ...sum, cols: plan.cols.filter(([i]) => i >> 4 >= r0 && i >> 4 <= r1).map(([i, to]) => [i, me.floor[i], to, me.above[i]]) });
  }
  if (what === "part") {
    // dig only the first batches of a chunk and leave it partly dug (to test going on after the game stops)
    const cx = Number(a),
      cz = Number(b);
    for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) if (!scanChunk(dim, cx + dx, cz + dz)) return reply({ waiting: [cx + dx, cz + dz] });
    const steps = digSteps(dim, cx, cz);
    let r;
    // (it says "tick" once after the planning and once after every batch)
    for (let ticks = 0; ticks <= (Number(words[3]) || 1) && !r?.done; ) if ((r = steps.next()).value === "tick") ticks++;
    return reply({ finished: !!r?.done, next: partDug().get(key(cx, cz)) ?? null });
  }
  if (what === "kinds") return reply(scanChunk(dim, Number(a), Number(b))?.kind.join("") ?? null);
  if (what === "settled") return reply({ done: chunkDone(Number(a), Number(b)), settled: hasBit("settled", Number(a), Number(b)) });
  if (what === "set") {
    if (a in DS) DS[a] = Number(b);
    return reply(DS);
  }
  reply(null);
});
addDebug("deepsea", () => ({ on: deepSeaOn(), stats, queue: queue.length, scans: scans.size, batch, partDug: [...partDug()], box: shackBox() ?? null, DS }));

