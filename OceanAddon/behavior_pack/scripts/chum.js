// The Chum Bucket (a Shack Desk upgrade, 2026-12-14: the family asked for "some more upgrades", and the young
// designer hunts with the harpoon a lot). Chum is what fishers call fish snacks thrown into the sea to bring the
// fish close.
//
// While a player is by the sea or out on it, every few minutes a RARE creature (Rare or better) swims up close to
// them: a splash, a line saying what it is and which way to look, and sparkles over it for half a minute. Catch it
// with the harpoon - or just watch it. Which kind comes is rolled like a catch (the tiers' weights and the Lucky
// Charm), so mostly Rare ones, now and then an Epic or a Legendary, once in a long while a super-rare one. Creatures
// of deep water only come over deep water, night creatures only at night; crawlers (crabs, shells) only where the
// sea floor is near enough to find them on.
//
// Numbers: tools/ocean/upgrades.py CHUM (-> upgrades_table.js). The visitor is an ordinary sea creature (dive.js):
// it stays until everybody has swum 48 blocks away, like the others. Nothing is saved.
import { world, system } from "@minecraft/server";
import { CHUM } from "./upgrades_table.js";
import { BY_KEY, RARITY, SECRET } from "./catch_table.js";
import { SWIMMERS } from "./dive_table.js";
import { contextAt, named } from "./catch.js";
import { charmBoosts } from "./luck.js";
import { upgradeLevel, knownKinds } from "./state.js";
import { shackSite, shackBounds } from "./shack.js";
import { onUpgrade } from "./desk.js";
import { tell, actionBar, ding, sound, particle, blockAt, isWater, isSeaAt, pickWeighted, rand, randInt } from "./util.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";

export const CH = {
  EVERY: null, // tests: seconds between two visits instead of the bought level's
  FIRST: 12, // seconds before the first visit after the world opens or the upgrade is bought (so you see it work)
  TRIES: 10, // places tried for one visit
};
const level = () => Math.min(upgradeLevel("chum"), CHUM.every.length - 1);
const every = () => CH.EVERY ?? CHUM.every[level()];
const now = () => system.currentTick;

const due = new Map(); // player id -> the tick of their next visit
const visitors = new Map(); // creature id -> { e, who (player id), key, until (its sparkles), tick }
let last = null; // the last visit (for tests)
const stats = { visits: 0, noPlace: 0, full: 0 };

/** Is this creature a Chum Bucket visitor whose sparkles are still on? (The workers leave those to the players.) */
export const isChumVisitor = (entity) => {
  const v = visitors.get(entity?.id);
  return !!v && now() < v.until;
};

const plainWater = (dim, x, y, z) => isWater(blockAt(dim, { x, y, z }));

/** Is a place inside the shack's own square (plus a little)? Tanks, the basement and the water under the decks are
 * no place for a visitor. */
function atShack(x, z) {
  try {
    const site = shackSite();
    if (!site) return false;
    const b = shackBounds(site);
    const m = CHUM.shack;
    return x >= b.x0 - m && x <= b.x1 + m && z >= b.z0 - m && z <= b.z1 + m;
  } catch {
    return false;
  }
}

/** Open sea water near a player for a visitor: { x, y, z, ctx, floor } or undefined (this try found none).
 * floor = the height a crawler stands at there, or undefined if the sea floor is too far down. */
function seaSpot(player) {
  const dim = player.dimension;
  const l = player.location;
  const a = Math.random() * Math.PI * 2;
  const d = rand(CHUM.near[0], CHUM.near[1]);
  const x = Math.floor(l.x + Math.cos(a) * d);
  const z = Math.floor(l.z + Math.sin(a) * d);
  if (atShack(x, z)) return undefined;
  let y;
  const head = player.getHeadLocation();
  if (plainWater(dim, Math.floor(head.x), Math.floor(head.y), Math.floor(head.z))) {
    // a diver: about as deep as they are
    y = Math.floor(head.y) + randInt(-3, 3);
  } else {
    // on a dock, a beach or a boat: a little under the surface (the first water under the open air there)
    let top;
    for (let yy = Math.floor(l.y) + 2; yy >= Math.floor(l.y) - 12; yy--) {
      const b = blockAt(dim, { x, y: yy, z });
      if (!b) return undefined;
      if (isWater(b)) {
        top = yy;
        break;
      }
      if (!b.isAir) return undefined; // land, a deck, ice, a boat port...
    }
    if (top === undefined) return undefined;
    y = top - randInt(CHUM.under[0], CHUM.under[1]);
  }
  // room to swim: water there and on all four sides
  for (const [dx, dz] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) if (!plainWater(dim, x + dx, y, z + dz)) return undefined;
  const at = { x: x + 0.5, y, z: z + 0.5 };
  if (!isSeaAt(dim, at)) return undefined;
  const ctx = contextAt(dim, at, undefined);
  // (ctx.depth: the water from here down, counted to 32 at most - further than that nobody knows where the floor is)
  const floorY = ctx.depth < 32 ? y - ctx.depth + 1 : undefined;
  const floor = floorY !== undefined && l.y - floorY <= CHUM.floor ? floorY + 0.05 : undefined;
  return { ...at, y: y + 0.2, ctx, floor };
}

/** The creatures that can come to a place right now, with their weights: [[swimmer, weight], ...]. */
export function chumWeights(spot) {
  const charm = charmBoosts();
  return SWIMMERS.filter(
    (sw) => sw.rarity >= CHUM.rarity && (!sw.crawler || spot.floor !== undefined) && sw.lives.split("+").every((w) => w === "sea" || !!spot.ctx[w])
  ).map((sw) => [sw, RARITY[sw.rarity].weight * (charm[sw.rarity] ?? 1)]);
}

/** Which way a place is from a player, in words they can use without a compass. */
function wayTo(player, at) {
  const v = player.getViewDirection();
  const dx = at.x - player.location.x;
  const dz = at.z - player.location.z;
  const ahead = v.x * dx + v.z * dz;
  const right = -v.z * dx + v.x * dz; // (facing south, +z, your right hand points west, -x)
  if (Math.abs(ahead) >= Math.abs(right)) return ahead >= 0 ? "ahead of you" : "behind you";
  return right >= 0 ? "on your right" : "on your left";
}

/** How many of a player's earlier visitors still swim near them. */
function stillNear(player) {
  let n = 0;
  for (const [id, v] of visitors) {
    if (!v.e.isValid) {
      visitors.delete(id);
      continue;
    }
    if (v.who !== player.id) continue;
    try {
      const l = v.e.location;
      if (Math.hypot(l.x - player.location.x, l.y - player.location.y, l.z - player.location.z) <= 40) n++;
    } catch {}
  }
  return n;
}

/** A rare creature swims up to a player, now. -> { ok, key, at, way } or { ok: false, why }.
 * key (tests, the cheat): this kind instead of a rolled one. */
export function chumVisit(player, key) {
  if (player.dimension.id !== "minecraft:overworld") return { ok: false, why: "not the overworld" };
  if (stillNear(player) >= CHUM.most) {
    stats.full++;
    return { ok: false, why: "full" };
  }
  let spot, sw;
  for (let i = 0; i < CH.TRIES && !sw; i++) {
    spot = seaSpot(player);
    if (!spot) continue;
    sw = key ? SWIMMERS.find((s) => s.key === key) : pickWeighted(chumWeights(spot));
    if (sw?.crawler && spot.floor === undefined) sw = undefined; // (a named crawler still needs a floor)
  }
  if (!sw) {
    stats.noPlace++;
    return { ok: false, why: "no sea near" };
  }
  const at = { x: spot.x, y: sw.crawler ? spot.floor : spot.y, z: spot.z };
  const dim = player.dimension;
  let e;
  try {
    e = dim.spawnEntity(sw.id, at);
  } catch (err) {
    return { ok: false, why: `spawn: ${err}` };
  }
  const row = BY_KEY[sw.key];
  visitors.set(e.id, { e, who: player.id, key: sw.key, until: now() + CHUM.sparkle * 20, tick: now() });
  stats.visits++;
  sound(dim, "random.splash", at, { volume: 1.0, pitch: 0.8 });
  particle(dim, "minecraft:water_splash_particle_manual", at);
  // a Secret creature nobody at the shack has caught keeps its name to itself (as in the Catch Book)
  const hidden = row.rarity === SECRET && !knownKinds()[row.key];
  const what = hidden ? `${RARITY[row.rarity].colour}something secret§r` : `a ${named(row)}`;
  const tier = `${RARITY[row.rarity].colour}${RARITY[row.rarity].name}§r`;
  const way = wayTo(player, at);
  for (const p of dim.getPlayers({ location: at, maxDistance: 32 })) {
    const w = p.id === player.id ? way : wayTo(p, at);
    actionBar(p, `§bChum Bucket:§r ${what} swam up ${w}! §7Follow the sparkles.`);
    tell(p, `§bChum Bucket:§r ${what} §7(${tier}§7)§r swam up close, ${w}. Follow the sparkles - quick, the harpoon!`);
    ding(p, "random.orb", 1.4, 0.7);
  }
  last = { ok: true, key: sw.key, id: e.id, rarity: row.rarity, at, way, who: player.name, hidden, tick: now(), deep: spot.ctx.deep, night: spot.ctx.night, crawler: !!sw.crawler };
  return last;
}

// every second: sparkles over the visitors, and the next visit for every player whose time has come
system.runInterval(() => {
  const t = now();
  for (const [id, v] of visitors) {
    if (!v.e.isValid) {
      visitors.delete(id);
      continue;
    }
    if (t >= v.until) continue; // (kept on the list until it is gone: it still counts as "near")
    try {
      const l = v.e.location;
      const up = (SWIMMERS.find((s) => s.key === v.key)?.box?.[1] ?? 0.5) + 0.3;
      particle(v.e.dimension, "minecraft:villager_happy", { x: l.x, y: l.y + up, z: l.z });
      particle(v.e.dimension, "minecraft:villager_happy", { x: l.x, y: l.y + up + 0.9, z: l.z });
    } catch {}
  }
  if (!level()) {
    due.clear();
    return;
  }
  for (const p of world.getAllPlayers()) {
    try {
      const at = due.get(p.id);
      if (at === undefined) {
        due.set(p.id, t + Math.round(CH.FIRST * 20 * rand(0.75, 1.25)));
        continue;
      }
      if (t < at) continue;
      const r = chumVisit(p);
      due.set(p.id, t + Math.round((r.ok ? every() * rand(0.75, 1.25) : CHUM.retry) * 20));
    } catch (e) {
      console.warn(`[ocean] chum: ${e}`);
      due.set(p.id, t + CHUM.retry * 20);
    }
  }
}, 20);

// bought (or made better): the next visit comes soon, to show what the money went on
onUpgrade((key) => {
  if (key === "chum") due.clear();
});

// ------------------------------------------------------------------------------- cheats and tests
// debug chum now [key]      a visit for the player, right now (key: that kind)
// debug chum every <s|off>  seconds between visits instead of the level's;  debug chum reset  forget the timers
// debug chum odds           what could come to a place near the player, in % (asks up to 40 places)
addDebugCommand("chum", (player, words) => {
  const what = words[0] ?? "now";
  if (what === "now") return reply(chumVisit(player, words[1]));
  if (what === "every") {
    CH.EVERY = words[1] === undefined || words[1] === "off" ? null : Number(words[1]);
    return reply(CH);
  }
  if (what === "first") {
    CH.FIRST = Number(words[1]) || 12;
    return reply(CH);
  }
  if (what === "reset") {
    due.clear();
    return reply(true);
  }
  if (what === "odds") {
    for (let i = 0; i < 40; i++) {
      const spot = seaSpot(player);
      if (!spot) continue;
      const rows = chumWeights(spot);
      const total = rows.reduce((s, r) => s + r[1], 0);
      const sums = {};
      for (const [sw, w] of rows) sums[sw.rarity] = (sums[sw.rarity] ?? 0) + w;
      const tiers = Object.fromEntries(Object.entries(sums).map(([r, w]) => [r, Math.round((10000 * w) / total) / 100]));
      return reply({ kinds: rows.length, deep: spot.ctx.deep, night: spot.ctx.night, floor: spot.floor ?? null, tiers, keys: rows.map((r) => r[0].key) });
    }
    return reply(null);
  }
  reply(null);
});
addDebug("chum", (player) => ({
  level: level(),
  every: every(),
  due: player && due.has(player.id) ? due.get(player.id) - now() : null,
  visitors: [...visitors.values()].filter((v) => v.e.isValid).map((v) => ({ id: v.e.id, key: v.key, sparkles: now() < v.until })),
  last,
  stats: { ...stats },
}));
