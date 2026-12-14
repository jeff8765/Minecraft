// Rival colonies: other ant colonies out in the world, for YOU to raid.
//
// Where: the Overworld is cut into squares V.CELL blocks wide, and most squares have one spot (always the
// same spot for the same square) where a rival colony lives. Its nest is dug (the same rooms as yours, see
// buildNest in colony.js) the first time a player comes within V.BUILD_NEAR blocks, if the ground there is
// open, dry and not too bumpy, and nobody's own nest is close. A flag on a pole stands by the hole; their
// queen sits in her royal chamber, and a barrel stands in their food store.
//
// The raid: an ant player who walks up to their hill (V.START blocks) starts it. Guards rush out of the
// hole in waves (WAVES; a tougher colony sends more). Beat every wave and the colony gives up: their barrel
// fills with food (LOOT), every ant player there gets Ant Points, and the colony grows back after V.REGROW
// seconds, one level tougher (up to level 3). Fall in the fight, or run away, and the guards go back in.
// Nobody can hurt the rival queen: this is a raid for food, not a war.
//
// Saved in the world property ants:rivals, { key: record }. key = "<square x>,<square z>" (or "h<x>,<z>" for
// one made with the "here" command). record = { x, y, z, d, k, lvl, wins, q, ready }: the block the hole was
// dug from, which way the nest goes (0-3 = S/W/N/E), the kind of ant, level, wins, the queen's id, and the
// world time (ticks) from which it can be raided again. Or { no: "why" } when the spot did not suit.
// On a guard: tag ants_rival, property ants:rival = the key. The rival queen: tag ants_rival, same property.
// How the guards behave (and that your ants fight them) is made by tools/ants/rivals_gen.py.
import { world, system, ItemStack, BlockPermutation } from "@minecraft/server";
import { SPECIES, BY_KEY } from "./species.js";
import { isAnt, tell, actionBar, statusBar, sound, particle, effect, dist, later } from "./util.js";
import { buildNest, nestPlan, nestOf } from "./colony.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { award } from "./points.js";
import { onTap } from "./taps.js";

// ---- things you can tune ----------------------------------------------------------------
// (blocks and seconds)
export const V = {
  CELL: 192, // the world is cut into squares this wide...
  EDGE: 32, // ...(a colony keeps this far from the square's edge)...
  CHANCE: 0.7, // ...and this part of the squares has a rival colony
  BUILD_NEAR: 64, // a rival nest is dug when a player first comes this close to its spot...
  NOT_NEAR_NEST: 64, // ...but never this close to a player's own nest
  NOTICE: 32, // "You found a rival colony!" when an ant player comes this close to the hole
  START: 10, // the raid starts when an ant player comes this close to the hole (sideways)...
  START_UP: 6, // ...and this close up or down
  HEAR: 40, // players this close to the hole see the raid's titles and progress line
  GIVE_UP: 40, // every ant player this far from the hole...
  GIVE_UP_SECONDS: 15, // ...for this long: the raid is over and the guards go back in
  LULL: 6, // quiet time between two waves
  WAVE_END: 150, // a wave nobody finishes off ends after this long (the last guards run home)
  MAX_ALIVE: 8, // guards out at once (the rest wait in the nest)
  LEASH: 30, // a guard that strays this far from its hole goes home
  REGROW: 1200, // after you win, the colony is ready to be raided again after this long (20 minutes)...
  RETRY: 30, // ...and after they chased you off, after this long
  MORE_PER_PLAYER: 1, // each extra ant player in the raid: this many more guards in every wave
};
// guards in each wave, by the colony's level; the last wave also brings a Royal Guard
const WAVES = { 1: [3, 4], 2: [4, 5, 6], 3: [5, 6, 7] };
// what fills their barrel when you win: [item, how many] by level (each level also gets the ones before it)
const LOOT = {
  1: [["minecraft:bread", 3], ["minecraft:sweet_berries", 6], ["minecraft:wheat_seeds", 8], ["minecraft:apple", 2]],
  2: [["minecraft:cooked_chicken", 3], ["minecraft:cookie", 6], ["minecraft:honey_bottle", 1]],
  3: [["minecraft:pumpkin_pie", 2], ["minecraft:golden_apple", 1], ["minecraft:cake", 1]],
};
// the colour of each kind's flag
const FLAG = {
  ghost: "white", bulldog: "red", green: "lime", army: "brown", weaver: "orange",
  dinosaur: "purple", trapjaw: "yellow", bullet: "black", carpenter: "gray", honeypot: "magenta",
};
const FACTS = [
  "Real ant colonies raid each other for food, and the losers sometimes move away.",
  "Some ants send scouts first: if the scouts find a weak colony, the whole army follows.",
  "Ants know who is family by smell. A stranger in the nest smells wrong right away!",
];
// ---------------------------------------------------------------------------------------

const OVERWORLD = "minecraft:overworld";
const DIRS = [{ x: 0, z: 1 }, { x: -1, z: 0 }, { x: 0, z: -1 }, { x: 1, z: 0 }];
const STEP = 10; // ticks between two thinks of a running raid
const PER_S = 20 / STEP;
// natural ground a rival hole may be dug into
const GROUND = new Set(
  ["grass_block", "dirt", "coarse_dirt", "podzol", "mycelium", "dirt_with_roots", "moss_block", "mud", "sand", "red_sand", "gravel", "clay",
    "stone", "granite", "diorite", "andesite", "sandstone", "red_sandstone", "snow", "terracotta", "hardened_clay", "packed_mud"].map((n) => "minecraft:" + n),
);
const SOFT = /(leaves|short_grass|tall_grass|fern|flower|tulip|dandelion|poppy|orchid|allium|azure_bluet|daisy|lily_of_the_valley|lilac|peony|bush$|snow_layer|vine|leaf_litter|pink_petals|sapling|mushroom$|dry_grass|^ants:.*_(plant|tree)$)/;

let enabled = true;
const raids = new Map(); // key -> the running raid
const told = new Set(); // "player id|key": already told "you found a rival colony"
const buildLog = []; // what became of the spots: { key, did }

// ---- small helpers ----------------------------------------------------------------------
const mid = (p, up = 0) => ({ x: p.x + 0.5, y: p.y + up, z: p.z + 0.5 });
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const mod = (n, m) => ((n % m) + m) % m;
function now() {
  try {
    return world.getAbsoluteTime();
  } catch {
    return system.currentTick;
  }
}
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
}
function kindOf(block) {
  if (!block) return "unloaded";
  if (block.isAir) return "air";
  if (block.isLiquid) return "liquid";
  const id = block.typeId;
  if (SOFT.test(id)) return "soft";
  return GROUND.has(id) || id.endsWith("_terracotta") ? "ground" : "other";
}
function title(player, text, subtitle, stay = 60) {
  try {
    player.onScreenDisplay.setTitle(text, { subtitle, fadeInDuration: 5, stayDuration: stay, fadeOutDuration: 10 });
  } catch {}
}
function puff(dim, id, p, count = 6, spread = 0.4) {
  for (let i = 0; i < count; i++) {
    particle(dim, id, { x: p.x + (Math.random() - 0.5) * 2 * spread, y: p.y + 0.2 + Math.random() * 0.6, z: p.z + (Math.random() - 0.5) * 2 * spread });
  }
}
function entity(id) {
  try {
    const e = typeof id === "string" ? world.getEntity(id) : undefined;
    return e?.isValid ? e : undefined;
  } catch {
    return undefined;
  }
}
function alive(e) {
  try {
    return e.isValid && (e.getComponent("minecraft:health")?.currentValue ?? 1) > 0;
  } catch {
    return false;
  }
}
/** An ant player who can raid: an ant, alive, not in Creative or Spectator. */
function raider(p) {
  if (!isAnt(p) || !alive(p)) return false;
  try {
    const mode = String(p.getGameMode()).toLowerCase();
    return mode !== "creative" && mode !== "spectator";
  } catch {
    return true;
  }
}
const kindName = (rec) => BY_KEY[rec.k]?.name ?? "Ant";
const colonyName = (rec) => `${kindName(rec)} colony`;
const WORDS = ["south", "south-west", "west", "north-west", "north", "north-east", "east", "south-east"];
function compassWord(from, to) {
  const yaw = (Math.atan2(-(to.x - from.x), to.z - from.z) * 180) / Math.PI; // 0 = south, 90 = west
  return WORDS[mod(Math.round(yaw / 45), 8)];
}

// ---- the list of rival colonies this world knows ------------------------------------------------
let saved;
function all() {
  if (!saved) {
    try {
      saved = JSON.parse(world.getDynamicProperty("ants:rivals") ?? "{}");
    } catch {
      saved = {};
    }
  }
  return saved;
}
function save() {
  let text = JSON.stringify(all());
  // (a world property holds at most 32k letters: forget the spots that did not suit first, then the oldest colonies)
  while (text.length > 30000) {
    const keys = Object.keys(saved);
    const drop = keys.find((k) => saved[k].no) ?? keys[0];
    delete saved[drop];
    text = JSON.stringify(saved);
  }
  world.setDynamicProperty("ants:rivals", text);
}
/** The record's nest: where everything is (see nestPlan in colony.js). */
const planOf = (rec) => nestPlan({ x: rec.x, y: rec.y, z: rec.z }, DIRS[rec.d]);
const holeOf = (rec) => planOf(rec).exit;
const isReady = (rec) => now() >= (rec.ready ?? 0);
const readyIn = (rec) => Math.max(0, Math.ceil(((rec.ready ?? 0) - now()) / 20));

/** The rival colonies near a place, nearest first: [[key, record, distance to the hole], ...] */
function coloniesNear(loc, within) {
  const out = [];
  for (const [key, rec] of Object.entries(all())) {
    if (rec.no) continue;
    const far = flat(mid(holeOf(rec)), loc);
    if (far <= within) out.push([key, rec, far]);
  }
  return out.sort((a, b) => a[2] - b[2]);
}

// ---- where rival colonies live ---------------------------------------------------------------------
function scramble(a, b, salt) {
  const t = (a * 389 + b * 131 + salt * 53 + 17) % 521;
  const u = (t * t + a * 43 + b * 97) % 503;
  return (u * u + t * 11 + 5) % 491;
}
/** The spot of square gx, gz: { key, x, z, kind, d } or undefined (no colony in this square). */
function spotOfCell(gx, gz) {
  const a = mod(gx, 1024), b = mod(gz, 1024);
  if (scramble(a, b, 1) % 100 >= V.CHANCE * 100) return undefined;
  const n = V.CELL - 2 * V.EDGE;
  return {
    key: `${gx},${gz}`,
    x: gx * V.CELL + V.EDGE + (scramble(a, b, 2) % n),
    z: gz * V.CELL + V.EDGE + (scramble(a, b, 3) % n),
    kind: SPECIES[scramble(a, b, 4) % SPECIES.length].key,
    d: scramble(a, b, 5) % 4,
  };
}
/** The spots of the squares round a place, nearest first. */
function spotsNear(loc) {
  const gx = Math.floor(loc.x / V.CELL), gz = Math.floor(loc.z / V.CELL);
  const out = [];
  for (let i = -1; i <= 1; i++) {
    for (let j = -1; j <= 1; j++) {
      const s = spotOfCell(gx + i, gz + j);
      if (s) out.push({ ...s, far: Math.round(Math.hypot(s.x + 0.5 - loc.x, s.z + 0.5 - loc.z)) });
    }
  }
  return out.sort((a, b) => a.far - b.far);
}

/** The level of the natural ground at x, z, looking from `top` down to `bottom`: a number, "unloaded", "water", or undefined. */
function groundAt(dim, x, z, top, bottom) {
  for (let y = top; y >= bottom; y--) {
    const kind = kindOf(blockAt(dim, { x, y, z }));
    if (kind === "unloaded") return kind;
    if (kind === "liquid") return "water";
    if (kind === "ground") return y;
    if (kind === "other") return undefined; // a tree, a house...
  }
  return undefined;
}

/** The natural ground under the open sky at x, z (under any leaves and grass): like groundAt. */
function surfaceAt(dim, x, z) {
  let top;
  try {
    const hit = dim.getBlockFromRay({ x: x + 0.5, y: dim.heightRange.max - 1, z: z + 0.5 }, { x: 0, y: -1, z: 0 },
      { maxDistance: dim.heightRange.max - dim.heightRange.min, includeLiquidBlocks: true, includePassableBlocks: false });
    top = hit?.block?.y;
  } catch {}
  if (top === undefined) return "unloaded";
  return groundAt(dim, x, z, top, top - 24);
}

/**
 * Can a rival nest be dug from start (the ground block) going d? -> { ok: true } or { ok: false, why }.
 * The hole needs fairly flat, open, dry ground; above the rooms the ground must not dip (or the rooms show).
 */
function survey(dim, start, d) {
  const g = start.y;
  if (g - 12 < dim.heightRange.min) return { ok: false, why: "too_deep" };
  for (let i = -2; i <= 2; i++) {
    for (let j = -2; j <= 2; j++) {
      const h = groundAt(dim, start.x + DIRS[d].x + i, start.z + DIRS[d].z + j, g + 4, g - 3);
      if (h === "unloaded" || h === "water") return { ok: false, why: h };
      if (h === undefined || Math.abs(h - g) > 1) return { ok: false, why: h === undefined ? "blocked" : "bumpy" };
    }
  }
  const plan = planOf({ ...start, d });
  const { c, f, r } = plan;
  for (const ff of [-7, -4, -1, 2, 5]) {
    for (const rr of [-9, -5, -1, 3, 7]) {
      const x = c.x + ff * f.x + rr * r.x, z = c.z + ff * f.z + rr * r.z;
      const h = groundAt(dim, x, z, g + 12, g - 4);
      if (h === "unloaded" || h === "water") return { ok: false, why: h };
      if (h !== undefined && h < g - 2) return { ok: false, why: "low" };
      // (undefined: a tree or something over the rooms; they are deep enough not to mind)
    }
  }
  return { ok: true };
}

function notNearNests(spot) {
  for (const p of world.getAllPlayers()) {
    const nest = nestOf(p);
    if (nest && nest.dimension.id === OVERWORLD && flat(nest.location, spot) < V.NOT_NEAR_NEST) return false;
  }
  return true;
}

function note(key, did) {
  buildLog.push({ key, did });
  if (buildLog.length > 20) buildLog.shift();
}

/** A spot wakes up: dig the colony if the ground allows (or remember that it does not). */
function wakeSpot(dim, spot) {
  if (all()[spot.key]) return;
  if (!notNearNests(spot)) {
    saved[spot.key] = { no: "near_nest" };
    note(spot.key, "near_nest");
    save();
    return;
  }
  // the ground right at the spot, or a few blocks over
  let why = "no_ground";
  for (const [sx, sz] of [[0, 0], [6, 0], [-6, 0], [0, 6], [0, -6]]) {
    const x = spot.x + sx, z = spot.z + sz;
    const g = surfaceAt(dim, x, z);
    if (g === "unloaded") return; // try again when the land is there
    if (typeof g !== "number") {
      if (g === "water") why = "water";
      continue;
    }
    for (let i = 0; i < 4; i++) {
      const d = (spot.d + i) % 4;
      const look = survey(dim, { x, y: g, z }, d);
      if (look.ok) {
        dig(dim, spot.key, { x, y: g, z }, d, spot.kind);
        note(spot.key, "built");
        return;
      }
      if (look.why === "unloaded") return;
      why = look.why;
    }
  }
  saved[spot.key] = { no: why };
  note(spot.key, why);
  save();
}

// ---- digging one ------------------------------------------------------------------------------------
function place(dim, p, typeId, states, onlyIfFree = true) {
  try {
    const b = dim.getBlock(p);
    if (!b) return false;
    if (onlyIfFree && !(b.isAir || SOFT.test(b.typeId))) return false;
    if (states) b.setPermutation(BlockPermutation.resolve(typeId, states));
    else b.setType(typeId);
    return true;
  } catch {
    return false;
  }
}

/** Dig a rival colony: the nest, the flag, the barrel and the queen. Saves and returns the record. */
function dig(dim, key, start, d, kind) {
  const nest = buildNest(dim, start, DIRS[d]);
  const at = (ff, rr, up = 0) => ({ x: nest.c.x + ff * nest.f.x + rr * nest.r.x, y: nest.c.y + up, z: nest.c.z + ff * nest.f.z + rr * nest.r.z });
  const top = nest.depth; // the grass level, counted from the chamber floor
  // the flag: a pole on the mound beside the hole, with a 2 x 2 flag in the kind's colour
  for (let up = 2; up <= 4; up++) place(dim, at(9, 1, top + up), "minecraft:oak_fence");
  const wool = `minecraft:${FLAG[kind] ?? "red"}_wool`;
  for (const rr of [2, 3]) for (const up of [3, 4]) place(dim, at(9, rr, top + up), wool);
  // the barrel in their food store (filled when somebody wins a raid)
  place(dim, at(0, 6), "minecraft:barrel", { facing_direction: 1 }, false);
  const rec = { x: start.x, y: start.y, z: start.z, d, k: kind, lvl: 1, wins: 0, ready: 0 };
  all()[key] = rec;
  rec.q = spawnQueen(dim, key, rec)?.id;
  save();
  return rec;
}

function spawnQueen(dim, key, rec) {
  const plan = planOf(rec);
  try {
    const queen = dim.spawnEntity("ants:queen", mid(plan.c, 0.05));
    queen.addTag("ants_rival");
    queen.setDynamicProperty("ants:rival", key);
    queen.setDynamicProperty("ants:kind", rec.k);
    queen.nameTag = `${kindName(rec)} Queen`;
    later(2, () => queen.triggerEvent(`ants:queen_${rec.k}`));
    return queen;
  } catch {
    return undefined;
  }
}

/** The colony's queen, if she is around; a new one if she went missing (her chamber must be loaded). */
function queenOf(key, rec) {
  const q = entity(rec.q);
  if (q) return q;
  const plan = planOf(rec);
  const dim = world.getDimension(OVERWORLD);
  if (!blockAt(dim, plan.c)) return undefined; // not loaded
  try {
    const there = dim.getEntities({ type: "ants:queen", tags: ["ants_rival"], location: mid(plan.c), maxDistance: 8 })
      .find((e) => e.getDynamicProperty("ants:rival") === key);
    if (there) {
      rec.q = there.id;
      save();
      return there;
    }
  } catch {}
  const queen = spawnQueen(dim, key, rec);
  if (queen) {
    rec.q = queen.id;
    save();
  }
  return queen;
}

function barrelOf(rec) {
  const plan = planOf(rec);
  const p = { x: plan.c.x + 6 * plan.r.x, y: plan.c.y, z: plan.c.z + 6 * plan.r.z };
  const b = blockAt(world.getDimension(OVERWORLD), p);
  return b?.typeId === "minecraft:barrel" ? b : undefined;
}

/** Fill the barrel with the prize for a raid on a colony of this level. Returns how many items went in. */
function fillBarrel(rec, lvl) {
  const barrel = barrelOf(rec);
  let n = 0;
  for (let l = 1; l <= lvl; l++) {
    for (const [id, count] of LOOT[l] ?? []) {
      let stack;
      try {
        stack = new ItemStack(id, count);
      } catch {
        continue;
      }
      n += count;
      const left = barrel?.getComponent("minecraft:inventory")?.container?.addItem(stack);
      if (barrel && !left) continue;
      // no barrel (somebody dug it up) or it is full: the food lies in the food store
      try {
        const plan = planOf(rec);
        world.getDimension(OVERWORLD).spawnItem(left ?? stack, mid({ x: plan.c.x + 5 * plan.r.x, y: plan.c.y, z: plan.c.z + 5 * plan.r.z }, 0.3));
      } catch {}
    }
  }
  return n;
}

// ---- a raid on a rival colony --------------------------------------------------------------------------
function fighters(rt) {
  return rt.dim.getPlayers({ location: rt.holeMid, maxDistance: V.GIVE_UP }).filter(raider);
}
function audience(rt) {
  return rt.dim.getPlayers({ location: rt.holeMid, maxDistance: V.HEAR });
}

/** Start a raid on this colony. Returns { ok: true } or { ok: false, why }. */
export function startRivalRaid(key, by) {
  const rec = all()[key];
  if (!rec || rec.no) return { ok: false, why: "There is no rival colony there." };
  if (raids.has(key)) return { ok: false, why: "That raid is already going on!" };
  if (!isReady(rec)) return { ok: false, why: `The ${colonyName(rec)} is still getting over the last raid (${Math.ceil(readyIn(rec) / 60)} min).` };
  const dim = world.getDimension(OVERWORLD);
  const plan = planOf(rec);
  const rt = {
    key, rec, dim, plan, holeMid: mid(plan.exit), lvl: rec.lvl ?? 1,
    wave: 0, waves: (WAVES[rec.lvl ?? 1] ?? WAVES[3]).length, queue: [], ids: new Set(),
    state: "wave", age: 0, total: 0, far: 0, beaten: 0, fled: 0, by: by?.name,
  };
  raids.set(key, rt);
  queenOf(key, rec);
  sound({ dimension: dim, location: rt.holeMid }, "raid.horn", { pitch: 1.4, volume: 1 });
  for (const p of audience(rt)) {
    title(p, "§cRAID!", `§eThe ${colonyName(rec)} guards are coming out!`);
    tell(p, `§c§lYou raid the ${colonyName(rec)}!§r Beat ${rt.waves} waves of guards and their food store is yours. §7(Ants following you fight too.)`);
  }
  startWave(rt, 1);
  return { ok: true };
}

function startWave(rt, n) {
  rt.state = "wave";
  rt.wave = n;
  rt.age = 0;
  const extra = Math.max(0, fighters(rt).length - 1) * V.MORE_PER_PLAYER;
  const count = (WAVES[rt.lvl] ?? WAVES[3])[n - 1] + extra;
  rt.queue = Array.from({ length: count }, () => ({ royal: false }));
  if (n === rt.waves) rt.queue.push({ royal: true });
  sound({ dimension: rt.dim, location: rt.holeMid }, "raid.horn", { pitch: 0.9, volume: 1 });
  for (const p of audience(rt)) actionBar(p, `§cWave ${n} of ${rt.waves}!`);
}

function spawnGuard(rt, what) {
  const spot = { x: rt.holeMid.x + (Math.random() - 0.5), y: rt.holeMid.y + 0.1, z: rt.holeMid.z + (Math.random() - 0.5) };
  const e = rt.dim.spawnEntity("ants:ant", spot, { spawnEvent: `ants:rival_${rt.rec.k}` });
  e.addTag("ants_rival");
  e.setDynamicProperty("ants:rival", rt.key);
  if (what.royal) {
    e.nameTag = "Royal Guard";
    effect(e, "resistance", 12000, 0);
    effect(e, "strength", 12000, 0);
  }
  rt.ids.add(e.id);
  puff(rt.dim, "minecraft:basic_smoke_particle", spot, 4, 0.3);
  sound(e, "dig.gravel", { pitch: 1.3, volume: 0.6 });
  return e;
}

/** A guard goes back into the nest (it is not beaten). */
function sendHome(rt, e) {
  try {
    puff(e.dimension, "minecraft:basic_smoke_particle", e.location, 5, 0.3);
    rt.ids.delete(e.id);
    e.remove();
  } catch {}
}

function guardsOut(rt) {
  const out = [];
  for (const id of rt.ids) {
    const e = entity(id);
    if (e) out.push(e);
    else rt.ids.delete(id);
  }
  return out;
}

function think(rt) {
  rt.age++;
  rt.total++;
  const out = guardsOut(rt);
  for (const e of out) if (flat(e.location, rt.holeMid) > V.LEASH) sendHome(rt, e);
  // is anybody still raiding?
  const near = fighters(rt);
  rt.far = near.length ? 0 : rt.far + 1;
  if (rt.far >= V.GIVE_UP_SECONDS * PER_S) return finish(rt, "left");

  if (rt.state === "lull") {
    if (rt.age >= V.LULL * PER_S) startWave(rt, rt.wave + 1);
  } else {
    // guards come out of the hole one by one (one a second)
    if (rt.queue.length && rt.age % PER_S === 0 && guardsOut(rt).length < V.MAX_ALIVE) {
      try {
        spawnGuard(rt, rt.queue[0]);
        rt.queue.shift();
      } catch {}
    }
    const left = guardsOut(rt).length + rt.queue.length;
    if (!left && rt.age > 2) {
      if (rt.wave >= rt.waves) return finish(rt, "won");
      rt.state = "lull";
      rt.age = 0;
      for (const p of audience(rt)) actionBar(p, `§aWave ${rt.wave} beaten!§r More guards are coming...`);
    } else if (rt.age >= V.WAVE_END * PER_S) {
      for (const e of guardsOut(rt)) sendHome(rt, e);
      rt.queue = [];
    }
  }
  const left = guardsOut(rt).length + rt.queue.length;
  const line = rt.state === "lull" ? `§c${colonyName(rt.rec)}§r  §7Wave ${rt.wave + 1} of ${rt.waves} is coming...`
    : `§c${colonyName(rt.rec)}§r  Wave ${rt.wave} of ${rt.waves}  §eGuards left: ${left}`;
  for (const p of audience(rt)) statusBar(p, line);
}

/** The end of a raid: "won", "chased" (you fell), "left" (you went away) or "stopped" (a command). */
function finish(rt, result) {
  raids.delete(rt.key);
  for (const e of guardsOut(rt)) sendHome(rt, e);
  const rec = rt.rec;
  rt.result = result;
  lastRaid = { key: rt.key, result, wave: rt.wave, waves: rt.waves, lvl: rt.lvl, beaten: rt.beaten, tick: system.currentTick };
  if (result === "won") {
    rec.wins = (rec.wins ?? 0) + 1;
    rec.lvl = Math.min(3, (rec.lvl ?? 1) + 1);
    rec.ready = now() + V.REGROW * 20;
    const items = fillBarrel(rec, rt.lvl);
    lastRaid.items = items;
    const queen = entity(rec.q);
    if (queen) queen.nameTag = `${kindName(rec)} Queen §7(gave up)`;
    sound({ dimension: rt.dim, location: rt.holeMid }, "random.levelup", { pitch: 1.1, volume: 1 });
    const fact = FACTS[(rec.wins - 1) % FACTS.length];
    for (const p of audience(rt)) {
      title(p, "§aRaid won!", "§eTheir food store is yours: look in the barrel down in their nest", 80);
      tell(p, `§a§lYou beat the ${colonyName(rec)}!§r Go down their tunnel: the barrel in their food store is full of food (${items} things). They will be ready for another raid in ${Math.round(V.REGROW / 60)} minutes, and tougher. §7${fact}`);
      if (isAnt(p)) award(p, `rival_won_${rt.lvl}`);
    }
  } else {
    rec.ready = now() + V.RETRY * 20;
    const words = result === "chased" ? `The ${colonyName(rec)} guards chased you off! Heal up, bring friends, and try again.`
      : result === "left" ? `You left the raid. The ${colonyName(rec)} guards went back inside.`
        : `The raid on the ${colonyName(rec)} was stopped.`;
    for (const p of audience(rt)) tell(p, `§e${words}`);
    const by = world.getAllPlayers().find((p) => p.name === rt.by);
    if (by && !audience(rt).some((p) => p.id === by.id)) tell(by, `§e${words}`);
  }
  save();
}
let lastRaid;

// ---- things that happen ------------------------------------------------------------------------
world.afterEvents.entityDie.subscribe((ev) => {
  try {
    const dead = ev.deadEntity;
    if (!dead || !raids.size) return;
    if (dead.typeId === "ants:ant") {
      for (const rt of raids.values()) {
        if (rt.ids.delete(dead.id)) {
          rt.beaten++;
          puff(dead.dimension, "minecraft:basic_crit_particle", dead.location, 4, 0.3);
        }
      }
    } else if (dead.typeId === "minecraft:player") {
      // the last ant player in the fight fell: the guards chased you off
      for (const rt of [...raids.values()]) {
        if (dead.dimension.id !== rt.dim.id || flat(dead.location, rt.holeMid) > V.GIVE_UP) continue;
        if (!fighters(rt).some((p) => p.id !== dead.id)) finish(rt, "chased");
      }
    }
  } catch (e) {
    console.warn(`[ants] rivals: a death went wrong: ${e}`);
  }
});

// tapping the rival queen: she tells you who she is
onTap("ants:queen", (player, queen) => {
  if (!queen.hasTag("ants_rival")) return;
  const key = queen.getDynamicProperty("ants:rival");
  const rec = all()[key];
  if (!rec || rec.no) return;
  const ready = isReady(rec) && !raids.has(key);
  actionBar(player, raids.has(key) ? `§c${queen.nameTag}: §f"Guards! Get that ant!"`
    : ready ? `§6${kindName(rec)} Queen: §f"This is OUR nest! Guards!"` : `§7${kindName(rec)} Queen: "Take the food... just leave us alone!"`);
  if (ready && raider(player)) startRivalRaid(key, player);
});

// ---- the clocks ----------------------------------------------------------------------------------
system.runInterval(() => {
  for (const rt of [...raids.values()]) {
    try {
      think(rt);
    } catch (e) {
      console.warn(`[ants] rival raid failed: ${e}`);
      raids.delete(rt.key);
    }
  }
}, STEP);

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      if (player.dimension.id !== OVERWORLD) continue;
      const loc = player.location;
      // 1. dig the colonies of nearby spots
      if (enabled) {
        for (const spot of spotsNear(loc)) {
          if (spot.far > V.BUILD_NEAR) break;
          if (!all()[spot.key]) wakeSpot(player.dimension, spot);
        }
      }
      // 2. the colonies close by: "you found one", and starting raids
      for (const [key, rec, far] of coloniesNear(loc, V.NOTICE)) {
        const hole = holeOf(rec);
        if (Math.abs(loc.y - hole.y) > 16) continue;
        const ready = isReady(rec);
        if (ready && rec.q) {
          const q = entity(rec.q);
          if (q && q.nameTag !== `${kindName(rec)} Queen`) q.nameTag = `${kindName(rec)} Queen`; // grown back
        }
        if (!isAnt(player)) continue;
        const seen = `${player.id}|${key}`;
        if (!told.has(seen)) {
          told.add(seen);
          queenOf(key, rec);
          tell(player, ready ? `§6You found a rival colony: the ${colonyName(rec)}!§r Their flag flies by the hole. Walk up to the hole to raid them, and guards will rush out. Win, and their food store is yours!`
            : `§6The ${colonyName(rec)} is here.§r They are still getting over your last raid (ready in ${Math.max(1, Math.ceil(readyIn(rec) / 60))} min).`);
        }
        if (enabled && ready && !raids.has(key) && raider(player) && far <= V.START && Math.abs(loc.y - hole.y) <= V.START_UP) {
          startRivalRaid(key, player);
        }
      }
    } catch (e) {
      console.warn(`[ants] rivals failed: ${e}`);
    }
  }
}, 20);

// ---- the Ant Guide ---------------------------------------------------------------------------------
function findText(player) {
  const near = coloniesNear(player.location, 1000)[0];
  if (near) {
    const [key, rec, far] = near;
    const state = raids.has(key) ? "§cbeing raided right now!" : isReady(rec) ? "§aready to raid" : `§7ready again in ${Math.max(1, Math.ceil(readyIn(rec) / 60))} min`;
    return `§6The nearest rival colony§r is the ${colonyName(rec)}, ${Math.round(far)} blocks to the ${compassWord(player.location, mid(holeOf(rec)))}: ${state}§r. (Won there: ${rec.wins ?? 0}, level ${rec.lvl ?? 1}.)`;
  }
  return "§6No rival colony found yet.§r Go exploring, far from your own nest! A rival colony has a coloured flag on a pole next to its hole.";
}

addGuideButton({
  label: "Rival colonies",
  icon: "textures/ants/items/queen_egg",
  show: (player) => isAnt(player),
  run: (player) => {
    tell(player, findText(player));
    tell(player, "§7Walk up to a rival hole to raid it. Beat every wave of guards and the food in their barrel is yours. Bring ants along (tell them to follow you), or friends!");
  },
});

// ---- commands ---------------------------------------------------------------------------------------
// /scriptevent ants:rival here | find | start | win | stop | ready | forget | on | off
//   here   = dig a rival colony right in front of you (any kind, or name one: here bullet)
function nearest(player, within = 48) {
  return coloniesNear(player.location, within)[0];
}
addCommand("rival", (player, words) => {
  const what = words[0];
  const reply = (text) => {
    tell(player, text);
    console.warn(`@@RIVAL ${text.replace(/§./g, "")}`); // (a note for tests, not an error)
    console.warn("@@END");
  };
  if (what === "on" || what === "off") {
    enabled = what === "on";
    world.setDynamicProperty("ants:rivals_off", !enabled);
    return reply(`Rival colonies are ${enabled ? "on" : "off"}.`);
  }
  if (what === "here") {
    if (player.dimension.id !== OVERWORLD) return reply("Rival colonies only live in the Overworld.");
    const start = { x: Math.floor(player.location.x), y: Math.floor(player.location.y - 0.5), z: Math.floor(player.location.z) };
    if (start.y - 12 < player.dimension.heightRange.min) return reply("Too deep here: stand on higher ground.");
    const yaw = mod(player.getRotation().y, 360);
    const d = yaw >= 45 && yaw < 135 ? 1 : yaw >= 135 && yaw < 225 ? 2 : yaw >= 225 && yaw < 315 ? 3 : 0;
    const kind = BY_KEY[words[1]] ? words[1] : SPECIES[Math.floor(Math.random() * SPECIES.length)].key;
    const key = `h${start.x},${start.z}`;
    const rec = dig(player.dimension, key, start, d, kind);
    rec.ready = now() + 200; // (a moment to step back first)
    save();
    told.add(`${player.id}|${key}`);
    const h = holeOf(rec);
    tell(player, "§7Step back, then walk up to the hole to raid it!");
    return reply(`A ${colonyName(rec)} dug its nest here. key=${key} hole=${h.x},${h.y},${h.z}`);
  }
  if (what === "find") return reply(findText(player));
  const near = nearest(player, what === "start" ? 64 : 200);
  if (!near) return reply("No rival colony near.");
  const [key, rec] = near;
  if (what === "start") {
    rec.ready = 0;
    const res = startRivalRaid(key, player);
    return reply(res.ok ? `Raid on the ${colonyName(rec)} started.` : res.why);
  }
  if (what === "win" || what === "stop") {
    const rt = raids.get(key);
    if (!rt) return reply("No raid going on there.");
    finish(rt, what === "win" ? "won" : "stopped");
    return reply(`Raid ${what === "win" ? "won" : "stopped"}.`);
  }
  if (what === "ready") {
    rec.ready = 0;
    save();
    return reply(`The ${colonyName(rec)} is ready to be raided.`);
  }
  if (what === "forget") {
    const rt = raids.get(key);
    if (rt) finish(rt, "stopped");
    entity(rec.q)?.remove();
    delete saved[key];
    save();
    return reply("Forgotten (the tunnels stay).");
  }
  reply("rival: here [kind] | find | start | win | stop | ready | forget | on | off");
});

// /scriptevent ants:debug vset GIVE_UP_SECONDS 3      change one of the V numbers until the world is closed
addDebugCommand("vset", (player, words) => {
  if (words[0] in V && Number.isFinite(Number(words[1]))) V[words[0]] = Number(words[1]);
});

addDebug("rivals", (player) => {
  const near = coloniesNear(player.location, 300).slice(0, 4).map(([key, rec, far]) => {
    const rt = raids.get(key);
    const plan = planOf(rec);
    return {
      key, kind: rec.k, lvl: rec.lvl, wins: rec.wins, far: Math.round(far), readyIn: readyIn(rec), queen: rec.q ?? null,
      hole: plan.exit, c: plan.c, barrel: (() => {
        const b = barrelOf(rec);
        return { x: plan.c.x + 6 * plan.r.x, y: plan.c.y, z: plan.c.z + 6 * plan.r.z, there: !!b };
      })(),
      raid: rt ? { state: rt.state, wave: rt.wave, waves: rt.waves, queue: rt.queue.length, out: guardsOut(rt).length, beaten: rt.beaten, far: rt.far } : null,
    };
  });
  return {
    on: enabled, near, last: lastRaid ?? null, log: buildLog.slice(-8),
    spots: spotsNear(player.location).slice(0, 3).map((s) => ({ ...s, rec: all()[s.key] ?? null })),
  };
});

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:rivals_off") !== true;
});
