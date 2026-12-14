// The special power of each kind of ant. You use a power by holding its item and "using" it
// (right-click / long-press). Each power is one small function below: return true if the
// power really happened (that starts the cooldown), false if it didn't (try again right away).
import { world, system, BlockPermutation, EntityDamageCause } from "@minecraft/server";
import { BY_KEY } from "./species.js";
import {
  speciesOf, tell, actionBar, sound, particle, effect, add, scale, dist, floor, flatLook, isFriend, enemiesNear,
  enemiesInFront, later,
} from "./util.js";

// ---- things you can tune -------------------------------------------------------------
const GHOST_SECONDS = 8;
const LEAP_POWER = 3.0; // bulldog: how far the leap throws you
const ACID_RANGE = 6, ACID_DAMAGE = 4, ACID_POISON_SECONDS = 5;
const SWARM_SIZE = 5, SWARM_SECONDS = 30;
const BRIDGE_LENGTH = 8, WEB_SECONDS = 8, SILK_RANGE = 10;
const ROAR_RANGE = 7, ROAR_PUSH = 2.6;
const SNAP_DAMAGE = 5, SNAP_PUSH = 4.0, SNAP_JUMP = 1.5;
const STING_DAMAGE = 16, STING_RANGE = 4;
const CHEW_REACH = 5, CHEW_BLOCKS = 3;
const HONEY_RANGE = 6, HONEY_HEAL = 6;
// ---------------------------------------------------------------------------------------

const hooks = { honey: [], power: [] };
/** colony.js asks to hear about honey sharing (so a honeypot ant can feed the queen). */
export const onHoney = (fn) => hooks.honey.push(fn);
/** fn(player, key) runs every time a power really happened through its item (points.js pays the first-time prize). */
export const onPower = (fn) => hooks.power.push(fn);

function hurt(player, target, amount) {
  try {
    return target.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: player });
  } catch {
    return false;
  }
}

function push(target, dir, strength, up) {
  try {
    target.applyKnockback({ x: dir.x * strength, z: dir.z * strength }, up);
  } catch {}
}

function puff(player, id, count = 8, spread = 0.6, at = player.location) {
  for (let i = 0; i < count; i++) {
    particle(player.dimension, id, {
      x: at.x + (Math.random() - 0.5) * spread * 2, y: at.y + Math.random() * spread, z: at.z + (Math.random() - 0.5) * spread * 2 });
  }
}

const WOOD = /(log|wood|planks|stem|hyphae|leaves|bamboo|bookshelf|crafting_table|barrel|ladder|_fence|_door|trapdoor|mangrove_roots|_sign|chest|bee_nest|beehive|composter|lectern|loom|note_block|jukebox)/;
const WOOD_KINDS = /(oak|spruce|birch|jungle|acacia|mangrove|cherry|bamboo|crimson|warped|wooden)/;
const NOT_WOOD = /(ender_chest|iron_|copper_|stone|brick|nether_brick|shulker|trial|vault)/;

/** Can a carpenter ant chew this block? Wood, logs, planks, leaves and things built from them. */
export function isWood(block) {
  const id = block.typeId.replace("minecraft:", "");
  if (NOT_WOOD.test(id)) return false;
  if (WOOD.test(id)) return true;
  return WOOD_KINDS.test(id) && /(stairs|slab|button|pressure_plate|fence_gate)/.test(id);
}

// webs spun by weaver ants, so they can be cleared away again: {dimension id, x, y, z, until tick}
let webs = [];

const POWERS = {
  ghost(player) {
    effect(player, "invisibility", GHOST_SECONDS * 20, 0);
    effect(player, "speed", GHOST_SECONDS * 20, 2);
    puff(player, "minecraft:basic_smoke_particle", 12, 0.3);
    sound(player, "mob.vex.ambient", { pitch: 1.6, volume: 0.6 });
    actionBar(player, "§7You fade away like a ghost...");
    return true;
  },

  bulldog(player) {
    const dir = flatLook(player);
    push(player, dir, LEAP_POWER, 0.62);
    effect(player, "strength", 100, 1);
    sound(player, "mob.goat.long_jump", { pitch: 1.3 });
    puff(player, "minecraft:basic_crit_particle", 6, 0.3);
    return true;
  },

  green(player) {
    const dir = player.getViewDirection();
    const eye = player.getHeadLocation();
    for (let i = 1; i <= ACID_RANGE; i++) {
      const at = add(eye, scale(dir, i));
      puff(player, "minecraft:villager_happy", 3 + i, 0.15 * i, at);
    }
    sound(player, "mob.llama.spit", { pitch: 1.4 });
    for (const e of enemiesInFront(player, ACID_RANGE, 32)) {
      hurt(player, e, ACID_DAMAGE);
      effect(e, "poison", ACID_POISON_SECONDS * 20, 1);
    }
    return true;
  },

  army(player) {
    const kind = BY_KEY.army;
    const until = system.currentTick + SWARM_SECONDS * 20;
    for (let i = 0; i < SWARM_SIZE; i++) {
      const angle = (i / SWARM_SIZE) * Math.PI * 2;
      const at = { x: player.location.x + Math.cos(angle) * 0.8, y: player.location.y + 0.2, z: player.location.z + Math.sin(angle) * 0.8 };
      try {
        const ant = player.dimension.spawnEntity("ants:ant", at, { spawnEvent: `ants:colony_${kind.key}` });
        ant.triggerEvent("ants:follow");
        ant.addTag("ants_colony");
        ant.addTag("ants_swarm");
        ant.setDynamicProperty("ants:until", until);
        ant.nameTag = "Soldier";
        later(2, () => ant.getComponent("minecraft:tameable")?.tame(player));
      } catch {}
    }
    sound(player, "raid.horn", { pitch: 1.8, volume: 0.5 });
    actionBar(player, "§6The swarm is here!");
    return true;
  },

  weaver(player) {
    const dim = player.dimension;
    if (player.isSneaking) {
      // glue: wrap the monster you look at in sticky silk
      const target = enemiesInFront(player, SILK_RANGE, 20)[0];
      if (!target) {
        actionBar(player, "§7Look at a monster to glue it.");
        return false;
      }
      const at = floor(target.location);
      const spots = [at, { x: at.x, y: at.y + 1, z: at.z }];
      for (const p of spots) {
        try {
          const block = dim.getBlock(p);
          if (block?.isAir) {
            block.setType("minecraft:web");
            webs.push({ dim: dim.id, ...p, until: system.currentTick + WEB_SECONDS * 20 });
          }
        } catch {}
      }
      effect(target, "slowness", WEB_SECONDS * 20, 5);
      sound(player, "mob.spider.say", { pitch: 1.8, volume: 0.6 });
      actionBar(player, "§fStuck in silk!");
      return true;
    }
    // bridge: glue leaves together in a line, level or climbing if you look up
    const dir = flatLook(player);
    const rise = player.getViewDirection().y > 0.35 ? 1 : 0;
    const leaves = BlockPermutation.resolve("minecraft:oak_leaves", { persistent_bit: true });
    const start = floor({ x: player.location.x, y: player.location.y - 1, z: player.location.z });
    let placed = 0;
    let last = `${start.x},${start.y},${start.z}`;
    for (let i = 1; i <= BRIDGE_LENGTH * 2 && placed < BRIDGE_LENGTH; i++) {
      const step = i * 0.55;
      const p = floor({
        x: player.location.x + dir.x * step, y: player.location.y - 1 + (rise ? Math.floor(step) : 0), z: player.location.z + dir.z * step });
      const key = `${p.x},${p.y},${p.z}`;
      if (key === last) continue;
      last = key;
      let block;
      try {
        block = dim.getBlock(p);
      } catch {}
      if (!block) break;
      if (block.isAir) {
        block.setPermutation(leaves);
        placed++;
      } else if (placed > 0 && !block.typeId.includes("leaves")) {
        break; // reached the far side
      }
    }
    if (!placed) {
      actionBar(player, "§7No room for a bridge here. Stand at an edge and look where it should go.");
      return false;
    }
    sound(player, "dig.grass", { pitch: 1.2 });
    actionBar(player, "§aYou glued a leaf bridge together!");
    return true;
  },

  dinosaur(player) {
    sound(player, "mob.ravager.roar", { pitch: 1.5, volume: 0.8 });
    puff(player, "minecraft:large_explosion", 1, 0.1);
    for (const e of enemiesNear(player, ROAR_RANGE)) {
      const dx = e.location.x - player.location.x, dz = e.location.z - player.location.z;
      const l = Math.sqrt(dx * dx + dz * dz) || 1;
      push(e, { x: dx / l, z: dz / l }, ROAR_PUSH, 0.5);
      effect(e, "weakness", 160, 1);
      effect(e, "slowness", 100, 1);
    }
    return true;
  },

  trapjaw(player) {
    const dir = flatLook(player);
    if (player.getViewDirection().y < -0.7) {
      // snap the jaws against the ground: the ant is flung up and backwards
      push(player, { x: -dir.x, z: -dir.z }, 0.9, SNAP_JUMP);
      sound(player, "random.bow", { pitch: 0.6 });
      puff(player, "minecraft:basic_crit_particle", 6, 0.2);
      return true;
    }
    const target = enemiesInFront(player, 3.5, 40)[0];
    sound(player, "random.break", { pitch: 1.8, volume: 0.6 });
    if (!target) {
      actionBar(player, "§7Snap! Nothing close enough. (Look down and snap to launch yourself.)");
      return false;
    }
    hurt(player, target, SNAP_DAMAGE);
    push(target, dir, SNAP_PUSH, 0.75);
    puff(player, "minecraft:basic_crit_particle", 8, 0.3, target.location);
    return true;
  },

  bullet(player) {
    const target = enemiesInFront(player, STING_RANGE, 35)[0];
    if (!target) {
      actionBar(player, "§7Get close to an enemy and look at it to sting.");
      return false;
    }
    hurt(player, target, STING_DAMAGE);
    effect(target, "poison", 120, 1);
    effect(target, "slowness", 120, 2);
    effect(target, "weakness", 120, 0);
    sound(player, "mob.bee.sting", { pitch: 0.7, volume: 1.0 });
    puff(player, "minecraft:lava_particle", 6, 0.3, target.location);
    actionBar(player, "§cBULLET STING!");
    return true;
  },

  carpenter(player) {
    const dim = player.dimension;
    const hit = player.getBlockFromViewDirection({ maxDistance: CHEW_REACH, includePassableBlocks: false, includeLiquidBlocks: false });
    if (!hit || !isWood(hit.block)) {
      actionBar(player, "§7Look at wood, logs, planks or leaves to chew them.");
      return false;
    }
    const dir = player.getViewDirection();
    let p = { x: hit.block.x + 0.5, y: hit.block.y + 0.5, z: hit.block.z + 0.5 };
    let chewed = 0;
    for (let i = 0; i < CHEW_BLOCKS; i++) {
      let block;
      try {
        block = dim.getBlock(floor(p));
      } catch {}
      if (!block || !isWood(block)) break;
      dim.runCommand(`setblock ${block.x} ${block.y} ${block.z} air destroy`);
      chewed++;
      p = add(p, dir);
    }
    sound(player, "dig.wood", { pitch: 1.4 });
    return chewed > 0;
  },

  honeypot(player) {
    let fed = 0;
    for (const e of player.dimension.getEntities({ location: player.location, maxDistance: HONEY_RANGE })) {
      if (!isFriend(player, e)) continue;
      const health = e.getComponent("minecraft:health");
      if (!health) continue;
      if (e.typeId === "minecraft:player") {
        effect(e, "regeneration", 100, 2);
        effect(e, "saturation", 5, 2);
      } else {
        health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + HONEY_HEAL));
      }
      puff(player, "minecraft:heart_particle", 2, 0.3, add(e.location, { x: 0, y: 0.3, z: 0 }));
      fed++;
    }
    for (const fn of hooks.honey) fn(player);
    sound(player, "random.drink_honey", { pitch: 1.2 });
    actionBar(player, fed > 1 ? `§6You shared honey with ${fed - 1} friend${fed > 2 ? "s" : ""}!` : "§6Mmm, honey!");
    return true;
  },
};

/** Use a power as if the player used its item. Returns true if it happened. (Tests and cheats call this too.) */
export function usePower(player, key) {
  const fn = POWERS[key];
  return fn ? !!fn(player) : false;
}

world.afterEvents.itemUse.subscribe((ev) => {
  const id = ev.itemStack?.typeId ?? "";
  if (!id.startsWith("ants:power_")) return;
  const key = id.slice("ants:power_".length);
  const player = ev.source;
  const sp = speciesOf(player);
  if (!sp || sp.key !== key) {
    actionBar(player, `§7Only a ${BY_KEY[key]?.name ?? "different ant"} can use this.`);
    return;
  }
  let worked = false;
  try {
    worked = usePower(player, key);
  } catch (e) {
    console.warn(`[ants] power ${key} failed: ${e}`);
  }
  if (worked) ev.itemStack.getComponent("minecraft:cooldown")?.startCooldown(player);
  if (worked) for (const fn of hooks.power) fn(player, key);
});

// ---- gifts that happen when an ant bites something
world.afterEvents.entityHurt.subscribe((ev) => {
  const attacker = ev.damageSource.damagingEntity;
  if (!attacker || attacker.typeId !== "minecraft:player" || ev.damageSource.cause !== EntityDamageCause.entityAttack) return;
  const sp = speciesOf(attacker);
  const target = ev.hurtEntity;
  if (!sp || !target?.isValid) return;
  if (sp.key === "green") effect(target, "poison", 60, 0);
  else if (sp.key === "weaver") effect(target, "slowness", 50, 3);
  else if (sp.key === "trapjaw") push(target, flatLook(attacker), 1.6, 0.35);
});

// ---- clean-up: silk webs melt away, the army ant's swarm goes home
system.runInterval(() => {
  const now = system.currentTick;
  if (webs.length) {
    webs = webs.filter((w) => {
      if (w.until > now) return true;
      try {
        const block = world.getDimension(w.dim).getBlock(w);
        if (block?.typeId === "minecraft:web") block.setType("minecraft:air");
      } catch {}
      return false;
    });
  }
  for (const dimId of ["overworld", "nether", "the_end"]) {
    let swarm = [];
    try {
      swarm = world.getDimension(dimId).getEntities({ type: "ants:ant", tags: ["ants_swarm"] });
    } catch {}
    for (const ant of swarm) {
      const until = ant.getDynamicProperty("ants:until") ?? 0;
      if (until <= now) {
        particle(ant.dimension, "minecraft:basic_smoke_particle", ant.location);
        ant.remove();
      }
    }
  }
}, 20);
