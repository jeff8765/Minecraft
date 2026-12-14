// Wild ants: little groups of ants that turn up on open ground near players, so the world
// feels alive (and a bit dangerous: wild ants fight every ant that is not their own kind).
// Spawn rules don't work well for this, so the script places them.
import { world, system } from "@minecraft/server";
import { SPECIES } from "./species.js";
import { later, dist } from "./util.js";
import { nestOf } from "./colony.js";
import { addCommand } from "./commands.js";

// ---- things you can tune -------------------------------------------------------------
const EVERY_TICKS = 400; // try every 20 seconds...
const CHANCE = 0.3; // ...and 3 times in 10 a group really appears
const NEARBY_CAP = 8; // never more wild ants than this within 48 blocks of a player
const GROUP_MIN = 2, GROUP_MAX = 4;
const NEAR = 16, FAR = 28; // how far from the player a group appears
const KEEP_AWAY_FROM_NEST = 20; // wild ants don't appear this close to your own nest
const GROUND = [
  "grass_block", "dirt", "coarse_dirt", "podzol", "sand", "red_sand", "moss_block", "mud", "rooted_dirt", "gravel",
  "mycelium", "dirt_path", "farmland", "packed_mud", "stone", "sandstone", "terracotta",
];
// ---------------------------------------------------------------------------------------

let enabled = true;

function surface(dim, x, z, nearY) {
  // the top solid block under open sky-ish air, looking down from a bit above the player
  try {
    const hit = dim.getBlockFromRay({ x: x + 0.5, y: nearY + 24, z: z + 0.5 }, { x: 0, y: -1, z: 0 }, {
      maxDistance: 48, includePassableBlocks: false, includeLiquidBlocks: true });
    const block = hit?.block;
    if (!block || !GROUND.includes(block.typeId.replace("minecraft:", ""))) return undefined;
    const above = block.above();
    if (!above || above.isLiquid) return undefined;
    return { x: x + 0.5, y: block.y + 1, z: z + 0.5 };
  } catch {
    return undefined;
  }
}

/** Put a group of wild ants of one kind near a spot. Returns how many appeared. */
export function spawnWildGroup(dim, at, kind, count) {
  let made = 0;
  for (let i = 0; i < count; i++) {
    try {
      // (the spawn event replaces the "random kind" one, so the whole group is one kind)
      dim.spawnEntity("ants:ant", { x: at.x + (Math.random() - 0.5) * 2, y: at.y, z: at.z + (Math.random() - 0.5) * 2 },
        { spawnEvent: `ants:wild_${kind.key}` });
      made++;
    } catch {}
  }
  return made;
}

/** Try once to place a group near the player. Returns how many ants appeared; why[reason] counts misses. */
function tryGroup(player, why = {}) {
  const miss = (reason) => {
    why[reason] = (why[reason] ?? 0) + 1;
    return 0;
  };
  const dim = player.dimension;
  if (dim.id !== "minecraft:overworld") return miss("not_overworld");
  const wild = dim.getEntities({ type: "ants:ant", families: ["ant_wild"], location: player.location, maxDistance: 48 });
  if (wild.length >= NEARBY_CAP) return miss("enough_already");
  const angle = Math.random() * Math.PI * 2;
  const far = NEAR + Math.random() * (FAR - NEAR);
  const x = Math.floor(player.location.x + Math.cos(angle) * far);
  const z = Math.floor(player.location.z + Math.sin(angle) * far);
  const at = surface(dim, x, z, player.location.y);
  if (!at) return miss("no_open_ground");
  if (Math.abs(at.y - player.location.y) > 12) return miss("too_high_or_low");
  const nest = nestOf(player);
  if (nest && nest.dimension.id === dim.id && dist({ ...nest.location, y: at.y }, at) < KEEP_AWAY_FROM_NEST) return miss("near_nest");
  const kind = SPECIES[Math.floor(Math.random() * SPECIES.length)];
  const count = GROUP_MIN + Math.floor(Math.random() * (GROUP_MAX - GROUP_MIN + 1));
  return spawnWildGroup(dim, at, kind, Math.min(count, NEARBY_CAP - wild.length)) || miss("spawn_failed");
}

system.runInterval(() => {
  if (!enabled) return;
  for (const player of world.getAllPlayers()) {
    try {
      if (Math.random() < CHANCE) tryGroup(player);
    } catch {}
  }
}, EVERY_TICKS);

// /scriptevent ants:wild on | off | now       (now = try to place a group near you right away)
addCommand("wild", (player, words) => {
  if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:wild_off", !enabled);
  } else if (words[0] === "now") {
    let made = 0;
    const why = {};
    for (let i = 0; i < 12 && !made; i++) made = tryGroup(player, why);
    console.warn(`@@WILD made=${made} misses=${JSON.stringify(why)}`); // (a note for tests, not an error)
  }
});

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:wild_off") !== true;
});
