// Beetles: big, shiny, armoured beetles with a horn. They lumber about near trees and logs.
//
// The HORN TOSS: whatever a beetle hits (you, one of your ants, anything) is flung up into the air and
// back, away from the beetle. Nobody is hurt by the landing (Slow Falling comes with it, until they are down).
// Where and when: every B.EVERY seconds, for every player, there is a chance (B.CHANCE where there are
// logs about, much less on open ground) that one beetle turns up on the ground B.MIN-B.MAX blocks away,
// next to a log if it can. Never more than B.CAP round a player, never next to your nest, none on Peaceful
// or with mob spawning switched off.
// The beetle itself (health, horn butt, speed, looks, what it drops) is made by tools/ants/beetles_gen.py.
// It counts as a monster: colony ants fight it, and an ant that beats one gets Ant Points.
// Sometimes a beaten beetle leaves its horn: hold the Beetle Horn and use it to toss whatever is in front of you.
import { world, system, BlockVolume, EntityDamageCause } from "@minecraft/server";
import { tell, sound, particle, effect, clearEffect, actionBar, later, enemiesInFront } from "./util.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { nestOf } from "./colony.js";

// ---- things you can tune ----------------------------------------------------------------
export const B = {
  EVERY: 20, // seconds between looks round each player
  CHANCE: 0.25, // chance a beetle turns up at each look, where there are logs (trees) near you...
  OPEN: 0.2, // ...and where there are none, the chance is multiplied by this (beetles like wood)
  CAP: 2, // never more beetles than this within CAP_RANGE blocks of a player
  CAP_RANGE: 48,
  MIN: 10, // blocks: a beetle never appears closer than this to a player...
  MAX: 20, // ...or further than this from the player it is for
  WOOD: 16, // blocks (sideways) round you that are searched for logs...
  HIGH: 8, // ...and this far up or down; the beetle's spot is at most this much higher or lower than you
  BY_LOG: 3, // blocks: "next to a log" means this close
  NEST: 20, // blocks: no beetle appears this close to your own nest
  TRIES: 12, // spots tried at each look
};
// the horn toss
export const T = {
  UP: 0.5, // how hard the victim is flung up...
  BACK: 0.9, // ...and back, away from the beetle (measured: about 2 blocks up and 5 away, for players and ants alike)
  FLOAT: 200, // the victim floats down with Slow Falling, so the landing never hurts. It ends when they land, or after this many ticks
  HORN: 1.0, // the Beetle Horn you can find tosses this many times as hard as a beetle does
  KING: 1.5, // the Beetle King (Beetle Bash raid, Bug Rumble) tosses this many times as hard
  HORN_REACH: 4, // blocks: how far the Beetle Horn reaches
};
const BEETLE = "ants:beetle";
const HORN = "ants:beetle_horn";
const HORN_COOLDOWN = "ants_beetle_horn";
const TOSS_MOVE = "animation.ants.beetle.toss";
const OVERWORLD = "minecraft:overworld";
const LOGS = [
  "oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak",
].flatMap((wood) => [`minecraft:${wood}_log`, `minecraft:stripped_${wood}_log`]);
// what a beetle may stand on
const GROUND = [
  "grass_block", "dirt", "coarse_dirt", "podzol", "moss_block", "mud", "dirt_with_roots", "gravel", "sand", "red_sand",
  "mycelium", "grass_path", "packed_mud", "stone", "snow", "pale_moss_block",
];
// things between the sky and the ground that still count as "the surface": the tree itself and small plants
const TREE = /leaves|_log$|_wood$|vine|mangrove_roots|bee_nest|azalea|cocoa/;
const PLANT = /grass$|fern|flower|dandelion|poppy|tulip|orchid|allium|bluet|daisy|cornflower|lily|rose|peony|lilac|bush|sapling|mushroom|snow_layer|leaf_litter|petals|carpet|sweet_berry|eyeblossom|firefly/;
// ---------------------------------------------------------------------------------------

let enabled = true;
const log = []; // the last few beetles: { x, y, z, wood, tick }
const tosses = []; // the last few horn tosses: { by, victim, tick }

const short = (block) => block.typeId.replace("minecraft:", "");

/** The ground at this column where a beetle can stand: under the open sky or under a tree, never in a cave, a house or water. */
function groundAt(dim, x, z) {
  try {
    let block = dim.getTopmostBlock({ x, z });
    for (let i = 0; i < 48 && block; i++) {
      const id = short(block);
      if (GROUND.includes(id)) {
        // room to stand: air or a small plant on top (not a tree trunk, not water, not a water plant)
        const over = block.above();
        if (!over || over.isLiquid || over.isWaterlogged || !(over.isAir || PLANT.test(short(over)))) return undefined;
        return { x: x + 0.5, y: block.y + 1, z: z + 0.5 };
      }
      if (block.isLiquid || !(block.isAir || TREE.test(id) || PLANT.test(id))) return undefined; // water, a roof, a road...
      block = block.below();
    }
  } catch {}
  return undefined;
}

/** Where the logs round a place are (at most 300 of them). */
function logsNear(dim, loc) {
  const x = Math.floor(loc.x), y = Math.floor(loc.y), z = Math.floor(loc.z);
  const lo = { x: x - B.WOOD, y: Math.max(dim.heightRange.min, y - B.HIGH), z: z - B.WOOD };
  const hi = { x: x + B.WOOD, y: Math.min(dim.heightRange.max - 1, y + B.HIGH), z: z + B.WOOD };
  const out = [];
  try {
    for (const p of dim.getBlocks(new BlockVolume(lo, hi), { includeTypes: LOGS }, true).getBlockLocationIterator()) {
      out.push(p);
      if (out.length >= 300) break;
    }
  } catch {}
  return out;
}

const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

function hint(player) {
  if (player.getDynamicProperty("ants:beetle_seen")) return;
  player.setDynamicProperty("ants:beetle_seen", true);
  tell(player, "§6A beetle is lumbering about near you!§r Beetles like trees and logs. They are slow but have a hard shell, and their horn tosses you up into the air. Beat one and you get Ant Points, and maybe its horn.");
}

/** The Beetle King? (its golden look is variant 1) */
export function isKing(beetle) {
  try {
    return beetle.getComponent("minecraft:variant")?.value === 1;
  } catch {
    return false;
  }
}

/** Put a beetle here. Returns it (or undefined). */
export function spawnBeetle(dim, at) {
  try {
    const beetle = dim.spawnEntity(BEETLE, at);
    beetle.setRotation({ x: 0, y: Math.random() * 360 - 180 });
    sound(beetle, "mob.silverfish.step", { pitch: 0.6 });
    return beetle;
  } catch {
    return undefined;
  }
}

/** Try once to bring a beetle near this player. force = skip the chance (for the "now" command). Returns 1 or 0; why[reason] counts misses. */
function tryPlayer(player, force = false, why = {}) {
  const miss = (reason) => {
    why[reason] = (why[reason] ?? 0) + 1;
    return 0;
  };
  const dim = player.dimension;
  if (dim.id !== OVERWORLD) return miss("not_overworld");
  if (String(world.getDifficulty()).toLowerCase() === "peaceful") return miss("peaceful");
  if (!force && world.gameRules.doMobSpawning === false) return miss("mob_spawning_off");
  const roll = Math.random();
  if (!force && roll >= B.CHANCE) return miss("chance");
  if (dim.getEntities({ type: BEETLE, location: player.location, maxDistance: B.CAP_RANGE }).length >= B.CAP) return miss("enough_already");
  const logs = logsNear(dim, player.location);
  if (!logs.length && !force && roll >= B.CHANCE * B.OPEN) return miss("no_logs");
  const nest = nestOf(player);
  const players = world.getAllPlayers().filter((p) => p.dimension.id === dim.id);
  let reason = "no_good_ground";
  for (let i = 0; i < B.TRIES; i++) {
    let x, z;
    if (logs.length) {
      const by = logs[Math.floor(Math.random() * logs.length)];
      x = by.x + Math.floor(Math.random() * (2 * B.BY_LOG + 1)) - B.BY_LOG;
      z = by.z + Math.floor(Math.random() * (2 * B.BY_LOG + 1)) - B.BY_LOG;
    } else {
      const angle = Math.random() * Math.PI * 2;
      const far = B.MIN + Math.random() * (B.MAX - B.MIN);
      x = Math.floor(player.location.x + Math.cos(angle) * far);
      z = Math.floor(player.location.z + Math.sin(angle) * far);
    }
    const at = groundAt(dim, x, z);
    if (!at) continue;
    if (Math.abs(at.y - player.location.y) > B.HIGH) continue;
    if (flat(at, player.location) > B.MAX || players.some((p) => flat(at, p.location) < B.MIN)) {
      reason = "too_near_or_far";
      continue;
    }
    if (nest && nest.dimension.id === dim.id && flat(at, nest.location) < B.NEST) {
      reason = "near_nest";
      continue;
    }
    if (!spawnBeetle(dim, at)) return miss("spawn_failed");
    log.push({ x: at.x, y: at.y, z: at.z, wood: logs.length > 0, tick: system.currentTick });
    if (log.length > 12) log.shift();
    hint(player);
    return 1;
  }
  return miss(reason);
}

let seconds = 0;
system.runInterval(() => {
  seconds++;
  if (!enabled || seconds % Math.max(1, Math.round(B.EVERY)) !== 0) return;
  const peaceful = String(world.getDifficulty()).toLowerCase() === "peaceful";
  for (const player of world.getAllPlayers()) {
    try {
      // on Peaceful the beetles round you go away, like the game's own monsters
      if (peaceful) for (const beetle of player.dimension.getEntities({ type: BEETLE, location: player.location, maxDistance: 64 })) beetle.remove();
      else tryPlayer(player);
    } catch (e) {
      console.warn(`[ants] beetles failed: ${e}`);
    }
  }
}, 20);

// ---- the horn toss ----------------------------------------------------------------------
/** Slow Falling until the victim is back on the ground (so a toss never ends in fall damage, not even off a cliff). */
function floatDown(victim) {
  const hadItAlready = !!victim.getEffect("slow_falling"); // (a potion or the Leaf Glider: leave theirs alone)
  effect(victim, "slow_falling", T.FLOAT, 0);
  if (hadItAlready) return;
  let ticks = 0;
  const run = system.runInterval(() => {
    ticks += 2;
    let down = ticks >= T.FLOAT;
    try {
      if (!victim.isValid || (ticks >= 6 && victim.isOnGround)) down = true;
    } catch {
      down = true;
    }
    if (!down) return;
    system.clearRun(run);
    clearEffect(victim, "slow_falling");
  }, 2);
}

/** Fling `victim` up and away from `from` (a beetle, or a player with a Beetle Horn). power 1 = a beetle's toss. */
export function toss(from, victim, power = 1) {
  try {
    if (!from?.isValid || !victim?.isValid) return false;
    let dx = victim.location.x - from.location.x, dz = victim.location.z - from.location.z;
    let l = Math.hypot(dx, dz);
    if (l < 0.05) {
      const look = from.getViewDirection();
      dx = look.x;
      dz = look.z;
      l = Math.hypot(dx, dz) || 1;
    }
    floatDown(victim);
    victim.applyKnockback({ x: (dx / l) * T.BACK * power, z: (dz / l) * T.BACK * power }, T.UP * power);
    sound(victim, "mob.irongolem.throw", { pitch: 1.3, volume: 0.7 });
    particle(victim.dimension, "minecraft:basic_crit_particle", { x: victim.location.x, y: victim.location.y + 0.3, z: victim.location.z });
    if (from.typeId === BEETLE) from.playAnimation(TOSS_MOVE);
    tosses.push({ by: from.typeId, victim: victim.typeId, tick: system.currentTick });
    if (tosses.length > 12) tosses.shift();
    return true;
  } catch {
    return false;
  }
}

world.afterEvents.entityHurt.subscribe((ev) => {
  const beetle = ev.damageSource?.damagingEntity;
  if (!beetle || beetle.typeId !== BEETLE || ev.damageSource.cause !== EntityDamageCause.entityAttack) return;
  const victim = ev.hurtEntity;
  if (victim?.typeId === "minecraft:player") hint(victim);
  // (the toss waits one tick: the game is still working out the hit, and its own little push would undo ours)
  later(1, () => toss(beetle, victim, isKing(beetle) ? T.KING : 1));
});

// ---- the Beetle Horn: use it to toss whatever is in front of you (it does not hurt) ------------
world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== HORN) return;
  const player = ev.source;
  // (a real player's game already refuses to use an item that is still cooling down; test players' doesn't)
  try {
    if (player.getItemCooldown(HORN_COOLDOWN) > 0) return;
  } catch {}
  const target = enemiesInFront(player, T.HORN_REACH, 40)[0];
  if (!target) {
    actionBar(player, "§7Point the Beetle Horn at something close by.");
    return;
  }
  if (!toss(player, target, T.HORN)) return;
  actionBar(player, "§6Horn toss!");
  try {
    ev.itemStack.getComponent("minecraft:cooldown")?.startCooldown(player);
  } catch {}
});

// /scriptevent ants:beetles on | off | now      (now = bring a beetle near you right away, by a log if there is one)
addCommand("beetles", (player, words) => {
  if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:beetles_off", !enabled);
    tell(player, `Beetles are ${enabled ? "on" : "off"}.`);
  } else if (words[0] === "now") {
    const why = {};
    const made = tryPlayer(player, true, why);
    console.warn(`@@BEETLES made=${made} misses=${JSON.stringify(why)}`); // (a note for tests, not an error)
    console.warn("@@END");
    if (!made) tell(player, `No beetle: ${Object.keys(why).join(", ").replace(/_/g, " ")}.`);
  } else {
    tell(player, "beetles: on | off | now");
  }
});

// /scriptevent ants:debug beetleset CHANCE 1      change one of the B or T numbers above until the world is closed
addDebugCommand("beetleset", (player, words) => {
  const table = words[0] in B ? B : words[0] in T ? T : undefined;
  if (table && Number.isFinite(Number(words[1]))) table[words[0]] = Number(words[1]);
});

addDebug("beetles", (player) => ({
  on: enabled,
  B,
  T,
  seen: player.getDynamicProperty("ants:beetle_seen") === true, // has this player had the hint yet
  near: player.dimension.getEntities({ type: BEETLE, location: player.location, maxDistance: B.CAP_RANGE }).length,
  logs: logsNear(player.dimension, player.location).length,
  log: log.slice(-6),
  tosses: tosses.slice(-6),
}));

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:beetles_off") !== true;
});
