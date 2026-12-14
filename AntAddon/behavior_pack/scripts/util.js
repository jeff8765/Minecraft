// Small helpers shared by the Ant Colony scripts.
import { system } from "@minecraft/server";
import { BY_ID } from "./species.js";

/** 0 = human, 1-10 = which ant the player (or ant mob) is. */
export function antType(entity) {
  try {
    return entity.getProperty("ants:type") ?? 0;
  } catch {
    return 0;
  }
}

/** The species row (see species.js) of a player or ant, or undefined for a human. */
export const speciesOf = (entity) => BY_ID[antType(entity)];

export const isAnt = (player) => antType(player) > 0;

export function tell(player, text) {
  try {
    player.sendMessage(text);
  } catch {}
}

const lastToast = new Map(); // player id -> tick of the last pop-up on the action bar

export function actionBar(player, text) {
  try {
    player.onScreenDisplay.setActionBar(text);
    lastToast.set(player.id, system.currentTick);
  } catch {}
}

/** A line that is shown all the time (the raid's progress). It waits while a pop-up ("+5 Ant Points") is up. */
export function statusBar(player, text) {
  try {
    if (system.currentTick - (lastToast.get(player.id) ?? -100) < 40) return;
    player.onScreenDisplay.setActionBar(text);
  } catch {}
}

export function sound(entity, id, options) {
  try {
    entity.dimension.playSound(id, entity.location, options);
  } catch {}
}

export function particle(dimension, id, location) {
  try {
    dimension.spawnParticle(id, location);
  } catch {}
}

/** Add an effect without the swirly particles. Never throws. */
export function effect(entity, id, ticks, amplifier = 0) {
  try {
    entity.addEffect(id, ticks, { amplifier, showParticles: false });
  } catch {}
}

export function clearEffect(entity, id) {
  try {
    entity.removeEffect(id);
  } catch {}
}

export const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
export const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
export const scale = (a, n) => ({ x: a.x * n, y: a.y * n, z: a.z * n });
export const len = (a) => Math.sqrt(a.x * a.x + a.y * a.y + a.z * a.z);
export const dist = (a, b) => len(sub(a, b));
export const floor = (a) => ({ x: Math.floor(a.x), y: Math.floor(a.y), z: Math.floor(a.z) });

/** Which way the player looks, flattened to the ground (length 1). Falls back to "north" when looking straight up/down. */
export function flatLook(player) {
  const d = player.getViewDirection();
  const l = Math.sqrt(d.x * d.x + d.z * d.z);
  if (l < 0.001) {
    const yaw = (player.getRotation().y * Math.PI) / 180;
    return { x: -Math.sin(yaw), y: 0, z: Math.cos(yaw) };
  }
  return { x: d.x / l, y: 0, z: d.z / l };
}

/** Is this something a power should never hit? Players, your queen, colony ants and ants of your own kind. */
export function isFriend(player, entity) {
  if (entity.id === player.id) return true;
  if (entity.typeId === "minecraft:player") return true;
  if (entity.typeId === "ants:queen") return true;
  if (entity.typeId === "ants:ant") {
    // raiders and the guards of a rival colony are never friends, whatever kind they are
    if (entity.hasTag("ants_raider") || entity.hasTag("ants_rival")) return false;
    return entity.hasTag("ants_colony") || antType(entity) === antType(player);
  }
  return false;
}

const NOT_ALIVE = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:painting", "minecraft:armor_stand"];

/** Living things near the player that are not friends. */
export function enemiesNear(player, range) {
  return player.dimension
    .getEntities({ location: player.location, maxDistance: range, excludeTypes: NOT_ALIVE })
    .filter((e) => !isFriend(player, e) && e.getComponent("minecraft:health"));
}

/** Enemies inside a cone in front of the player, nearest first. */
export function enemiesInFront(player, range, halfAngleDegrees) {
  const look = player.getViewDirection();
  const eye = player.getHeadLocation();
  const limit = Math.cos((halfAngleDegrees * Math.PI) / 180);
  const out = [];
  for (const e of enemiesNear(player, range + 2)) {
    // aim at the middle of the creature: big mobs tower over a tiny ant
    let to = sub(add(e.location, { x: 0, y: 0.4, z: 0 }), eye);
    let d = len(to);
    if (d > range + 1.5) continue;
    if (d < 0.6) {
      out.push([d, e]);
      continue;
    }
    // looking level at the feet of a tall mob should still count, so compare flat directions too
    const flatDot = (to.x * look.x + to.z * look.z) / (Math.sqrt(to.x * to.x + to.z * to.z) * Math.sqrt(look.x * look.x + look.z * look.z) || 1);
    const dot = (to.x * look.x + to.y * look.y + to.z * look.z) / d;
    if (Math.max(dot, flatDot * 0.98) >= limit) out.push([d, e]);
  }
  return out.sort((a, b) => a[0] - b[0]).map((p) => p[1]);
}

/** Run something a few ticks from now, ignoring errors from things that left the world meanwhile. */
export function later(ticks, fn) {
  system.runTimeout(() => {
    try {
      fn();
    } catch {}
  }, ticks);
}
