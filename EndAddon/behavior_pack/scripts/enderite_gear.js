// Enderite gear: the "ender" metal lets you do a few enderman tricks.
//   - Enderite Sword:   use it (right-click / hold the screen) to BLINK to where you're looking.
//   - Enderite Pickaxe: whatever you mine warps straight to your feet (handy over the void!).
//   - Enderite Helmet:  you can see in the dark while you wear it.
//   - Enderite Boots:   if you fall into the void, they pull you back to the last place you stood.
import { world, system } from "@minecraft/server";

const SWORD = "endx:enderite_sword";
const PICKAXE = "endx:enderite_pickaxe";
const HELMET = "endx:enderite_helmet";
const BOOTS = "endx:enderite_boots";

// --- numbers you can change ---
const BLINK_RANGE = 10; // how many blocks the sword can blink
const BLINK_DROP = 4; // how far below where you're looking it searches for ground to land on
const BLINK_COOLDOWN = 40; // ticks between blinks (20 ticks = 1 second)
const BLINK_COST = 1; // sword durability used by each blink
const RESCUE_DEPTH = 1; // how far below the bottom of the world you fall before the boots save you
// (keep it small: in The End the void starts to hurt only about 16 blocks below the bottom)
const RESCUE_COST = 25; // boot durability used by each rescue
const POCKET_REACH = 1.5; // how close to the mined block a drop must be for the pickaxe to warp it

const isValid = (e) => (typeof e.isValid === "function" ? e.isValid() : e.isValid);

function blockAt(dim, x, y, z) {
  try {
    return dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
  } catch {
    return undefined; // unloaded or outside the world
  }
}

const DOWN = { x: 0, y: -1, z: 0 };
const UP = { x: 0, y: 1, z: 0 };

// Looks straight down from a point for something solid to stand on (grass, vines and
// water don't count). Returns the place your feet would go, or undefined if there's nothing.
function groundBelow(dim, x, y, z, reach) {
  try {
    const hit = dim.getBlockFromRay({ x, y, z }, DOWN, { maxDistance: reach, includeLiquidBlocks: false, includePassableBlocks: false });
    return hit ? { x, y: hit.block.location.y + 1, z } : undefined;
  } catch {
    return undefined; // unloaded or outside the world
  }
}

// Is there room for a player to stand with their feet here? (no blocks, water or lava in the way)
function hasRoom(dim, spot) {
  try {
    const feet = blockAt(dim, spot.x, spot.y + 0.05, spot.z);
    if (!feet || feet.isLiquid) return false;
    const bump = dim.getBlockFromRay({ x: spot.x, y: spot.y + 0.05, z: spot.z }, UP, { maxDistance: 1.8, includeLiquidBlocks: true, includePassableBlocks: false });
    return bump === undefined;
  } catch {
    return false;
  }
}

// Is this still a good place to stand: solid ground right under it and room above?
function isSafeSpot(dim, spot) {
  return groundBelow(dim, spot.x, spot.y + 0.5, spot.z, 1) !== undefined && hasRoom(dim, spot);
}

const isCreative = (player) => {
  const mode = String(player.getGameMode()).toLowerCase();
  return mode === "creative" || mode === "spectator";
};

// A little puff of purple enderman sparkles and the teleport "vwoop" sound.
function enderPuff(dim, loc, pitch = 1) {
  try {
    for (const dy of [0.2, 1, 1.7]) dim.spawnParticle("minecraft:mob_portal", { x: loc.x, y: loc.y + dy, z: loc.z });
    dim.playSound("mob.endermen.portal", loc, { volume: 0.8, pitch });
  } catch {
    // too far away to show; never mind
  }
}

// Use up some of an item's durability, but never break it: it stops at 1 use left.
// Returns the item to put back, or undefined if nothing changed.
function wear(item, amount) {
  const dur = item.getComponent("minecraft:durability");
  if (!dur) return undefined;
  const newDamage = Math.min(dur.damage + amount, dur.maxDurability - 1);
  if (newDamage <= dur.damage) return undefined;
  dur.damage = newDamage;
  return item;
}

function usesLeft(item) {
  const dur = item.getComponent("minecraft:durability");
  return dur ? dur.maxDurability - dur.damage : 0;
}

// ---------------------------------------------------------------- Enderite Sword: blink
// Finds a safe place to land along the line you're looking down. It never picks thin air:
// there must be solid ground under your feet, so a blink can't drop you into the void.
function findBlinkSpot(player) {
  const dim = player.dimension;
  const head = player.getHeadLocation();
  const dir = player.getViewDirection();
  let reach = BLINK_RANGE;
  let hit;
  try {
    hit = player.getBlockFromViewDirection({ maxDistance: BLINK_RANGE, includeLiquidBlocks: false, includePassableBlocks: false });
  } catch {
    hit = undefined;
  }
  if (hit) {
    const b = hit.block.location;
    if (hit.face === "Up") {
      // Looking at the top of a block: land on it.
      const spot = { x: b.x + 0.5, y: b.y + 1, z: b.z + 0.5 };
      if (hasRoom(dim, spot)) return spot;
    } else if (hit.face !== "Down" && blockAt(dim, b.x, b.y + 1, b.z)?.isAir && blockAt(dim, b.x, b.y + 2, b.z)?.isAir) {
      // Looking at the side of a block with nothing on top of it: hop up onto it.
      return { x: b.x + 0.5, y: b.y + 1, z: b.z + 0.5 };
    }
    // Otherwise stop just in front of the block (blinks never go through walls).
    reach = Math.min(BLINK_RANGE, distanceToFace(head, dir, b, hit.face) - 0.4);
  }
  // Walk back from the far end of the line towards you until there's ground to stand on.
  for (let d = reach; d >= 2; d -= 0.5) {
    const x = Math.floor(head.x + dir.x * d) + 0.5;
    const z = Math.floor(head.z + dir.z * d) + 0.5;
    const spot = groundBelow(dim, x, head.y + dir.y * d, z, BLINK_DROP + 1.7);
    if (spot && hasRoom(dim, spot)) return spot;
  }
  return undefined;
}

// How far along your line of sight the face of a block is.
function distanceToFace(head, dir, b, face) {
  const walls = {
    Up: ["y", b.y + 1], Down: ["y", b.y], East: ["x", b.x + 1], West: ["x", b.x], South: ["z", b.z + 1], North: ["z", b.z],
  };
  const [axis, wall] = walls[face] ?? ["y", b.y];
  if (Math.abs(dir[axis]) > 0.001) return (wall - head[axis]) / dir[axis];
  return Math.hypot(b.x + 0.5 - head.x, b.y + 0.5 - head.y, b.z + 0.5 - head.z) - 1;
}

const lastBlink = new Map(); // player id -> the tick they last blinked

function blink(player) {
  const now = system.currentTick;
  if (now - (lastBlink.get(player.id) ?? -1000) < BLINK_COOLDOWN) return;
  const from = player.location;
  const spot = findBlinkSpot(player);
  if (!spot || Math.hypot(spot.x - from.x, spot.y - from.y, spot.z - from.z) < 1.5) {
    lastBlink.set(player.id, now - BLINK_COOLDOWN + 10); // try again in half a second
    player.onScreenDisplay.setActionBar("§5Nowhere safe to blink to!");
    return;
  }
  lastBlink.set(player.id, now);
  const dim = player.dimension;
  enderPuff(dim, from);
  player.teleport(spot, { keepVelocity: false });
  enderPuff(dim, spot, 1.2);
  const hand = player.getComponent("minecraft:equippable");
  const sword = hand?.getEquipment("Mainhand");
  if (sword?.typeId !== SWORD) return;
  try {
    sword.getComponent("minecraft:cooldown")?.startCooldown(player); // shows the cooldown on the sword icon
  } catch {}
  if (!isCreative(player)) {
    const worn = wear(sword, BLINK_COST);
    if (worn) hand.setEquipment("Mainhand", worn);
  }
}

world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== SWORD) return;
  try {
    blink(ev.source);
  } catch (e) {
    console.warn(`[Enderite] blink failed: ${e}`);
  }
});

// ---------------------------------------------------------------- Enderite Pickaxe: ender pocket
// The things a block drops (and its XP) warp to your feet instead of falling away.
world.afterEvents.playerBreakBlock.subscribe((ev) => {
  if (ev.itemStackBeforeBreak?.typeId !== PICKAXE) return;
  const { player, dimension } = ev;
  const b = ev.block.location;
  const center = { x: b.x + 0.5, y: b.y + 0.5, z: b.z + 0.5 };
  const pull = () => {
    try {
      if (!isValid(player) || player.dimension.id !== dimension.id) return;
      let moved = 0;
      for (const type of ["minecraft:item", "minecraft:xp_orb"]) {
        for (const drop of dimension.getEntities({ type, location: center, maxDistance: POCKET_REACH })) {
          drop.teleport(player.location, { keepVelocity: false });
          moved++;
        }
      }
      if (moved) dimension.spawnParticle("minecraft:mob_portal", center);
    } catch {
      // the block was too far away or the drops are already gone
    }
  };
  pull(); // drops that are already there...
  system.runTimeout(pull, 1); // ...and any that pop out a moment later
  try {
    wearPickaxe(player);
  } catch (e) {
    console.warn(`[Enderite] pickaxe wear failed: ${e}`);
  }
});

// The game doesn't wear out add-on pickaxes by itself, so we do it here: 1 durability per
// block, the Unbreaking enchantment helps like normal, and at 0 it breaks like any other tool.
function wearPickaxe(player) {
  if (isCreative(player)) return;
  const hand = player.getComponent("minecraft:equippable");
  const pick = hand?.getEquipment("Mainhand");
  if (pick?.typeId !== PICKAXE) return;
  const dur = pick.getComponent("minecraft:durability");
  if (!dur) return;
  const unbreaking = pick.getComponent("minecraft:enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
  if (Math.random() >= 1 / (unbreaking + 1)) return; // Unbreaking saved it this time
  if (dur.damage >= dur.maxDurability) {
    hand.setEquipment("Mainhand", undefined);
    player.dimension.playSound("random.break", player.location);
    return;
  }
  dur.damage += 1;
  hand.setEquipment("Mainhand", pick);
}

// ---------------------------------------------------------------- Enderite Helmet + Boots
const safeSpots = new Map(); // player id -> the last few places they stood on solid ground (newest first)
const rescueFailed = new Map(); // player id -> the tick a rescue last found nowhere to go
const helmetGlow = new Set(); // player ids whose night vision came from the helmet
const SPOT_KEY = "endx:enderite_safe_spot"; // saved on the player so it survives leaving the game
const NIGHT_VISION = "night_vision";

// Remember where the player is standing, if it's proper solid ground.
function rememberSpot(player) {
  if (!player.isOnGround) return;
  const dim = player.dimension;
  const l = player.location;
  let spots = safeSpots.get(player.id);
  if (!spots) safeSpots.set(player.id, (spots = []));
  const newest = spots[0];
  if (newest && newest.dim === dim.id && Math.hypot(newest.x - l.x, newest.y - l.y, newest.z - l.z) < 3) return;
  if (!isSafeSpot(dim, l)) return; // e.g. leaning out over an edge
  spots.unshift({ dim: dim.id, x: l.x, y: l.y, z: l.z });
  spots.length = Math.min(spots.length, 4);
  player.setDynamicProperty(SPOT_KEY, JSON.stringify(spots[0]));
}

// If none of the remembered spots is still there, look for the top of the ground right next
// to one instead. (This is what saves you when you dig straight down through an island:
// every place you stood in the hole is gone, but the rim of the hole is still there.)
const NEXT_TO = [];
for (let dx = -2; dx <= 2; dx++) for (let dz = -2; dz <= 2; dz++) NEXT_TO.push([dx, dz]);
NEXT_TO.sort((a, b) => a[0] ** 2 + a[1] ** 2 - (b[0] ** 2 + b[1] ** 2));

function groundNear(dim, spot) {
  const { min, max } = dim.heightRange;
  for (const [dx, dz] of NEXT_TO) {
    const top = groundBelow(dim, Math.floor(spot.x + dx) + 0.5, max - 1, Math.floor(spot.z + dz) + 0.5, max - min);
    if (top && hasRoom(dim, top)) return top;
  }
  return undefined;
}

// The boots' trick: back to the newest remembered spot that is still solid ground.
function rescue(player, boots, feet) {
  const dim = player.dimension;
  let spots = safeSpots.get(player.id);
  if (!spots || spots.length === 0) {
    try {
      spots = [JSON.parse(player.getDynamicProperty(SPOT_KEY) ?? "null")].filter(Boolean);
    } catch {
      spots = [];
    }
  }
  spots = spots.filter((s) => s.dim === dim.id);
  let spot = spots.find((s) => isSafeSpot(dim, s));
  for (let i = 0; !spot && i < spots.length; i++) spot = groundNear(dim, spots[i]);
  if (!spot) {
    rescueFailed.set(player.id, system.currentTick); // nowhere to go; don't keep searching all the way down
    return false;
  }
  player.teleport({ x: spot.x, y: spot.y + 0.1, z: spot.z }, { keepVelocity: false });
  player.addEffect("slow_falling", 60, { showParticles: false }); // a soft landing, just in case
  enderPuff(dim, spot, 0.8);
  const worn = wear(boots, RESCUE_COST);
  if (worn) feet.setEquipment("Feet", worn);
  const left = usesLeft(worn ?? boots);
  player.sendMessage(
    left > RESCUE_COST
      ? "§dYour Enderite Boots pulled you out of the void!"
      : "§dYour Enderite Boots pulled you out of the void! §cThey are nearly worn out - fix them with an Enderite Ingot on an anvil."
  );
  return true;
}

function bootsTick(player, gear) {
  const boots = gear.getEquipment("Feet");
  if (boots?.typeId !== BOOTS) return;
  if (isCreative(player)) return;
  const bottom = player.dimension.heightRange.min;
  if (player.location.y >= bottom - RESCUE_DEPTH) {
    if (player.location.y >= bottom) rememberSpot(player);
    return;
  }
  if (usesLeft(boots) <= 1) return; // worn out: no more rescues until they're repaired
  if (system.currentTick - (rescueFailed.get(player.id) ?? -1000) < 100) return; // already tried on this fall
  rescue(player, boots, gear);
}

function helmetTick(player, gear) {
  const wearing = gear.getEquipment("Head")?.typeId === HELMET;
  const effect = player.getEffect(NIGHT_VISION);
  if (wearing) {
    // Top it up before it gets low (night vision flickers in its last 10 seconds).
    if (!effect || effect.duration < 220) {
      player.addEffect(NIGHT_VISION, 320, { showParticles: false });
      helmetGlow.add(player.id);
    }
  } else if (helmetGlow.delete(player.id)) {
    // Helmet came off: switch off the night vision we gave (a longer potion effect is left alone).
    if (effect && effect.duration <= 320) player.removeEffect(NIGHT_VISION);
  }
}

let gearTick = 0;
system.runInterval(() => {
  gearTick++;
  for (const player of world.getAllPlayers()) {
    try {
      const gear = player.getComponent("minecraft:equippable");
      if (!gear) continue;
      bootsTick(player, gear); // every 2 ticks, so even the fastest fall is caught in time
      if (gearTick % 10 === 0) helmetTick(player, gear); // once a second is plenty
    } catch {
      // the player left or is between dimensions; try again next time
    }
  }
}, 2);

world.afterEvents.playerLeave.subscribe((ev) => {
  safeSpots.delete(ev.playerId);
  rescueFailed.delete(ev.playerId);
  helmetGlow.delete(ev.playerId);
  lastBlink.delete(ev.playerId);
});
