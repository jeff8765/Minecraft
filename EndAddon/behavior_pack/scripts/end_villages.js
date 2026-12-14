// End Villages: bring villages to life, and let players build Endurn Golems.
//
// 1. Village Hearts. Each End Village house has a hidden "Village Heart" block in its floor
//    (it looks just like Endurn Bricks). The first time it ticks, it spawns an End Villager
//    (or an Endurn Golem in the village square) and turns into plain Endurn Bricks.
// 2. Build an Endurn Golem like an iron golem: a T of 4 Blocks of Endurn with a carved
//    pumpkin (or jack o'lantern) on top.
import { world, system, BlockVolume } from "@minecraft/server";
import { noteVillageNear } from "./sites.js";

const HEARTS = {
  "endx:villager_heart": "endx:end_villager",
  "endx:golem_heart": "endx:endurn_golem",
};
const ENDURN_BLOCK = "endx:endurn_block";
const PUMPKINS = new Set(["minecraft:carved_pumpkin", "minecraft:lit_pumpkin"]);

// Can a mob stand in this block? (air, or a carpet lying on the floor)
function isClear(block) {
  return block !== undefined && (block.isAir || block.typeId.endsWith("_carpet"));
}

function wakeHeart(block) {
  const mob = HEARTS[block.typeId];
  if (!mob) return;
  const dim = block.dimension;
  // Find standing room (2 open blocks) just above the heart.
  let spot;
  for (let up = 1; up <= 4 && !spot; up++) {
    const feet = block.offset({ x: 0, y: up, z: 0 });
    const head = block.offset({ x: 0, y: up + 1, z: 0 });
    if (isClear(feet) && isClear(head)) spot = feet.location;
  }
  const heartLoc = block.location;
  block.setType("endx:endurn_bricks");
  // Remember this village so the End Finder can take you back here instantly.
  system.run(() => noteVillageNear(dim, heartLoc));
  if (!spot) return;
  try {
    dim.spawnEntity(mob, { x: spot.x + 0.5, y: spot.y, z: spot.z + 0.5 });
  } catch (e) {
    console.warn(`[EndVillages] could not spawn ${mob}: ${e}`);
  }
}

// Backup wake-up: a heart's own timer doesn't always start in naturally generated villages,
// so every 2 seconds wake any hearts within 32 blocks of a player in The End.
const HEART_TYPES = Object.keys(HEARTS);
system.runInterval(() => {
  const end = world.getDimension("the_end");
  const watchers = [...world.getPlayers({ dimension: end }), ...end.getEntities({ tags: ["endx_bait"] })]; // endx_bait: for tests
  for (const watcher of watchers) {
    const dim = end;
    const p = watcher.location;
    const y1 = Math.max(0, Math.floor(p.y) - 16);
    const y2 = Math.min(255, Math.floor(p.y) + 16);
    try {
      const vol = new BlockVolume({ x: Math.floor(p.x) - 32, y: y1, z: Math.floor(p.z) - 32 }, { x: Math.floor(p.x) + 32, y: y2, z: Math.floor(p.z) + 32 });
      for (const loc of dim.getBlocks(vol, { includeTypes: HEART_TYPES }, true).getBlockLocationIterator()) {
        const b = dim.getBlock(loc);
        if (b) wakeHeart(b);
      }
    } catch {
      // part of the area isn't loaded yet; try again next time
    }
  }
}, 40);

system.beforeEvents.startup.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent("endx:village_heart", {
    onTick: (e) => wakeHeart(e.block),
    onRandomTick: (e) => wakeHeart(e.block),
  });
});

// --- Build-a-golem ---
function tryBuildGolem(head) {
  const at = (x, y, z) => {
    try {
      return head.offset({ x, y, z });
    } catch {
      return undefined;
    }
  };
  const isEndurn = (b) => b?.typeId === ENDURN_BLOCK;
  const body = at(0, -1, 0);
  const legs = at(0, -2, 0);
  if (!isEndurn(body) || !isEndurn(legs)) return false;
  // Arms can stick out east-west or north-south.
  for (const [dx, dz] of [[1, 0], [0, 1]]) {
    const a = at(dx, -1, dz);
    const b = at(-dx, -1, -dz);
    if (isEndurn(a) && isEndurn(b)) {
      for (const blk of [head, body, legs, a, b]) blk.setType("minecraft:air");
      const l = legs.location;
      head.dimension.spawnEntity("endx:endurn_golem", { x: l.x + 0.5, y: l.y, z: l.z + 0.5 });
      return true;
    }
  }
  return false;
}

world.afterEvents.playerPlaceBlock.subscribe((ev) => {
  const b = ev.block;
  if (PUMPKINS.has(b.typeId)) {
    tryBuildGolem(b);
  } else if (b.typeId === ENDURN_BLOCK) {
    // The pumpkin may already be on top if the arms were placed last: check nearby pumpkins.
    for (const [x, y, z] of [[0, 1, 0], [0, 2, 0], [1, 1, 0], [-1, 1, 0], [0, 1, 1], [0, 1, -1]]) {
      try {
        const p = b.offset({ x, y, z });
        if (p && PUMPKINS.has(p.typeId) && tryBuildGolem(p)) return;
      } catch {
        // outside the world
      }
    }
  }
});
