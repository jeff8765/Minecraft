// Wild sea gardens: little old garden plots on the sea floor, out in the sea, where some Sea Garden plants already
// grow - ready to pick, for everybody (no Sea Garden upgrade needed).
//
// The world asks once per sea chunk: tryWildGarden(dim, cx, cz) (the deep-sea pass calls it before it digs in or
// next to a chunk). A cheap hash of the chunk's place says whether it may have one (about 1 in 25); then the
// chunk is searched for a fairly flat bit of natural sea floor 4-22 blocks under water, and a 7 x 7 garden is built
// there from the game's own blocks (a mossy border set into the floor, moss beds with little paths between them, a
// post with a sea lantern in the middle that glows at night) with 2 or 3 kinds of sea plants that suit that sea, most
// of them ripe. The plants are WILD plants (farm.js): no saved record, no garden cap, they grow back by chance while
// loaded. Numbers: WILD in tools/ocean/farm_gen.py.
import { world, system, BlockPermutation } from "@minecraft/server";
import { CROP_BY_KEY, FARM, WILD } from "./farm_table.js";
import { placeWild, onWildHint } from "./farm.js";
import { contextAt } from "./catch.js";
import { shackSite, shackBounds } from "./shack.js";
import { OW, tell, blockAt } from "./util.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";
import { onSeaChunk } from "./deepsea.js";

const R = 3; // the plot is 7 x 7: R blocks round its middle
const DOWN = { x: 0, y: -1, z: 0 };
// natural sea floor a garden may be dug into (not our own moss, paths or bricks: a garden is never built twice)
const NATURAL = /^minecraft:(sand|red_sand|gravel|dirt|clay|mud|stone|andesite|diorite|granite|deepslate|tuff|calcite|sandstone|red_sandstone|grass_block|podzol|mycelium|dirt_with_roots|suspicious_sand|suspicious_gravel)$/;
// what may be in the water over the plot (the plants are cleared away)
const WATERY = /^minecraft:(water|flowing_water|seagrass|tall_seagrass|kelp|kelp_plant|sea_pickle)$/;
const PLANT = /^minecraft:(seagrass|tall_seagrass|kelp|kelp_plant|sea_pickle)$/;
const ICE = /^minecraft:(ice|packed_ice|blue_ice|frosted_ice)$/;

// what a refusal means, in words (for the cheat)
const WORDS = {
  "not overworld": "wild sea gardens only grow in the sea of the Overworld",
  "not sea": "wild sea gardens only grow in the ocean",
  land: "that's not under the sea",
  "too deep": `the sea is too deep here (wild gardens grow ${WILD.depth[0]} to ${WILD.depth[1]} blocks under water)`,
  "too shallow": `the water is too shallow here (wild gardens grow ${WILD.depth[0]} to ${WILD.depth[1]} blocks under water)`,
  "in the way": "something is in the way (only plain sea floor will do)",
  bumpy: "the sea floor is too bumpy here",
  shack: `it's too close to the Fishing Shack (${WILD.shack} blocks)`,
};

// ------------------------------------------------------------------------------- which chunks
/** A cheap, fixed number for a chunk's place (the same every time). */
export function chunkHash(cx, cz) {
  let h = (Math.imul(cx | 0, 0x27d4eb2d) ^ Math.imul(cz | 0, 0x165667b1) ^ 0x5eed5eed) >>> 0;
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return (h ^ (h >>> 16)) >>> 0;
}
let CUT = Math.round(WILD.chance * 10000); // (tests: debug wildgarden chance 0.5 - not saved)
/** May this chunk have a wild sea garden? (about WILD.chance of them) */
export const isCandidate = (cx, cz) => chunkHash(cx, cz) % 10000 < CUT;

/** Dice that roll the same for the same seed (so a chunk's garden doesn't depend on luck). */
function dice(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function shuffle(list, rnd) {
  for (let i = list.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [list[i], list[j]] = [list[j], list[i]];
  }
  return list;
}

// ------------------------------------------------------------------------------- looking at the sea floor
/** The top of the water at (x, z): the first block a ray from the sky meets (water, ice, or land). */
function surfaceAt(dim, x, z) {
  const sky = Math.min(dim.heightRange.max - 1, 112);
  const opts = { includeLiquidBlocks: true, includePassableBlocks: true, maxDistance: sky - dim.heightRange.min };
  return dim.getBlockFromRay({ x: x + 0.5, y: sky, z: z + 0.5 }, DOWN, opts)?.block;
}

/** One column of the plot: the sea floor under (x, z) -> {y, depth} or {why}. surf = the water's top block y. */
function column(dim, x, z, surf, iced) {
  const top = blockAt(dim, { x, y: surf, z });
  if (!top || !(WATERY.test(top.typeId) || ICE.test(top.typeId))) return { why: "land" };
  const opts = { includeLiquidBlocks: false, includePassableBlocks: false, maxDistance: WILD.depth[1] + 2 };
  const hit = dim.getBlockFromRay({ x: x + 0.5, y: surf + (iced ? -0.01 : 0.99), z: z + 0.5 }, DOWN, opts)?.block;
  if (!hit) return { why: "too deep" };
  const y = hit.location.y;
  const depth = surf - y; // blocks of water above the floor
  if (depth > WILD.depth[1]) return { why: "too deep" };
  if (depth < WILD.depth[0]) return { why: "too shallow" };
  if (!NATURAL.test(hit.typeId)) return { why: "in the way", id: hit.typeId, at: [x, y, z] };
  const above = blockAt(dim, { x, y: y + 1, z });
  if (!above || !WATERY.test(above.typeId)) return { why: "in the way", id: above?.typeId, at: [x, y + 1, z] };
  return { y, depth };
}

/** How far a spot is from the Fishing Shack (its ground), or Infinity with no shack. */
function shackDistance(x, z) {
  const site = shackSite();
  if (!site) return Infinity;
  let b;
  try {
    b = shackBounds(site);
  } catch {
    b = { x0: site.x, x1: site.x, z0: site.z, z1: site.z };
  }
  const dx = Math.max(b.x0 - x, 0, x - b.x1);
  const dz = Math.max(b.z0 - z, 0, z - b.z1);
  return Math.sqrt(dx * dx + dz * dz);
}

/** A quick look at the middle of a plot: {surf, iced, mid} or {why}. */
function probe(dim, x, z) {
  if (shackDistance(x, z) < WILD.shack + R) return { why: "shack" };
  const s = surfaceAt(dim, x, z);
  if (!s) return { why: "land" };
  const iced = ICE.test(s.typeId);
  if (!(iced || WATERY.test(s.typeId))) return { why: "land" };
  const surf = s.location.y;
  const mid = column(dim, x, z, surf, iced);
  if (mid.why) return mid;
  return { surf, iced, mid };
}

/** The whole plot round (x, z): every column's floor -> {floors, minDepth, ctx} or {why}. */
function survey(dim, x, z, p) {
  const ctx = contextAt(dim, { x: x + 0.5, y: p.mid.y + 1.5, z: z + 0.5 });
  if (!ctx.sea || !/ocean/.test(ctx.biome)) return { why: "not sea" };
  const floors = [];
  let lo = Infinity,
    hi = -Infinity,
    minDepth = Infinity;
  for (let dx = -R; dx <= R; dx++) {
    const row = [];
    for (let dz = -R; dz <= R; dz++) {
      const c = column(dim, x + dx, z + dz, p.surf, p.iced);
      if (c.why) return c;
      row.push(c.y);
      lo = Math.min(lo, c.y);
      hi = Math.max(hi, c.y);
      minDepth = Math.min(minDepth, c.depth);
    }
    floors.push(row);
  }
  if (hi - lo > WILD.bumpy) return { why: "bumpy", lo, hi };
  return { floors, minDepth, ctx };
}

// ------------------------------------------------------------------------------- building it
const BORDER = [
  ["minecraft:mossy_cobblestone", 0.55],
  ["minecraft:mossy_stone_bricks", 0.3],
  ["minecraft:cracked_stone_bricks", 0.15],
];
// the plant spots (dx, dz): three rows, with the post in the middle of the middle row
const SPOTS = [-2, 0, 2].flatMap((dz) => [-2, -1, 1, 2].map((dx) => [dx, dz]));

function pickBorder(rnd) {
  let r = rnd();
  for (const [id, w] of BORDER) if ((r -= w) < 0) return id;
  return BORDER[0][0];
}

/** Clear sea plants (seagrass, kelp...) from a column above the floor, top first (kelp would break and drop). */
function clearPlants(dim, x, y, z, surf) {
  const found = [];
  for (let yy = y + 1; yy <= surf; yy++) {
    const b = blockAt(dim, { x, y: yy, z });
    if (!b || !PLANT.test(b.typeId)) break;
    found.push(b);
  }
  for (let i = found.length - 1; i >= 0; i--) found[i].setType("minecraft:water");
}

function waterlog(block) {
  try {
    if (!block.isWaterlogged) block.setWaterlogged(true);
  } catch {}
}

/** The kinds of plants that suit this sea and this depth. */
function kindsFor(ctx, minDepth) {
  const list = WILD.seas[ctx.warm ? "warm" : ctx.cold ? "cold" : "any"] ?? WILD.seas.any;
  return list.filter((k) => {
    const c = CROP_BY_KEY[k];
    if (!c) return false;
    if (c.where.includes("deep") && minDepth < FARM.deep) return false;
    if (c.where.includes("tall") && minDepth < FARM.tall) return false;
    return true;
  });
}

/** Build the garden round (x, z) (survey says where the floor is). Returns the plants: [[key, x, y, z, look]]. */
function build(dim, x, z, p, s, rnd) {
  const { floors, minDepth, ctx } = s;
  const floorAt = (dx, dz) => floors[dx + R][dz + R];
  // the bed: a mossy border set into the floor, moss beds in rows, little paths between them
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const y = floorAt(dx, dz);
      clearPlants(dim, x + dx, y, z + dz, p.surf);
      const ring = Math.max(Math.abs(dx), Math.abs(dz));
      let id;
      if (ring === R) id = Math.abs(dx) === R && Math.abs(dz) === R ? "minecraft:mossy_stone_bricks" : pickBorder(rnd);
      else if (dx === 0 && dz === 0) id = "minecraft:mossy_stone_bricks";
      else if (dz % 2 === 0) id = "minecraft:moss_block";
      else id = "minecraft:coarse_dirt";
      blockAt(dim, { x: x + dx, y, z: z + dz })?.setType(id);
    }
  }
  // the post in the middle, with a sea lantern on top (2 blocks of water above it at least)
  const y0 = floorAt(0, 0);
  const tall = p.surf - y0 >= 10 ? 2 : 1;
  for (let i = 1; i <= tall; i++) {
    const b = blockAt(dim, { x, y: y0 + i, z });
    if (!b) continue;
    try {
      b.setPermutation(BlockPermutation.resolve("minecraft:mossy_stone_brick_wall", { wall_post_bit: true }));
      waterlog(b);
    } catch {
      b.setType("minecraft:mossy_stone_bricks");
    }
  }
  blockAt(dim, { x, y: y0 + tall + 1, z })?.setType("minecraft:sea_lantern");
  // the plants: 2 or 3 kinds that suit this sea, one kind per row (2 kinds: the first in the outer rows)
  const fit = shuffle(kindsFor(ctx, minDepth), rnd);
  const kinds = fit.slice(0, Math.min(fit.length, rnd() < 0.5 ? 3 : 2));
  if (!kinds.length) return [];
  const rowKind = { "-2": kinds[0], 0: kinds[1 % kinds.length], 2: kinds[kinds.length === 3 ? 2 : 0] };
  const spots = shuffle(SPOTS.slice(), rnd).slice(0, 7 + Math.floor(rnd() * 4)); // 7 to 10 plants
  const looks = spots.map(() => (rnd() < WILD.ripe ? 3 : rnd() < 0.5 ? 1 : 2));
  // most of them ripe: at least half
  for (let i = 0; looks.filter((l) => l === 3).length < Math.ceil(spots.length / 2); i++) looks[i] = 3;
  const plants = [];
  spots.forEach(([dx, dz], i) => {
    const crop = CROP_BY_KEY[rowKind[dz]];
    const at = { x: x + dx, y: floorAt(dx, dz) + 1, z: z + dz };
    const b = blockAt(dim, at);
    if (!b || !crop) return;
    placeWild(b, crop, looks[i]);
    plants.push([crop.key, at.x, at.y, at.z, looks[i]]);
  });
  return plants;
}

// ------------------------------------------------------------------------------- the gardens the world knows
const KNOWN = "ocean:wild_gardens";
let known; // [[x, y, z], ...] newest last
function knownGardens() {
  if (!known) {
    // (reading throws before the world has loaded: that is let through, so an empty list is never cached and saved)
    const raw = world.getDynamicProperty(KNOWN);
    try {
      known = typeof raw === "string" ? JSON.parse(raw) : [];
    } catch {
      known = [];
    }
  }
  return known;
}
function remember(at) {
  const list = knownGardens();
  list.push([at.x, at.y, at.z]);
  while (list.length > WILD.remember) list.shift();
  try {
    world.setDynamicProperty(KNOWN, JSON.stringify(list));
  } catch {}
}

/** The nearest garden the world knows: {x, y, z, dist} or undefined. */
export function nearestGarden(loc) {
  let best;
  for (const [x, y, z] of knownGardens()) {
    const d = Math.sqrt((x + 0.5 - loc.x) ** 2 + (z + 0.5 - loc.z) ** 2);
    if (!best || d < best.dist) best = { x, y, z, dist: d };
  }
  return best;
}

const COMPASS = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"];
/** "about 230 blocks north-east" */
function wayTo(from, to) {
  const dx = to.x + 0.5 - from.x,
    dz = to.z + 0.5 - from.z;
  const deg = (Math.atan2(dx, -dz) * 180) / Math.PI; // 0 = north, 90 = east
  const dir = COMPASS[Math.round((deg + 360) / 45) % 8];
  const d = Math.sqrt(dx * dx + dz * dz);
  return `about ${d < 100 ? Math.round(d / 5) * 5 || 5 : Math.round(d / 10) * 10} blocks ${dir}`;
}

/** A line for the Sea Garden page: where the nearest wild sea garden is. */
export function wildHint(player) {
  const g = player && player.dimension?.id === "minecraft:overworld" ? nearestGarden(player.location) : undefined;
  if (!g) return "§2Wild sea gardens§r grow out in the sea: look for a glowing lantern on the sea floor. Anybody may pick them!";
  if (g.dist < 6) return "§2You are at a wild sea garden!§r Pick the ripe plants - they grow back.";
  return `§2The nearest wild sea garden§r is ${wayTo(player.location, g)} of you, on the sea floor. Look for its glowing lantern!`;
}
onWildHint(wildHint);

// ------------------------------------------------------------------------------- making one
const stats = { asked: 0, candidates: 0, built: 0, why: {} };
let last = null;

function finish(result, t0) {
  result.ms = Date.now() - t0;
  if (!result.built) stats.why[result.why] = (stats.why[result.why] ?? 0) + 1;
  last = result;
  return result;
}

/** Look at one plot round (x, z) and build the garden if it fits: {built, at, plants, kinds} or {built: false, why}. */
function tryAt(dim, x, z, rnd, p = probe(dim, x, z)) {
  if (p.why) return { built: false, why: p.why, ...(p.at ? { block: p.id, where: p.at } : {}) };
  const s = survey(dim, x, z, p);
  if (s.why) return { built: false, why: s.why, ...(s.at ? { block: s.id, where: s.at } : {}) };
  const plants = build(dim, x, z, p, s, rnd);
  const at = { x, y: s.floors[R][R], z };
  remember(at);
  stats.built++;
  return {
    built: true,
    at,
    plants: plants.map((q) => q[0]),
    kinds: [...new Set(plants.map((q) => q[0]))],
    spots: plants,
    sea: s.ctx.warm ? "warm" : s.ctx.cold ? "cold" : "any",
    depth: p.surf - at.y,
  };
}

/** Called once for each finished sea chunk (cx, cz = CHUNK coordinates; it and its neighbours are loaded). Maybe
 * builds a wild sea garden inside it. Never throws. */
export function tryWildGarden(dim, cx, cz) {
  stats.asked++;
  const h = chunkHash(cx, cz);
  if (h % 10000 >= CUT) return { built: false, why: "not this chunk" };
  const t0 = Date.now();
  stats.candidates++;
  try {
    if (dim.id !== "minecraft:overworld") return finish({ built: false, why: "not overworld" }, t0);
    const rnd = dice(h ^ 0x9e3779b9);
    // plot middles inside the chunk (the plot stays a block away from the chunk's edges)
    const mids = shuffle([4, 8, 11].flatMap((a) => [4, 8, 11].map((b) => [cx * 16 + a, cz * 16 + b])), rnd);
    const why = {};
    let tried = 0;
    for (const [x, z] of mids) {
      const p = probe(dim, x, z);
      if (p.why) {
        why[p.why] = (why[p.why] ?? 0) + 1;
        continue;
      }
      const r = tryAt(dim, x, z, rnd, p);
      if (r.built) return finish(r, t0);
      why[r.why] = (why[r.why] ?? 0) + 1;
      if (++tried >= 3) break; // (a full look costs 49 rays: three at most)
    }
    const top = Object.entries(why).sort((a, b) => b[1] - a[1])[0];
    return finish({ built: false, why: top ? top[0] : "nothing", whys: why }, t0);
  } catch (e) {
    return finish({ built: false, why: `error: ${e}` }, t0);
  }
}

/** Build a garden round a spot (x, z) whatever the hash says (the cheat). */
export function wildGardenAt(dim, x, z) {
  const t0 = Date.now();
  try {
    if (dim.id !== "minecraft:overworld") return finish({ built: false, why: "not overworld" }, t0);
    return finish(tryAt(dim, Math.floor(x), Math.floor(z), dice(chunkHash(Math.floor(x), Math.floor(z)))), t0);
  } catch (e) {
    return finish({ built: false, why: `error: ${e}` }, t0);
  }
}

// ------------------------------------------------------------------------------- growing by themselves
// The deep-sea pass (deepsea.js) offers every sea chunk near a player once, BEFORE it digs there (or, with the
// digging switched off, when the chunk is loaded). That is when its garden is built, on the old sea floor - and
// because a garden is not plain sea floor the digging leaves it alone: it ends up on a hill in the deep sea.
// /scriptevent ocean:wildgarden auto off   stops that (tests; "auto on" starts it again). Saved in the world.
const AUTO = "ocean:wildgarden_auto";
export const wildAuto = () => world.getDynamicProperty(AUTO) !== "off";
onSeaChunk((dim, cx, cz) => (wildAuto() ? tryWildGarden(dim, cx, cz) : false)); // (false: ask again later)

// ------------------------------------------------------------------------------- cheats and tests
// /scriptevent ocean:wildgarden here       a wild sea garden on the sea floor under you
// /scriptevent ocean:wildgarden near       where the nearest wild sea garden is
// /scriptevent ocean:wildgarden auto off   no more gardens by themselves (auto on: again)
addCommand("wildgarden", (player, words) => {
  const what = words[0] ?? "near";
  if (what === "auto") {
    if (words[1] === "on" || words[1] === "off") world.setDynamicProperty(AUTO, words[1] === "off" ? "off" : undefined);
    return reply(wildAuto());
  }
  if (what === "here") {
    if (!player) return reply(null);
    const r = wildGardenAt(player.dimension, player.location.x, player.location.z);
    if (r.built) tell(player, `§aA wild sea garden grew on the sea floor below you!§r (${r.kinds.length} kinds, ${r.plants.length} plants)`);
    else tell(player, `§7No wild sea garden here: ${WORDS[r.why] ?? r.why}.`);
    return reply(r);
  }
  const g = player ? nearestGarden(player.location) : undefined;
  if (player) tell(player, wildHint(player));
  return reply(g ?? null);
});

// /scriptevent ocean:debug wildgarden <what> ...
//   try <cx> <cz>    tryWildGarden on a chunk
//   at <x> <z>       a garden round a spot, whatever the hash says (like "here")
//   rate <n>         how many of n x n chunks (from 0, 0) may have a garden
//   forget           the world forgets every garden it knows
//   chance <p>       how many chunks may have a garden, 0..1 (until the game stops; WILD.chance is the real one)
addDebugCommand("wildgarden", (player, words) => {
  const [what, a, b] = words;
  if (what === "try") return reply(tryWildGarden(OW(), Number(a), Number(b)));
  if (what === "at") return reply(wildGardenAt(OW(), Number(a), Number(b)));
  if (what === "rate") {
    const n = Number(a) || 100;
    let c = 0;
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) if (isCandidate(i - (n >> 1), j - (n >> 1))) c++;
    return reply({ chunks: n * n, candidates: c, same: isCandidate(3, -7) === isCandidate(3, -7) });
  }
  if (what === "forget") {
    known = [];
    try {
      world.setDynamicProperty(KNOWN, undefined);
    } catch {}
    return reply(0);
  }
  if (what === "chance") {
    if (a !== undefined) CUT = Math.round(Number(a) * 10000);
    return reply(CUT / 10000);
  }
  if (what === "hint") return reply(player ? wildHint(player) : null);
  reply(null);
});

addDebug("wildgarden", () => ({ ...stats, auto: wildAuto(), known: knownGardens().length, last, tick: system.currentTick }));
