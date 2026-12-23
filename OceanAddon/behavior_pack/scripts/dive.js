// Diving: the Harpoon, the Diving Gear, and the sea creatures that swim in the sea.
//
// Harpoon: use it (right-click / tap) and a harpoon bolt flies straight and fast where you look - under water too.
//   EVERY creature in the catch table lives in the sea as a mob you can see (ocean:<key>; cod, salmon, tropical
//   fish, pufferfish and squid are the game's own mobs). If the bolt hits one,
//   that creature is your catch: it counts like a rod catch (Catch Book, bonuses, scoreboard). Sea monsters
//   (drowned, guardians) get a little poke; nobody else is ever hurt (sea friends just get "you can't catch a friend!"). The bolt disappears after it lands.
// Diving Gear (worn): Diving Helmet = breathe + see under water while your head is in the water; Flippers = move
//   fast in the water (Depth Strider III + Speed); Wetsuit = bumps hurt less in the water. Settings: tools/ocean/dive_gen.py (GEAR, HARPOON).
// The Harpoon upgrade's levels 2 and 3 (Quick Harpoon, Master Harpoon; dive_gen.py HARPOON "better"): ready again
//   sooner, a faster bolt, and a bolt that passes a little farther from a creature still catches it.
// Bosses (scripts/boss.js) are hit, not caught: a bolt takes some of their health.
// Sea creatures (ocean:<key>, made by dive_gen.py) swim by themselves and can't be hurt; hit one with anything
// but the harpoon and it swims away. One that ends up out of the water splashes back to the sea (it disappears).
import { world, system, ItemStack, EquipmentSlot, EnchantmentTypes } from "@minecraft/server";
import { BY_KEY } from "./catch_table.js";
import { SWIMMERS, SWIMMER_BY_ID, VANILLA_CATCH, HARPOON, GEAR } from "./dive_table.js";
import { landCatch } from "./catch.js";
import { charmKeeps } from "./luck.js";
import { upgradeLevel } from "./state.js";
import { tell, actionBar, sound, particle, blockAt, isWater, giveItem, countItem, coolDown } from "./util.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

export const D = {
  SPEED: HARPOON.speed, // blocks per tick
  LIFE: HARPOON.life * 20, // ticks before a bolt that hit nothing is taken away
  POKE: HARPOON.poke,
  STRANDED: 3, // checks (2 s apart) out of the water before a sea creature splashes back to the sea
  REACH: 1.0, // a bolt passing this close (blocks) to a creature's middle catches it: small fish are hard to hit
};

export const HARPOON_NAMES = ["Harpoon", "Harpoon", "Quick Harpoon", "Master Harpoon"]; // by level of the Harpoon upgrade
/** The harpoon the shack has bought: { cooldown (seconds), speed (blocks a tick), reach (times D.REACH) }.
 * (A harpoon from a cheat, with no upgrade bought, is a first harpoon.) */
export const harpoonNow = () => HARPOON.better[Math.max(0, Math.min(upgradeLevel("harpoon"), HARPOON.better.length) - 1)];

// ------------------------------------------------------------------------------- what the harpoon catches
/** The catch-table key of a creature the harpoon catches, or undefined. */
export function harpoonKey(entity) {
  return SWIMMER_BY_ID[entity.typeId]?.key ?? VANILLA_CATCH[entity.typeId];
}

// Other files' own harpoon targets (the bosses, scripts/boss.js):
const hitHooks = [];
/** onHarpoonHit((player, target) => "what happened" | undefined) - asked first for everything a bolt hits. */
export const onHarpoonHit = (fn) => hitHooks.push(fn);
const pathHooks = [];
/** onHarpoonPath((dim, from, to) => entity | undefined) - something a bolt flying from..to brushes past. */
export const onHarpoonPath = (fn) => pathHooks.push(fn);

const bolts = new Map(); // bolt id -> { bolt, player, t0 }
let last = null; // what the last bolt did (for tests): { tick, what, target, key }
const stats = { thrown: 0, cooldown: 0, failed: 0 }; // (for tests)
const note = (what, target, key) => (last = { tick: system.currentTick, what, target: target ?? null, key: key ?? null });

// ------------------------------------------------------------------------------- throwing the harpoon
/** Launch a harpoon bolt from a player where they look. Returns the bolt's id, or null (cooldown / failed). */
export function throwHarpoon(player, item) {
  if (player.getItemCooldown("ocean_harpoon") > 0) {
    stats.cooldown++;
    return null;
  }
  const mine = harpoonNow();
  coolDown(player, item, "ocean_harpoon", mine.cooldown);
  const speed = (D.SPEED * mine.speed) / HARPOON.speed; // (D.SPEED: the first harpoon's, a test may change it)
  const head = player.getHeadLocation();
  const dir = player.getViewDirection();
  const start = { x: head.x + dir.x * 0.9, y: head.y + dir.y * 0.9, z: head.z + dir.z * 0.9 };
  let bolt;
  try {
    bolt = player.dimension.spawnEntity(HARPOON.bolt, start);
    const proj = bolt.getComponent("minecraft:projectile");
    proj.owner = player;
    proj.shoot({ x: dir.x * speed, y: dir.y * speed, z: dir.z * speed }, { uncertainty: 0 });
  } catch (e) {
    console.warn(`[ocean] harpoon: ${e}`);
    stats.failed++;
    try {
      bolt?.remove();
    } catch {}
    return null;
  }
  stats.thrown++;
  bolts.set(bolt.id, { bolt, player, t0: system.currentTick, prev: start, dim: player.dimension, reach: D.REACH * mine.reach, speed });
  sound(player, "item.trident.throw", undefined, { volume: 0.8, pitch: 1.2 });
  return bolt.id;
}

world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== HARPOON.item) return;
  try {
    throwHarpoon(ev.source, ev.itemStack);
  } catch (e) {
    console.warn(`[ocean] harpoon: ${e}`);
  }
});

function dropBolt(id) {
  const b = bolts.get(id);
  bolts.delete(id);
  try {
    if (b?.bolt.isValid) b.bolt.remove();
  } catch {}
}

/** A bolt hit an entity: catch it, poke it, or leave it be. */
export function harpoonHit(player, target) {
  if (!target?.isValid) return note("nothing");
  for (const fn of hitHooks) {
    const what = fn(player, target);
    if (what) return note(what, target.typeId);
  }
  const key = harpoonKey(target);
  if (key && BY_KEY[key]) {
    if (target.nameTag) {
      // somebody's named pet fish: let it swim
      if (SWIMMER_BY_ID[target.typeId]) target.triggerEvent("ocean:scared");
      actionBar(player, `§7${target.nameTag} is somebody's friend - let it swim!`);
      return note("pet", target.typeId, key);
    }
    const at = target.location;
    const dim = target.dimension;
    target.remove();
    particle(dim, "minecraft:water_splash_particle_manual", at);
    particle(dim, "minecraft:villager_happy", { x: at.x, y: at.y + 0.5, z: at.z });
    sound(dim, "random.splash", at, { volume: 0.8 });
    landCatch(player, BY_KEY[key], "harpoon");
    return note("catch", target.typeId, key);
  }
  if (target.matches({ families: ["ocean_friend"] })) {
    // seals, sea lions, dugongs and seagulls are friends: feed them instead (scripts/friends.js)
    actionBar(player, "§eYou can't catch a friend!§r Try feeding it instead.");
    return note("friend", target.typeId);
  }
  if (target.matches({ families: ["monster"] })) {
    const hit = target;
    system.run(() => {
      try {
        if (hit.isValid) hit.applyDamage(D.POKE, { cause: "entityAttack", damagingEntity: player }); // ("projectile" needs a real arrow)
      } catch {}
    });
    return note("poke", target.typeId);
  }
  return note("nothing", target.typeId); // players, workers, dolphins, turtles, pets... are never hurt
}

world.afterEvents.projectileHitEntity.subscribe((ev) => {
  let id;
  try {
    id = ev.projectile.id;
  } catch {
    return;
  }
  const b = bolts.get(id);
  if (!b) return;
  try {
    const target = ev.getEntityHit()?.entity;
    if (b.player?.isValid) harpoonHit(b.player, target);
  } catch (e) {
    console.warn(`[ocean] harpoon hit: ${e}`);
  }
  dropBolt(id);
});

world.afterEvents.projectileHitBlock.subscribe((ev) => {
  let id;
  try {
    id = ev.projectile.id;
  } catch {
    return;
  }
  const b = bolts.get(id);
  if (!b) return;
  note("block", ev.getBlockHit()?.block?.typeId);
  try {
    particle(ev.dimension, "minecraft:water_splash_particle_manual", ev.location);
  } catch {}
  dropBolt(id);
});

/** A creature the harpoon catches near a bolt's path from a to b (the game's own hit test only counts a
 * bolt that goes right through a creature's box, which is very small for an anchovy). */
function nearCatch(dim, a, b, reach = D.REACH) {
  const len = Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z);
  const steps = Math.max(1, Math.ceil(len / 0.7));
  for (let i = 1; i <= steps; i++) {
    const t = i / steps;
    const p = { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, z: a.z + (b.z - a.z) * t };
    for (const e of dim.getEntities({ location: { x: p.x, y: p.y - 0.3, z: p.z }, maxDistance: reach + 0.6 })) {
      if (!harpoonKey(e)) continue;
      // distance to the creature's middle (its location is the bottom of its box)
      const l = e.location;
      const lift = (SWIMMER_BY_ID[e.typeId]?.box?.[1] ?? 0.4) / 2;
      if (Math.hypot(l.x - p.x, l.y + lift - p.y, l.z - p.z) <= reach) return e;
    }
  }
  return undefined;
}

// every tick: a bolt that brushes past a creature catches it; bolts that flew off and never landed go away
system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, b] of bolts) {
    if (!b.bolt.isValid) {
      // (the game removes a bolt that hits something before the hit event arrives: keep it a moment for that)
      b.gone ??= now;
      if (now - b.gone > 5) bolts.delete(id);
      continue;
    }
    if (now - b.t0 > D.LIFE) {
      note("timeout");
      dropBolt(id);
      continue;
    }
    let at;
    try {
      at = b.bolt.location;
      let target = nearCatch(b.dim, b.prev, at, b.reach);
      for (const fn of pathHooks) target ??= fn(b.dim, b.prev, at);
      b.prev = at;
      if (target && b.player?.isValid) {
        harpoonHit(b.player, target);
        dropBolt(id);
      }
    } catch {}
  }
}, 1);

// ------------------------------------------------------------------------------- diving gear
const SLOTS = { Head: EquipmentSlot.Head, Chest: EquipmentSlot.Chest, Feet: EquipmentSlot.Feet };

/** Which diving gear a player wears: { helmet: true, ... } */
export function wornGear(player) {
  const out = {};
  try {
    const eq = player.getComponent("minecraft:equippable");
    for (const [key, g] of Object.entries(GEAR)) out[key] = eq.getEquipment(SLOTS[g.slot])?.typeId === g.item;
  } catch {}
  return out;
}

/** Is the player's head under water? */
function headUnder(player) {
  const b = blockAt(player.dimension, player.getHeadLocation());
  return !!b && (isWater(b) || b.isWaterlogged);
}

const gaveNightVision = new Set(); // players whose night vision came from the helmet

/** Give the gear's effects for one second. Returns which pieces are working (for tests). */
export function gearTick(player) {
  const worn = wornGear(player);
  const inWater = player.isInWater;
  const head = worn.helmet && headUnder(player);
  const working = {};
  for (const [key, g] of Object.entries(GEAR)) {
    if (!worn[key]) continue;
    const on = g.when === "head" ? head : inWater;
    working[key] = on;
    if (!on) continue;
    for (const [effect, amplifier, ticks] of g.effects) {
      try {
        player.addEffect(effect, ticks, { amplifier, showParticles: false });
      } catch {}
    }
    if (key === "helmet") gaveNightVision.add(player.id);
  }
  // out of the water: the helmet's night vision goes (a night vision potion's longer one stays)
  if (!head && gaveNightVision.has(player.id)) {
    gaveNightVision.delete(player.id);
    try {
      const nv = player.getEffect("night_vision");
      const mine = GEAR.helmet.effects.find((e) => e[0] === "night_vision")?.[2] ?? 0;
      if (nv && nv.duration <= mine) player.removeEffect("night_vision");
    } catch {}
  }
  return working;
}

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      gearTick(player);
    } catch {}
  }
}, 20);

/** A piece of diving gear, with its enchantments (helmet: Aqua Affinity, flippers: Depth Strider III). */
export function makeGear(key) {
  const stack = new ItemStack(GEAR[key].item, 1);
  for (const [type, level] of GEAR[key].enchant ?? []) {
    try {
      stack.getComponent("minecraft:enchantable").addEnchantment({ type: EnchantmentTypes.get(type), level });
    } catch (e) {
      console.warn(`[ocean] ${key} enchant ${type}: ${e}`);
    }
  }
  return stack;
}

/** The Tool Stand: the gear pieces a player doesn't have yet (in the bag or worn). Returns what was given. */
export function giveMissingGear(player) {
  const worn = wornGear(player);
  const given = [];
  for (const [key, g] of Object.entries(GEAR)) {
    if (worn[key] || countItem(player, g.item)) continue;
    giveItem(player, makeGear(key));
    given.push(g.name);
  }
  return given;
}

/** Put on every piece of diving gear (cheat / tests). */
export function wearGear(player, on = true) {
  const eq = player.getComponent("minecraft:equippable");
  for (const [key, g] of Object.entries(GEAR)) eq.setEquipment(SLOTS[g.slot], on ? makeGear(key) : undefined);
  return wornGear(player);
}

// ------------------------------------------------------------------------------- the sea creatures
// One that gets out of the water (washed up, or spawned on land by a cheat) splashes back to the sea.
const stranded = new Map(); // id -> checks out of the water
system.runInterval(() => {
  let all;
  try {
    all = world.getDimension("overworld").getEntities({ families: ["ocean_swimmer"] });
  } catch {
    return;
  }
  const seen = new Set();
  for (const e of all) {
    seen.add(e.id);
    let dry = false;
    try {
      dry = !e.isInWater;
    } catch {}
    if (!dry) {
      stranded.delete(e.id);
      continue;
    }
    const n = (stranded.get(e.id) ?? 0) + 1;
    stranded.set(e.id, n);
    if (n >= D.STRANDED) {
      stranded.delete(e.id);
      try {
        particle(e.dimension, "minecraft:water_splash_particle_manual", e.location);
        e.remove();
      } catch {}
    }
  }
  for (const id of stranded.keys()) if (!seen.has(id)) stranded.delete(id);
}, 40);

// Crawlers (crabs, shells, starfish...) live on the sea floor, and the sea is deep: one the game puts high in the
// water would take minutes to sink (about 0.4 blocks a second), so a wild one is put on the floor below at once.
// If that floor is so far down that nobody is near (the game takes creatures away 48 blocks from the players), it
// is taken away instead - its place goes to another creature. (Dive down: the crabs are where the floor is.)
const DOWN = { x: 0, y: -1, z: 0 };
const CRAWLER_NEAR = 44;
world.afterEvents.entitySpawn.subscribe((ev) => {
  const e = ev.entity;
  let sw;
  try {
    sw = e?.isValid ? SWIMMER_BY_ID[e.typeId] : undefined;
  } catch {}
  if (!sw?.crawler) return;
  system.run(() => {
    try {
      if (!e.isValid || !e.getProperty("ocean:wild") || !e.isInWater) return; // (only the ones the game put there)
      const at = e.location;
      const floor = e.dimension.getBlockFromRay(at, DOWN, { includeLiquidBlocks: false, includePassableBlocks: false, maxDistance: 130 })?.block;
      if (!floor || at.y - (floor.y + 1) < 1.5) return;
      const to = { x: at.x, y: floor.y + 1.05, z: at.z };
      const near = e.dimension.getPlayers({ location: to, maxDistance: CRAWLER_NEAR }).length > 0;
      if (near) e.teleport(to);
      else e.remove();
    } catch {}
  });
});

// The Lucky Charm: a rare creature the sea would have taken away again at once (dive_gen.py KEEP) may stay after all.
// The spawn rule's event marks the ones only luck can keep (ocean:maybe); a charm at its top level keeps them all,
// no charm keeps none.
const lucky = { kept: 0, gone: 0 };
/** Decide about a creature marked ocean:maybe. -> "kept" / "gone" / undefined (not one of those) */
export function luckyStay(e, roll = Math.random()) {
  if (!e?.isValid || !e.getProperty("ocean:maybe")) return undefined;
  if (roll < charmKeeps()) {
    e.setProperty("ocean:maybe", false);
    lucky.kept++;
    return "kept";
  }
  e.remove();
  lucky.gone++;
  return "gone";
}
world.afterEvents.entitySpawn.subscribe((ev) => {
  const e = ev.entity;
  try {
    if (!e?.isValid || !SWIMMER_BY_ID[e.typeId]) return;
  } catch {
    return;
  }
  system.run(() => {
    try {
      luckyStay(e);
    } catch {}
  });
});

/** Put sea creatures in the water in front of a player (cheat / tests). Returns their ids. */
export function spawnSwimmer(player, key, n = 1) {
  const sw = SWIMMERS.find((s) => s.key === key);
  if (!sw) return null;
  const head = player.getHeadLocation();
  const dir = player.getViewDirection();
  const ids = [];
  for (let i = 0; i < n; i++) {
    const at = { x: head.x + dir.x * 4 + (i % 3) * 0.6, y: head.y + dir.y * 4, z: head.z + dir.z * 4 + Math.floor(i / 3) * 0.6 };
    ids.push(player.dimension.spawnEntity(sw.id, at).id);
  }
  return ids;
}

// ------------------------------------------------------------------------------- cheats and tests
// /scriptevent ocean:dive gear            a harpoon and all the diving gear (no upgrades needed)
// /scriptevent ocean:dive wear | off      put the diving gear on / take it off
// /scriptevent ocean:dive spawn <key> [n] sea creatures in front of you (look at the water)
// /scriptevent ocean:dive list            how many of each sea creature are near you
addCommand("dive", (player, words) => {
  const what = words[0] ?? "gear";
  if (what === "gear") {
    if (!countItem(player, HARPOON.item)) giveItem(player, new ItemStack(HARPOON.item, 1));
    const given = giveMissingGear(player);
    tell(player, `§bHarpoon and Diving Gear!§r ${given.length ? `(${given.join(", ")})` : ""}`);
    return reply({ given });
  }
  if (what === "wear" || what === "off") return reply(wearGear(player, what === "wear"));
  if (what === "spawn") {
    const key = words[1] ?? "great_white";
    const ids = spawnSwimmer(player, key, Math.min(20, Number(words[2]) || 1));
    if (!ids) tell(player, `§7No sea creature called "${key}". Try: ${SWIMMERS.map((s) => s.key).join(", ")}`);
    return reply(ids);
  }
  if (what === "list") {
    const counts = {};
    for (const e of player.dimension.getEntities({ families: ["ocean_swimmer"], location: player.location, maxDistance: 64 }))
      counts[e.typeId.slice(6)] = (counts[e.typeId.slice(6)] ?? 0) + 1;
    tell(player, `Sea creatures near you: ${Object.entries(counts).map(([k, n]) => `${k} x${n}`).join(", ") || "none"}`);
    return reply(counts);
  }
  tell(player, "§7ocean:dive gear | wear | off | spawn <key> [n] | list");
});
addDebugCommand("harpoon", (player) => reply(throwHarpoon(player)));
addDebugCommand("gear", (player) => reply({ worn: wornGear(player), working: gearTick(player), inWater: player.isInWater }));
addDebug("dive", (player) => ({
  last,
  stats,
  bolts: bolts.size,
  worn: player ? wornGear(player) : null,
  lucky: { ...lucky },
  harpoon: { ...harpoonNow(), reach: D.REACH * harpoonNow().reach, flying: [...bolts.values()].map((b) => ({ speed: b.speed, reach: b.reach })) },
  cooldown: player ? player.getItemCooldown("ocean_harpoon") : null,
}));
// debug wild <entity id>: the spawn rule's event on a creature, as if the game had just put it in the sea; the
// answer says what became of it ("stays", "gone", or with the Lucky Charm's say "kept" / "gone")
addDebugCommand("wild", (player, words) => {
  let e;
  try {
    e = world.getEntity(words[0]);
  } catch {}
  if (!e?.isValid) return reply(null);
  e.triggerEvent("ocean:wild");
  system.runTimeout(() => {
    try {
      if (!e.isValid) return reply("gone");
      reply(luckyStay(e) ?? "stays");
    } catch (err) {
      reply(`ERR ${err}`);
    }
  }, 2);
});
