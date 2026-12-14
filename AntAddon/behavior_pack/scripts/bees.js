// Bees: big, fuzzy, yellow-and-black bees that buzz about flowers by day.
//
// A bee leaves you alone. It turns ANGRY (red eyes, a loud buzz) if you hit it, or if you crowd it: stand
// within B.NEAR blocks of it for B.PATIENCE seconds (it warns you halfway; creeping - sneaking - does not
// bother it). An angry bee calls the bees near it and dives at you to STING: a little damage and Poison
// for B.POISON seconds. A sting wears it out: it flies off to rest for a few seconds and is calm again
// after that (it does not die of it, as the game's own bees do). And it has had enough: for B.ENOUGH
// seconds after a sting it does not come when another bee calls, and crowding does not bother it. Only
// hitting THAT bee makes it angry again. So each bee stings you once, unless you go on hitting it.
// Where and when: by day, every B.EVERY seconds, for every player, there is a chance (B.CHANCE) that one
// bee turns up over a flower (or at a bee nest) within B.REACH blocks. Never more than B.CAP round a player,
// never right next to you or your nest, none on Peaceful or with mob spawning switched off. At night the
// calm bees go home.
// The bee itself (health, sting, speed, looks, the honeycomb it sometimes drops) is made by
// tools/ants/flyers_gen.py. A calm bee is not a monster, so your colony's ants leave it alone; an angry
// (or resting) one is: they fight it, and beating it pays Ant Points.
import { world, system, BlockVolume, EntityDamageCause } from "@minecraft/server";
import { tell, sound, particle, effect, actionBar } from "./util.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { nestOf } from "./colony.js";
import { addMonster } from "./points.js";
import { BEE, MOOD, FLOWERS, HIVES, STING_MOVE } from "./flyers_table.js";

// ---- things you can tune ----------------------------------------------------------------
export const B = {
  EVERY: 20, // seconds between looks round each player
  CHANCE: 0.3, // chance a bee turns up at each look, where there are flowers (or a bee nest) near you
  CAP: 3, // never more bees than this within CAP_RANGE blocks of a player
  CAP_RANGE: 48,
  MIN: 6, // blocks: a bee never appears closer than this to a player
  REACH: 16, // blocks (sideways) round you that are searched for flowers...
  HIGH: 8, // ...and this far up or down
  NEST: 16, // blocks: no bee appears this close to your own nest
  TRIES: 12, // flowers tried at each look
  NIGHT: 0, // 1 = bees are about at night too
  // getting cross
  NEAR: 2.5, // blocks (sideways; a bee overhead counts too): closer than this to a calm bee is crowding it...
  PATIENCE: 6, // ...and after this many seconds of it the bee is angry
  WARN: 3, // seconds of crowding before its warning buzz ("back away!")
  COOL: 1, // seconds of crossness a bee forgets every second you keep away
  SNEAK_OK: 1, // 1 = creeping (sneaking) never bothers a bee
  // the sting
  POISON: 3, // seconds of Poison after a sting (it never takes your last heart; 0 = none)
  ENOUGH: 30, // seconds after its sting that a bee does not answer another bee's call (hit it and it is angry all the same)
  BUZZ: 3, // seconds between a bee's buzzes (0 = silent)
};
const OVERWORLD = "minecraft:overworld";
const TARGETS = [...FLOWERS, ...HIVES];
// ---------------------------------------------------------------------------------------

addMonster(BEE); // (beating a bee pays Ant Points like a monster, also in the moment before it has turned angry)

let enabled = true;
const log = []; // the last few bees: { x, y, z, at (the flower), tick }
const stings = []; // the last few stings: { victim, poison, tick }
const cross = new Map(); // bee id -> { s: seconds of crowding so far, warned, tick }
const hitAt = new Map(); // bee id -> the tick it was last hit
const stungAt = new Map(); // bee id -> the tick of its last sting
const hadEnough = (bee) => system.currentTick - (stungAt.get(bee.id) ?? -1e9) < B.ENOUGH * 20;

const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const isDay = () => world.getTimeOfDay() < 12500 || world.getTimeOfDay() >= 23500;
const isPeaceful = () => String(world.getDifficulty()).toLowerCase() === "peaceful";

/** 0 = calm, 1 = angry, 2 = resting after a sting (see MOOD). */
export function moodOf(bee) {
  try {
    return bee.getComponent("minecraft:variant")?.value ?? 0;
  } catch {
    return 0;
  }
}

/** Where the flowers and bee nests round a place are (at most 200 of them). */
function flowersNear(dim, loc) {
  const x = Math.floor(loc.x), y = Math.floor(loc.y), z = Math.floor(loc.z);
  const lo = { x: x - B.REACH, y: Math.max(dim.heightRange.min, y - B.HIGH), z: z - B.REACH };
  const hi = { x: x + B.REACH, y: Math.min(dim.heightRange.max - 1, y + B.HIGH), z: z + B.REACH };
  const out = [];
  try {
    for (const p of dim.getBlocks(new BlockVolume(lo, hi), { includeTypes: TARGETS }, true).getBlockLocationIterator()) {
      out.push(p);
      if (out.length >= 200) break;
    }
  } catch {}
  return out;
}

/** The air next to a flower (or a bee nest) where a bee can turn up: above it, or beside it. */
function airBy(dim, p) {
  for (const [dx, dy, dz] of [[0, 1, 0], [0, 2, 0], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]]) {
    try {
      const block = dim.getBlock({ x: p.x + dx, y: p.y + dy, z: p.z + dz });
      if (block?.isAir) return { x: block.x + 0.5, y: block.y + 0.2, z: block.z + 0.5 };
    } catch {}
  }
  return undefined;
}

function hint(player, key, text) {
  if (player.getDynamicProperty(key)) return;
  player.setDynamicProperty(key, true);
  tell(player, text);
}
const seenHint = (player) =>
  hint(player, "ants:bee_seen", "§6A bee is buzzing about the flowers near you.§r Bees leave you alone - unless you hit one or crowd it for too long. Then it stings! Creep (sneak) past and it does not mind.");

/** Put a bee here. Returns it (or undefined). */
export function spawnBee(dim, at) {
  try {
    const bee = dim.spawnEntity(BEE, at);
    bee.setRotation({ x: 0, y: Math.random() * 360 - 180 });
    sound(bee, "mob.bee.pollinate", { volume: 0.6, pitch: 0.8 });
    return bee;
  } catch {
    return undefined;
  }
}

/** Try once to bring a bee near this player. force = skip the chance and the time of day (for the "now" command). Returns 1 or 0; why[reason] counts misses. */
function tryPlayer(player, force = false, why = {}) {
  const miss = (reason) => {
    why[reason] = (why[reason] ?? 0) + 1;
    return 0;
  };
  const dim = player.dimension;
  if (dim.id !== OVERWORLD) return miss("not_overworld");
  if (isPeaceful()) return miss("peaceful");
  if (!force && world.gameRules.doMobSpawning === false) return miss("mob_spawning_off");
  if (!force && !B.NIGHT && !isDay()) return miss("night");
  if (!force && Math.random() >= B.CHANCE) return miss("chance");
  if (dim.getEntities({ type: BEE, location: player.location, maxDistance: B.CAP_RANGE }).length >= B.CAP) return miss("enough_already");
  const flowers = flowersNear(dim, player.location);
  if (!flowers.length) return miss("no_flowers");
  const nest = nestOf(player);
  const players = world.getAllPlayers().filter((p) => p.dimension.id === dim.id);
  let reason = "no_room";
  for (let i = 0; i < B.TRIES; i++) {
    const flower = flowers[Math.floor(Math.random() * flowers.length)];
    const at = airBy(dim, flower);
    if (!at) continue;
    if (players.some((p) => flat(at, p.location) < B.MIN)) {
      reason = "too_near";
      continue;
    }
    if (nest && nest.dimension.id === dim.id && flat(at, nest.location) < B.NEST) {
      reason = "near_nest";
      continue;
    }
    if (!spawnBee(dim, at)) return miss("spawn_failed");
    log.push({ x: at.x, y: at.y, z: at.z, at: [flower.x, flower.y, flower.z], tick: system.currentTick });
    if (log.length > 12) log.shift();
    seenHint(player);
    return 1;
  }
  return miss(reason);
}

let seconds = 0;
system.runInterval(() => {
  seconds++;
  if (!enabled || seconds % Math.max(1, Math.round(B.EVERY)) !== 0) return;
  const peaceful = isPeaceful();
  const night = !B.NIGHT && !isDay();
  for (const player of world.getAllPlayers()) {
    try {
      // on Peaceful the bees round you go away, like the game's own monsters; at night the calm ones go home
      if (peaceful || night) {
        for (const bee of player.dimension.getEntities({ type: BEE, location: player.location, maxDistance: 64 })) {
          if (peaceful || moodOf(bee) === MOOD.calm) bee.remove();
        }
      }
      if (!peaceful) tryPlayer(player);
    } catch (e) {
      console.warn(`[ants] bees failed: ${e}`);
    }
  }
}, 20);

// ---- getting cross: crowd a calm bee for too long and it turns angry ----------------------------
function minds(player) {
  try {
    const mode = String(player.getGameMode()).toLowerCase();
    if (mode === "creative" || mode === "spectator") return false;
    if (B.SNEAK_OK && player.isSneaking) return false;
    return true;
  } catch {
    return false;
  }
}

const STEP = 10; // ticks between looks at who is crowding whom
let buzzTick = 0;
system.runInterval(() => {
  const now = system.currentTick;
  const dt = STEP / 20;
  buzzTick += STEP;
  const buzz = B.BUZZ > 0 && buzzTick >= B.BUZZ * 20;
  if (buzz) buzzTick = 0;
  const seen = new Set();
  for (const player of world.getAllPlayers()) {
    try {
      if (buzz) {
        for (const bee of player.dimension.getEntities({ type: BEE, location: player.location, maxDistance: 16 })) {
          if (seen.has(bee.id)) continue;
          seen.add(bee.id);
          const angry = moodOf(bee) === MOOD.angry;
          sound(bee, angry ? "mob.bee.loop.aggressive" : "mob.bee.loop", { volume: angry ? 0.7 : 0.4, pitch: 0.8 });
        }
      }
      if (!minds(player) || isPeaceful()) continue;
      for (const bee of player.dimension.getEntities({ type: BEE, location: player.location, maxDistance: B.NEAR + 4 })) {
        if (flat(bee.location, player.location) >= B.NEAR || Math.abs(bee.location.y - player.location.y) > 4) continue;
        if (moodOf(bee) !== MOOD.calm) continue;
        seenHint(player);
        if (hadEnough(bee)) continue;
        let c = cross.get(bee.id);
        if (!c) cross.set(bee.id, (c = { s: 0, warned: false, tick: now }));
        if (c.tick === now && c.s > 0) continue; // (two players crowding the same bee count once)
        c.s += dt;
        c.tick = now;
        if (c.s >= B.PATIENCE) {
          cross.delete(bee.id);
          bee.triggerEvent("ants:angry");
          sound(bee, "mob.bee.loop.aggressive", { volume: 0.9, pitch: 0.9 });
          actionBar(player, "§cThe bee is ANGRY! Run - or fight!");
        } else if (c.s >= B.WARN && !c.warned) {
          c.warned = true;
          sound(bee, "mob.bee.loop.aggressive", { volume: 0.6, pitch: 1.2 });
          actionBar(player, "§eBzzz! The bee is getting cross. Back away (or creep)!");
        }
      }
    } catch {}
  }
  if (hitAt.size + stungAt.size > 200) {
    hitAt.clear(); // (bees long gone)
    stungAt.clear();
  }
  // a bee nobody is crowding any more forgets about it, bit by bit
  for (const [id, c] of cross) {
    if (c.tick === now) continue;
    c.s -= B.COOL * dt;
    if (c.s <= 0) cross.delete(id);
    else if (c.s < B.WARN) c.warned = false;
  }
}, STEP);

// ---- angry or not? ----------------------------------------------------------------------------
// The game tells us when a bee has somebody to go for (the event ants:provoked): it was hit, or an angry bee
// near it called for help. A bee that was hit is angry. A bee that was only called comes too - unless it has
// stung a moment ago and has had enough.
// (The game also tells us when a bee has stung: ants:stung. That is noted here and not where the sting hurts,
// because a sting that lands in the same half second as another bee's does not hurt - and that bee has had
// enough all the same.)
world.afterEvents.dataDrivenEntityTrigger.subscribe(
  (ev) => {
    try {
      const bee = ev.entity;
      if (ev.eventId === "ants:stung") {
        stungAt.set(bee.id, system.currentTick);
        return;
      }
      if (moodOf(bee) === MOOD.resting) return;
      const hit = system.currentTick - (hitAt.get(bee.id) ?? -1e9) <= 40;
      bee.triggerEvent(hit || !hadEnough(bee) ? "ants:angry" : "ants:shrug");
    } catch {}
  },
  { entityTypes: [BEE], eventTypes: ["ants:provoked", "ants:stung"] },
);

// ---- the sting --------------------------------------------------------------------------------
world.afterEvents.entityHurt.subscribe((ev) => {
  const by = ev.damageSource?.damagingEntity;
  const victim = ev.hurtEntity;
  if (victim?.typeId === BEE) {
    hitAt.set(victim.id, system.currentTick);
    sound(victim, "mob.bee.hurt", { volume: 0.7, pitch: 0.8 });
    if (by?.typeId === "minecraft:player") hint(by, "ants:bee_angry", "§cYou made a bee angry!§r It calls the bees near it, and each one stings once. A sting hurts and poisons you for a moment; after it the bee has to rest. Beat an angry bee and you get Ant Points, and maybe honeycomb for your colony.");
    return;
  }
  if (by?.typeId !== BEE || ev.damageSource.cause !== EntityDamageCause.entityAttack) return;
  let poison = 0;
  if (victim?.typeId === "minecraft:player" && B.POISON > 0) {
    poison = Math.round(B.POISON * 20);
    effect(victim, "poison", poison, 0);
    actionBar(victim, "§cOuch! A bee sting!");
  }
  sound(victim, "mob.bee.sting", { volume: 0.9 });
  particle(victim.dimension, "minecraft:basic_crit_particle", { x: victim.location.x, y: victim.location.y + 0.3, z: victim.location.z });
  try {
    by.playAnimation(STING_MOVE);
  } catch {}
  stings.push({ victim: victim.typeId, poison, tick: system.currentTick });
  if (stings.length > 12) stings.shift();
});

world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity?.typeId !== BEE) return;
  try {
    sound(ev.deadEntity, "mob.bee.death", { volume: 0.7, pitch: 0.8 });
  } catch {}
});

// /scriptevent ants:bees on | off | now      (now = bring a bee to a flower near you right away, day or night)
addCommand("bees", (player, words) => {
  if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:bees_off", !enabled);
    tell(player, `Bees are ${enabled ? "on" : "off"}.`);
  } else if (words[0] === "now") {
    const why = {};
    const made = tryPlayer(player, true, why);
    console.warn(`@@BEES made=${made} misses=${JSON.stringify(why)}`); // (a note for tests, not an error)
    console.warn("@@END");
    if (!made) tell(player, `No bee: ${Object.keys(why).join(", ").replace(/_/g, " ")}.`);
  } else {
    tell(player, "bees: on | off | now");
  }
});

// /scriptevent ants:debug beeset CHANCE 1      change one of the B numbers above until the world is closed
addDebugCommand("beeset", (player, words) => {
  if (words[0] in B && Number.isFinite(Number(words[1]))) B[words[0]] = Number(words[1]);
});

addDebug("bees", (player) => ({
  on: enabled,
  B,
  day: isDay(),
  seen: player.getDynamicProperty("ants:bee_seen") === true, // has this player had the hints yet
  told: player.getDynamicProperty("ants:bee_angry") === true,
  near: player.dimension.getEntities({ type: BEE, location: player.location, maxDistance: B.CAP_RANGE }).length,
  flowers: flowersNear(player.dimension, player.location).length,
  cross: [...cross].map(([id, c]) => [id, Math.round(c.s * 10) / 10, c.warned]),
  log: log.slice(-6),
  stings: stings.slice(-6),
}));

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:bees_off") !== true;
});
