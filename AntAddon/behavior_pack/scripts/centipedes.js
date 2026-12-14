// Centipedes: long, orange, many-legged bugs that live UNDERGROUND, in caves and dark tunnels.
//
// In caves: every B.EVERY seconds, for every player who is underground (a roof of ground over their head),
// there is a chance (B.CHANCE) that one centipede turns up B.MIN-B.MAX blocks away: on stone, dirt or gravel,
// with at least B.ROOF blocks between it and the surface, and only where it is DARK (light B.DARK or less),
// so torches keep centipedes away. Never more than B.CAP round a player, none on Peaceful or with mob
// spawning switched off.
// In YOUR NEST: now and then (B.NEST at each look, while you are at home and no raid is on, at most once
// every B.NEST_REST seconds) a YOUNG one (smaller, half the health) crawls up into the rubbish room at the back of your nest. Never into the queen's
// room, the nursery or the food store, and only when the colony has B.NEST_ANTS workers or more to help you
// (worker ants take only a quarter of its bite, and no poison).
// /scriptevent ants:centipedes nest off switches just these visits off.
// Its bite is venomous: a short Poison (B.POISON seconds; Poison never takes your last heart).
// The centipede itself (health, bite, speed, climbing walls, rearing up before it bites, looks) is made by
// tools/ants/centipedes_gen.py. It counts as a monster and an arthropod: colony ants fight it, and beating one
// pays Ant Points.
import { world, system, EntityDamageCause } from "@minecraft/server";
import { tell, sound, actionBar, later } from "./util.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { nestOf, queenOf, nestRecord, colonySize } from "./colony.js";
import { raidActive } from "./raids.js";

// ---- things you can tune ----------------------------------------------------------------
export const B = {
  EVERY: 30, // seconds between looks round each player
  CHANCE: 0.2, // chance a centipede turns up at each look (while you are underground and there is a dark spot for it)
  CAP: 1, // never more centipedes than this within CAP_RANGE blocks of a player
  CAP_RANGE: 48,
  MIN: 7, // blocks: a centipede never appears closer than this to a player...
  MAX: 16, // ...or further than this (sideways) from the player it is for...
  HIGH: 6, // ...or more than this much higher or lower
  ROOF: 4, // blocks: "underground" = the surface is at least this far above the centipede's spot
  DARK: 7, // only where the light is this low or lower (0 = pitch black, 15 = anywhere): torches keep them away
  POISON: 3, // seconds of Poison a bite gives a player (0 = none)
  NEST: 0.03, // chance at each look that one crawls into the rubbish room of your nest while you are at home (0 = never)
  NEST_HOME: 20, // blocks: "at home" = this close to the middle of your nest
  NEST_ANTS: 5, // only when your colony has at least this many worker ants (a brand-new colony of 3 is left in peace)
  NEST_REST: 600, // seconds at least between two visits to the same player's nest
  NEST_SAFE: 14, // blocks: a cave centipede never appears this close to the middle of your nest (the queen's room)
  TRIES: 20, // spots tried at each look
};
const CENTIPEDE = "ants:centipede";
const OVERWORLD = "minecraft:overworld";
// what a cave centipede may stand on (not planks or packed mud: houses and ant nests are not caves)
const GROUND = [
  "stone", "deepslate", "cobblestone", "mossy_cobblestone", "cobbled_deepslate", "dirt", "coarse_dirt", "dirt_with_roots", "gravel",
  "andesite", "diorite", "granite", "tuff", "calcite", "dripstone_block", "moss_block", "clay", "sand", "sandstone", "mud",
  "smooth_basalt", "sculk", "terracotta",
];
// ---------------------------------------------------------------------------------------

let enabled = true;
let nestVisits = true; // (/scriptevent ants:centipedes nest on | off)
const log = []; // the last few centipedes: { x, y, z, where: "cave" | "nest", light, tick }
const bites = []; // the last few venomous bites: { victim, seconds, tick }
const lastVisit = new Map(); // player id -> the tick of the last nest visit
const lastWhy = new Map(); // player id -> why the last look by itself brought no centipede (for the debug dump)

const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const far3 = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const short = (block) => block.typeId.replace("minecraft:", "");
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined; // (that part of the world is not loaded right now)
  }
}
function lightAt(dim, at) {
  try {
    return dim.getLightLevel(at);
  } catch {
    return 0; // (a game that cannot tell: every place counts as dark)
  }
}
/** How many blocks the surface is above this place (0 or less = open sky). */
function roofOver(dim, at) {
  try {
    const top = dim.getTopmostBlock({ x: Math.floor(at.x), z: Math.floor(at.z) });
    return top ? top.y - Math.floor(at.y) : 0;
  } catch {
    return 0;
  }
}

function hint(player, inNest) {
  if (inNest) actionBar(player, "§cA young centipede crawled into your nest!§r It is in the rubbish room.");
  if (player.getDynamicProperty("ants:centipede_seen")) return;
  player.setDynamicProperty("ants:centipede_seen", true);
  tell(player, "§6A centipede is about!§r Centipedes live underground where it is dark (torches keep them away). They are slow but tough, they climb walls, and they rear up before they bite: back away then! The bite is a little poisonous. Beat one and you get Ant Points.");
}

/** Put a centipede here (young = a smaller one with half the health). Returns it (or undefined). */
export function spawnCentipede(dim, at, young = false) {
  try {
    const centipede = dim.spawnEntity(CENTIPEDE, at);
    if (young) centipede.triggerEvent("ants:young");
    centipede.setRotation({ x: 0, y: Math.random() * 360 - 180 });
    sound(centipede, "mob.spider.say", { pitch: 0.7, volume: 0.7 });
    return centipede;
  } catch {
    return undefined;
  }
}

function note(at, where, light) {
  log.push({ x: at.x, y: at.y, z: at.z, where, light, tick: system.currentTick });
  if (log.length > 12) log.shift();
}

/** A cave spot near the player: a free block over stone, dirt or gravel, underground and dark. */
function caveSpot(player, force, why) {
  const dim = player.dimension;
  const nest = nestOf(player);
  const players = world.getAllPlayers().filter((p) => p.dimension.id === dim.id);
  const py = Math.floor(player.location.y);
  let reason = "no_cave_floor";
  for (let i = 0; i < B.TRIES; i++) {
    const angle = Math.random() * Math.PI * 2;
    const far = B.MIN + Math.random() * (B.MAX - B.MIN);
    const x = Math.floor(player.location.x + Math.cos(angle) * far);
    const z = Math.floor(player.location.z + Math.sin(angle) * far);
    // (start far enough under the surface, so the grass above a cave never hides the cave)
    const top = Math.min(py + B.HIGH, Math.floor(py) + roofOver(dim, { x, y: py, z }) - B.ROOF);
    if (top < py - B.HIGH) {
      reason = "not_underground";
      continue;
    }
    let at;
    for (let y = top; y >= py - B.HIGH && !at; y--) {
      const here = blockAt(dim, { x, y, z });
      if (!here || !here.isAir) continue;
      const under = here.below();
      if (under && GROUND.includes(short(under))) at = { x: x + 0.5, y, z: z + 0.5 };
      else if (under && !under.isAir) break; // (a floor of something else: a house, a nest, water...)
    }
    if (!at) continue;
    if (players.some((p) => far3(at, p.location) < B.MIN)) {
      reason = "too_near_you";
      continue;
    }
    if (nest && nest.dimension.id === dim.id && far3(at, nest.location) < B.NEST_SAFE) {
      reason = "near_nest";
      continue;
    }
    const light = lightAt(dim, at);
    if (!force && light > B.DARK) {
      reason = "too_light";
      continue;
    }
    return { at, light };
  }
  why[reason] = (why[reason] ?? 0) + 1;
  return undefined;
}

/** A free floor cell in the rubbish room of the player's nest (the room farthest from the nursery and the food). */
function nestSpot(player, why) {
  const miss = (reason) => {
    why[reason] = (why[reason] ?? 0) + 1;
    return undefined;
  };
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest?.c || !nest.f || !nest.r) return miss("no_nest_here");
  const dim = queen.dimension;
  // (the words of colony.js: C = the middle of the queen's room, F = towards the stairs, R = to the right.
  //  The rubbish room is F -6..-4, R -1..1; the rubbish heap itself is at F -5, R 0.)
  const cells = [[-6, -1], [-6, 0], [-6, 1], [-5, -1], [-5, 1]];
  for (let i = cells.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [cells[i], cells[j]] = [cells[j], cells[i]];
  }
  for (const [f, r] of cells) {
    const p = { x: nest.c.x + f * nest.f.x + r * nest.r.x, y: nest.c.y, z: nest.c.z + f * nest.f.z + r * nest.r.z };
    const here = blockAt(dim, p);
    if (!here?.isAir || here.below()?.isAir !== false) continue;
    const at = { x: p.x + 0.5, y: p.y, z: p.z + 0.5 };
    if (world.getAllPlayers().some((q) => q.dimension.id === dim.id && far3(at, q.location) < 3)) continue;
    return { at, dim };
  }
  return miss("rubbish_room_full");
}

/** Try once to bring a centipede into this player's nest. force = skip the chance and the waiting time. Returns 1 or 0. */
function tryNest(player, force = false, why = {}) {
  const miss = (reason) => {
    why[reason] = (why[reason] ?? 0) + 1;
    return 0;
  };
  if (String(world.getDifficulty()).toLowerCase() === "peaceful") return miss("peaceful");
  if (!force && (!nestVisits || B.NEST <= 0)) return miss("nest_visits_off");
  const nest = nestOf(player);
  if (!nest || nest.dimension.id !== player.dimension.id || far3(player.location, nest.location) > B.NEST_HOME) return miss("not_at_home");
  if (!force) {
    if (Math.random() >= B.NEST) return miss("chance");
    if (system.currentTick - (lastVisit.get(player.id) ?? -1e9) < B.NEST_REST * 20) return miss("had_one_lately");
    if (colonySize(player) < B.NEST_ANTS) return miss("colony_too_small");
    if (raidActive(player)) return miss("raid_on");
  }
  if (player.dimension.getEntities({ type: CENTIPEDE, location: nest.location, maxDistance: 32 }).length) return miss("enough_already");
  const spot = nestSpot(player, why);
  if (!spot) return 0;
  if (!spawnCentipede(spot.dim, spot.at, true)) return miss("spawn_failed"); // (a young one: fair on your worker ants)
  lastVisit.set(player.id, system.currentTick);
  note(spot.at, "nest", lightAt(spot.dim, spot.at));
  hint(player, true);
  return 1;
}

/** Try once to bring a cave centipede near this player. force = skip the chance, the light and "are you underground". Returns 1 or 0. */
function tryPlayer(player, force = false, why = {}) {
  const miss = (reason) => {
    why[reason] = (why[reason] ?? 0) + 1;
    return 0;
  };
  const dim = player.dimension;
  if (dim.id !== OVERWORLD) return miss("not_overworld");
  if (String(world.getDifficulty()).toLowerCase() === "peaceful") return miss("peaceful");
  if (!force && world.gameRules.doMobSpawning === false) return miss("mob_spawning_off");
  if (!force && roofOver(dim, player.location) < 2) return miss("you_are_not_underground");
  if (!force && Math.random() >= B.CHANCE) return miss("chance");
  if (dim.getEntities({ type: CENTIPEDE, location: player.location, maxDistance: B.CAP_RANGE }).length >= B.CAP) return miss("enough_already");
  const spot = caveSpot(player, force, why);
  if (!spot) return 0;
  if (!spawnCentipede(dim, spot.at)) return miss("spawn_failed");
  note(spot.at, "cave", spot.light);
  hint(player, false);
  return 1;
}

let seconds = 0;
system.runInterval(() => {
  seconds++;
  if (!enabled || seconds % Math.max(1, Math.round(B.EVERY)) !== 0) return;
  const peaceful = String(world.getDifficulty()).toLowerCase() === "peaceful";
  for (const player of world.getAllPlayers()) {
    try {
      // on Peaceful the centipedes round you go away, like the game's own monsters
      if (peaceful) for (const c of player.dimension.getEntities({ type: CENTIPEDE, location: player.location, maxDistance: 64 })) c.remove();
      else if (player.dimension.id === OVERWORLD && world.gameRules.doMobSpawning !== false) {
        const why = {};
        if (!tryNest(player, false, why)) tryPlayer(player, false, why);
        lastWhy.set(player.id, why);
      }
    } catch (e) {
      console.warn(`[ants] centipedes failed: ${e}`);
    }
  }
}, 20);

// ---- the venomous bite --------------------------------------------------------------------
world.afterEvents.entityHurt.subscribe((ev) => {
  const by = ev.damageSource?.damagingEntity;
  if (by?.typeId !== CENTIPEDE || ev.damageSource.cause !== EntityDamageCause.entityAttack) return;
  const victim = ev.hurtEntity;
  sound(by, "mob.spider.step", { pitch: 0.6 });
  if (victim?.typeId !== "minecraft:player") return; // (your worker ants are spared the poison)
  hint(victim, false);
  if (B.POISON <= 0) return;
  later(1, () => {
    victim.addEffect("poison", Math.round(B.POISON * 20), { amplifier: 0, showParticles: true });
    bites.push({ victim: victim.name, seconds: B.POISON, tick: system.currentTick });
    if (bites.length > 12) bites.shift();
  });
});

// /scriptevent ants:centipedes on | off | now | now nest | nest on | nest off
//   now = bring a centipede into a cave spot near you right away;  now nest = into your nest's rubbish room
//   nest off = no more visits to nests (cave centipedes stay)
addCommand("centipedes", (player, words) => {
  if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:centipedes_off", !enabled);
    tell(player, `Centipedes are ${enabled ? "on" : "off"}.`);
  } else if (words[0] === "nest" && (words[1] === "on" || words[1] === "off")) {
    nestVisits = words[1] === "on";
    world.setDynamicProperty("ants:centipedes_nest_off", !nestVisits);
    tell(player, `Centipedes ${nestVisits ? "can turn up in ant nests again" : "stay out of ant nests now"}.`);
  } else if (words[0] === "now") {
    const why = {};
    const inNest = words[1] === "nest";
    const made = inNest ? tryNest(player, true, why) : tryPlayer(player, true, why);
    console.warn(`@@CENTIPEDES made=${made} where=${inNest ? "nest" : "cave"} misses=${JSON.stringify(why)}`); // (a note for tests, not an error)
    console.warn("@@END");
    if (!made) tell(player, `No centipede: ${Object.keys(why).join(", ").replace(/_/g, " ")}.`);
  } else {
    tell(player, "centipedes: on | off | now | now nest | nest on | nest off");
  }
});

// /scriptevent ants:debug centiset CHANCE 1      change one of the B numbers above until the world is closed
addDebugCommand("centiset", (player, words) => {
  if (words[0] in B && Number.isFinite(Number(words[1]))) B[words[0]] = Number(words[1]);
});

addDebug("centipedes", (player) => ({
  on: enabled,
  nest: nestVisits,
  B,
  seen: player.getDynamicProperty("ants:centipede_seen") === true, // has this player had the hint yet
  near: player.dimension.getEntities({ type: CENTIPEDE, location: player.location, maxDistance: B.CAP_RANGE }).length,
  roof: roofOver(player.dimension, player.location), // how far underground the player is
  light: lightAt(player.dimension, player.location),
  why: lastWhy.get(player.id) ?? null, // what stopped the last look by itself (empty = one came)
  log: log.slice(-6),
  bites: bites.slice(-6),
}));

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:centipedes_off") !== true;
  nestVisits = world.getDynamicProperty("ants:centipedes_nest_off") !== true;
});
