// End Skeletons: they climb up into the Voidwood canopy, hang from the
// leaves and vines, slide along above you, then drop down to surprise you!
// Also: arrows shot from an End Bow make whatever they hit float up.
import { world, system } from "@minecraft/server";

const SKELETON = "endx:end_skeleton";
// Blocks an End Skeleton can hang from.
const HOLDS = new Set(["endx:voidwood_leaves", "endx:voidwood_log", "endx:void_vine"]);
const SLIDE_SPEED = 0.18; // blocks per tick (about 3.6 blocks per second)
const NOTICE_RANGE = 24; // how far away (sideways) it notices you
const DROP_RANGE = 0.7; // how close to being right above you before it drops
const EDGE_DROP_RANGE = 3; // if stuck at the canopy edge, drop when you're this close
const CLIMB_SEARCH = 14; // how high it looks for a canopy to climb into
const RECLIMB_RANGE = 20; // goes back up to hide when no player is this close
const DIMENSIONS = ["the_end", "overworld", "nether"];
const BAIT_TAG = "endx_bait"; // test-only: entities with this tag are treated like players
const DEBUG_TAG = "endx_debug"; // skeletons with this tag log what they're doing

const isValid = (e) => (typeof e.isValid === "function" ? e.isValid() : e.isValid);

function blockAt(dim, x, y, z) {
  try {
    return dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
  } catch {
    return undefined; // unloaded or outside the world
  }
}

const isHold = (dim, x, y, z) => HOLDS.has(blockAt(dim, x, y, z)?.typeId);

function isOpen(dim, x, y, z) {
  const b = blockAt(dim, x, y, z);
  return b !== undefined && (b.isAir || b.typeId === "endx:void_vine");
}

// Can a skeleton with its feet at (x, feetY, z) hang here?
// Its body needs open space and its hands need something to grab just above its head.
function canHang(dim, x, feetY, z) {
  if (!isOpen(dim, x, feetY, z) || !isOpen(dim, x, feetY + 1, z)) return false;
  for (let up = 2; up <= 3; up++) {
    if (isHold(dim, x, feetY + up, z)) return true;
  }
  return false;
}

function debug(e, msg) {
  if (e.hasTag(DEBUG_TAG)) {
    const l = e.location;
    console.warn(`[EndSkeleton] ${msg} at ${l.x.toFixed(1)} ${l.y.toFixed(1)} ${l.z.toFixed(1)}`);
  }
}

function setHanging(e, hanging) {
  e.triggerEvent(hanging ? "endx:start_hanging" : "endx:drop");
  e.setProperty("endx:hanging", hanging);
}

// Look straight up for the underside of a canopy and climb up to hang from it.
function tryClimb(e) {
  const dim = e.dimension;
  const { x, y, z } = e.location;
  const base = Math.floor(y);
  for (let up = 2; up <= CLIMB_SEARCH; up++) {
    const b = blockAt(dim, x, base + up, z);
    if (b === undefined) return false;
    if (HOLDS.has(b.typeId)) {
      const feetY = base + up - 2;
      if (feetY <= base || !canHang(dim, x, feetY, z)) return false;
      e.teleport({ x, y: feetY, z }, { keepVelocity: false });
      setHanging(e, true);
      debug(e, "climbed up to hang");
      return true;
    }
    if (!b.isAir) return false; // something solid in the way
  }
  return false;
}

function drop(e) {
  setHanging(e, false);
  e.dimension.playSound("mob.skeleton.say", e.location, { volume: 1.5, pitch: 0.7 });
  debug(e, "DROP!");
}

// Nearest player (or test bait) that is below the skeleton.
function findTarget(e) {
  const loc = e.location;
  const dim = e.dimension;
  const candidates = [
    ...dim.getPlayers({ location: loc, maxDistance: NOTICE_RANGE + CLIMB_SEARCH }),
    ...dim.getEntities({ tags: [BAIT_TAG], location: loc, maxDistance: NOTICE_RANGE + CLIMB_SEARCH }),
  ];
  let best;
  let bestDist = NOTICE_RANGE;
  for (const t of candidates) {
    const tl = t.location;
    if (tl.y > loc.y - 1) continue; // only ambush things below us
    const d = Math.hypot(tl.x - loc.x, tl.z - loc.z);
    if (d < bestDist) {
      best = t;
      bestDist = d;
    }
  }
  return best ? { target: best, dist: bestDist } : undefined;
}

function slide(e) {
  const dim = e.dimension;
  const loc = e.location;

  // If the canopy above got chopped away, fall.
  if (!canHang(dim, loc.x, loc.y, loc.z)) {
    drop(e);
    return;
  }
  const found = findTarget(e);
  if (!found) return;
  const { target, dist } = found;
  if (dist <= DROP_RANGE) {
    drop(e);
    return;
  }
  const tl = target.location;
  const step = Math.min(SLIDE_SPEED, dist);
  const dx = ((tl.x - loc.x) / dist) * step;
  const dz = ((tl.z - loc.z) / dist) * step;
  // Try moving diagonally, then along just one side, so it slides along canopy edges.
  for (const [mx, mz] of [[dx, dz], [dx, 0], [0, dz]]) {
    if ((mx !== 0 || mz !== 0) && canHang(dim, loc.x + mx, loc.y, loc.z + mz)) {
      e.teleport({ x: loc.x + mx, y: loc.y, z: loc.z + mz }, { facingLocation: tl, keepVelocity: false });
      return;
    }
  }
  // Stuck at the edge of the canopy: drop if the target is close enough anyway.
  if (dist <= EDGE_DROP_RANGE) drop(e);
}

function nearbyPlayer(e, range) {
  const loc = e.location;
  return (
    e.dimension.getPlayers({ location: loc, maxDistance: range }).length > 0 ||
    e.dimension.getEntities({ tags: [BAIT_TAG], location: loc, maxDistance: range }).length > 0
  );
}

let tick = 0;
system.runInterval(() => {
  tick++;
  for (const id of DIMENSIONS) {
    let skeletons;
    try {
      skeletons = world.getDimension(id).getEntities({ type: SKELETON });
    } catch {
      continue;
    }
    for (const e of skeletons) {
      try {
        if (tick % 10 === 0) debug(e, e.getProperty("endx:hanging") ? "hanging" : "on foot");
        if (e.getProperty("endx:hanging")) {
          slide(e);
        } else if (tick % 20 === 0 && !nearbyPlayer(e, RECLIMB_RANGE)) {
          tryClimb(e); // nobody around: sneak back up into the trees
        }
      } catch (err) {
        // entity may have died or unloaded this tick
      }
    }
  }
}, 1);

// New skeletons climb straight up into the canopy if there is one above them.
world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  if (entity.typeId === SKELETON) {
    system.run(() => {
      if (isValid(entity)) tryClimb(entity);
    });
  }
});

// Hitting a hanging skeleton knocks it down.
world.afterEvents.entityHurt.subscribe(
  ({ hurtEntity }) => {
    if (isValid(hurtEntity) && hurtEntity.getProperty("endx:hanging")) drop(hurtEntity);
  },
  { entityTypes: [SKELETON] }
);

// --- End Bow: arrows it shoots give a short burst of levitation ---
const endArrows = new Set();

world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  if (entity.typeId !== "minecraft:arrow") return;
  system.run(() => {
    if (!isValid(entity)) return;
    const owner = entity.getComponent("minecraft:projectile")?.owner;
    if (!owner || owner.typeId !== "minecraft:player") return;
    const held = owner.getComponent("minecraft:equippable")?.getEquipment("Mainhand");
    if (held?.typeId === "endx:end_bow") {
      endArrows.add(entity.id);
      system.runTimeout(() => endArrows.delete(entity.id), 200);
    }
  });
});

world.afterEvents.projectileHitEntity.subscribe((ev) => {
  try {
    if (!endArrows.has(ev.projectile.id)) return;
    const hit = ev.getEntityHit()?.entity;
    if (hit && isValid(hit)) {
      hit.addEffect("levitation", 40, { amplifier: 1, showParticles: true });
    }
  } catch {
    // arrow or target already gone
  }
});
