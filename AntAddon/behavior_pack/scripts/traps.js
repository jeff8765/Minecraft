// Nest traps: four more rows on the Ant Shop's "Defenses" page (next to the door and the walls, defenses.js).
// The first three are things real ants do:
//
//   STICKY TRAPS (Sticky Sap -> Honey Glue -> Spider Silk). A puddle of goo on every step of the nest tunnel.
//   You and your ants walk through it as if it was not there; an enemy standing in it is slowed down, and
//   Spider Silk also holds it completely still for a moment when it first steps in.
//
//   ACID SPRAYERS (Acid Squirter -> Acid Sprayer -> Acid Cannon). Wood ants spray formic acid at whatever
//   attacks their nest. Acid tanks on the mound beside the nest hole (one, then two) squirt at enemies on
//   the ground round the nest: raiders, rival ants and monsters. Never at you, your ants, wild ants,
//   villagers or animals. Later levels reach further, sting (Poison) and splash everyone near the target.
//
//   PEBBLE TRAPS (Pebble Drop -> Rock Drop -> Boulder Drop). Desert ants drop little stones on enemies at
//   their nest hole. Pockets of stones in the tunnel ceiling over the two steps in front of the door: an
//   enemy under one gets the stones on its head and is too dizzy to move or chew the door for a moment.
//   A pocket fills up again after a few seconds.
//
//   BARBED WIRE (Barbed Wire -> Razor Wire -> Electric Wire). A ring of wire on the ground round the nest
//   hole, a block out from the mound and round the guard post. You and your ants step through it; an enemy in it is slowed down and
//   scratched every second, and Electric Wire also zaps it and throws it back, away from the hole.
//
// Prices: tools/ants/shop.py (rows "sticky", "acid", "pebbles", "wire"); how strong each level is: STICKY /
// ACID / PEBBLES / WIRE in tools/ants/defenses.py; numbers about HOW they behave: the T block below.
// Saved: only the four levels (shop.js colonyLevel). The trap blocks are put back every colony tick.
import { world, system, EntityDamageCause } from "@minecraft/server";
import { STICKY_KEY, ACID_KEY, PEBBLE_KEY, STICKY, ACID, PEBBLES, ACID_PARTICLE, SPLASH_PARTICLE, WIRE_KEY, WIRE } from "./defenses_table.js";
import { tell, actionBar, sound, particle, effect, dist } from "./util.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { colonyLevel, onUpgrade } from "./shop.js";
import { queenOf, ownerOf, nestRecord, wallBlock } from "./colony.js";
import { onColonyTick } from "./jobs.js";
import { DOOR_F, cell, mid, rel, deep, isEnemy, blockAt, puff, addDefenseRow, addBiteCheck } from "./defenses.js";

// ---- things you can tune -------------------------------------------------------------
// (how strong each level is: tools/ants/defenses.py)
export const T = {
  THINK: 4, // game ticks between two looks at the traps (4 = five times a second)
  NEAR: 48, // traps only work while a player is this close to the nest door
  GOO_TICKS: 10, // the goo's slowness lasts this many ticks after an enemy steps out of it
  ACID_UP: 1.05, // where a squirt leaves the tank: this far above the bottom of the tank's block
  ACID_SPEED: 1.2, // blocks a squirt flies each game tick
  ACID_HIT: 2, // a squirt still hits a target that moved at most this far while it flew
  POCKET_REACH: 0.75, // an enemy this close (along the tunnel) to the step under a pocket gets the stones
  WIRE_OUT: 3, // the wire ring runs this many blocks out from the middle of the nest hole, sideways...
  WIRE_BACK: 4, // ...this many behind the hole (over the nest)...
  WIRE_FRONT: 4, // ...and this many in front of it (where you walk out; the guard post, 3 out, stays inside)
  ZAP_UP: 0.4, // an Electric Wire zap throws an enemy back this much upwards...
  ZAP_PUSH: 0.6, // ...and this much sideways for every block of its zap_throw (the wire's slowness holds it back)
  ON: true, // false: no trap does anything (the blocks stay)
};
// ---------------------------------------------------------------------------------------

const NOT_MOBS = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow"];
const GOO_BLOCKS = new Set(STICKY.map((g) => g.block));
const ACID_BLOCKS = new Set(ACID.map((a) => a.block));
const POCKET_BLOCKS = new Set(PEBBLES.map((p) => p.block));
const WIRE_BLOCKS = new Set(WIRE.map((w) => w.block));
// a tank may go where one of these is (they get flattened); anything else is the player's and is left alone
const SOFT = new Set(["minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern", "minecraft:large_fern", "minecraft:snow_layer", "minecraft:deadbush"]);

const stunUntil = new Map(); // enemy id -> game tick until which it is held still (stones on its head, or silk)
const states = new Map(); // queen id -> counters and timers, see stateOf

const gooOf = (queen) => STICKY[colonyLevel(queen, STICKY_KEY) - 1];
const acidOf = (queen) => ACID[colonyLevel(queen, ACID_KEY) - 1];
const pebOf = (queen) => PEBBLES[colonyLevel(queen, PEBBLE_KEY) - 1];
const wireOf = (queen) => WIRE[colonyLevel(queen, WIRE_KEY) - 1];
const anyTrap = (queen) => !!(gooOf(queen) || acidOf(queen) || pebOf(queen) || wireOf(queen));

function stateOf(queen) {
  let st = states.get(queen.id);
  if (!st) {
    st = { scratchAt: new Map(), zapAt: new Map(), scratches: 0, zaps: 0, wired: new Set(), slowed: new Set(), held: 0, heldAt: new Map(), shots: 0, hits: 0, splashed: 0, drops: 0, bonked: 0, tankT: [-999, -999], pocketT: [-999, -999], told: new Set(), look: [] };
    states.set(queen.id, st);
  }
  return st;
}

// ---- where the traps go (the nest's own words: f = towards the stair, r = to the right) ------------------
/** On every step of the tunnel stair, from the one right at the door up to the top one. */
const gooCells = (nest) => Array.from({ length: deep(nest) }, (_, i) => cell(nest, DOOR_F + 1 + i, 0, 1 + i));
/** On the mound beside the nest hole: left first, then right. */
const tankCells = (nest) => [-1, 1].map((r) => cell(nest, DOOR_F + deep(nest) - 1, r, deep(nest) + 2));
/** In the ceiling over the two steps nearest the door (the third one has the stair's lamp). */
const pocketCells = (nest) => [0, 1].map((i) => cell(nest, DOOR_F + 1 + i, 0, 3 + i));
const surfaceY = (nest) => nest.c.y + deep(nest) + 1; // the feet of somebody standing on the grass by the hole
/** The middle of the nest hole, on the grass. */
const holeMid = (nest) => mid(cell(nest, DOOR_F + deep(nest), 0, deep(nest) + 1), 0);
/** The wire ring round the hole: one column of the ground for every block of the ring (the wire goes on the ground there). */
function wireColumns(nest) {
  const h = DOOR_F + deep(nest);
  const out = [];
  for (let f = h - T.WIRE_BACK; f <= h + T.WIRE_FRONT; f++) {
    for (let r = -T.WIRE_OUT; r <= T.WIRE_OUT; r++) {
      if (f === h - T.WIRE_BACK || f === h + T.WIRE_FRONT || Math.abs(r) === T.WIRE_OUT) out.push(cell(nest, f, r, deep(nest) + 1));
    }
  }
  return out;
}
const UPDOWN = [0, 1, -1, 2, -2];
const loose = (b) => b.isAir || SOFT.has(b.typeId) || WIRE_BLOCKS.has(b.typeId);
/** Where the wire of this column goes: the first free block, at grass level or up to two above or below, with ground under it. */
function wireSpot(dim, col) {
  const ground = blockAt(dim, col);
  if (ground && !loose(ground) && ground.typeId.startsWith("ants:")) return undefined; // (a guard post, a trail mark...: no wire on top)
  for (const dy of UPDOWN) {
    const p = { x: col.x, y: col.y + dy, z: col.z };
    const here = blockAt(dim, p);
    const under = blockAt(dim, { x: p.x, y: p.y - 1, z: p.z });
    if (!here || !under) return undefined;
    if (loose(here) && !loose(under) && !under.isLiquid) return p;
  }
  return undefined;
}

/**
 * Put one trap block in place. mayGo(block) = may it replace what is there? Returns "ok", "blocked" or
 * "unloaded".
 */
function putBlock(dim, p, want, mayGo) {
  const block = blockAt(dim, p);
  if (!block) return "unloaded";
  try {
    if (block.typeId === want) return "ok";
    if (!mayGo(block)) return "blocked";
    block.setType(want);
    return "ok";
  } catch {
    return "unloaded";
  }
}

/** Take our blocks out of these cells (`to` = what goes back). */
function clearCells(dim, cells, ours, to) {
  for (const p of cells) {
    const block = blockAt(dim, p);
    try {
      if (block && ours.has(block.typeId)) block.setType(to);
    } catch {}
  }
}

/** Make the nest's trap blocks match the three levels. Returns { goo, tanks, pockets }: how many are in place. */
function sync(queen, nest, loud = false) {
  const dim = queen.dimension;
  const st = stateOf(queen);
  const owner = ownerOf(queen);
  const plain = wallBlock(queen);
  const out = { goo: 0, tanks: 0, pockets: 0, wire: 0, blocked: [] };
  const warn = (what, text) => {
    out.blocked.push(what);
    if (st.told.has(what) && !loud) return;
    st.told.add(what);
    if (owner) tell(owner, text);
  };

  const goo = gooOf(queen);
  if (!goo) clearCells(dim, gooCells(nest), GOO_BLOCKS, "minecraft:air");
  else {
    for (const p of gooCells(nest)) {
      // (the stair cells are only ever air, goo, or the colony's tunnel mess: mess is cleaned away first)
      if (putBlock(dim, p, goo.block, (b) => b.isAir || GOO_BLOCKS.has(b.typeId)) === "ok") out.goo++;
    }
  }

  const acid = acidOf(queen);
  const tanks = tankCells(nest);
  clearCells(dim, tanks.slice(acid ? acid.turrets : 0), ACID_BLOCKS, "minecraft:air");
  if (acid) {
    for (const p of tanks.slice(0, acid.turrets)) {
      const r = putBlock(dim, p, acid.block, (b) => b.isAir || ACID_BLOCKS.has(b.typeId) || SOFT.has(b.typeId));
      if (r === "ok") out.tanks++;
      else if (r === "blocked") warn("tank", `§eSomething is on the mound beside your nest hole.§r Clear it and your ants will put the ${acid.name} there.`);
    }
  }

  const peb = pebOf(queen);
  const pockets = pocketCells(nest);
  clearCells(dim, pockets.slice(peb ? peb.pockets : 0), POCKET_BLOCKS, plain);
  if (peb) {
    for (const p of pockets.slice(0, peb.pockets)) {
      const r = putBlock(dim, p, peb.block, (b) => b.typeId === plain || b.typeId === "minecraft:packed_mud" || POCKET_BLOCKS.has(b.typeId));
      if (r === "ok") out.pockets++;
      else if (r === "blocked") warn("pocket", `§eThe tunnel ceiling in front of your door is not plain nest wall any more.§r Your ants can only fill pockets in nest wall.`);
    }
  }
  const wire = wireOf(queen);
  for (const col of wireColumns(nest)) {
    const spot = wire && wireSpot(dim, col);
    for (const dy of UPDOWN) {
      const p = { x: col.x, y: col.y + dy, z: col.z };
      if (spot && p.y === spot.y) continue;
      const block = blockAt(dim, p);
      try {
        if (block && WIRE_BLOCKS.has(block.typeId)) block.setType("minecraft:air"); // (wire that is not where it should be)
      } catch {}
    }
    if (spot && putBlock(dim, spot, wire.block, loose) === "ok") out.wire++;
  }
  return out;
}

// ---- one look at the traps (five times a second) ------------------------------------------------------
const stunned = (e, now = system.currentTick) => (stunUntil.get(e.id) ?? 0) > now;

function hold(e, ticks, now) {
  stunUntil.set(e.id, Math.max(stunUntil.get(e.id) ?? 0, now + ticks));
  try {
    e.addEffect("slowness", ticks, { amplifier: 255, showParticles: false });
  } catch {}
}

/** Somebody the acid tanks squirt at: an enemy, but not a wild ant (they are not after your nest). */
function acidTarget(e) {
  if (!isEnemy(e)) return false;
  try {
    return e.hasTag("ants_raider") || e.hasTag("ants_rival") || !e.matches({ families: ["ant_wild"] });
  } catch {
    return false;
  }
}

/** Can a squirt fly from `from` to `to` without hitting a block? */
function clearShot(dim, from, to) {
  const d = { x: to.x - from.x, y: to.y - from.y, z: to.z - from.z };
  const len = Math.hypot(d.x, d.y, d.z);
  if (len < 1) return true;
  const dir = { x: d.x / len, y: d.y / len, z: d.z / len };
  // (start the look just outside the tank's own block, or a squirt aimed downhill "hits" the tank itself)
  const skip = 0.75;
  from = { x: from.x + dir.x * skip, y: from.y + dir.y * skip, z: from.z + dir.z * skip };
  const far = len - skip;
  try {
    // (cast well past the target and measure where the ray met a block: a short ray misses blocks near its end)
    const hit = dim.getBlockFromRay(from, dir, { maxDistance: far * 2 + 8, includeLiquidBlocks: false, includePassableBlocks: false });
    if (!hit) return true;
    const f = hit.faceLocation;
    const at = { x: hit.block.location.x + f.x, y: hit.block.location.y + (hit.face === "Up" && f.y === 0 ? 1 : f.y), z: hit.block.location.z + f.z };
    return dist(from, at) >= far - 0.4;
  } catch {
    return true;
  }
}

function squirt(queen, acid, st, from, target) {
  const dim = queen.dimension;
  const aim = { x: target.location.x, y: target.location.y + 0.5, z: target.location.z };
  const len = dist(from, aim);
  const steps = Math.max(1, Math.ceil(len / T.ACID_SPEED));
  st.shots++;
  sound({ dimension: dim, location: from }, "mob.llama.spit", { pitch: acid.key === "cannon" ? 0.7 : 1.3, volume: 0.8 });
  for (let t = 1; t <= steps; t++) {
    system.runTimeout(() => {
      const k = t / steps;
      const arc = Math.sin(Math.PI * k) * Math.min(1.2, len * 0.12);
      particle(dim, ACID_PARTICLE, { x: from.x + (aim.x - from.x) * k, y: from.y + (aim.y - from.y) * k + arc, z: from.z + (aim.z - from.z) * k });
      if (t < steps) return;
      // it lands
      particle(dim, SPLASH_PARTICLE, aim);
      sound({ dimension: dim, location: aim }, "random.fizz", { pitch: 1.4, volume: 0.6 });
      const burn = (e) => {
        try {
          e.applyDamage(acid.damage, { cause: EntityDamageCause.override });
          if (acid.poison > 0) effect(e, "poison", acid.poison * 20, 0);
        } catch {}
      };
      try {
        if (target.isValid && dist(target.location, aim) <= T.ACID_HIT + 0.5) {
          burn(target);
          st.hits++;
        }
        if (acid.splash > 0) {
          for (const e of dim.getEntities({ location: aim, maxDistance: acid.splash, excludeTypes: NOT_MOBS })) {
            if (e.id === target.id || !acidTarget(e)) continue;
            burn(e);
            st.splashed++;
          }
        }
      } catch {}
    }, t);
  }
}

function think(queen) {
  const goo = gooOf(queen);
  const acid = acidOf(queen);
  const peb = pebOf(queen);
  const wire = wireOf(queen);
  if (!goo && !acid && !peb && !wire) return;
  const nest = nestRecord(queen);
  if (!nest) return;
  const dim = queen.dimension;
  const door = mid(cell(nest, DOOR_F, 0), 0.5);
  if (!dim.getPlayers({ location: door, maxDistance: T.NEAR }).length) return;
  const st = stateOf(queen);
  const now = system.currentTick;

  // --- the tunnel: goo and stone pockets
  if (goo || peb) {
    const enemies = [];
    for (const e of dim.getEntities({ location: door, maxDistance: deep(nest) + 3, excludeTypes: NOT_MOBS })) {
      if (isEnemy(e)) enemies.push([e, rel(nest, e.location)]);
    }
    if (goo) {
      for (const [e] of enemies) {
        const b = blockAt(dim, { x: Math.floor(e.location.x), y: Math.floor(e.location.y + 0.01), z: Math.floor(e.location.z) });
        if (b?.typeId !== goo.block || stunned(e, now)) continue;
        st.slowed.add(e.id);
        const last = st.heldAt.get(e.id);
        if (goo.hold > 0 && (last === undefined || now - last >= goo.rest * 20)) {
          st.heldAt.set(e.id, now);
          st.held++;
          hold(e, goo.hold * 20, now);
          puff(dim, "minecraft:basic_smoke_particle", { x: e.location.x, y: e.location.y + 0.4, z: e.location.z }, 5, 0.3);
          sound(e, "mob.slime.small", { pitch: 0.6, volume: 0.8 });
        } else effect(e, "slowness", T.GOO_TICKS, goo.slow - 1);
      }
    }
    if (peb) {
      pocketCells(nest).slice(0, peb.pockets).forEach((p, i) => {
        if (now - st.pocketT[i] < peb.every * 20) return;
        const step = DOOR_F + 1 + i;
        const under = enemies.filter(([, q]) => Math.abs(q.f - step) <= T.POCKET_REACH && Math.abs(q.r) <= 0.8 && q.y > i + 0.4 && q.y < i + 2.5);
        if (!under.length || blockAt(dim, p)?.typeId !== peb.block) return;
        st.pocketT[i] = now;
        st.drops++;
        const from = mid(p, -0.05);
        for (let n = 0; n < 6; n++) particle(dim, peb.particle, { x: from.x + (Math.random() - 0.5) * 0.6, y: from.y, z: from.z + (Math.random() - 0.5) * 0.6 });
        sound({ dimension: dim, location: from }, "dig.gravel", { pitch: 0.8, volume: 1 });
        for (const [e] of under) {
          try {
            e.applyDamage(peb.damage, { cause: EntityDamageCause.override });
          } catch {}
          hold(e, Math.round(peb.stun * 20), now);
          st.bonked++;
          puff(dim, "minecraft:basic_crit_particle", { x: e.location.x, y: e.location.y + 0.8, z: e.location.z }, 4, 0.25);
        }
      });
    }
  }

  // --- the wire round the hole
  if (wire) {
    const hole = holeMid(nest);
    const reach = Math.hypot(T.WIRE_OUT, Math.max(T.WIRE_BACK, T.WIRE_FRONT)) + 1.5;
    for (const e of dim.getEntities({ location: hole, maxDistance: reach, excludeTypes: NOT_MOBS })) {
      if (!acidTarget(e)) continue;
      const b = blockAt(dim, { x: Math.floor(e.location.x), y: Math.floor(e.location.y + 0.01), z: Math.floor(e.location.z) });
      if (b?.typeId !== wire.block) continue;
      st.wired.add(e.id);
      if (!stunned(e, now)) effect(e, "slowness", T.GOO_TICKS, wire.slow - 1);
      if (now - (st.scratchAt.get(e.id) ?? -9999) >= wire.every * 20) {
        st.scratchAt.set(e.id, now);
        st.scratches++;
        try {
          e.applyDamage(wire.damage, { cause: EntityDamageCause.override });
        } catch {}
        sound(e, "damage.thorns", { volume: 0.7 });
        puff(dim, "minecraft:basic_crit_particle", { x: e.location.x, y: e.location.y + 0.4, z: e.location.z }, 3, 0.3);
      }
      if (wire.zap > 0 && now - (st.zapAt.get(e.id) ?? -9999) >= wire.zap_every * 20) {
        st.zapAt.set(e.id, now);
        st.zaps++;
        try {
          e.applyDamage(wire.zap, { cause: EntityDamageCause.override });
        } catch {}
        sound(e, "random.fizz", { pitch: 1.8, volume: 0.9 });
        puff(dim, "minecraft:electric_spark_particle", { x: e.location.x, y: e.location.y + 0.4, z: e.location.z }, 8, 0.35);
        // thrown back, away from the hole
        const away = { x: e.location.x - hole.x, z: e.location.z - hole.z };
        const len = Math.hypot(away.x, away.z) || 1;
        try {
          e.applyKnockback({ x: (away.x / len) * T.ZAP_PUSH * wire.zap_throw, z: (away.z / len) * T.ZAP_PUSH * wire.zap_throw }, T.ZAP_UP);
        } catch {}
      }
    }
  }

  // --- the acid tanks on the mound
  if (acid) {
    tankCells(nest).slice(0, acid.turrets).forEach((p, i) => {
      if (now - st.tankT[i] < acid.every * 20) return;
      if (blockAt(dim, p)?.typeId !== acid.block) return;
      const from = { x: p.x + 0.5, y: p.y + T.ACID_UP, z: p.z + 0.5 };
      let best;
      let bestD = Infinity;
      const look = { near: 0, targets: 0, clear: 0, t: now };
      st.look[i] = look;
      for (const e of dim.getEntities({ location: from, maxDistance: acid.range, excludeTypes: NOT_MOBS })) {
        look.near++;
        if (!acidTarget(e) || e.location.y < surfaceY(nest) - 1.5) continue; // (nobody down in the tunnel: the tank can't see there)
        look.targets++;
        const d = dist(from, e.location);
        const clear = clearShot(dim, from, { x: e.location.x, y: e.location.y + 0.5, z: e.location.z });
        if (clear) look.clear++;
        if (d < bestD && clear) {
          best = e;
          bestD = d;
        }
      }
      if (!best) return;
      st.tankT[i] = now;
      squirt(queen, acid, st, from, best);
    });
  }
}

system.runInterval(() => {
  if (!T.ON) return;
  const seen = new Set();
  for (const player of world.getAllPlayers()) {
    try {
      const queen = queenOf(player);
      if (!queen || seen.has(queen.id)) continue;
      seen.add(queen.id);
      think(queen);
    } catch (e) {
      console.warn(`[ants] nest traps think failed: ${e} ${e?.stack ?? ""}`);
    }
  }
  // forget enemies that are long gone
  if (system.currentTick % 200 === 0) {
    const now = system.currentTick;
    for (const [id, until] of stunUntil) if (until < now - 200) stunUntil.delete(id);
    for (const st of states.values()) {
      for (const [id, at] of st.heldAt) if (now - at > 2400) st.heldAt.delete(id);
      if (st.slowed.size > 200) st.slowed.clear();
    }
  }
}, T.THINK);

// a raider with stones on its head (or stuck in silk) can't chew the nest door
addBiteCheck((raider) => !stunned(raider));

// ---- buying, and keeping things in place -----------------------------------------------------------------
onUpgrade((player, key, level) => {
  if (key !== STICKY_KEY && key !== ACID_KEY && key !== PEBBLE_KEY && key !== WIRE_KEY) return;
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest) return;
  const done = sync(queen, nest, true);
  if (level <= 0) return;
  const dim = queen.dimension;
  if (key === STICKY_KEY) {
    const goo = STICKY[level - 1];
    for (const p of gooCells(nest)) particle(dim, "minecraft:villager_happy", mid(p, 0.3));
    sound({ dimension: dim, location: mid(gooCells(nest)[0], 0.5) }, "mob.slime.big", { pitch: 1.2, volume: 0.8 });
    tell(player, `§aYour ants spread ${goo.name} on every step of the nest tunnel!§r You and your ants walk right through it, but raiders get stuck`
      + (goo.hold > 0 ? " - and the silk holds them fast for a moment!" : "."));
  } else if (key === ACID_KEY) {
    const acid = ACID[level - 1];
    for (const p of tankCells(nest).slice(0, acid.turrets)) particle(dim, "minecraft:villager_happy", mid(p, 0.6));
    if (done.tanks) {
      tell(player, `§aYour ants put ${acid.turrets > 1 ? "two" : "an"} ${acid.name}${acid.turrets > 1 ? "s" : ""} on the mound by your nest hole!§r `
        + `${acid.turrets > 1 ? "They squirt" : "It squirts"} acid at raiders and monsters up to ${acid.range} blocks away.`);
    }
  } else if (key === WIRE_KEY) {
    const wire = WIRE[level - 1];
    const hole = holeMid(nest);
    sound({ dimension: dim, location: hole }, "random.anvil_use", { pitch: 1.6, volume: 0.6 });
    tell(player, `§aYour ants rolled out ${wire.name} round your nest hole!§r You and your ants step right through it, but raiders get scratched and slowed`
      + (wire.zap > 0 ? " - and ZAPPED back!" : "."));
  } else {
    const peb = PEBBLES[level - 1];
    for (const p of pocketCells(nest).slice(0, peb.pockets)) particle(dim, "minecraft:villager_happy", mid(p, -0.2));
    if (done.pockets) {
      tell(player, `§aYour ants filled ${peb.pockets} ${peb.name} pockets in the tunnel ceiling!§r Raiders in front of your door get bonked and are too dizzy to chew.`);
    }
  }
});

// every colony tick (5 s): put trap blocks back if they went missing
onColonyTick((queen) => {
  if (!anyTrap(queen)) return;
  const nest = nestRecord(queen);
  if (nest) sync(queen, nest);
});

// tapping a trap: how it is doing
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const type = ev.block.typeId;
  if (!GOO_BLOCKS.has(type) && !ACID_BLOCKS.has(type) && !POCKET_BLOCKS.has(type) && !WIRE_BLOCKS.has(type)) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const { player } = ev;
  system.run(() => {
    try {
      const goo = STICKY.find((g) => g.block === type);
      const acid = ACID.find((a) => a.block === type);
      const peb = PEBBLES.find((p) => p.block === type);
      const wire = WIRE.find((w) => w.block === type);
      if (goo) actionBar(player, `§6${goo.name}§r  raiders get stuck here${goo.hold ? ", for a moment completely" : ""}`);
      else if (acid) actionBar(player, `§a${acid.name}§r  squirts raiders up to ${acid.range} blocks away${acid.poison ? ", the acid stings" : ""}`);
      else if (peb) actionBar(player, `§7${peb.name}§r  full of stones for raiders' heads`);
      else if (wire) actionBar(player, `§7${wire.name}§r  ouch! (only for raiders)${wire.zap ? "  §bIt zaps!" : ""}`);
    } catch {}
  });
});

// ---- the Defenses page -------------------------------------------------------------------------------------
function status(queen) {
  const names = [gooOf(queen), acidOf(queen), pebOf(queen), wireOf(queen)].filter(Boolean).map((row) => row.name);
  return names.length ? `§lTraps:§r ${names.join(", ")}` : "§lTraps:§r none yet.";
}
const iconOf = (row) => `textures/ants/items/${row.block.split(":")[1]}`;
addDefenseRow({ key: STICKY_KEY, rows: STICKY, icon: iconOf, status });
addDefenseRow({ key: ACID_KEY, rows: ACID, icon: iconOf });
addDefenseRow({ key: PEBBLE_KEY, rows: PEBBLES, icon: iconOf });
addDefenseRow({ key: WIRE_KEY, rows: WIRE, icon: iconOf });

// ---- commands ---------------------------------------------------------------------------------------------
// /scriptevent ants:traps          what traps your nest has (and put missing trap blocks back now)
// (buying for free: /scriptevent ants:points level sticky 2   ... level acid 3   ... level pebbles 1   ... level wire 3)
addCommand("traps", (player) => {
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest) {
    tell(player, "Your queen is not near.");
    return;
  }
  sync(queen, nest, true);
  tell(player, `§7${status(queen)}`);
});

// /scriptevent ants:debug trapset ACID_SPEED 2   change one of the T numbers until the world is closed (tests)
addDebugCommand("trapset", (player, words) => {
  if (words[0] in T) T[words[0]] = words[1] === "true" ? true : words[1] === "false" ? false : Number(words[1]);
});

addDebug("traps", (player) => {
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest) return { loaded: false };
  const st = stateOf(queen);
  const type = (p) => blockAt(queen.dimension, p)?.typeId ?? null;
  const now = system.currentTick;
  return {
    loaded: true,
    levels: { sticky: colonyLevel(queen, STICKY_KEY), acid: colonyLevel(queen, ACID_KEY), pebbles: colonyLevel(queen, PEBBLE_KEY), wire: colonyLevel(queen, WIRE_KEY) },
    wire: { cols: wireColumns(nest).length, spots: wireColumns(nest).map((c) => wireSpot(queen.dimension, c)?.y ?? null), at: wireColumns(nest).map((c) => [c.x, c.z]),
      laid: wireColumns(nest).filter((c) => UPDOWN.some((dy) => WIRE_BLOCKS.has(type({ x: c.x, y: c.y + dy, z: c.z })))).length, y: surfaceY(nest) },
    look: st.look, tankT: st.tankT, now,
    hole: holeMid(nest), wired: st.wired.size, scratches: st.scratches, zaps: st.zaps,
    goo: { at: gooCells(nest), blocks: gooCells(nest).map(type) },
    tanks: { at: tankCells(nest), blocks: tankCells(nest).map(type) },
    pockets: { at: pocketCells(nest), blocks: pocketCells(nest).map(type) },
    slowed: st.slowed.size, held: st.held, shots: st.shots, hits: st.hits, splashed: st.splashed, drops: st.drops, bonked: st.bonked,
    stunned: [...stunUntil].filter(([, until]) => until > now).map(([id]) => id),
    status: status(queen),
  };
});
