// What the shop's tools do when you use or hold them.
//
// "Use" = hold the tool and right-click / long-press, just like a power item. Each tool has one
// small handler: handler(player, level, stats, itemStack) returns true if it really did something
// (that starts the tool's cooldown), false if not (try again right away).
// `stats` are that level's numbers from tools/ants/shop.py (radius, bonus, ...).
//
// The Food Basket, Leaf Glider, Home Trail and Stinger Tip live here. Other files add theirs with
// onToolUse: jobs.js has the Ant Mop and Honey Dropper, the raids code has the Alarm Scent.
// Digging Jaws need no script at all (the item itself digs fast).
import { world, system, EntityDamageCause } from "@minecraft/server";
import { TOOL_BY_KEY } from "./shop_table.js";
import { colonyApi, addPointsCommand } from "./points.js";
import { addDebug, addDebugCommand } from "./commands.js";
import { toolOf, carriedLevel, heldTool, statsFor } from "./shop.js";
import { actionBar, sound, particle, effect, flatLook, isFriend, later } from "./util.js";

// ---- things you can tune -------------------------------------------------------------
const FLOAT_EVERY = 5; // the Leaf Glider checks this often (ticks) whether you are falling
const NOT_ALIVE = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:painting", "minecraft:armor_stand"];
// ---------------------------------------------------------------------------------------

const handlers = {};
/** handler(player, level, stats, itemStack) -> true if it worked (starts the cooldown). */
export function onToolUse(key, handler) {
  handlers[key] = handler;
}

function run(player, key, level, itemStack) {
  const handler = handlers[key];
  if (!handler) return false; // nobody has taught this tool its trick (yet)
  try {
    return handler(player, level, statsFor(player, key, level), itemStack) || false;
  } catch (e) {
    console.warn(`[ants] tool ${key} failed: ${e} ${e?.stack ?? ""}`);
    return false;
  }
}

/** Use a tool the player is carrying, without clicking and without cooldown (tests and cheats). Returns true if it worked. */
export function useTool(player, key) {
  const level = carriedLevel(player, key);
  if (!level) return false;
  let itemStack;
  try {
    const inv = player.getComponent("minecraft:inventory")?.container;
    for (let i = 0; inv && i < inv.size && !itemStack; i++) {
      const it = inv.getItem(i);
      const tool = toolOf(it?.typeId);
      if (tool?.key === key && tool.level === level) itemStack = it;
    }
  } catch {}
  return !!run(player, key, level, itemStack);
}

world.afterEvents.itemUse.subscribe((ev) => {
  const tool = toolOf(ev.itemStack?.typeId);
  if (!tool) return;
  // (a real player's game already refuses to use a tool that is still cooling down; test players' doesn't)
  const category = TOOL_BY_KEY[tool.key].levels[tool.level - 1].category;
  try {
    if (category && ev.source.getItemCooldown(category) > 0) return;
  } catch {}
  const worked = run(ev.source, tool.key, tool.level, ev.itemStack);
  // (a handler may answer "no_cooldown": it worked, but the tool can be used again at once)
  if (worked && worked !== "no_cooldown") {
    try {
      ev.itemStack.getComponent("minecraft:cooldown")?.startCooldown(ev.source);
    } catch {}
  }
});

function puff(dimension, at, id = "minecraft:villager_happy", count = 8) {
  for (let i = 0; i < count; i++) {
    particle(dimension, id, { x: at.x + Math.random() - 0.5, y: at.y + Math.random() * 0.8, z: at.z + Math.random() - 0.5 });
  }
}

// ---- Food Basket: scoop every dropped thing near you to your feet ------------------------------
onToolUse("basket", (player, level, stats) => {
  const drops = player.dimension.getEntities({ type: "minecraft:item", location: player.location, maxDistance: stats.radius });
  let moved = 0;
  for (const drop of drops) {
    try {
      drop.teleport(player.location, { keepVelocity: false });
      moved++;
    } catch {}
  }
  if (!moved) {
    actionBar(player, "§7Nothing to scoop up near you.");
    return false;
  }
  sound(player, "random.pop", { pitch: 1.4, volume: 0.6 });
  actionBar(player, `§aScooped up ${moved} thing${moved > 1 ? "s" : ""}!`);
  return true;
});

// ---- Leaf Glider: float down while you hold it; level 2 and up puff you up into the air ---------
onToolUse("leaf", (player, level, stats) => {
  if (!(stats.up > 0)) {
    actionBar(player, "§7Just hold the leaf: you float down slowly.");
    return false;
  }
  const look = flatLook(player);
  player.applyKnockback({ x: look.x * stats.forward, z: look.z * stats.forward }, stats.up);
  sound(player, "mob.phantom.flap", { pitch: 1.4, volume: 0.6 });
  puff(player.dimension, player.location, "minecraft:basic_smoke_particle", 6);
  return true;
});

// (The game's own "is falling" flag switches off while you float, so this looks at your speed instead.
// Only on the way down: floating on the way up would make every jump and puff far too high.)
system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      if (player.isOnGround || heldTool(player)?.key !== "leaf") continue;
      if (player.isFlying || player.isGliding || player.isSwimming || player.isInWater || player.getProperty("ants:climb")) continue;
      if (player.getVelocity().y > 0) continue;
      effect(player, "slow_falling", FLOAT_EVERY * 3, 0);
    } catch {}
  }
}, FLOAT_EVERY);

// ---- Home Trail: zip home to your queen (and take the ants that follow you) ---------------------
function followsPlayer(ant, player) {
  try {
    if (ant.getComponent("minecraft:tameable")?.tamedToPlayer?.id !== player.id) return false;
    let job;
    try {
      job = ant.getProperty("ants:job");
    } catch {}
    // 0 = "Follow me". (Before ants had jobs, only the army ant's swarm followed you.)
    return job === undefined ? ant.hasTag("ants_swarm") : job === 0;
  } catch {
    return false;
  }
}

onToolUse("home", (player, level, stats) => {
  const nest = colonyApi().nestOf?.(player);
  if (!nest) {
    actionBar(player, "§eYou have no nest yet!");
    return false;
  }
  const from = { ...player.location };
  const fromDim = player.dimension;
  let friends = [];
  if (stats.bring > 0) {
    friends = fromDim
      .getEntities({ type: "ants:ant", tags: ["ants_colony"], location: from, maxDistance: stats.bring })
      .filter((ant) => followsPlayer(ant, player));
  }
  // one step to the side of the queen, who sits in the middle of the royal chamber
  const to = { x: nest.location.x + 1, y: nest.location.y, z: nest.location.z + 1 };
  puff(fromDim, from);
  sound(player, "mob.endermen.portal", { pitch: 1.6, volume: 0.5 });
  player.teleport(to, { dimension: nest.dimension, keepVelocity: false });
  // the ants come a moment later, when the nest is awake around the player
  later(4, () => {
    for (const ant of friends) {
      try {
        if (ant.isValid) ant.teleport({ x: to.x - 1 + Math.random(), y: to.y, z: to.z - 1 + Math.random() }, { dimension: nest.dimension, keepVelocity: false });
      } catch {}
    }
    puff(nest.dimension, to);
    sound(player, "mob.endermen.portal", { pitch: 1.8, volume: 0.5 });
  });
  actionBar(player, friends.length ? `§aHome! ${friends.length} ant${friends.length > 1 ? "s" : ""} came with you.` : "§aHome sweet home!");
  // while raiders attack your nest you may zip home as often as you like (the raids code tells us)
  return colonyApi().raidActive?.(player) ? "no_cooldown" : true;
});

// ---- Stinger Tip: your bite does more (the item's own damage) and the better ones do extra ------
world.afterEvents.entityHurt.subscribe((ev) => {
  const attacker = ev.damageSource.damagingEntity;
  if (!attacker || attacker.typeId !== "minecraft:player" || ev.damageSource.cause !== EntityDamageCause.entityAttack) return;
  const held = heldTool(attacker);
  if (held?.key !== "stinger") return;
  const target = ev.hurtEntity;
  if (!target?.isValid) return;
  const stats = held.stats;
  if (stats.weak > 0) effect(target, "weakness", Math.round(stats.weak * 20), 0);
  // (the zap waits one tick: the game ignores new damage dealt while it is still working out the bite)
  if (stats.zap > 0) later(1, () => zap(attacker, target, stats));
});

function zap(attacker, target, stats) {
  if (!attacker.isValid || !target.isValid) return;
  let zapped = 0;
  for (const other of target.dimension.getEntities({ location: target.location, maxDistance: stats.zap, excludeTypes: NOT_ALIVE })) {
    try {
      if (other.id === target.id || isFriend(attacker, other) || !other.getComponent("minecraft:health")) continue;
      // (a different kind of damage than a bite, so a zap never starts another zap)
      if (!other.applyDamage(stats.zap_damage, { cause: EntityDamageCause.magic, damagingEntity: attacker })) continue;
      particle(other.dimension, "minecraft:critical_hit_emitter", { x: other.location.x, y: other.location.y + 0.5, z: other.location.z });
      zapped++;
    } catch {}
  }
  if (zapped) sound(target, "random.orb", { pitch: 0.6, volume: 0.5 });
}

// ---- /scriptevent ants:points use <tool>  (no click, no cooldown) ----------------------------------
addPointsCommand("use", (player, words) => {
  if (!carriedLevel(player, words[0])) return { ok: false, reason: "not_carried", say: "§7You are not carrying that tool." };
  const worked = useTool(player, words[0]);
  return { ok: worked, reason: worked ? undefined : "nothing_happened" };
});

// ---- for tests: /scriptevent ants:debug faketool mop   gives a tool a pretend trick that always works
// and remembers what it was called with (shown as "tools" in the debug dump).
const calls = [];
addDebugCommand("faketool", (player, words) => {
  onToolUse(words[0], (user, level, stats, itemStack) => {
    calls.push({ key: words[0], level, stats, item: itemStack?.typeId ?? null, by: user.name });
    return true;
  });
});
addDebug("tools", (player) => ({ handlers: Object.keys(handlers), held: heldTool(player)?.stats ?? null, calls: calls.slice(-5) }));
