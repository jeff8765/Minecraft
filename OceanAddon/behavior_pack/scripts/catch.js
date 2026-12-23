// Catching fish and sea creatures.
//
// The fishing rod is the game's own: cast it, wait for the bobber to be pulled under, reel in. When the game says
// "a fish", the add-on's fishing loot gives a stand-in item ("Something on the line!") and this file swaps it at
// once for a real catch from the table (catch_table.js, made from tools/ocean/catches.py), picked by where you
// fish: sea or river, deep water, night, from the Old Boat, and how lucky your rod is. (Every kind of sea - warm,
// cold, frozen - has every creature, sea plant and sea friend; `warm` and `cold` are still worked out here, but only
// the Lighthouse Telescope's words use them.)
// The Fishing Net and Crab Traps (gear.js) use the same rollCatch / recordCatch.
//
// Every catch counts: your own total (the "Fish Caught" scoreboard), the kinds in your Catch Book, your biggest
// of each, prizes for the first of each kind and for big totals (MILESTONES).
import { world, system, ItemStack } from "@minecraft/server";
import { CATCHES, RARITY, NEW_BONUS, MILESTONES, BY_KEY, LUCK_TOP } from "./catch_table.js";
import { state, saveState, me, saveMe, addMoney, setScore, setCrewScore, upgradeLevel, showBoard, learnKinds, $ } from "./state.js";
import { OW, tell, tellAll, actionBar, title, ding, particle, giveItem, pickWeighted, isNight, isWater, blockAt, heldItem, SEA_BIOME } from "./util.js";
import { boatOf } from "./boat.js";
import { BOAT_UPGRADE } from "./boats_table.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";
import { charmBoosts, placeLuck } from "./luck.js";
import { hooksChance, findTreasure, noteDouble } from "./perks.js";

export const C = {
  BITE_DROP: 0.1, // how far (blocks) the bobber must be pulled under to count as a bite (for the "Reel in!" alert)
  DEEP: 8, // blocks of water under the bobber for "deep" water
  LUCK_STEP: 0.35, // each level of luck makes rarer catches this much more likely, per step of rarity
};

// ------------------------------------------------------------------------------- what is it like here?
const FORCE = {}; // tests: pretend the place is sea / deep / night / boat (or warm / cold, for sea plants; see "debug force")

/** What the water at a place is like, for picking a catch. */
export function contextAt(dim, loc, player) {
  let biome = "";
  try {
    biome = dim.getBiome(loc)?.id ?? "";
  } catch {}
  let depth = 0;
  for (let y = Math.floor(loc.y); depth < 32; y--) {
    const b = blockAt(dim, { x: Math.floor(loc.x), y, z: Math.floor(loc.z) });
    if (!b || !(isWater(b) || b.isWaterlogged || /seagrass|kelp/.test(b.typeId))) break;
    depth++;
  }
  const ctx = {
    biome,
    depth,
    sea: SEA_BIOME.test(biome),
    deep: depth >= C.DEEP,
    warm: /warm|mangrove/.test(biome),
    cold: /cold|frozen|snowy/.test(biome),
    night: isNight(),
    boat: !!(player && boatOf(player)),
    luck: 0,
  };
  // the Fish Finder (a Boat Upgrade, boat.js): fishing from any boat is luckier
  if (ctx.boat && upgradeLevel(BOAT_UPGRADE.finder.key) > 0) ctx.luck += BOAT_UPGRADE.finder.luck;
  for (const [k, v] of Object.entries(FORCE)) ctx[k] = v;
  return ctx;
}

/** The luck of a fishing rod: its Luck of the Sea level. */
export function rodLuck(item) {
  try {
    return item?.getComponent("minecraft:enchantable")?.getEnchantment("luck_of_the_sea")?.level ?? 0;
  } catch {
    return 0;
  }
}

// ------------------------------------------------------------------------------- picking a catch
/** Can this tool catch this creature here? */
export const canCatch = (row, tool, ctx) => row.how.includes(tool) && row.where.every((w) => ctx[w]);

/** Pick what was caught with a tool ("rod", "net", "trap") in a place (contextAt). undefined = nothing lives here.
 * A row's boost (catches.py) makes it that many times more likely than others of its rarity. Luck helps the
 * super-rare tiers (above LUCK_TOP = Legendary) only as much as a Legendary, so they stay far apart. The Lucky Charm
 * (luck.js) is what lifts the high tiers: every level of it multiplies each tier's chances, the rarer the more. */
export const rollCatch = (tool, ctx) => pickWeighted(catchWeights(tool, ctx));

/** Every creature a tool can catch in a place, with its weight: [[row, weight], ...]. */
export function catchWeights(tool, ctx) {
  const luck = ctx.luck ?? 0;
  const charm = charmBoosts();
  return CATCHES.filter((c) => canCatch(c, tool, ctx) && c.rarity >= (ctx.minRarity ?? 1)).map((c) => [
    c,
    RARITY[c.rarity].weight * (c.boost ?? 1) * (1 + luck * C.LUCK_STEP * (Math.min(c.rarity, LUCK_TOP) - 1)) * (charm[c.rarity] ?? 1),
  ]);
}

/** A size for a catch (cm): most are middling, a few are huge. */
export function rollSize(row) {
  const [lo, hi] = row.size;
  const u = (Math.random() + Math.random()) / 2;
  const s = lo + (hi - lo) * u;
  return s < 20 ? Math.round(s * 10) / 10 : Math.round(s);
}
export const fmtSize = (cm) => (cm >= 100 ? `${(cm / 100).toFixed(cm >= 1000 ? 1 : 2)} m` : `${cm} cm`);
export const named = (row) => `${RARITY[row.rarity].colour}${row.name}§r`;

// ------------------------------------------------------------------------------- remembering a catch
const catchHooks = [];
/** The last super-rare (rarity 6+) catches, newest last (for the debug dump / tests). */
const bigCatches = [];
const BIG = 6;

/** A super-rare catch is a big moment for everybody: a message to all, a sound and sparkles for all. */
function bigMoment(row, who, size) {
  const rarity = RARITY[row.rarity];
  const tier = rarity.name.toUpperCase();
  tellAll(`${rarity.colour}*** ${tier} CATCH! ***§r ${who} caught a ${named(row)}${size ? ` §7(${fmtSize(size)})§r` : ""}!`);
  for (const p of world.getAllPlayers()) {
    ding(p, "random.totem", 1.0, 0.8);
    ding(p, "random.levelup", 0.7);
    particle(p.dimension, "minecraft:totem_particle", { x: p.location.x, y: p.location.y + 1.2, z: p.location.z });
  }
  bigCatches.push({ key: row.key, rarity: row.rarity, who, tick: system.currentTick });
  if (bigCatches.length > 10) bigCatches.shift();
}
/** onCatch((player, row, size, tool) => ...) - after any player's catch is counted. */
export const onCatch = (fn) => catchHooks.push(fn);

/** Count a catch for a player (the item has already been given). Says so, pays first-time and milestone prizes. */
export function recordCatch(player, row, size, tool) {
  const s = state();
  s.total = (s.total ?? 0) + 1;
  saveState();
  const rec = me(player);
  const first = !rec.kinds[row.key];
  rec.caught += 1;
  rec.kinds[row.key] = (rec.kinds[row.key] ?? 0) + 1;
  learnKinds([row.key]); // everyone's price list at the Fish Crate shows it now
  const record = !first && size > (rec.best[row.key] ?? 0);
  if (first || record) rec.best[row.key] = size;
  // big totals
  let prize = 0;
  while (rec.milestone < MILESTONES.length && rec.caught >= MILESTONES[rec.milestone][0]) {
    prize += MILESTONES[rec.milestone][1];
    rec.milestone++;
  }
  saveMe(player, rec);
  setScore(player, rec.caught);

  const rarity = RARITY[row.rarity];
  const line = `${named(row)} §7(${fmtSize(size)})§r`;
  if (row.rarity >= BIG) title(player, `${rarity.colour}§l${rarity.name.toUpperCase()}!`, `§f${row.name} - ${fmtSize(size)}`, 110);
  else if (row.rarity >= 3) title(player, `${rarity.colour}${rarity.name} catch!`, `${row.name} - ${fmtSize(size)}`, 50);
  actionBar(player, `You caught a ${line}${first ? "  §e§lNEW!§r" : record ? "  §bBiggest yet!§r" : ""}`);
  ding(player, row.rarity >= 3 ? "random.levelup" : "random.orb", row.rarity >= 4 ? 1.3 : 1.0 + Math.random() * 0.3);
  particle(player.dimension, "minecraft:villager_happy", { x: player.location.x, y: player.location.y + 1.8, z: player.location.z });
  if (first) {
    const bonus = NEW_BONUS[row.rarity] ?? 0;
    addMoney(bonus);
    tell(player, `§e§lNew!§r ${line} is in your Catch Book. ${rarity.colour}${rarity.name}§r find: +${$(bonus)}`);
  }
  if (row.rarity >= BIG) bigMoment(row, `§l${player.name}§r`, size);
  else if (row.rarity >= 4) tellAll(`§l${player.name}§r caught a ${line}!`);
  if (prize) {
    addMoney(prize);
    title(player, `§e${rec.caught} catches!`, `§fPrize: ${prize} Sand Dollars`, 60);
    tell(player, `§e§lWow, ${rec.caught} catches!§r Prize: +${$(prize)}`);
  }
  for (const fn of catchHooks) {
    try {
      fn(player, row, size, tool);
    } catch (e) {
      console.warn(`[ocean] onCatch: ${e}`);
    }
  }
  // the Treasure Magnet (perks.js): now and then treasure comes up with the catch
  try {
    findTreasure(player, tool);
  } catch (e) {
    console.warn(`[ocean] treasure: ${e}`);
  }
}

/** Count a catch made by a hired worker (the workers decide what happens to the fish). */
export function recordCrewCatch(row) {
  const s = state();
  s.total = (s.total ?? 0) + 1;
  s.crew = (s.crew ?? 0) + 1;
  s.crewKinds ??= {};
  s.crewKinds[row.key] = (s.crewKinds[row.key] ?? 0) + 1;
  saveState();
  setCrewScore(s.crew);
  if (row.rarity >= BIG) bigMoment(row, "§lyour crew§r");
}

/** Give a player a catch and count it. Returns [row, size]. */
export function landCatch(player, row, tool) {
  const size = rollSize(row);
  giveItem(player, new ItemStack(row.item, 1));
  recordCatch(player, row, size, tool);
  return [row, size];
}

/** A second catch comes up with the first (Double Hooks on the rod, the Giant Net): rolled for the same place, a
 * moment later so that both catches get their say. `why`: what to tell the player. */
export function secondCatch(player, tool, ctx, why) {
  noteDouble(tool);
  system.runTimeout(() => {
    try {
      if (!player.isValid) return;
      const row = rollCatch(tool, ctx) ?? (tool === "rod" ? BY_KEY.cod : undefined);
      if (!row) return;
      tell(player, why);
      landCatch(player, row, tool);
    } catch (e) {
      console.warn(`[ocean] second catch: ${e}`);
    }
  }, 14);
}

// ------------------------------------------------------------------------------- the fishing rod
// Every bobber in the water: who threw it, where it is, and its last heights (to see a bite).
const hooks = new Map(); // id -> { hook, owner, last, ys, gone, alerted }

world.afterEvents.entitySpawn.subscribe((ev) => {
  const e = ev.entity;
  if (!e?.isValid) return; // gone already (an item that merged into a stack the moment it appeared)
  try {
    if (e.typeId === "minecraft:fishing_hook") {
      const owner = e.getComponent("minecraft:projectile")?.owner;
      hooks.set(e.id, { hook: e, owner: owner?.typeId === "minecraft:player" ? owner : undefined, last: e.location, dim: e.dimension, ys: [], gone: 0, alerted: 0 });
    } else if (e.typeId === "minecraft:item" && e.getComponent("minecraft:item")?.itemStack?.typeId === "ocean:fish_catch") {
      swapStandIn(e);
    }
  } catch (err) {
    if (e.isValid) console.warn(`[ocean] catch: ${err}`); // (vanishing during this tick is fine, anything else isn't)
  }
});

function swapStandIn(item) {
  const loc = item.location;
  const dim = item.dimension;
  let best, bestD = 25;
  for (const h of hooks.values()) {
    if (h.dim.id !== dim.id) continue;
    const d = (h.last.x - loc.x) ** 2 + (h.last.y - loc.y) ** 2 + (h.last.z - loc.z) ** 2;
    if (d < bestD) [best, bestD] = [h, d];
  }
  let player = best?.owner;
  if (!player?.isValid) player = dim.getPlayers({ location: loc, maxDistance: 48, closest: 1 })[0];
  const amount = item.getComponent("minecraft:item")?.itemStack?.amount ?? 1;
  item.remove();
  if (!player) return;
  const ctx = contextAt(dim, best?.last ?? loc, player);
  ctx.luck += rodLuck(heldItem(player)) + placeLuck(ctx);
  for (let i = 0; i < amount; i++) {
    const row = rollCatch("rod", ctx) ?? BY_KEY.cod;
    landCatch(player, row, "rod");
    // Double Hooks (a Shack Desk upgrade): now and then two come up at once
    if (Math.random() < hooksChance()) secondCatch(player, "rod", ctx, "§b§lDouble Hooks!§r Two on the line at once!");
  }
  particle(dim, "minecraft:water_splash_particle_manual", best?.last ?? loc);
}

// Watch the bobbers: forget the ones that are gone, and shout when a fish bites.
system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, h] of hooks) {
    if (!h.hook.isValid) {
      h.gone ||= now;
      if (now - h.gone > 10) hooks.delete(id);
      continue;
    }
    try {
      h.last = h.hook.location;
    } catch {
      continue;
    }
    if (!h.owner?.isValid) continue;
    const ys = h.ys;
    ys.push(h.last.y);
    if (ys.length > 40) ys.shift();
    if (ys.length < 30) continue;
    let sum = 0;
    for (let i = ys.length - 30; i < ys.length - 3; i++) sum += ys[i];
    const base = sum / 27;
    if (h.last.y < base - C.BITE_DROP && now - h.alerted > 30) {
      h.alerted = now;
      actionBar(h.owner, "§e§l! ! !§r  §fA bite! Reel it in!§r  §e§l! ! !");
      ding(h.owner, "note.pling", 1.6, 0.8);
    }
  }
}, 1);

// Just in case a stand-in ever ends up in someone's bag: swap it there.
system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      const c = player.getComponent("minecraft:inventory").container;
      for (let i = 0; i < c.size; i++) {
        const it = c.getItem(i);
        if (it?.typeId !== "ocean:fish_catch") continue;
        c.setItem(i, undefined);
        const ctx = contextAt(player.dimension, player.location, player);
        for (let k = 0; k < it.amount; k++) landCatch(player, rollCatch("rod", ctx) ?? BY_KEY.cod, "rod");
      }
    } catch {}
  }
}, 40);

// ------------------------------------------------------------------------------- the scoreboard when someone joins
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  try {
    setScore(ev.player, me(ev.player).caught);
    setCrewScore(state().crew ?? 0);
  } catch {}
});

// ------------------------------------------------------------------------------- tests and cheats
addCommand("board", (player, words) => showBoard(words[0] !== "off"));
addDebugCommand("force", (player, words) => {
  for (const k of Object.keys(FORCE)) delete FORCE[k];
  for (const w of (words[0] ?? "").split(",").filter((x) => x && x !== "off")) {
    const [k, v] = w.split("=");
    FORCE[k] = v === undefined ? true : v === "false" ? false : Number(v);
  }
  reply(FORCE);
});
// debug catch <key|tool>: give and count a catch (a key from the table, or a tool to roll one here)
addDebugCommand("catch", (player, words) => {
  const what = words[0] ?? "rod";
  const row = BY_KEY[what] ?? rollCatch(what, contextAt(player.dimension, player.location, player));
  if (!row) return reply(null);
  const [r, size] = landCatch(player, row, BY_KEY[what] ? "cheat" : what);
  reply({ key: r.key, size });
});
// debug roll <tool> <n> [luck] [min rarity]: how often each catch comes up here (nothing is given); min rarity 6 =
// only the super-rare tiers (to test where they live without millions of rolls)
addDebugCommand("roll", (player, words) => {
  const ctx = contextAt(player.dimension, player.location, player);
  if (words[2]) ctx.luck = Number(words[2]);
  if (words[3]) ctx.minRarity = Number(words[3]);
  const counts = {};
  const n = Number(words[1]) || 1000;
  // the place does not change between the rolls: the weights are worked out once (20000 rolls in one tick must
  // not come near the 10 s the game allows a script)
  const rows = catchWeights(words[0] ?? "rod", ctx);
  for (let i = 0; i < n; i++) {
    const row = pickWeighted(rows);
    const k = row?.key ?? "nothing";
    counts[k] = (counts[k] ?? 0) + 1;
  }
  reply({ ctx, counts });
});
addDebug("bigCatches", () => bigCatches);
addDebug("hooks", () => [...hooks.values()].map((h) => ({ owner: h.owner?.name ?? null, valid: h.hook.isValid })));
