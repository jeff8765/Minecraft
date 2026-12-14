// Flies: small, quick, buzzy pests with big red eyes. They come in little swarms to wherever it SMELLS.
//
// What smells (the SMELL table below says how much): a mess in your nest, the rubbish pile (the fuller, the
// smellier; an empty one does not smell), the food pile (a little), a picnic, a restaurant's trays, a
// composter, rotten flesh lying on the ground.
// Where and when: every F.EVERY seconds, for every player, one smelly spot within F.REACH blocks is picked
// (smellier spots more often) and there is a chance of F.CHANCE x its smell that a swarm of F.SWARM_MIN to
// F.SWARM_MAX flies turns up in the air round it. So a messy nest gets flies often and a clean one hardly
// ever. Never more than F.CAP flies round a player, no second swarm at a spot that still has flies, none
// on Peaceful or with mob spawning switched off.
// What they do: flit about the smell and PESTER anybody who comes close: with a fly within F.BITE_NEAR blocks
// you lose F.BITE health every F.BITE_EVERY seconds (once for the whole swarm, however many flies), but never
// when you have F.SAFE health or less: flies cannot beat anybody. And at your food pile they nibble the
// colony's FOOD: every F.FOOD_EVERY seconds F.FOOD food is gone for every F.FOOD_FLIES flies there (at most
// F.FOOD_MAX at a time, and never below the R.FOOD_FLOOR of scripts/raids.js).
// One bite swats a fly, and your colony's ants swat them too. A swarm whose smell is gone (the picnic was
// opened, the mess mopped up) flies off.
// The fly itself (health, nibble, speed, looks) is made by tools/ants/flyers_gen.py. It counts as a monster,
// but a small one: swatting one pays the "enemy_pest" Ant Points (tools/ants/shop.py), not a monster's.
import { world, system, BlockVolume, EntityDamageCause } from "@minecraft/server";
import { tell, sound, actionBar } from "./util.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { queenOf, nestRecord, getFood, addFood } from "./colony.js";
import { addPest } from "./points.js";
import { R as RAIDS } from "./raids.js";
import { FLY, SMELLY, SMELLY_ITEMS, NIBBLE_MOVE } from "./flyers_table.js";

// ---- things you can tune ----------------------------------------------------------------
export const F = {
  EVERY: 30, // seconds between looks round each player
  CHANCE: 0.25, // chance of a swarm at each look, for a spot that smells 1 (see SMELL)
  SWARM_MIN: 3, // a swarm is at least this many flies...
  SWARM_MAX: 5, // ...and at most this many
  CAP: 6, // never more flies than this within CAP_RANGE blocks of a player
  CAP_RANGE: 32,
  REACH: 20, // blocks (sideways) round you that are searched for smelly things...
  HIGH: 10, // ...and this far up or down
  SPREAD: 2, // blocks: a swarm turns up in the air this close to its smelly spot...
  MIN: 2, // ...but never closer than this to a player
  SPOT_FULL: 6, // blocks: no new swarm at a spot that still has a fly this close
  // pestering players (a fly's own nibble never hurts a player: tools/ants/flyers_gen.py extend_player)
  BITE: 1, // health a nibble takes (half a heart)...
  BITE_EVERY: 3, // ...at most once in this many seconds, for the whole swarm together
  BITE_NEAR: 1.5, // blocks (sideways): a fly this close to you can nibble you
  SAFE: 6, // flies only pester: with this much health or less (3 hearts) they cannot hurt you
  // nibbling the colony's food pile
  FOOD_EVERY: 30, // seconds between nibbles
  FOOD: 1, // food gone at each nibble for every FOOD_FLIES flies at the pile...
  FOOD_FLIES: 3,
  FOOD_MAX: 2, // ...but never more than this at one nibble
  FOOD_REACH: 6, // blocks: "at the pile" means this close to it (the food store and the doorway to it)
  TELL_EVERY: 40, // seconds between the "flies are nibbling your food!" lines
  // going away again
  BORED: 10, // blocks: a swarm fly with nothing smelly this close flies off (at the next look)
  BUZZ: 2, // seconds between a swarm's buzzes (0 = silent)
};
// how much each thing smells (0 = flies do not care for it; 1 = a swarm at one look in four, see F.CHANCE)
export const SMELL = {
  mess: 1, // a mess in the nest (every mess counts: three messes are picked three times as often)
  rubbish: 0.6, // a FULL rubbish pile (a third full: a third of this; an empty one does not smell at all)
  pile: 0.1, // the food pile (a clean nest still gets a few flies, once in a long while)
  picnic: 0.6,
  tray: 0.25, // a restaurant tray (there are seven in a Burger Bar)
  composter: 0.3,
  rotten: 1, // rotten flesh lying on the ground
};
const OVERWORLD = "minecraft:overworld";
const SMELLY_BLOCKS = Object.keys(SMELLY);
const SWARM_TAG = "ants_fly_swarm"; // on flies this file brought (a fly from a spawn egg stays where it is put)
// ---------------------------------------------------------------------------------------

addPest(FLY);

let enabled = true;
const log = []; // the last few swarms: { x, y, z, what, flies, tick }
const nibbles = []; // the last few nibbles at a food pile: { flies, took, left, tick }
const bites = []; // the last few nibbles at a player: { hp (before), flies, tick }
const lastBite = new Map(); // player id -> tick of the last nibble
const told = new Map(); // player id -> tick of the last "flies are nibbling" line

const isPeaceful = () => String(world.getDifficulty()).toLowerCase() === "peaceful";
const d3 = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const mid = (p) => ({ x: p.x + 0.5, y: p.y + 0.5, z: p.z + 0.5 });

/** Everything smelly round a place: [{ x, y, z, what, smell }] (block positions; at most 150). */
function smellsNear(dim, loc, reach = F.REACH, high = F.HIGH) {
  const x = Math.floor(loc.x), y = Math.floor(loc.y), z = Math.floor(loc.z);
  const lo = { x: x - reach, y: Math.max(dim.heightRange.min, y - high), z: z - reach };
  const hi = { x: x + reach, y: Math.min(dim.heightRange.max - 1, y + high), z: z + reach };
  const out = [];
  try {
    for (const p of dim.getBlocks(new BlockVolume(lo, hi), { includeTypes: SMELLY_BLOCKS }, true).getBlockLocationIterator()) {
      let what, part = 1;
      try {
        const block = dim.getBlock(p);
        what = SMELLY[block?.typeId];
        if (what === "rubbish") part = (block.permutation.getState("ants:fill") ?? 3) / 3; // (how full the pile is: 0 to 3)
      } catch {}
      const smell = (SMELL[what] ?? 0) * part;
      if (what && smell > 0) out.push({ x: p.x, y: p.y, z: p.z, what, smell });
      if (out.length >= 150) break;
    }
  } catch {}
  try {
    for (const item of dim.getEntities({ type: "minecraft:item", location: loc, maxDistance: reach })) {
      const what = SMELLY_ITEMS[item.getComponent("minecraft:item")?.itemStack?.typeId];
      if (what && SMELL[what] > 0) out.push({ x: Math.floor(item.location.x), y: Math.floor(item.location.y), z: Math.floor(item.location.z), what, smell: SMELL[what] });
    }
  } catch {}
  return out;
}

/** Air round a smelly spot where a fly can turn up (not right next to a player). */
function airRound(dim, spot, players) {
  const cells = [];
  const r = Math.max(1, Math.round(F.SPREAD));
  for (let dx = -r; dx <= r; dx++) {
    for (let dz = -r; dz <= r; dz++) {
      for (let dy = 0; dy <= 2; dy++) {
        try {
          const block = dim.getBlock({ x: spot.x + dx, y: spot.y + dy, z: spot.z + dz });
          if (!block?.isAir) continue;
          const at = { x: block.x + 0.5, y: block.y + 0.3, z: block.z + 0.5 };
          if (players.some((p) => d3(at, p.location) < F.MIN)) continue;
          cells.push(at);
        } catch {}
      }
    }
  }
  return cells;
}

function hint(player) {
  if (player.getDynamicProperty("ants:fly_seen")) return;
  player.setDynamicProperty("ants:fly_seen", true);
  tell(player, "§6Flies!§r They come to anything smelly: a mess, rubbish, food, a picnic. They nibble you, and they nibble your colony's food pile. One bite swats a fly. Keep your nest clean and fewer come!");
}

/** Put one fly here. Returns it (or undefined). */
export function spawnFly(dim, at, swarm = true) {
  try {
    const fly = dim.spawnEntity(FLY, at);
    fly.setRotation({ x: 0, y: Math.random() * 360 - 180 });
    if (swarm) fly.addTag(SWARM_TAG);
    return fly;
  } catch {
    return undefined;
  }
}

/** Try once to bring a swarm near this player. force = skip the chance (for the "now" command). Returns how many flies came; why[reason] counts misses. */
function tryPlayer(player, force = false, why = {}) {
  const miss = (reason) => {
    why[reason] = (why[reason] ?? 0) + 1;
    return 0;
  };
  const dim = player.dimension;
  if (dim.id !== OVERWORLD) return miss("not_overworld");
  if (isPeaceful()) return miss("peaceful");
  if (!force && world.gameRules.doMobSpawning === false) return miss("mob_spawning_off");
  const near = dim.getEntities({ type: FLY, location: player.location, maxDistance: F.CAP_RANGE }).length;
  const room = Math.floor(F.CAP) - near;
  if (room < 1) return miss("enough_already");
  const smells = smellsNear(dim, player.location);
  if (!smells.length) return miss("nothing_smelly");
  // one spot, smellier ones more often
  let pick = Math.random() * smells.reduce((sum, s) => sum + s.smell, 0);
  let spot = smells[smells.length - 1];
  for (const s of smells) {
    pick -= s.smell;
    if (pick <= 0) {
      spot = s;
      break;
    }
  }
  if (!force && Math.random() >= F.CHANCE * spot.smell) return miss("chance");
  if (dim.getEntities({ type: FLY, location: mid(spot), maxDistance: F.SPOT_FULL }).length) return miss("flies_there_already");
  const players = world.getAllPlayers().filter((p) => p.dimension.id === dim.id);
  const cells = airRound(dim, spot, players);
  if (!cells.length) return miss("no_room");
  const lo = Math.max(1, Math.round(F.SWARM_MIN)), hi = Math.max(lo, Math.round(F.SWARM_MAX));
  const want = Math.min(room, lo + Math.floor(Math.random() * (hi - lo + 1)));
  let made = 0;
  for (let i = 0; i < want; i++) {
    if (spawnFly(dim, cells[Math.floor(Math.random() * cells.length)])) made++;
  }
  if (!made) return miss("spawn_failed");
  sound(player, "mob.bee.loop", { volume: 0.5, pitch: 1.9 });
  log.push({ x: spot.x, y: spot.y, z: spot.z, what: spot.what, flies: made, tick: system.currentTick });
  if (log.length > 12) log.shift();
  hint(player);
  return made;
}

/** Swarm flies round this player with nothing smelly near them any more fly off. Returns how many went. */
function bored(player) {
  let gone = 0;
  const dim = player.dimension;
  for (const fly of dim.getEntities({ type: FLY, tags: [SWARM_TAG], location: player.location, maxDistance: 48 })) {
    const r = Math.max(1, Math.round(F.BORED));
    if (smellsNear(dim, fly.location, r, r).length) continue;
    fly.remove();
    gone++;
  }
  return gone;
}

/** The flies at this queen's food pile nibble it. Returns the food they took. */
function nibble(queen, owner) {
  const nest = nestRecord(queen);
  if (!nest?.pile) return 0;
  const flies = queen.dimension.getEntities({ type: FLY, location: mid(nest.pile), maxDistance: F.FOOD_REACH }).length;
  if (!flies) return 0;
  const food = getFood(queen);
  const want = Math.min(F.FOOD_MAX, F.FOOD * Math.ceil(flies / Math.max(1, F.FOOD_FLIES)));
  const took = Math.max(0, Math.min(Math.floor(want), food - RAIDS.FOOD_FLOOR));
  if (took > 0) addFood(queen, -took);
  nibbles.push({ flies, took, left: getFood(queen), tick: system.currentTick });
  if (nibbles.length > 12) nibbles.shift();
  if (took > 0 && owner?.isValid) {
    hint(owner);
    const now = system.currentTick;
    if (now - (told.get(owner.id) ?? -1e9) >= F.TELL_EVERY * 20) {
      told.set(owner.id, now);
      tell(owner, `§6Flies are nibbling your food pile!§r Swat them, or send your ants. §7(${getFood(queen)} food left)`);
    }
    actionBar(owner, `§6Flies nibbled ${took} food!`);
  }
  return took;
}

/** The flies round this player nibble them (once for the whole swarm). Returns the health it took. */
function pester(player) {
  const now = system.currentTick;
  if (now - (lastBite.get(player.id) ?? -1e9) < F.BITE_EVERY * 20) return 0;
  const mode = String(player.getGameMode()).toLowerCase();
  if (mode === "creative" || mode === "spectator") return 0;
  const here = player.location;
  const flies = player.dimension
    .getEntities({ type: FLY, location: here, maxDistance: F.BITE_NEAR + 3 })
    .filter((f) => Math.hypot(f.location.x - here.x, f.location.z - here.z) <= F.BITE_NEAR && f.location.y - here.y > -1 && f.location.y - here.y < 2.5);
  if (!flies.length) return 0;
  hint(player);
  const health = player.getComponent("minecraft:health");
  const hp = health?.currentValue ?? 0;
  if (hp <= F.SAFE || F.BITE <= 0) return 0;
  lastBite.set(player.id, now);
  // (no "who did it": the game would hold a fly's own nibble back, see extend_player in flyers_gen.py)
  const took = Math.min(F.BITE, hp - F.SAFE);
  player.applyDamage(took, { cause: EntityDamageCause.entityAttack });
  try {
    flies[0].playAnimation(NIBBLE_MOVE);
  } catch {}
  bites.push({ hp, flies: flies.length, tick: now });
  if (bites.length > 12) bites.shift();
  return took;
}

let seconds = 0;
system.runInterval(() => {
  seconds++;
  const every = (n) => seconds % Math.max(1, Math.round(n)) === 0;
  const players = world.getAllPlayers();
  // the buzz
  if (F.BUZZ > 0 && every(F.BUZZ)) {
    const heard = new Set();
    for (const player of players) {
      try {
        const fly = player.dimension.getEntities({ type: FLY, location: player.location, maxDistance: 12, closest: 1 })[0];
        if (!fly || heard.has(fly.id)) continue;
        heard.add(fly.id);
        sound(fly, "mob.bee.loop", { volume: 0.35, pitch: 1.9 }); // (a bee's buzz, much higher)
      } catch {}
    }
  }
  if (!isPeaceful()) {
    for (const player of players) {
      try {
        pester(player);
      } catch {}
    }
  }
  if (!enabled) return;
  if (every(F.FOOD_EVERY)) {
    const done = new Set();
    for (const player of players) {
      try {
        const queen = queenOf(player);
        if (!queen || done.has(queen.id)) continue;
        done.add(queen.id);
        nibble(queen, player);
      } catch (e) {
        console.warn(`[ants] flies at the food pile failed: ${e}`);
      }
    }
  }
  if (!every(F.EVERY)) return;
  const peaceful = isPeaceful();
  for (const player of players) {
    try {
      // on Peaceful the flies round you go away, like the game's own monsters
      if (peaceful) for (const fly of player.dimension.getEntities({ type: FLY, location: player.location, maxDistance: 64 })) fly.remove();
      else {
        bored(player);
        tryPlayer(player);
      }
    } catch (e) {
      console.warn(`[ants] flies failed: ${e}`);
    }
  }
}, 20);

// (a fly nibbling an ant that swatted at it)
world.afterEvents.entityHurt.subscribe((ev) => {
  const by = ev.damageSource?.damagingEntity;
  if (by?.typeId !== FLY || ev.damageSource.cause !== EntityDamageCause.entityAttack) return;
  try {
    by.playAnimation(NIBBLE_MOVE);
  } catch {}
});

world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity?.typeId !== FLY) return;
  try {
    sound(ev.deadEntity, "mob.bee.hurt", { volume: 0.5, pitch: 1.9 });
  } catch {}
});

// /scriptevent ants:flies on | off | now      (now = bring a swarm to something smelly near you right away)
addCommand("flies", (player, words) => {
  if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:flies_off", !enabled);
    tell(player, `Flies are ${enabled ? "on" : "off"}.`);
  } else if (words[0] === "now") {
    const why = {};
    const made = tryPlayer(player, true, why);
    console.warn(`@@FLIES made=${made} misses=${JSON.stringify(why)}`); // (a note for tests, not an error)
    console.warn("@@END");
    if (!made) tell(player, `No flies: ${Object.keys(why).join(", ").replace(/_/g, " ")}.`);
  } else {
    tell(player, "flies: on | off | now");
  }
});

// /scriptevent ants:debug flyset CHANCE 1      change one of the F or SMELL numbers above until the world is closed
// /scriptevent ants:debug flyset nibble        the flies at your food pile nibble it right now
addDebugCommand("flyset", (player, words) => {
  if (words[0] === "nibble") {
    const queen = queenOf(player);
    if (queen) nibble(queen, player);
    return;
  }
  const table = words[0] in F ? F : words[0] in SMELL ? SMELL : undefined;
  if (table && Number.isFinite(Number(words[1]))) table[words[0]] = Number(words[1]);
});

addDebug("flies", (player) => {
  const smells = smellsNear(player.dimension, player.location);
  const count = {};
  for (const s of smells) count[s.what] = (count[s.what] ?? 0) + 1;
  return {
    on: enabled,
    F,
    SMELL,
    floor: RAIDS.FOOD_FLOOR,
    seen: player.getDynamicProperty("ants:fly_seen") === true, // has this player had the hint yet
    near: player.dimension.getEntities({ type: FLY, location: player.location, maxDistance: F.CAP_RANGE }).length,
    smells: count,
    log: log.slice(-6),
    nibbles: nibbles.slice(-6),
    bites: bites.slice(-6),
  };
});

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:flies_off") !== true;
});
