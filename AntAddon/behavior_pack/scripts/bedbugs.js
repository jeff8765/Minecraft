// Bedbugs: little rusty-red bugs that live in beds and crawl out to bite.
//
// Which beds: beds in villages (a villager lives within B.HOME blocks) and the beds in a restaurant's
// staff room (its cook is that close). A bed somebody put in their own house far from a village stays clean.
// When: every B.EVERY seconds, for every player, a chance (B.NIGHT at night, B.DAY by day) that one bug
// crawls out of one of those beds within B.REACH blocks. Never more than B.CAP bugs round a player, or
// B.PER_BED round one bed, and none on Peaceful or with mob spawning switched off.
// The bug itself (how it moves, bites, climbs walls, wanders off) is made by tools/ants/bedbugs_gen.py.
// It counts as a monster: colony ants fight it, and an ant that beats one gets Ant Points.
import { world, system, BlockVolume } from "@minecraft/server";
import { tell, sound, particle } from "./util.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";

// ---- things you can tune ----------------------------------------------------------------
export const B = {
  EVERY: 10, // seconds between looks round each player
  NIGHT: 0.4, // chance a bug crawls out at each look, at night...
  DAY: 0.08, // ...and by day
  REACH: 20, // blocks: beds this far from the player (sideways) can let a bug out...
  HIGH: 8, // ...and this far up or down
  CAP: 4, // never more bedbugs than this within 32 blocks of a player
  PER_BED: 2, // ...or within 6 blocks of one bed
  HOME: 24, // blocks: a bed is a village (or restaurant) bed if a villager (or a cook) is this close
  NOT_RIGHT_ON: 1.5, // blocks: no bug pops out of a bed a player is standing on (or lying in)
};
const BUG = "ants:bedbug";
const HOSTS = ["minecraft:villager_v2", "minecraft:villager", "ants:cook"];
const OVERWORLD = "minecraft:overworld";
// ---------------------------------------------------------------------------------------

let enabled = true;
const log = []; // the last few bugs: { x, y, z, host, night }

const isNight = () => world.getTimeOfDay() >= 13000 && world.getTimeOfDay() < 23000;
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
}
const middle = (b) => ({ x: b.location.x + 0.5, y: b.location.y + 0.5, z: b.location.z + 0.5 });

/** Every bed near a place, once each (its pillow end). */
function bedsNear(dim, loc) {
  const x = Math.floor(loc.x), y = Math.floor(loc.y), z = Math.floor(loc.z);
  const lo = { x: x - B.REACH, y: Math.max(dim.heightRange.min, y - B.HIGH), z: z - B.REACH };
  const hi = { x: x + B.REACH, y: Math.min(dim.heightRange.max - 1, y + B.HIGH), z: z + B.REACH };
  const out = [];
  try {
    for (const p of dim.getBlocks(new BlockVolume(lo, hi), { includeTypes: ["minecraft:bed"] }, true).getBlockLocationIterator()) {
      const bed = blockAt(dim, p);
      if (bed?.permutation.getState("head_piece_bit")) out.push(bed);
    }
  } catch {}
  return out;
}

/** Who makes this a bedbug bed: "minecraft:villager_v2", "ants:cook", ... or undefined. */
function hostOf(bed) {
  for (const type of HOSTS) {
    try {
      if (bed.dimension.getEntities({ type, location: middle(bed), maxDistance: B.HOME, closest: 1 }).length) return type;
    } catch {}
  }
  return undefined;
}

/** A bug crawls out of this bed. Returns the bug (or undefined). */
export function crawlOut(bed) {
  const dim = bed.dimension;
  const at = { x: bed.location.x + 0.5, y: bed.location.y + 0.6, z: bed.location.z + 0.5 };
  let bug;
  try {
    bug = dim.spawnEntity(BUG, at);
  } catch {
    return undefined;
  }
  particle(dim, "minecraft:basic_crit_particle", at);
  sound(bug, "mob.silverfish.step", { pitch: 1.6 });
  return bug;
}

function hint(player, bed) {
  if (player.getDynamicProperty("ants:bedbug_seen")) return;
  const far = Math.hypot(bed.location.x + 0.5 - player.location.x, bed.location.z + 0.5 - player.location.z);
  if (far > 24) return;
  player.setDynamicProperty("ants:bedbug_seen", true);
  tell(player, "§cA bedbug crawled out of a bed!§r Bedbugs live in village beds and restaurant beds and come out mostly at night. They bite, but beat one and you get Ant Points.");
}

/** Try once to let a bug out near this player. force = skip the chance (for the "now" command). Returns 1 or 0; why[reason] counts misses. */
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
  if (dim.getEntities({ type: BUG, location: player.location, maxDistance: 32 }).length >= B.CAP) return miss("enough_already");
  const beds = bedsNear(dim, player.location);
  if (!beds.length) return miss("no_bed");
  for (let i = beds.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [beds[i], beds[j]] = [beds[j], beds[i]];
  }
  let reason = "no_village_bed";
  for (const bed of beds) {
    const above = blockAt(dim, { x: bed.location.x, y: bed.location.y + 1, z: bed.location.z });
    if (!above?.isAir) {
      reason = "bed_covered";
      continue;
    }
    if (world.getAllPlayers().some((p) => p.dimension.id === dim.id && Math.hypot(p.location.x - (bed.location.x + 0.5), p.location.y - bed.location.y, p.location.z - (bed.location.z + 0.5)) < B.NOT_RIGHT_ON)) {
      reason = "player_on_bed";
      continue;
    }
    const host = hostOf(bed);
    if (!host) continue;
    if (dim.getEntities({ type: BUG, location: middle(bed), maxDistance: 6 }).length >= B.PER_BED) {
      reason = "bed_full";
      continue;
    }
    const bug = crawlOut(bed);
    if (!bug) return miss("spawn_failed");
    log.push({ x: bed.location.x, y: bed.location.y, z: bed.location.z, host, night, tick: system.currentTick });
    if (log.length > 12) log.shift();
    hint(player, bed);
    return 1;
  }
  return miss(reason);
}

system.runInterval(() => {
  if (!enabled) return;
  for (const player of world.getAllPlayers()) {
    try {
      tryPlayer(player);
    } catch (e) {
      console.warn(`[ants] bedbugs failed: ${e}`);
    }
  }
}, B.EVERY * 20);

// /scriptevent ants:bedbugs on | off | now      (now = let a bug out of a bed near you right away, if there is a village or restaurant bed)
addCommand("bedbugs", (player, words) => {
  if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:bedbugs_off", !enabled);
    tell(player, `Bedbugs are ${enabled ? "on" : "off"}.`);
  } else if (words[0] === "now") {
    const why = {};
    const made = tryPlayer(player, true, why);
    console.warn(`@@BEDBUGS made=${made} misses=${JSON.stringify(why)}`); // (a note for tests, not an error)
    console.warn("@@END");
    if (!made) tell(player, `No bedbug: ${Object.keys(why).join(", ").replace(/_/g, " ")}.`);
  } else {
    tell(player, "bedbugs: on | off | now");
  }
});

// /scriptevent ants:debug bset NIGHT 1      change one of the B numbers above until the world is closed
addDebugCommand("bset", (player, words) => {
  if (words[0] in B && Number.isFinite(Number(words[1]))) B[words[0]] = Number(words[1]);
});

addDebug("bedbugs", (player) => ({
  on: enabled,
  B,
  night: isNight(),
  near: player.dimension.getEntities({ type: BUG, location: player.location, maxDistance: 32 }).length,
  beds: bedsNear(player.dimension, player.location).map((b) => [b.location.x, b.location.y, b.location.z, hostOf(b) ?? null]),
  log: log.slice(-6),
}));

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:bedbugs_off") !== true;
});
