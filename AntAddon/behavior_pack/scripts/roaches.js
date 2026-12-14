// Cockroaches: shiny brown, flat, FAST runners with long feelers.
//
// Where and when: at NIGHT (and by day only in dark corners) roaches come out in Burger Bar kitchens (by the
// grill), next to food that is lying on the ground, and by village beds. Every B.EVERY seconds, for every
// player, there is a chance (B.NIGHT at night, B.DAY by day) that one turns up at such a place within B.REACH
// blocks. Never more than B.CAP round a player, never right next to you, none on Peaceful or with mob spawning
// switched off.
// Its trick (made in tools/ants/roaches_gen.py, like its health, bite, speed and looks): when a roach is hurt it
// SCURRIES AWAY fast, and a few seconds later it comes back. So you have to chase it down, or wait for it.
// FOOD THIEVES: about half of all roaches are thieves. A thief runs to food lying on the ground and grabs one
// piece (the game does that part), or snatches a meal from a restaurant tray it is next to (this file does that:
// B.TRAY). It runs off with it in its mouth; beat the thief and it drops what it took.
// THE COOK: a cook that is awake shoos roaches out of its kitchen ("Shoo, cockroach!"): they get a fright and run.
// A roach counts as a monster and an arthropod: colony ants fight it, and beating one pays Ant Points.
import { world, system, BlockVolume, ItemStack, EntityDamageCause } from "@minecraft/server";
import { tell, sound, particle, actionBar, later } from "./util.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { nestOf } from "./colony.js";
import { GRILLS, COOK, ALL_TRAYS as TRAYS } from "./restaurants_table.js"; // (every kind of restaurant: the Burger Bar, Billy Bob's...)

// ---- things you can tune ----------------------------------------------------------------
export const B = {
  EVERY: 10, // seconds between looks round each player
  NIGHT: 0.3, // chance a roach turns up at each look, at night...
  DAY: 0.06, // ...and by day (then only in a dark place: see DARK)
  DARK: 7, // by day a roach only comes out where the light is this low or lower (0 = pitch black, 15 = daylight)
  REACH: 20, // blocks: kitchens, lying food and village beds this far from the player (sideways) can let a roach out...
  HIGH: 8, // ...and this far up or down
  NEAR: 3, // blocks: the roach appears this close to the grill, the food or the bed
  MIN: 4, // blocks: a roach never appears closer than this to a player
  CAP: 3, // never more roaches than this within CAP_RANGE blocks of a player
  CAP_RANGE: 40,
  PER_PLACE: 2, // ...or within 8 blocks of the place it comes out at
  HOME: 24, // blocks: a bed is a village bed if a villager is this close
  NEST: 16, // blocks: no roach appears this close to your own nest
  TRIES: 12, // spots tried at each look
  // food thieves
  TRAY: 0.25, // chance (each second) that a thief standing next to a full restaurant tray snatches the meal from it
  TRAY_REACH: 2, // blocks: "next to a tray" means this close
  // the cook
  COOK_SEES: 5, // blocks: a cook that is awake shoos a roach that comes this close
  COOK_REST: 6, // seconds before the same cook shoos again
};
// what the cook shouts (one after the other)
const COOK_LINES = ["Shoo, cockroach!", "Eek! A cockroach in my kitchen! Shoo!", "Out, out, you little crumb thief!"];
const ROACH = "ants:cockroach";
const OVERWORLD = "minecraft:overworld";
const VILLAGERS = ["minecraft:villager_v2", "minecraft:villager"];
const TRAY_OF = Object.fromEntries(TRAYS.map((t) => [t.block, t]));
// ---------------------------------------------------------------------------------------

let enabled = true;
const log = []; // the last few roaches: { x, y, z, kind, night, tick }
const snatches = []; // the last few things roaches took: { item, from, x, y, z, tick }
const shoos = []; // the last few times a cook shooed a roach: { line, x, z, tick }
const loaded = new Set(); // ids of roaches that carry something (and have been told so)
const cookRest = new Map(); // cook id -> the tick from which it may shoo again
const lastWhy = new Map(); // player id -> why the last look by itself brought no roach (for the debug dump)

const isNight = () => world.getTimeOfDay() >= 13000 && world.getTimeOfDay() < 23000;
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const far3 = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined; // (that part of the world is not loaded right now)
  }
}
function isFood(stack) {
  try {
    return !!stack && (stack.hasTag("minecraft:is_food") || !!stack.getComponent("minecraft:food"));
  } catch {
    return false;
  }
}
const itemName = (id) => id.replace(/^[a-z]+:/, "").replace(/_/g, " ");

/** Blocks of some types in the box round a place (at most `most` of them). */
function blocksNear(dim, loc, types, sideways, updown, most = 40) {
  const x = Math.floor(loc.x), y = Math.floor(loc.y), z = Math.floor(loc.z);
  const lo = { x: x - sideways, y: Math.max(dim.heightRange.min, y - updown), z: z - sideways };
  const hi = { x: x + sideways, y: Math.min(dim.heightRange.max - 1, y + updown), z: z + sideways };
  const out = [];
  try {
    for (const p of dim.getBlocks(new BlockVolume(lo, hi), { includeTypes: types }, true).getBlockLocationIterator()) {
      out.push(p);
      if (out.length >= most) break;
    }
  } catch {}
  return out;
}

/** The places near a player a roach could come out at: [{ kind: "kitchen" | "food" | "village", x, y, z }] */
function placesNear(player) {
  const dim = player.dimension;
  const out = [];
  for (const p of blocksNear(dim, player.location, GRILLS, B.REACH, B.HIGH, 8)) out.push({ kind: "kitchen", ...p });
  try {
    for (const item of dim.getEntities({ type: "minecraft:item", location: player.location, maxDistance: B.REACH })) {
      if (out.length > 40) break;
      if (isFood(item.getComponent("minecraft:item")?.itemStack)) out.push({ kind: "food", x: Math.floor(item.location.x), y: Math.floor(item.location.y), z: Math.floor(item.location.z) });
    }
  } catch {}
  for (const p of blocksNear(dim, player.location, ["minecraft:bed"], B.REACH, B.HIGH, 24)) {
    const mid = { x: p.x + 0.5, y: p.y + 0.5, z: p.z + 0.5 };
    let host = false;
    for (const type of VILLAGERS) {
      try {
        if (dim.getEntities({ type, location: mid, maxDistance: B.HOME, closest: 1 }).length) host = true;
      } catch {}
    }
    if (host) out.push({ kind: "village", ...p });
  }
  return out;
}

/** Somewhere to stand within B.NEAR blocks of a place: a free block with something solid under it. */
function spotBy(dim, place) {
  const x = place.x + Math.floor(Math.random() * (2 * B.NEAR + 1)) - B.NEAR;
  const z = place.z + Math.floor(Math.random() * (2 * B.NEAR + 1)) - B.NEAR;
  for (let y = place.y + 1; y >= place.y - 2; y--) {
    const here = blockAt(dim, { x, y, z });
    if (!here || !here.isAir) continue;
    const under = here.below();
    if (!under || under.isAir) continue;
    if (under.isLiquid || under.typeId === "minecraft:bed" || under.typeId in TRAY_OF) return undefined; // (not in water, not on a pillow or a tray)
    if (place.kind === "kitchen") {
      // a kitchen roach comes out INSIDE the restaurant: there must be a ceiling over the spot
      let roof = false;
      for (let up = 1; up <= 5 && !roof; up++) roof = blockAt(dim, { x, y: y + up, z })?.isAir === false;
      if (!roof) return undefined;
    }
    return { x: x + 0.5, y, z: z + 0.5 };
  }
  return undefined;
}

function lightAt(dim, at) {
  try {
    return dim.getLightLevel(at);
  } catch {
    return 0; // (a game that cannot tell: every place counts as dark)
  }
}

function hint(player) {
  if (player.getDynamicProperty("ants:roach_seen")) return;
  player.setDynamicProperty("ants:roach_seen", true);
  tell(player, "§6A cockroach scurried out!§r Roaches come out at night, in kitchens, by beds and wherever food is lying about. Hit one and it runs away, but it comes back. Some snatch food: beat the thief and it drops what it took.");
}

/** Put a roach here. Returns it (or undefined). */
export function spawnRoach(dim, at) {
  try {
    const roach = dim.spawnEntity(ROACH, at);
    roach.setRotation({ x: 0, y: Math.random() * 360 - 180 });
    sound(roach, "mob.silverfish.say", { pitch: 1.5, volume: 0.6 });
    return roach;
  } catch {
    return undefined;
  }
}

/** Try once to bring a roach near this player. force = skip the chance, the time of day and the light (for the "now" command). Returns 1 or 0; why[reason] counts misses. */
function tryPlayer(player, force = false, why = {}) {
  const miss = (reason) => {
    why[reason] = (why[reason] ?? 0) + 1;
    return 0;
  };
  const dim = player.dimension;
  if (dim.id !== OVERWORLD) return miss("not_overworld");
  if (String(world.getDifficulty()).toLowerCase() === "peaceful") return miss("peaceful");
  if (!force && world.gameRules.doMobSpawning === false) return miss("mob_spawning_off");
  const night = isNight();
  if (!force && Math.random() >= (night ? B.NIGHT : B.DAY)) return miss("chance");
  if (dim.getEntities({ type: ROACH, location: player.location, maxDistance: B.CAP_RANGE }).length >= B.CAP) return miss("enough_already");
  const places = placesNear(player);
  if (!places.length) return miss("no_kitchen_food_or_village_bed");
  const nest = nestOf(player);
  const players = world.getAllPlayers().filter((p) => p.dimension.id === dim.id);
  let reason = "no_room";
  for (let i = 0; i < B.TRIES; i++) {
    const place = places[Math.floor(Math.random() * places.length)];
    const at = spotBy(dim, place);
    if (!at) continue;
    if (players.some((p) => far3(at, p.location) < B.MIN)) {
      reason = "too_near_you";
      continue;
    }
    if (nest && nest.dimension.id === dim.id && flat(at, nest.location) < B.NEST) {
      reason = "near_nest";
      continue;
    }
    if (!force && !night && lightAt(dim, at) > B.DARK) {
      reason = "too_light_by_day";
      continue;
    }
    if (dim.getEntities({ type: ROACH, location: at, maxDistance: 8 }).length >= B.PER_PLACE) {
      reason = "place_full";
      continue;
    }
    if (!spawnRoach(dim, at)) return miss("spawn_failed");
    log.push({ x: at.x, y: at.y, z: at.z, kind: place.kind, night, tick: system.currentTick });
    if (log.length > 12) log.shift();
    why.kind = place.kind;
    if (flat(at, player.location) <= 24) hint(player);
    return 1;
  }
  return miss(reason);
}

let seconds = 0;
system.runInterval(() => {
  seconds++;
  try {
    everySecond();
  } catch (e) {
    console.warn(`[ants] roaches failed: ${e}`);
  }
  if (!enabled || seconds % Math.max(1, Math.round(B.EVERY)) !== 0) return;
  const peaceful = String(world.getDifficulty()).toLowerCase() === "peaceful";
  for (const player of world.getAllPlayers()) {
    try {
      // on Peaceful the roaches round you go away, like the game's own monsters
      if (peaceful) for (const roach of player.dimension.getEntities({ type: ROACH, location: player.location, maxDistance: 64 })) roach.remove();
      else {
        const why = {};
        tryPlayer(player, false, why);
        lastWhy.set(player.id, why);
      }
    } catch (e) {
      console.warn(`[ants] roaches failed: ${e}`);
    }
  }
}, 20);

// ---- food thieves, and the cook ---------------------------------------------------------------
/** What a roach has in its pocket (only thieves have one): an ItemStack or undefined. */
function pocketOf(roach) {
  try {
    return roach.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
}

function noteSnatch(roach, item, from) {
  loaded.add(roach.id);
  try {
    roach.triggerEvent("ants:loaded"); // (shows the crumb in its mouth, and off it runs)
  } catch {}
  sound(roach, "random.pop", { pitch: 1.4, volume: 0.7 });
  snatches.push({ item, from, x: Math.round(roach.location.x * 10) / 10, y: Math.round(roach.location.y * 10) / 10, z: Math.round(roach.location.z * 10) / 10, tick: system.currentTick });
  if (snatches.length > 12) snatches.shift();
  for (const player of roach.dimension.getPlayers({ location: roach.location, maxDistance: 16 })) {
    actionBar(player, `§6A cockroach snatched ${/^[aeiou]/.test(itemName(item)) ? "an" : "a"} ${itemName(item)}!§r Beat it to get it back.`);
  }
}

/** A thief next to a full tray (no lid on it) sometimes snatches the meal. */
function tryTray(roach, pocket) {
  if (Math.random() >= B.TRAY) return;
  const dim = roach.dimension;
  for (const p of blocksNear(dim, roach.location, Object.keys(TRAY_OF), Math.ceil(B.TRAY_REACH), 2, 12)) {
    if (far3({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 }, roach.location) > B.TRAY_REACH + 0.5) continue;
    const tray = blockAt(dim, p);
    const perm = tray?.permutation;
    if (!perm || perm.getState("ants:food") !== 1 || perm.getState("ants:lid") === 1) continue;
    const meal = TRAY_OF[tray.typeId].meal;
    try {
      pocket.setItem(0, new ItemStack(meal, 1));
      tray.setPermutation(perm.withState("ants:food", 0));
    } catch {
      return;
    }
    noteSnatch(roach, meal, "tray");
    return;
  }
}

function cookShoos(cook, roach, players) {
  const line = COOK_LINES[shoos.length % COOK_LINES.length];
  try {
    cook.teleport(cook.location, { facingLocation: roach.location });
    cook.setProperty("ants:shoo", true); // (the cook flaps its arms)
    later(40, () => cook.setProperty("ants:shoo", false));
  } catch {}
  sound(cook, "mob.villager.no");
  try {
    roach.triggerEvent("ants:scared");
    const dx = roach.location.x - cook.location.x, dz = roach.location.z - cook.location.z;
    const l = Math.hypot(dx, dz) || 1;
    roach.applyKnockback({ x: (dx / l) * 0.6, z: (dz / l) * 0.6 }, 0.25);
  } catch {}
  sound(roach, "mob.silverfish.step", { pitch: 1.8 });
  for (const player of players) if (far3(player.location, cook.location) <= 16) tell(player, `§6${line}§r`);
  shoos.push({ line, x: Math.round(roach.location.x * 10) / 10, z: Math.round(roach.location.z * 10) / 10, tick: system.currentTick });
  if (shoos.length > 12) shoos.shift();
}

function everySecond() {
  const done = new Set();
  const players = world.getAllPlayers();
  for (const player of players) {
    const dim = player.dimension;
    if (dim.id !== OVERWORLD) continue;
    const roaches = dim.getEntities({ type: ROACH, location: player.location, maxDistance: 48 });
    if (!roaches.length) continue;
    for (const roach of roaches) {
      if (done.has(roach.id)) continue;
      done.add(roach.id);
      // what is in its pocket? (the game puts food from the ground in there by itself)
      const pocket = pocketOf(roach);
      const item = pocket?.getItem(0);
      if (item && !loaded.has(roach.id) && roach.getProperty("ants:carry") !== true) noteSnatch(roach, item.typeId, "ground");
      else if (pocket && !item && enabled && B.TRAY > 0 && roach.getProperty("ants:scared") !== true) tryTray(roach, pocket);
    }
    // a cook that is awake shoos roaches out of its kitchen
    if (B.COOK_SEES <= 0) continue;
    for (const cook of dim.getEntities({ type: COOK, location: player.location, maxDistance: 48 })) {
      if (done.has(cook.id)) continue;
      done.add(cook.id);
      if ((cookRest.get(cook.id) ?? 0) > system.currentTick) continue;
      let asleep = false;
      try {
        asleep = cook.getProperty("ants:sleep") === true;
      } catch {}
      if (asleep) continue;
      const roach = roaches.find((r) => r.isValid && far3(r.location, cook.location) <= B.COOK_SEES && r.getProperty("ants:scared") !== true);
      if (!roach) continue;
      cookRest.set(cook.id, system.currentTick + B.COOK_REST * 20);
      cookShoos(cook, roach, players);
    }
  }
}

world.afterEvents.entityHurt.subscribe((ev) => {
  const hurt = ev.hurtEntity;
  if (hurt?.typeId === ROACH) {
    sound(hurt, "mob.silverfish.hit", { pitch: 1.5 }); // (and off it scurries: its own files do that)
    return;
  }
  const by = ev.damageSource?.damagingEntity;
  if (by?.typeId !== ROACH || ev.damageSource.cause !== EntityDamageCause.entityAttack) return;
  if (hurt?.typeId === "minecraft:player") hint(hurt);
});

world.afterEvents.entityDie.subscribe((ev) => {
  const dead = ev.deadEntity;
  if (dead?.typeId !== ROACH) return;
  // (what it carried drops by itself: the game empties its pocket)
  if (loaded.delete(dead.id)) {
    try {
      particle(dead.dimension, "minecraft:basic_crit_particle", dead.location);
    } catch {}
  }
});

// /scriptevent ants:roaches on | off | now      (now = bring a roach right away, by a kitchen grill, lying food or a village bed near you)
addCommand("roaches", (player, words) => {
  if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:roaches_off", !enabled);
    tell(player, `Cockroaches are ${enabled ? "on" : "off"}.`);
  } else if (words[0] === "now") {
    const why = {};
    const made = tryPlayer(player, true, why);
    const kind = why.kind ?? "-";
    delete why.kind;
    console.warn(`@@ROACHES made=${made} kind=${kind} misses=${JSON.stringify(why)}`); // (a note for tests, not an error)
    console.warn("@@END");
    if (!made) tell(player, `No cockroach: ${Object.keys(why).join(", ").replace(/_/g, " ")}.`);
  } else {
    tell(player, "roaches: on | off | now");
  }
});

// /scriptevent ants:debug roachset NIGHT 1      change one of the B numbers above until the world is closed
addDebugCommand("roachset", (player, words) => {
  if (words[0] in B && Number.isFinite(Number(words[1]))) B[words[0]] = Number(words[1]);
});

addDebug("roaches", (player) => {
  const places = placesNear(player);
  const count = (kind) => places.filter((p) => p.kind === kind).length;
  return {
    on: enabled,
    B,
    night: isNight(),
    seen: player.getDynamicProperty("ants:roach_seen") === true, // has this player had the hint yet
    near: player.dimension.getEntities({ type: ROACH, location: player.location, maxDistance: B.CAP_RANGE }).length,
    places: { kitchen: count("kitchen"), food: count("food"), village: count("village") },
    why: lastWhy.get(player.id) ?? null, // what stopped the last look by itself (only "kind" = one came)
    log: log.slice(-6),
    snatches: snatches.slice(-6),
    shoos: shoos.slice(-6),
  };
});

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:roaches_off") !== true;
});
