// Prankster Points: a second wallet, separate from Ant Points. You earn Prankster Points by playing
// silly, harmless pranks on villagers and by snatching their snacks, and you spend them in the
// Prankster Shop (a page of the Ant Guide) on more prank tools.
//
//   Snatching a snack: creep up BEHIND a villager (it must not be looking at you), then sneak and tap it
//   with an empty hand, or use the Snack Snatcher on it. You get a real snack in your pockets and points.
//   If the villager is looking your way it catches you: it tells you off and keeps its snack. That's all.
//
//   Prank tools (prices and numbers: tools/ants/pranks.py): Whoopee Cushion, Confetti Popper,
//   Sneezing Powder, Fake Spider, Stink Bomb. Each pays points for every villager it pranks.
//
// Pranks never hurt anybody: villagers only jump, sneeze, drop a snack or run away (impulses, sounds and
// particles; no damage), so iron golems stay calm and trading prices stay the same.
//
// Saved on each player: ants:prank_points (to spend), ants:prank_earned (ever earned),
//                       ants:prank_tools (owned tools, e.g. "snatcher,cushion"), ants:prank_told (the tip was shown)
// Saved on the world:   ants:prank_traps (cushions and spiders lying around)
import { world, system, ItemStack, GameMode } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { PRANK_CURRENCY, PRANK_TOOLS, PRANK_TOOL_BY_KEY, SNACKS, CUSHION, SPIDER } from "./pranks_table.js";
import { tell, actionBar, sound, particle, effect } from "./util.js";
import { addGuideButton, openGuide } from "./menu.js";
import { addCommand, addDebug } from "./commands.js";

// ---- things you can tune -------------------------------------------------------------
export const PR = {
  STEAL_POINTS: 3, // Prankster Points for one snatched snack
  SEE_ANGLE: 90, // a villager sees you if you are less than this many degrees from where it looks (90 = anywhere in front of it)
  SNEAK_TO_STEAL: true, // empty hand: you must be sneaking (crouching). A plain tap still opens the villager's trading screen.
  STEAL_WAIT: 3, // seconds between two snatches by the same player (caught or not)
  SNACK_WAIT: 120, // seconds before a villager that lost its snack has a new one (for everybody)
  PRANK_AGAIN: 45, // seconds before the same player earns points again for pranking the SAME villager (any tool)
  PER_MINUTE: 40, // the most Prankster Points one player can earn in one minute
  BABIES: false, // true = you may snatch snacks from baby villagers too (pranks work on babies either way)
  TRAP_EVERY: 4, // ticks between looks for villagers stepping on a cushion or walking up to a spider
  TOOT_WAIT: 3, // seconds before the same cushion toots for the same villager again
  EEK_WAIT: 5, // seconds before the same spider scares the same villager again
  STINK_EVERY: 10, // ticks between puffs of a stink cloud (each puff makes villagers in it run away)
  SAY_RANGE: 12, // players this close hear what a villager says (a line in the chat)
  HINT: true, // the first time a player comes close to a villager, explain snatching once in the chat
};
// who counts as a villager (wandering traders and zombie villagers are left alone)
const WHO = ["minecraft:villager_v2", "minecraft:villager"];
const TRAP_BLOCK = { cushion: CUSHION, spider: SPIDER };
// ---------------------------------------------------------------------------------------

const now = () => system.currentTick;
const isVillager = (e) => !!e && WHO.includes(e.typeId);
const isBaby = (e) => {
  try {
    return !!e.getComponent("minecraft:is_baby");
  } catch {
    return false;
  }
};
const pick = (list) => list[Math.floor(Math.random() * list.length)];

/** Every villager within `range` blocks of a spot, each one once. (Measured: asking for "minecraft:villager"
 * also finds minecraft:villager_v2, so asking for both types would find every villager twice.) */
function villagersNear(dim, location, range) {
  const seen = new Map();
  for (const type of WHO) {
    try {
      for (const v of dim.getEntities({ type, location, maxDistance: range })) seen.set(v.id, v);
    } catch {}
  }
  return [...seen.values()];
}
const center = (e) => ({ x: e.location.x, y: e.location.y + 1, z: e.location.z });
const stats = { steals: 0, caught: 0, pranks: 0, repeats: 0, log: [] };

function record(entry) {
  stats.log.push({ tick: now(), ...entry });
  if (stats.log.length > 20) stats.log.shift();
}

// ---- the wallet -------------------------------------------------------------------------
const number = (player, name) => {
  try {
    const v = player.getDynamicProperty(name);
    return typeof v === "number" ? v : 0;
  } catch {
    return 0;
  }
};

/** Prankster Points the player can spend right now. */
export const getPrankPoints = (player) => number(player, "ants:prank_points");
/** All the Prankster Points the player ever earned. */
export const getPrankEarned = (player) => number(player, "ants:prank_earned");

function setPrankPoints(player, value) {
  player.setDynamicProperty("ants:prank_points", Math.max(0, Math.round(value)));
}

/** Give (or take, with a negative number) Prankster Points. No limits. Shows a pop-up. Returns the new total. */
export function addPrankPoints(player, amount, reason) {
  amount = Math.round(Number(amount) || 0);
  if (!amount) return getPrankPoints(player);
  const before = getPrankPoints(player);
  setPrankPoints(player, before + amount);
  if (amount > 0) player.setDynamicProperty("ants:prank_earned", getPrankEarned(player) + amount);
  toast(player, getPrankPoints(player) - before, reason);
  return getPrankPoints(player);
}

const minute = new Map(); // player id -> { start, paid }

/** Points earned by pranking: respects PER_MINUTE. Returns what was really paid. */
function earn(player, amount, reason) {
  let m = minute.get(player.id);
  if (!m || now() - m.start >= 1200) minute.set(player.id, (m = { start: now(), paid: 0 }));
  const paid = Math.max(0, Math.min(amount, PR.PER_MINUTE - m.paid));
  if (paid <= 0) return 0;
  m.paid += paid;
  addPrankPoints(player, paid, reason);
  return paid;
}

/** Points for a prank another file plays (the Big Picnic's plates): the same limits as every prank. Returns what was really paid. */
export const earnPrankPoints = (player, amount, reason) => earn(player, amount, reason);

/** Pay for something: true and the points are gone, or false and nothing happens. */
function spendPrank(player, cost) {
  if (getPrankPoints(player) < cost) return false;
  setPrankPoints(player, getPrankPoints(player) - cost);
  return true;
}

// ---- pop-ups ("+3 Prankster Points") ------------------------------------------------------
const pending = new Map(); // player id -> { sum, reason }

function toast(player, amount, reason) {
  let p = pending.get(player.id);
  if (!p) {
    pending.set(player.id, (p = { sum: 0 }));
    system.runTimeout(() => flush(player), 10);
  }
  p.sum += amount;
  if (reason) p.reason = reason;
}

function flush(player) {
  const p = pending.get(player.id);
  pending.delete(player.id);
  try {
    if (!p || !p.sum || !player.isValid) return;
    actionBar(player, `§d${p.sum > 0 ? "+" : ""}${p.sum} ${PRANK_CURRENCY}${p.reason ? ` §7${p.reason}` : ""} §8| §f${getPrankPoints(player)}`);
    if (p.sum > 0) player.playSound("random.orb", { volume: 0.5, pitch: 1.6 });
  } catch {}
}

world.beforeEvents.playerLeave.subscribe((ev) => {
  pending.delete(ev.player.id);
});

// ---- what villagers say ---------------------------------------------------------------------
/** A villager's words, as a chat line for the players close by. */
function say(villager, text) {
  try {
    for (const p of villager.dimension.getPlayers({ location: villager.location, maxDistance: PR.SAY_RANGE })) tell(p, `§6Villager:§r "${text}"`);
  } catch {}
}

function burst(dimension, at, id, count, spread = 0.8, up = 0.8) {
  for (let i = 0; i < count; i++) {
    particle(dimension, id, { x: at.x + (Math.random() - 0.5) * spread * 2, y: at.y + Math.random() * up, z: at.z + (Math.random() - 0.5) * spread * 2 });
  }
}

/** A jump of surprise. (Slow Falling for a moment, so no jump can ever end in a fall that hurts.) */
function hop(villager, strength) {
  try {
    villager.applyImpulse({ x: 0, y: strength, z: 0 });
  } catch {}
  effect(villager, "slow_falling", 40, 0);
}

/** Make a villager run away from a spot for a moment (pushes, never damage). */
function runAway(villager, from, power) {
  const push = (scale) => {
    if (!villager.isValid) return;
    let dx = villager.location.x - from.x;
    let dz = villager.location.z - from.z;
    let l = Math.hypot(dx, dz);
    if (l < 0.05) {
      const a = Math.random() * Math.PI * 2;
      [dx, dz, l] = [Math.cos(a), Math.sin(a), 1];
    }
    try {
      villager.applyKnockback({ x: (dx / l) * power * scale, z: (dz / l) * power * scale }, 0.25);
    } catch {}
  };
  push(1);
  effect(villager, "speed", 60, 1);
  effect(villager, "slow_falling", 40, 0);
  system.runTimeout(() => push(0.6), 8);
}

// ---- who sees whom ----------------------------------------------------------------------------
/** Is the player in front of the villager (inside its SEE_ANGLE)? Sleeping villagers see nothing; invisible players are never seen. */
export function seesYou(villager, player) {
  try {
    if (villager.isSleeping) return false;
    if (player.getEffect("invisibility")) return false;
  } catch {}
  const look = villager.getViewDirection();
  const dx = player.location.x - villager.location.x;
  const dz = player.location.z - villager.location.z;
  const l = Math.hypot(dx, dz);
  const ll = Math.hypot(look.x, look.z);
  if (l < 0.2 || ll < 0.01) return false;
  const angle = (Math.acos(Math.max(-1, Math.min(1, (dx * look.x + dz * look.z) / (l * ll)))) * 180) / Math.PI;
  return angle < PR.SEE_ANGLE;
}

/** The villager the player is pointing at, within `reach` blocks (or nearly pointing at: a tiny ant has a hard time aiming). */
export function villagerInFront(player, reach) {
  try {
    for (const hit of player.getEntitiesFromViewDirection({ maxDistance: reach })) if (isVillager(hit.entity)) return hit.entity;
  } catch {}
  const eye = player.getHeadLocation();
  const look = player.getViewDirection();
  const ll = Math.hypot(look.x, look.z) || 1;
  let best, bestD = Infinity;
  for (const v of villagersNear(player.dimension, player.location, reach + 1)) {
    const dx = v.location.x - eye.x;
    const dz = v.location.z - eye.z;
    const d = Math.hypot(dx, dz);
    if (d > reach) continue;
    const cos = d < 0.5 ? 1 : (dx * look.x + dz * look.z) / (d * ll);
    if (cos >= 0.85 && d < bestD) [best, bestD] = [v, d];
  }
  return best;
}

// ---- snatching snacks ------------------------------------------------------------------------
const lastTry = new Map(); // player id -> tick of the last snatch (caught or not)
const robbed = new Map(); // villager id -> tick it lost its snack

const unknownSnacks = new Set(); // snacks this game doesn't have (a part of the add-on that is missing): skipped

/** A snack row picked by weight (onGround: only ones villagers leave lying). undefined = none at all. */
function pickSnack(onGround) {
  for (;;) {
    const rows = SNACKS.filter((s) => s.weight > 0 && (!onGround || s.drop) && !unknownSnacks.has(s.id));
    if (!rows.length) return undefined;
    let roll = Math.random() * rows.reduce((sum, s) => sum + s.weight, 0);
    const row = rows.find((s) => (roll -= s.weight) < 0) ?? rows[rows.length - 1];
    try {
      new ItemStack(row.id, 1);
      return row;
    } catch {
      unknownSnacks.add(row.id);
    }
  }
}

function giveItem(player, stack) {
  try {
    const left = player.getComponent("minecraft:inventory").container.addItem(stack);
    if (left) player.dimension.spawnItem(left, player.location);
  } catch {}
}

const CAUGHT = ["Hey! I can see you!", "Nice try, sneaky!", "Hands off my snack!", "I saw that!", "Not today, prankster!"];
const NO_SNACK = ["I already lost my snack!", "My pockets are empty!", "You took it already!"];

/**
 * Try to snatch a snack from a villager. how: "hand" (sneak + tap with an empty hand) or "snatcher".
 * Returns { ok, why?, snack?, paid? }. why: no_villager, baby, too_soon, caught, no_snack.
 */
export function trySteal(player, villager, how = "hand") {
  const no = (why, extra) => {
    record({ what: "steal", how, ok: false, why, villager: villager?.id ?? null });
    return { ok: false, why, ...extra };
  };
  if (!isVillager(villager) || !villager.isValid) return no("no_villager");
  if (isBaby(villager) && !PR.BABIES) {
    actionBar(player, "§7Aww, that's a baby villager. Let it keep its snack.");
    return no("baby");
  }
  const t = now();
  if (t - (lastTry.get(player.id) ?? -1e9) < PR.STEAL_WAIT * 20) return no("too_soon");
  lastTry.set(player.id, t);
  if (seesYou(villager, player)) {
    stats.caught++;
    say(villager, pick(CAUGHT));
    sound(villager, "mob.villager.no", { volume: 0.9 });
    burst(villager.dimension, center(villager), "minecraft:villager_angry", 2, 0.3, 0.5);
    actionBar(player, "§cCaught! §7Sneak up from BEHIND, where the villager can't see you.");
    return no("caught");
  }
  if (t - (robbed.get(villager.id) ?? -1e9) < PR.SNACK_WAIT * 20) {
    say(villager, pick(NO_SNACK));
    sound(villager, "mob.villager.idle", { pitch: 1.2 });
    actionBar(player, "§7This villager has no snack left. Try another one!");
    return no("no_snack");
  }
  const snack = pickSnack(false);
  if (!snack) return no("no_snack");
  robbed.set(villager.id, t);
  giveItem(player, new ItemStack(snack.id, 1));
  stats.steals++;
  say(villager, `Hey! My ${snack.name}!`);
  sound(villager, "mob.villager.haggle", { pitch: 1.3 });
  sound(player, "random.pop", { pitch: 1.6, volume: 0.6 });
  burst(villager.dimension, center(villager), "minecraft:villager_happy", 5, 0.4, 0.6);
  hop(villager, 0.3);
  const paid = earn(player, PR.STEAL_POINTS, `Snatched a ${snack.name}!`);
  record({ what: "steal", how, ok: true, snack: snack.id, paid, villager: villager.id });
  return { ok: true, snack: snack.id, paid };
}

// ---- pranks pay points -------------------------------------------------------------------------
const pranked = new Map(); // "<player id>|<villager id>" -> tick of the last paid prank

/** A prank landed on a villager: pay the player (unless it pranked that villager just now). Returns the points paid. */
function landed(player, villager, tool) {
  stats.pranks++;
  if (!player?.isValid) {
    record({ what: "prank", tool: tool.key, villager: villager.id, paid: 0, why: "owner_away" });
    return 0;
  }
  const key = `${player.id}|${villager.id}`;
  const t = now();
  let paid = 0;
  let why;
  if (t - (pranked.get(key) ?? -1e9) < PR.PRANK_AGAIN * 20) {
    stats.repeats++;
    why = "again";
  } else {
    pranked.set(key, t);
    paid = earn(player, tool.points, `${tool.name}!`);
    if (!paid) why = "minute_limit";
  }
  record({ what: "prank", tool: tool.key, villager: villager.id, paid, why });
  return paid;
}

// ---- cushions and spiders on the ground ---------------------------------------------------------
let traps = []; // { kind, x, y, z, dim, owner, left (seconds), hits: { villager id: tick } }

function saveTraps() {
  try {
    world.setDynamicProperty("ants:prank_traps", JSON.stringify(traps.map(({ hits, ...t }) => t)));
  } catch {}
}

function loadTraps() {
  try {
    const data = JSON.parse(world.getDynamicProperty("ants:prank_traps") ?? "[]");
    traps = Array.isArray(data) ? data.map((t) => ({ ...t, hits: {} })) : [];
  } catch {
    traps = [];
  }
}

function blockAt(trap) {
  try {
    return world.getDimension(trap.dim).getBlock(trap);
  } catch {
    return undefined;
  }
}

/** Take a trap away (its block too, if it is still there). */
function removeTrap(trap, puff = true) {
  traps = traps.filter((t) => t !== trap);
  const block = blockAt(trap);
  try {
    if (block?.typeId === TRAP_BLOCK[trap.kind]) {
      block.setType("minecraft:air");
      if (puff) burst(block.dimension, { x: trap.x + 0.5, y: trap.y + 0.1, z: trap.z + 0.5 }, "minecraft:basic_smoke_particle", 4, 0.3, 0.3);
    }
  } catch {}
  saveTraps();
}

const groundOk = (block) => {
  try {
    return !!block && !block.isAir && !block.isLiquid && !block.typeId.startsWith("ants:");
  } catch {
    return false;
  }
};
const roomOk = (block) => {
  try {
    return !!block && (block.isAir || block.typeId === "minecraft:short_grass" || block.typeId === "minecraft:tall_grass");
  } catch {
    return false;
  }
};

/** Where a trap would go: on top of the block that was tapped, or the one the player looks at, or the ground just in front. */
function trapSpot(player, tapped) {
  const tryOn = (ground) => {
    if (!groundOk(ground)) return undefined;
    const room = ground.above();
    return roomOk(room) ? room : undefined;
  };
  if (tapped) return tryOn(tapped);
  try {
    const hit = player.getBlockFromViewDirection({ maxDistance: 6 });
    const spot = hit && tryOn(hit.block);
    if (spot) return spot;
  } catch {}
  // the ground about 1.5 blocks in front of the player's feet
  const look = player.getViewDirection();
  const l = Math.hypot(look.x, look.z) || 1;
  const x = Math.floor(player.location.x + (look.x / l) * 1.5);
  const z = Math.floor(player.location.z + (look.z / l) * 1.5);
  for (let dy = 1; dy >= -3; dy--) {
    try {
      const spot = tryOn(player.dimension.getBlock({ x, y: Math.floor(player.location.y) + dy - 1, z }));
      if (spot) return spot;
    } catch {}
  }
  return undefined;
}

function placeTrap(player, tool, tapped) {
  const spot = trapSpot(player, tapped);
  if (!spot) {
    actionBar(player, "§7Point at the ground to put it down.");
    return { ok: false, why: "no_room" };
  }
  // too many out? the oldest one goes
  const mine = traps.filter((t) => t.owner === player.id && t.kind === tool.key);
  for (const old of mine.slice(0, Math.max(0, mine.length - tool.most + 1))) removeTrap(old);
  spot.setType(TRAP_BLOCK[tool.key]);
  const trap = { kind: tool.key, x: spot.location.x, y: spot.location.y, z: spot.location.z, dim: spot.dimension.id, owner: player.id, left: tool.seconds, hits: {} };
  traps.push(trap);
  saveTraps();
  sound(player, tool.key === "cushion" ? "mob.slime.squish" : "mob.spider.step", { volume: 0.7, pitch: 1.3 });
  actionBar(player, tool.key === "cushion" ? "§dWhoopee Cushion ready! §7Wait for a villager to step on it..." : "§dFake Spider ready! §7Wait for a villager to come close...");
  record({ what: "place", tool: tool.key, at: [trap.x, trap.y, trap.z] });
  return { ok: true, at: [trap.x, trap.y, trap.z] };
}

function toot(trap, villager, owner) {
  const tool = PRANK_TOOL_BY_KEY.cushion;
  const at = { x: trap.x + 0.5, y: trap.y + 0.1, z: trap.z + 0.5 };
  const dim = villager.dimension;
  try {
    dim.playSound("note.didgeridoo", at, { pitch: 0.5, volume: 1 });
    system.runTimeout(() => {
      try {
        dim.playSound("note.didgeridoo", at, { pitch: 0.6, volume: 0.8 });
      } catch {}
    }, 3);
  } catch {}
  burst(dim, at, "minecraft:basic_smoke_particle", 6, 0.4, 0.3);
  hop(villager, tool.jump);
  say(villager, pick(["Whoa! Pardon me!", "Who put that there?!", "Excuse me!", "That wasn't me!"]));
  if (owner) actionBar(owner, "§dTOOT! §7A villager sat on your Whoopee Cushion!");
  return landed(owner, villager, tool);
}

function eek(trap, villager, owner) {
  const tool = PRANK_TOOL_BY_KEY.spider;
  const at = { x: trap.x + 0.5, y: trap.y + 0.1, z: trap.z + 0.5 };
  sound(villager, "mob.villager.no", { pitch: 1.6 });
  try {
    villager.dimension.playSound("mob.spider.say", at, { pitch: 1.5, volume: 0.6 });
  } catch {}
  burst(villager.dimension, center(villager), "minecraft:stunned_emitter", 1, 0.1, 0.2);
  say(villager, pick(["EEK! A spider!", "Eeek! Get it away!", "Aaah! Spider!"]));
  runAway(villager, at, tool.run);
  if (owner) actionBar(owner, "§dEEK! §7Your Fake Spider scared a villager!");
  return landed(owner, villager, tool);
}

const ownerOf = (trap) => world.getAllPlayers().find((p) => p.id === trap.owner);

/** One look at every trap: villagers on a cushion toot, villagers near a spider run. */
function checkTraps() {
  const t = now();
  for (const trap of [...traps]) {
    const block = blockAt(trap);
    if (!block) continue; // too far from every player: the chunk is asleep
    if (block.typeId !== TRAP_BLOCK[trap.kind]) {
      removeTrap(trap, false); // someone broke it
      continue;
    }
    const tool = PRANK_TOOL_BY_KEY[trap.kind];
    const at = { x: trap.x + 0.5, y: trap.y, z: trap.z + 0.5 };
    const wait = (trap.kind === "cushion" ? PR.TOOT_WAIT : PR.EEK_WAIT) * 20;
    for (const v of villagersNear(block.dimension, at, tool.radius + 1.5)) {
      const flat = Math.hypot(v.location.x - at.x, v.location.z - at.z);
      if (flat > tool.radius || Math.abs(v.location.y - at.y) > 1.5) continue;
      if (t - (trap.hits[v.id] ?? -1e9) < wait) continue;
      trap.hits[v.id] = t;
      if (trap.kind === "cushion") toot(trap, v, ownerOf(trap));
      else eek(trap, v, ownerOf(trap));
    }
  }
}

// ---- stink clouds -------------------------------------------------------------------------------
let clouds = []; // { dim, x, y, z, owner, left (ticks) }

function puffClouds() {
  for (const cloud of [...clouds]) {
    cloud.left -= PR.STINK_EVERY;
    if (cloud.left <= 0) {
      clouds = clouds.filter((c) => c !== cloud);
      continue;
    }
    const tool = PRANK_TOOL_BY_KEY.stink;
    let dim;
    try {
      dim = world.getDimension(cloud.dim);
      burst(dim, cloud, "minecraft:sneeze", 10, tool.radius * 0.5, 1.6);
      burst(dim, cloud, "minecraft:villager_happy", 3, tool.radius * 0.5, 1.2);
    } catch {
      continue;
    }
    const owner = world.getAllPlayers().find((p) => p.id === cloud.owner);
    for (const v of villagersNear(dim, cloud, tool.radius)) {
      if (!cloud.hit.has(v.id)) {
        cloud.hit.add(v.id);
        say(v, pick(["Pee-yew! What's that smell?!", "Ewww! Stinky!", "Hold your nose!"]));
        sound(v, "mob.villager.no", { pitch: 0.8 });
        landed(owner, v, tool);
      }
      runAway(v, cloud, tool.run);
    }
  }
}

// ---- what each tool does when it is used ----------------------------------------------------------
// handler(player, tool, target, tapped) -> { ok, why?, ... }. target = the villager it was used on (if any),
// tapped = the block it was used on (if any). ok starts the tool's cooldown.
const USES = {
  snatcher(player, tool, target) {
    const villager = target ?? villagerInFront(player, tool.reach);
    if (!villager) {
      actionBar(player, "§7Point the snatcher at a villager (from behind!).");
      return { ok: false, why: "no_villager" };
    }
    const r = trySteal(player, villager, "snatcher");
    return { ...r, ok: r.ok || r.why === "caught" || r.why === "no_snack" };
  },
  cushion(player, tool, target, tapped) {
    return placeTrap(player, tool, tapped);
  },
  spider(player, tool, target, tapped) {
    return placeTrap(player, tool, tapped);
  },
  popper(player, tool) {
    const at = player.location;
    const dim = player.dimension;
    sound(player, "firework.blast", { volume: 1, pitch: 1.2 });
    sound(player, "firework.twinkle", { volume: 0.8, pitch: 1.4 });
    burst(dim, { x: at.x, y: at.y + 1, z: at.z }, "minecraft:totem_particle", 14, 1.2, 1.5);
    burst(dim, { x: at.x, y: at.y + 1, z: at.z }, "minecraft:note_particle", 6, 1.2, 1.2);
    burst(dim, { x: at.x, y: at.y + 1, z: at.z }, "minecraft:balloon_gas_particle", 6, 1.0, 1.0);
    let jumped = 0;
    for (const v of villagersNear(dim, at, tool.radius)) {
      hop(v, tool.jump);
      burst(dim, center(v), "minecraft:totem_particle", 4, 0.4, 0.6);
      if (jumped++ === 0) say(v, pick(["Whoa!", "What was THAT?!", "Yikes!", "My ears!"]));
      landed(player, v, tool);
    }
    actionBar(player, jumped ? `§dBANG! §7${jumped} villager${jumped > 1 ? "s" : ""} jumped!` : "§dBANG! §7Confetti everywhere! (No villagers close by.)");
    return { ok: true, jumped };
  },
  sneeze(player, tool, target) {
    const villager = target ?? villagerInFront(player, tool.reach);
    if (!villager) {
      actionBar(player, "§7Point the powder at a villager.");
      return { ok: false, why: "no_villager" };
    }
    const dim = villager.dimension;
    const head = { x: villager.location.x, y: villager.location.y + 1.5, z: villager.location.z };
    burst(dim, head, "minecraft:sneeze", 8, 0.3, 0.4);
    sound(villager, "mob.panda.presneeze", { pitch: 1.4 });
    system.runTimeout(() => {
      try {
        if (!villager.isValid) return;
        sound(villager, "mob.panda.sneeze", { pitch: 1.2, volume: 1 });
        burst(dim, head, "minecraft:sneeze", 12, 0.6, 0.6);
        hop(villager, tool.jump);
      } catch {}
    }, 12);
    // ACHOO: a snack falls out of its pocket, straight down at its feet
    const snack = pickSnack(true);
    let dropped = null;
    try {
      const item = dim.spawnItem(new ItemStack(snack.id, 1), { x: villager.location.x, y: villager.location.y + 0.8, z: villager.location.z });
      item.clearVelocity();
      item.addTag("ants_crumb");
      dropped = snack.id;
    } catch {}
    say(villager, `Ah... ah... ACHOO!${dropped ? ` Oh no, my ${snack.name}!` : ""}`);
    landed(player, villager, tool);
    return { ok: true, dropped };
  },
  stink(player, tool) {
    const look = player.getViewDirection();
    const l = Math.hypot(look.x, look.z) || 1;
    const at = { x: player.location.x + (look.x / l) * 3, y: player.location.y, z: player.location.z + (look.z / l) * 3 };
    clouds.push({ dim: player.dimension.id, ...at, owner: player.id, left: tool.seconds * 20, hit: new Set() });
    sound(player, "mob.slime.squish", { pitch: 0.6, volume: 1 });
    sound(player, "random.fizz", { pitch: 0.7, volume: 0.6 });
    burst(player.dimension, at, "minecraft:sneeze", 20, 1.5, 1.5);
    actionBar(player, "§2Pee-yew! §7A stink cloud!");
    record({ what: "stink", at: [Math.round(at.x * 10) / 10, Math.round(at.y * 10) / 10, Math.round(at.z * 10) / 10] });
    return { ok: true, at: [at.x, at.y, at.z] };
  },
};

// ---- owning tools -------------------------------------------------------------------------------
function ownedList(player) {
  const text = player.getDynamicProperty("ants:prank_tools");
  return typeof text === "string" && text ? text.split(",").filter((k) => PRANK_TOOL_BY_KEY[k]) : [];
}
export const ownsPrankTool = (player, key) => ownedList(player).includes(key);

function saveOwned(player, list) {
  const keys = PRANK_TOOLS.map((t) => t.key).filter((k) => list.includes(k));
  player.setDynamicProperty("ants:prank_tools", keys.length ? keys.join(",") : undefined);
}

const container = (player) => player.getComponent("minecraft:inventory")?.container;
const toolOfItem = (typeId) => PRANK_TOOLS.find((t) => t.id === typeId);

function carries(player, key) {
  const inv = container(player);
  for (let i = 0; inv && i < inv.size; i++) if (inv.getItem(i)?.typeId === PRANK_TOOL_BY_KEY[key].id) return true;
  return false;
}

function makeItem(tool) {
  const item = new ItemStack(tool.id, 1);
  item.keepOnDeath = true;
  item.setLore([`§r§d${PRANK_CURRENCY} tool`, `§r§7${tool.text}`]);
  return item;
}

function handOut(player, tool) {
  if (carries(player, tool.key)) return false;
  giveItem(player, makeItem(tool));
  return true;
}

function takeAway(player, key) {
  const inv = container(player);
  for (let i = 0; inv && i < inv.size; i++) if (inv.getItem(i)?.typeId === PRANK_TOOL_BY_KEY[key].id) inv.setItem(i, undefined);
}

/** Buy a prank tool with Prankster Points (free ones cost nothing). Returns { ok, why?, cost, points }. */
export function buyPrankTool(player, key) {
  const tool = PRANK_TOOL_BY_KEY[key];
  if (!tool) return { ok: false, why: "unknown_tool" };
  if (ownsPrankTool(player, key)) {
    const given = handOut(player, tool);
    return { ok: given, why: given ? "given_back" : "already_owned", cost: 0, points: getPrankPoints(player) };
  }
  const points = getPrankPoints(player);
  if (points < tool.price || !spendPrank(player, tool.price)) return { ok: false, why: "need_points", missing: tool.price - points, cost: tool.price, points };
  saveOwned(player, [...ownedList(player), key]);
  handOut(player, tool);
  return { ok: true, cost: tool.price, points: getPrankPoints(player) };
}

/** Give a tool for free (tests and grown-ups). */
export function givePrankTool(player, key) {
  const tool = PRANK_TOOL_BY_KEY[key];
  if (!tool) return false;
  if (!ownsPrankTool(player, key)) saveOwned(player, [...ownedList(player), key]);
  handOut(player, tool);
  return true;
}

function missingTools(player) {
  return ownedList(player).filter((k) => !carries(player, k));
}

// ---- using the tools ------------------------------------------------------------------------------
const lastUse = new Map(); // player id -> tick a tool was last used through a tap (so the same click doesn't count twice)

/** Use a prank tool. force = no cooldown check (commands). target / tapped as for USES. */
export function usePrankTool(player, key, { target, tapped, itemStack, force = false } = {}) {
  const tool = PRANK_TOOL_BY_KEY[key];
  if (!tool) return { ok: false, why: "unknown_tool" };
  if (!force) {
    try {
      if (player.getItemCooldown(tool.category) > 0) return { ok: false, why: "cooling_down" };
    } catch {}
  }
  let result;
  try {
    result = USES[key](player, tool, target, tapped) ?? { ok: false };
  } catch (e) {
    console.warn(`[ants] prank tool ${key} failed: ${e} ${e?.stack ?? ""}`);
    return { ok: false, why: "error" };
  }
  if (result.ok && !force) {
    try {
      (itemStack ?? makeItem(tool)).getComponent("minecraft:cooldown")?.startCooldown(player);
    } catch {}
  }
  return result;
}

const recentTap = (player) => now() - (lastUse.get(player.id) ?? -1e9) <= 3;

world.afterEvents.itemUse.subscribe((ev) => {
  const tool = toolOfItem(ev.itemStack?.typeId);
  if (!tool || recentTap(ev.source)) return;
  usePrankTool(ev.source, tool.key, { itemStack: ev.itemStack });
});

// A tap on a villager: with a prank tool it is that tool's target; with an empty hand while sneaking it is a snatch.
// Either way the trading screen is not opened. (Test players can't send this tap: they use the snatcher or the command.)
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const player = ev.player;
  const villager = ev.target;
  if (!isVillager(villager)) return;
  const tool = toolOfItem(ev.itemStack?.typeId);
  if (!tool && (ev.itemStack || (PR.SNEAK_TO_STEAL && !player.isSneaking))) return;
  ev.cancel = true;
  lastUse.set(player.id, now());
  const itemStack = ev.itemStack;
  system.run(() => {
    try {
      if (!player.isValid || !villager.isValid) return;
      if (tool) usePrankTool(player, tool.key, { target: tool.key === "snatcher" || tool.key === "sneeze" ? villager : undefined, itemStack });
      else trySteal(player, villager, "hand");
    } catch (e) {
      console.warn(`[ants] villager tap failed: ${e}`);
    }
  });
});

// A tap on the ground with a cushion or spider puts it right there.
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const tool = toolOfItem(ev.itemStack?.typeId);
  if (!tool || !TRAP_BLOCK[tool.key] || !ev.isFirstEvent) return;
  ev.cancel = true;
  if (recentTap(ev.player)) return;
  lastUse.set(ev.player.id, now());
  const { player, block, itemStack } = ev;
  system.run(() => {
    try {
      if (player.isValid) usePrankTool(player, tool.key, { tapped: block, itemStack });
    } catch (e) {
      console.warn(`[ants] prank tap failed: ${e}`);
    }
  });
});

// ---- timers -----------------------------------------------------------------------------------------
system.runInterval(() => {
  if (traps.length) checkTraps();
}, PR.TRAP_EVERY);

system.runInterval(() => {
  if (clouds.length) puffClouds();
}, PR.STINK_EVERY);

const told = new Set();
let seconds = 0;
system.runInterval(() => {
  seconds++;
  // traps wear out
  let changed = false;
  for (const trap of [...traps]) {
    if (!blockAt(trap)) continue; // (a trap far away from everybody waits)
    trap.left -= 1;
    if (trap.left <= 0) removeTrap(trap);
    else changed = true;
  }
  if (changed && seconds % 10 === 0) saveTraps();
  // forget old waiting times
  if (seconds % 30 === 0) {
    const t = now();
    for (const [k, tick] of pranked) if (t - tick > PR.PRANK_AGAIN * 20) pranked.delete(k);
    for (const [k, tick] of robbed) if (t - tick > PR.SNACK_WAIT * 20) robbed.delete(k);
    for (const [k, tick] of lastTry) if (t - tick > PR.STEAL_WAIT * 20) lastTry.delete(k);
  }
  // the tip, once per player, the first time a villager is close
  if (PR.HINT && seconds % 2 === 0) {
    for (const player of world.getAllPlayers()) {
      try {
        if (told.has(player.id)) continue;
        if (player.getDynamicProperty("ants:prank_told")) {
          told.add(player.id);
          continue;
        }
        if (player.getGameMode() === GameMode.Spectator) continue;
        const near = villagersNear(player.dimension, player.location, 6).length > 0;
        if (!near) continue;
        told.add(player.id);
        player.setDynamicProperty("ants:prank_told", true);
        tell(player, `§dPrankster tip:§r sneak up BEHIND a villager, crouch and tap it with an empty hand to snatch its snack! You earn §d${PRANK_CURRENCY}§r for snacks and pranks. Spend them in the §dPrankster Shop§r (in the Ant Guide).`);
      } catch {}
    }
  }
}, 20);

world.afterEvents.worldLoad.subscribe(() => loadTraps());

// ---- the screens ---------------------------------------------------------------------------------
const sleep = (ticks) => new Promise((done) => system.runTimeout(done, ticks));

async function show(player, form) {
  for (let tries = 0; tries < 10; tries++) {
    let res;
    try {
      res = await form.show(player);
    } catch {
      return undefined; // test players can't see forms
    }
    if (!res.canceled || res.cancelationReason !== "UserBusy") return res;
    await sleep(10);
  }
  return undefined;
}

/** The text on a tool's button in the Prankster Shop. */
export function prankButton(player, tool) {
  if (ownsPrankTool(player, tool.key)) return carries(player, tool.key) ? `${tool.name}\n§2You have it` : `${tool.name}\n§2Get it back: free`;
  if (tool.price === 0) return `${tool.name}\n§2Free!`;
  return getPrankPoints(player) >= tool.price ? `${tool.name}\n§2Buy: ${tool.price}` : `${tool.name}\n§8Costs ${tool.price}`;
}

/** The lines of the "How do I get Prankster Points?" page. */
export function prankHowLines() {
  const lines = [
    `§lSnatch a snack§r  §d+${PR.STEAL_POINTS}§r`,
    "Creep up BEHIND a villager. Crouch (sneak) and tap it with an empty hand, or use the Snack Snatcher. If it can see you, it catches you!",
    "",
    "§lPrank a villager§r with a prank tool:",
  ];
  for (const tool of PRANK_TOOLS) if (tool.points > 0) lines.push(`${tool.name}  §d+${tool.points}§r each villager`);
  lines.push(
    "",
    `§7The same villager can only lose its snack every ${Math.round(PR.SNACK_WAIT / 60)} minutes, and pays for a prank once every ${PR.PRANK_AGAIN} seconds. Prank lots of different villagers!`,
    "§7Pranks are only silly: nobody ever gets hurt.",
  );
  return lines;
}

function celebrate(player, tool, cost) {
  try {
    player.onScreenDisplay.setTitle(`§d${tool.name}!`, { subtitle: "It's yours!", fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
    player.playSound("random.levelup", { volume: 0.7, pitch: 1.4 });
  } catch {}
  tell(player, `§dYou got the ${tool.name}!§r ${tool.text} §7(${cost ? `-${cost} ${PRANK_CURRENCY}` : "free"})`);
}

async function prankShop(player) {
  const form = new ActionFormData()
    .title("Prankster Shop")
    .body(`You have §l${getPrankPoints(player)} ${PRANK_CURRENCY}§r.\nPrank villagers and snatch their snacks to earn more. Tap a tool to look at it.`);
  const actions = [];
  for (const tool of PRANK_TOOLS) {
    form.button(prankButton(player, tool), tool.icon);
    actions.push(() => toolScreen(player, tool.key));
  }
  form.button(`How do I get ${PRANK_CURRENCY}?`, "textures/ants/items/prank_point");
  actions.push(() => howScreen(player));
  form.button("Back");
  actions.push(() => openGuide(player));
  const res = await show(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  await actions[res.selection]?.();
}

async function toolScreen(player, key) {
  const tool = PRANK_TOOL_BY_KEY[key];
  const owned = ownsPrankTool(player, key);
  const points = getPrankPoints(player);
  const lines = [tool.about, ""];
  if (tool.points > 0) lines.push(`Each villager it pranks: §d+${tool.points} ${PRANK_CURRENCY}§r`, "");
  const form = new ActionFormData().title(tool.name);
  const actions = [];
  if (owned) {
    lines.push("§2You have this one!§r");
    if (!carries(player, key)) {
      form.button("Get it back (free)", tool.icon);
      actions.push(() => {
        handOut(player, tool);
        return prankShop(player);
      });
    }
  } else {
    lines.push(tool.price === 0 ? "It's §lfree§r!" : `Costs §l${tool.price}§r ${PRANK_CURRENCY}. You have §l${points}§r.`);
    if (points < tool.price) {
      lines.push(`§cYou need ${tool.price - points} more ${PRANK_CURRENCY}.§r`);
      form.button(`How do I get ${PRANK_CURRENCY}?`, "textures/ants/items/prank_point");
      actions.push(() => howScreen(player));
    } else {
      form.button(tool.price === 0 ? "Get it!" : "Buy it!", tool.icon);
      actions.push(() => {
        const r = buyPrankTool(player, key);
        if (r.ok) celebrate(player, tool, r.cost);
        return prankShop(player);
      });
    }
  }
  form.body(lines.join("\n")).button("Back");
  actions.push(() => prankShop(player));
  const res = await show(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  await actions[res.selection]?.();
}

async function howScreen(player) {
  const form = new ActionFormData()
    .title(`How do I get ${PRANK_CURRENCY}?`)
    .body(`You have §l${getPrankPoints(player)} ${PRANK_CURRENCY}§r.\n\n${prankHowLines().join("\n")}`)
    .button("Back");
  const res = await show(player, form);
  if (res && !res.canceled) await prankShop(player);
}

export function openPrankShop(player) {
  prankShop(player).catch((e) => console.warn(`[ants] prankster shop failed: ${e} ${e?.stack ?? ""}`));
}

addGuideButton({
  label: (player) => `Prankster Shop\n§8${getPrankPoints(player)} ${PRANK_CURRENCY}`,
  icon: "textures/ants/items/prank_shop",
  run: openPrankShop,
});

// ---- commands ----------------------------------------------------------------------------------------
// /scriptevent ants:prank                  how many Prankster Points you have and which tools
// /scriptevent ants:prank add 20           give yourself Prankster Points (points 50 sets them)
// /scriptevent ants:prank buy cushion      buy a tool with Prankster Points, like the shop's button
// /scriptevent ants:prank give spider      a tool for free ("give all" = every tool);  take spider / take all
// /scriptevent ants:prank back             get every tool you own back into your pockets
// /scriptevent ants:prank steal            snatch from the villager in front of you (like sneaking up and tapping it)
// /scriptevent ants:prank use popper       use a tool you carry right now (no waiting)
// /scriptevent ants:prank traps            list the cushions and spiders lying around;  clear  takes them all away
// /scriptevent ants:prank tune STEAL_WAIT 0   change a number in the PR block until the world is closed
// /scriptevent ants:prank reset            back to 0 Prankster Points and no tools; forgets every waiting time
// /scriptevent ants:prank shop             open the Prankster Shop
// Every command also prints one line for the tests: "@@= {...}".
const report = (player, result) => {
  const out = { ...result, points: getPrankPoints(player), earned: getPrankEarned(player), tools: ownedList(player) };
  console.log("@@= " + JSON.stringify(out));
  console.log("@@END");
  return out;
};

const SAY = {
  need_points: (r) => `§cYou need ${r.missing} more ${PRANK_CURRENCY}.`,
  already_owned: () => "§7You already have that tool.",
  unknown_tool: () => `§cNo prank tool with that name. They are: ${PRANK_TOOLS.map((t) => t.key).join(", ")}.`,
};

addCommand("prank", (player, words) => {
  const [what = "get", a, b] = words;
  let result = { ok: true };
  if (what === "get") {
    tell(player, `§d${player.name}:§r ${getPrankPoints(player)} ${PRANK_CURRENCY} (${getPrankEarned(player)} earned). Tools: ${ownedList(player).join(", ") || "none yet"}`);
  } else if (what === "add") {
    const n = Math.round(Number(a));
    result = Number.isFinite(n) ? { ok: true, total: addPrankPoints(player, n, "A present") } : { ok: false, why: "not_a_number" };
  } else if (what === "points") {
    const n = Math.round(Number(a));
    if (Number.isFinite(n) && n >= 0) setPrankPoints(player, n);
    else result = { ok: false, why: "not_a_number" };
  } else if (what === "buy") {
    result = buyPrankTool(player, a);
    if (result.ok && result.why !== "given_back") celebrate(player, PRANK_TOOL_BY_KEY[a], result.cost);
    else if (!result.ok) tell(player, SAY[result.why]?.(result) ?? "§7Nothing happened.");
  } else if (what === "give" || what === "take") {
    const keys = a === "all" ? PRANK_TOOLS.map((t) => t.key) : [a];
    if (!keys.every((k) => PRANK_TOOL_BY_KEY[k])) result = { ok: false, why: "unknown_tool" };
    else if (what === "give") keys.forEach((k) => givePrankTool(player, k));
    else {
      keys.forEach((k) => takeAway(player, k));
      saveOwned(player, ownedList(player).filter((k) => !keys.includes(k)));
    }
  } else if (what === "back") {
    const given = missingTools(player).filter((k) => handOut(player, PRANK_TOOL_BY_KEY[k]));
    result = { ok: true, given };
  } else if (what === "steal") {
    const villager = villagerInFront(player, PRANK_TOOL_BY_KEY.snatcher.reach);
    result = villager ? trySteal(player, villager, "hand") : { ok: false, why: "no_villager" };
  } else if (what === "use") {
    if (!PRANK_TOOL_BY_KEY[a]) result = { ok: false, why: "unknown_tool" };
    else if (!carries(player, a)) result = { ok: false, why: "not_carried" };
    else result = usePrankTool(player, a, { force: true });
  } else if (what === "traps") {
    result = { ok: true, traps: traps.map(({ hits, ...t }) => t), clouds: clouds.length };
  } else if (what === "clear") {
    const n = traps.length;
    for (const trap of [...traps]) removeTrap(trap, false);
    clouds = [];
    result = { ok: true, removed: n };
  } else if (what === "tune") {
    if (a in PR) PR[a] = b === "true" ? true : b === "false" ? false : Number(b);
    else result = { ok: false, why: "unknown_number" };
    result.PR = PR;
  } else if (what === "reset") {
    for (const tool of PRANK_TOOLS) takeAway(player, tool.key);
    for (const name of ["ants:prank_points", "ants:prank_earned", "ants:prank_tools", "ants:prank_told"]) player.setDynamicProperty(name, undefined);
    told.delete(player.id);
    minute.delete(player.id);
    lastTry.delete(player.id);
    robbed.clear();
    for (const k of [...pranked.keys()]) if (k.startsWith(`${player.id}|`)) pranked.delete(k);
    tell(player, `§7Your ${PRANK_CURRENCY} and prank tools are back to the start.`);
  } else if (what === "shop") {
    openPrankShop(player);
  } else {
    result = { ok: false, why: "unknown_command" };
    tell(player, `§cants:prank doesn't know "${what}".`);
  }
  report(player, result);
});

addDebug("pranks", (player) => ({
  points: getPrankPoints(player),
  earned: getPrankEarned(player),
  tools: ownedList(player),
  carried: PRANK_TOOLS.filter((t) => carries(player, t.key)).map((t) => t.key),
  missing: missingTools(player),
  told: player.getDynamicProperty("ants:prank_told") === true,
  minute: minute.get(player.id)?.paid ?? 0,
  traps: traps.map((t) => [t.kind, t.x, t.y, t.z, t.left, t.owner === player.id]),
  clouds: clouds.length,
  buttons: PRANK_TOOLS.map((t) => prankButton(player, t)),
  steals: stats.steals, caught: stats.caught, pranks: stats.pranks, repeats: stats.repeats,
  log: stats.log.slice(-10),
  unknownSnacks: [...unknownSnacks],
  PR,
}));
