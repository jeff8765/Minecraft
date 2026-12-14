// Being an ant: changing into one of the ten kinds, what every ant can do (climb walls,
// no fall damage, no armor) and the always-on gift of each kind.
import { world, system, ItemStack, EquipmentSlot } from "@minecraft/server";
import { SPECIES, BY_KEY } from "./species.js";
import { antType, speciesOf, tell, actionBar, sound, particle, effect, clearEffect, flatLook, later } from "./util.js";

// ---- things you can tune -------------------------------------------------------------
const CLIMB_SPEED = 2; // how fast ants run up walls (levitation level: 0 = slow, 3 = very fast)
const CLIMB_EVERY = 2; // check for walls every this many ticks (20 ticks = 1 second)
const ARMOR_SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];
// effects that belong to one kind of ant; cleared when you change kind
const GIFT_EFFECTS = ["night_vision", "haste", "jump_boost", "resistance", "saturation", "regeneration", "speed", "invisibility", "strength"];
// ---------------------------------------------------------------------------------------

const POWER_ITEMS = SPECIES.map((s) => `ants:power_${s.key}`);
const listeners = [];
/** Other files can ask to be told when a player changes kind: fn(player, speciesOrUndefined). */
export const onBecome = (fn) => listeners.push(fn);
const armorHooks = [];
/** Other files can make an ant's shell harder: fn(player) -> extra armor points (shop.js: the Tough Shell). */
export const onArmor = (fn) => armorHooks.push(fn);

function inventory(player) {
  return player.getComponent("minecraft:inventory")?.container;
}

export function hasItem(player, typeId) {
  const inv = inventory(player);
  if (!inv) return false;
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === typeId) return true;
  return false;
}

export function giveItem(player, typeId) {
  const inv = inventory(player);
  if (!inv) return;
  const left = inv.addItem(new ItemStack(typeId, 1));
  if (left) player.dimension.spawnItem(left, player.location);
}

function removeItems(player, typeIds) {
  const inv = inventory(player);
  if (!inv) return;
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it && typeIds.includes(it.typeId)) inv.setItem(i, undefined);
  }
}

/** Turn a player into an ant ("bullet", "weaver", ...) or back into a human ("human"). */
export function become(player, key) {
  const sp = BY_KEY[key];
  if (!sp && key !== "human") return false;
  player.triggerEvent(sp ? `ants:become_${sp.key}` : "ants:become_human");
  for (const id of GIFT_EFFECTS) clearEffect(player, id);
  clearEffect(player, "levitation");
  removeItems(player, POWER_ITEMS.filter((id) => !sp || id !== `ants:power_${sp.key}`));
  if (sp && !hasItem(player, `ants:power_${sp.key}`)) giveItem(player, `ants:power_${sp.key}`);
  // the new body arrives a moment later: fill its health and tell everyone who cares
  later(3, () => {
    const health = player.getComponent("minecraft:health");
    health?.setCurrentValue(health.effectiveMax);
    gifts(player);
    for (const fn of listeners) fn(player, sp);
  });
  sound(player, "random.levelup", { pitch: sp ? 1.6 : 0.8, volume: 0.6 });
  for (let i = 0; i < 6; i++) {
    particle(player.dimension, "minecraft:villager_happy", {
      x: player.location.x + Math.random() - 0.5, y: player.location.y + Math.random() * 0.8, z: player.location.z + Math.random() - 0.5 });
  }
  if (sp) {
    tell(player, `§6You are now a ${sp.name}!§r ${sp.passive}`);
    tell(player, `§ePower: ${sp.power}§r - ${sp.powerText} §7(hold the ${sp.power} item and use it)`);
    tell(player, "§7Walk into a wall to climb it. Falling never hurts an ant.");
  } else {
    tell(player, "§6You are a human again.");
  }
  return true;
}

// ---- the always-on gift of each kind (re-applied every second so it never runs out)
function gifts(player) {
  const sp = speciesOf(player);
  if (!sp) return;
  let armor = sp.armor;
  for (const fn of armorHooks) armor += Number(fn(player)) || 0;
  armor = Math.min(4, armor); // 4 is the hardest a shell can get
  if (armor > 0) effect(player, "resistance", 60, armor - 1);
  switch (sp.key) {
    case "bulldog":
      effect(player, "jump_boost", 60, 1);
      break;
    case "dinosaur":
      effect(player, "night_vision", 320, 0);
      break;
    case "carpenter":
      effect(player, "haste", 60, 1);
      break;
    case "honeypot":
      effect(player, "saturation", 60, 0);
      effect(player, "regeneration", 60, 0);
      break;
  }
}

// ---- ants can't wear armor: their shell is their armor
function dropArmor(player) {
  const eq = player.getComponent("minecraft:equippable");
  if (!eq) return;
  let took = false;
  for (const slot of ARMOR_SLOTS) {
    const it = eq.getEquipment(slot);
    if (!it) continue;
    eq.setEquipment(slot, undefined);
    const left = inventory(player)?.addItem(it);
    if (left) player.dimension.spawnItem(left, player.location);
    took = true;
  }
  if (took) actionBar(player, "§eAnts can't wear armor - your shell is your armor!");
}

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      // the Ant Guide is the way into every menu, so it comes back if it is ever lost
      if (player.hasTag("ants_has_guide") && !hasItem(player, "ants:guide")) giveItem(player, "ants:guide");
      const sp = speciesOf(player);
      if (!sp) continue;
      gifts(player);
      dropArmor(player);
      if (!hasItem(player, `ants:power_${sp.key}`)) giveItem(player, `ants:power_${sp.key}`);
    } catch {}
  }
}, 20);

// ---- wall climbing: push forward into a wall and you run straight up it
const climbing = new Set();

function wallAhead(player, look) {
  const dim = player.dimension;
  const sp = speciesOf(player);
  const reach = 0.3 * (sp?.scale ?? 1) + 0.28; // from the middle of the ant to just past its nose
  const loc = player.location;
  for (const up of [0.08, 0.3]) {
    // (very short rays find nothing, so look a block and a half ahead and measure how far the wall is)
    const hit = dim.getBlockFromRay({ x: loc.x, y: loc.y + up, z: loc.z }, look, {
      maxDistance: 1.5, includePassableBlocks: false, includeLiquidBlocks: false });
    if (!hit) continue;
    const b = hit.block;
    const dx = look.x > 0 ? b.x - loc.x : loc.x - (b.x + 1);
    const dz = look.z > 0 ? b.z - loc.z : loc.z - (b.z + 1);
    // distance along the look direction to the nearer face of that block
    const tx = Math.abs(look.x) > 0.001 ? dx / Math.abs(look.x) : -1;
    const tz = Math.abs(look.z) > 0.001 ? dz / Math.abs(look.z) : -1;
    if (Math.max(tx, tz) <= reach) return true;
  }
  return false;
}

function wantsForward(player) {
  if (player.hasTag("ants_test_forward")) return true; // test players can't hold a stick forward
  try {
    return player.inputInfo.getMovementVector().y > 0.3;
  } catch {
    return false;
  }
}

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      const was = climbing.has(player.id);
      let now = false;
      if (antType(player) > 0 && !player.isSwimming && !player.isFlying && !player.isGliding) {
        now = wantsForward(player) && wallAhead(player, flatLook(player));
      }
      if (now) {
        effect(player, "levitation", CLIMB_EVERY + 2, CLIMB_SPEED);
        if (!was) {
          climbing.add(player.id);
          player.setProperty("ants:climb", true);
        }
      } else if (was) {
        climbing.delete(player.id);
        clearEffect(player, "levitation");
        player.setProperty("ants:climb", false);
      }
    } catch {}
  }
}, CLIMB_EVERY);

// ---- keep the ant body through death and rejoining
world.afterEvents.playerSpawn.subscribe((ev) => {
  const player = ev.player;
  later(5, () => {
    const sp = speciesOf(player);
    if (sp) {
      player.triggerEvent(`ants:become_${sp.key}`);
      later(3, () => {
        const health = player.getComponent("minecraft:health");
        if (!ev.initialSpawn) health?.setCurrentValue(health.effectiveMax);
      });
    }
    if (!player.hasTag("ants_has_guide")) {
      player.addTag("ants_has_guide");
      giveItem(player, "ants:guide");
      tell(player, "§6Ant Colony:§r open the §eAnt Guide§r book to choose which ant to be!");
    }
  });
});

world.afterEvents.playerLeave.subscribe((ev) => climbing.delete(ev.playerId));
