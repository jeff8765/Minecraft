// Nest defenses: the Ant Shop's "Defenses" page. Two things to buy, both for the whole colony:
//
//   THE NEST DOOR (Iron -> Gold -> Diamond -> Laser). Your ants put it in the doorway at the bottom of the
//   nest's stair, between the tunnel and the queen's chamber. While all is quiet you and your ants walk
//   through it (it slides open). The moment an enemy is in the tunnel it LOCKS. Raiders then have to chew
//   it down, and every level takes more chewing. You still get through: walk into your locked door (or tap
//   it) and you slip through to the other side; your ants slip out to fight whoever is in the tunnel.
//   The Laser Door also zaps every enemy that touches it. A battered or broken door is mended by your
//   ants, for free, a little while after the raid.
//
//   THE NEST WALLS (Stone -> Iron -> Crystal). Raiders that cannot walk in dig themselves into the nest
//   (raids.js digIn; thieves do the same to get at the food). The walls round the queen's chamber and beside
//   the stair turn into tougher blocks, digging in takes 2, then 3 times longer, and nobody digs through
//   Crystal Walls at all while the door stands: those raiders are sent down the tunnel to the door.
//
// The prices are in tools/ants/shop.py (UPGRADES rows "door" and "walls"), how strong each level is in
// tools/ants/defenses.py, and the numbers about HOW it all behaves are in the D block below.
//
// Saved on the queen: the two levels (shop.js: colonyLevel(queen, "door" / "walls")), ants:door_hp (only
// while the door is damaged) and ants:walls_built (the wall level her nest shows). The door blocks' own
// states say how the door looks; see tools/ants/defenses_gen.py.
import { world, system, BlockPermutation, EntityDamageCause } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { DOOR_KEY, WALLS_KEY, DOORS, WALLS, BITES, BITE_OTHER, BITE_KING } from "./defenses_table.js";
import { CURRENCY, UPGRADE_BY_KEY } from "./shop_table.js";
import { tell, actionBar, sound, particle, flatLook, dist } from "./util.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { getPoints } from "./points.js";
import { colonyLevel, quoteUpgrade, buyUpgrade, onUpgrade, addShopPage } from "./shop.js";
import { queenOf, ownerOf, nestRecord, hasColony, wallBlock } from "./colony.js";
import { onColonyTick } from "./jobs.js";
import { setRaidDefenses } from "./raids.js";

// ---- things you can tune -------------------------------------------------------------
// (seconds are real seconds; how strong each door and wall is: tools/ants/defenses.py)
export const D = {
  THINK: 4, // game ticks between two looks at every door (4 = five times a second)
  NEAR: 48, // a door only works while a player is this close to it
  OPEN_NEAR: 2.2, // the door slides open when you are this close to it...
  ANT_OPEN_NEAR: 1.7, // ...or one of your ants is, walking
  VISITORS: true, // true: other players can use your door as well. false: only you
  UNLOCK_AFTER: 1.5, // seconds with no enemy in the tunnel before a locked door unlocks

  SLIP_NEAR: 0.9, // walk into your LOCKED door this close to it and you slip through to the other side...
  SLIP_STEP: 0.04, // ..."walking into it" = you came at least this much closer to it since the door last looked...
  SLIP_REST: 1, // ...at most once every this many seconds
  ANT_SLIP_NEAR: 0.75, // one of your ants that stands this close to the locked door...
  ANT_SLIP_WAIT: 1, // ...for this many seconds slips out to fight (or back in, when an enemy got inside)...
  ANT_SLIP_REST: 2, // ...at most once every this many seconds

  BITE_REACH: 2.6, // a raider in the tunnel this close to the door (the two lowest steps) chews on it...
  BITE_EVERY: 1.5, // ...one bite every this many seconds (how hard a bite is: BITES in defenses.py)...
  BITERS: 2, // ...but only this many raiders at once (the tunnel is narrow)
  FIGHT_NEAR: 1.8, // a raider with one of your ants (or you) this close to it in the tunnel fights instead of chewing
  TELL_AT: 0.5, // you are told when the door is down to this part of its strength

  ZAP_REACH: 1.8, // the Laser Door zaps every enemy this close to it (the lowest step: the one right at the door)...
  ZAP_EVERY: 2, // ...once every this many seconds (how hard: "zap" in defenses.py)...
  ZAP_THROW: 2, // ...and throws it this many steps back up the stair

  REPAIR_AFTER: 30, // seconds after the raid (and the last bite) until your ants have mended the door
  WALLS_EVERY: 6, // the walls are looked over once every this many colony ticks (a colony tick is 5 seconds)
};
// The doorway the door goes in: cell F 3, R 0 of the nest (colony.js buildNest), two blocks high.
const DOOR_F = 3;
// ---------------------------------------------------------------------------------------

const MODE = { SHUT: 0, OPEN: 1, LOCKED: 2, BROKEN: 3 };

// ---- [defense rows hook] more rows on the Defenses page (traps.js) -----------------------------------------
//   addDefenseRow({ key, rows, icon: (row) => "textures/...", status: (queen) => "§lTraps:§r ..." })
//   key = a shop.py UPGRADES row with page "defenses"; rows = its levels' table (each row has a key and a name).
//   addBiteCheck((raider) => bool)   false = this raider cannot chew the door right now (it is stunned, stuck...)
const extraRows = [];
const biteChecks = [];
export const addDefenseRow = (row) => extraRows.push(row);
export const addBiteCheck = (fn) => biteChecks.push(fn);
const mayBite = (e) => biteChecks.every((fn) => {
  try {
    return fn(e) !== false;
  } catch {
    return true;
  }
});
const DOOR_BLOCKS = new Set(DOORS.map((d) => d.block));
const WALL_BLOCKS = new Set(WALLS.map((w) => w.block));
const NOT_MOBS = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow"];
const doors = new Map(); // queen id -> what we know about her door right now (see stateOf)

// ---- small helpers ----------------------------------------------------------------------
const doorOf = (queen) => DOORS[colonyLevel(queen, DOOR_KEY) - 1];
const wallsOf = (queen) => WALLS[colonyLevel(queen, WALLS_KEY) - 1];
/** Block position of nest cell (f, r): f = towards the stairs, r = to the right (the nest's own words, colony.js). */
const cell = (nest, f, r, up = 0) => ({ x: nest.c.x + f * nest.f.x + r * nest.r.x, y: nest.c.y + up, z: nest.c.z + f * nest.f.z + r * nest.r.z });
const mid = (p, up = 0) => ({ x: p.x + 0.5, y: p.y + up, z: p.z + 0.5 });
/** Where a point is in the nest's own words: f and r in blocks from the middle of the queen's chamber, y above its floor. */
function rel(nest, at) {
  const dx = at.x - (nest.c.x + 0.5);
  const dz = at.z - (nest.c.z + 0.5);
  return { f: dx * nest.f.x + dz * nest.f.z, r: dx * nest.r.x + dz * nest.r.z, y: at.y - nest.c.y };
}
/** How many steps the stair has (older nests did not write it down). */
const deep = (nest) => nest.depth ?? nest.exit.y - nest.c.y - 1;
const doorCells = (nest) => [cell(nest, DOOR_F, 0, 0), cell(nest, DOOR_F, 0, 1)];
const doorMid = (nest) => mid(cell(nest, DOOR_F, 0), 0.5);
/** In the tunnel (on the stair), on the outside of the door. */
const inTunnel = (nest, p) => p.f > DOOR_F + 0.05 && p.f <= DOOR_F + deep(nest) + 0.6 && Math.abs(p.r) <= 0.95 && p.y >= -0.3 && p.y <= deep(nest) + 0.45;
/** Right at the door, on either side of it. */
const atDoor = (p, reach) => Math.abs(p.f - DOOR_F) <= reach && Math.abs(p.r) <= 0.7 && p.y > -0.5 && p.y < 1.8;

function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
}

function puff(dim, id, at, count = 6, spread = 0.4) {
  for (let i = 0; i < count; i++) {
    particle(dim, id, { x: at.x + (Math.random() - 0.5) * 2 * spread, y: at.y + (Math.random() - 0.5) * 1.6, z: at.z + (Math.random() - 0.5) * 2 * spread });
  }
}

function stateOf(queen) {
  let st = doors.get(queen.id);
  if (!st) {
    st = { mode: -1, crack: -1, calm: 0, fix: 0, zapT: 0, zaps: 0, slipped: 0, sent: 0, opens: 0, locks: 0, told: false, blocked: false, gate: 0, bites: new Map(), rest: new Map(), wait: new Map(), last: new Map() };
    doors.set(queen.id, st);
  }
  return st;
}

function getHp(queen, door) {
  const hp = queen.getDynamicProperty("ants:door_hp");
  return typeof hp === "number" ? Math.max(0, Math.min(door.hp, hp)) : door.hp;
}
const setHp = (queen, door, hp) => queen.setDynamicProperty("ants:door_hp", hp >= door.hp ? undefined : Math.max(0, hp));
const crackOf = (hp, door) => (hp >= door.hp * 0.75 ? 0 : hp >= door.hp * 0.5 ? 1 : hp >= door.hp * 0.25 ? 2 : 3);
const raidOn = (queen) => typeof queen.getDynamicProperty("ants:raid") === "string";

/** May this player use this queen's door? */
const mayUse = (player, queen) => D.VISITORS || player.id === queen.getDynamicProperty("ants:owner");
const myAnt = (e, queen) => e.typeId === "ants:ant" && e.hasTag("ants_colony") && e.getDynamicProperty("ants:queen") === queen.id;

/** Something a door keeps out: raiders, the ants of a rival colony, wild ants and monsters. */
function isEnemy(e) {
  try {
    if (e.typeId === "minecraft:player" || e.typeId === "ants:queen") return false;
    if (e.hasTag("ants_raider") || e.hasTag("ants_rival")) return true;
    if (e.hasTag("ants_colony")) return false;
    return e.matches({ families: ["monster"] }) || e.matches({ families: ["ant_wild"] }) || e.matches({ families: ["ant_raider"] });
  } catch {
    return false;
  }
}

/** A player who can be bitten (raiders leave players in Creative alone). */
function inSurvival(player) {
  try {
    const mode = String(player.getGameMode()).toLowerCase();
    return mode !== "creative" && mode !== "spectator";
  } catch {
    return true;
  }
}

function moves(e) {
  try {
    const v = e.getVelocity();
    return v.x * v.x + v.z * v.z > 0.0004;
  } catch {
    return false;
  }
}

function wantsForward(player) {
  if (player.hasTag("ants_test_forward")) return true; // (test players can't hold a stick forward)
  try {
    return player.inputInfo.getMovementVector().y > 0.3;
  } catch {
    return false;
  }
}

// ---- the door blocks ----------------------------------------------------------------------
const replaceable = (block) => block.isAir || DOOR_BLOCKS.has(block.typeId) || block.typeId === "ants:mess";

/** Make the two door blocks look like this (and put them in if they are not there). False = that place is not loaded. */
function showDoor(queen, nest, door, st, mode, crack) {
  const dim = queen.dimension;
  const turn = nest.f.x !== 0 ? 1 : 0;
  let loaded = true;
  let blocked = false;
  doorCells(nest).forEach((p, top) => {
    const block = blockAt(dim, p);
    if (!block) {
      loaded = false;
      return;
    }
    const want = { "ants:mode": mode, "ants:crack": crack, "ants:top": top, "ants:turn": turn };
    try {
      if (block.typeId === door.block) {
        const now = block.permutation.getAllStates();
        if (Object.keys(want).every((k) => now[k] === want[k])) return;
      } else if (!replaceable(block)) {
        blocked = true; // something of the player's is in the doorway: leave it alone
        return;
      }
      block.setPermutation(BlockPermutation.resolve(door.block, want));
    } catch (e) {
      console.warn(`[ants] nest door: ${e}`);
    }
  });
  if (!loaded) return false;
  st.mode = mode;
  st.crack = crack;
  if (blocked && !st.blocked) {
    const owner = ownerOf(queen);
    if (owner) tell(owner, `§eSomething is in the doorway at the bottom of your nest tunnel.§r Take it away and your ants will put the ${door.name} in.`);
  }
  st.blocked = blocked;
  return true;
}

/** Take a door out again (the upgrade was taken away). Only ever touches door blocks. */
function removeDoor(queen, nest) {
  for (const p of doorCells(nest)) {
    const block = blockAt(queen.dimension, p);
    try {
      if (block && DOOR_BLOCKS.has(block.typeId)) block.setType("minecraft:air");
    } catch {}
  }
  queen.setDynamicProperty("ants:door_hp", undefined);
  doors.delete(queen.id);
}

/** Put a player or an ant on the other side of the door. */
function slipThrough(queen, nest, st, e, p) {
  const inside = p.f > DOOR_F; // (it is outside now, so it goes in)
  const to = inside ? cell(nest, DOOR_F - 1, 0, 0) : cell(nest, DOOR_F + 1, 0, 1);
  try {
    e.teleport(mid(to, 0.05), { keepVelocity: false });
  } catch {
    return false;
  }
  st.rest.set(e.id, system.currentTick);
  st.slipped++;
  if (e.typeId === "minecraft:player") sound(e, "random.door_open", { pitch: 1.5, volume: 0.5 });
  return true;
}

// ---- damage, breaking, mending ----------------------------------------------------------------
function biteOf(raider) {
  if (raider.typeId === "ants:beetle" && raider.nameTag === "Beetle King") return BITE_KING;
  return BITES[raider.typeId] ?? BITE_OTHER;
}

/** Something takes `amount` off the door. Returns what is left. */
function hitDoor(queen, nest, door, st, amount) {
  const before = getHp(queen, door);
  const hp = Math.max(0, before - amount);
  if (hp === before) return hp;
  setHp(queen, door, hp);
  st.fix = 0;
  const dim = queen.dimension;
  const at = doorMid(nest);
  const owner = ownerOf(queen);
  const laser = door.zap > 0;
  if (hp <= 0) {
    showDoor(queen, nest, door, st, MODE.BROKEN, 3);
    sound({ dimension: dim, location: at }, laser ? "random.glass" : "mob.zombie.woodbreak", { volume: 1 });
    sound({ dimension: dim, location: at }, "random.break", { pitch: 0.7, volume: 1 });
    puff(dim, "minecraft:basic_smoke_particle", at, 10, 0.5);
    if (owner) {
      try {
        owner.onScreenDisplay.setTitle("§cThe door is down!", { subtitle: `§eRaiders broke your ${door.name}`, fadeInDuration: 5, stayDuration: 50, fadeOutDuration: 10 });
      } catch {}
      tell(owner, `§cRaiders broke your ${door.name}!§r Your ants will mend it after the fight.`);
    }
    return hp;
  }
  sound({ dimension: dim, location: at }, laser ? "random.fizz" : "mob.zombie.wood", { pitch: laser ? 1.6 : 1.2, volume: 0.7 });
  puff(dim, "minecraft:basic_crit_particle", at, 3, 0.4);
  if (!st.told && hp <= door.hp * D.TELL_AT) {
    st.told = true;
    if (owner) tell(owner, `§eRaiders are chewing through your ${door.name}!§r It is half way down.`);
  }
  const crack = crackOf(hp, door);
  if (crack !== st.crack) showDoor(queen, nest, door, st, st.mode === MODE.LOCKED ? MODE.LOCKED : MODE.SHUT, crack);
  return hp;
}

function mend(queen, nest, door, st, quiet = false) {
  setHp(queen, door, door.hp);
  st.fix = 0;
  st.told = false;
  st.bites.clear();
  showDoor(queen, nest, door, st, MODE.SHUT, 0);
  if (quiet) return;
  const at = doorMid(nest);
  sound({ dimension: queen.dimension, location: at }, "random.anvil_use", { pitch: 1.3, volume: 0.6 });
  puff(queen.dimension, "minecraft:villager_happy", at, 8, 0.6);
  const owner = ownerOf(queen);
  if (owner) tell(owner, `§aYour ants mended the ${door.name}.§r Good as new!`);
}

// ---- one look at one door (five times a second) ---------------------------------------------------
function think(queen) {
  const door = doorOf(queen);
  if (!door) return;
  const nest = nestRecord(queen);
  if (!nest) return;
  const dim = queen.dimension;
  const at = doorMid(nest);
  if (!dim.getPlayers({ location: at, maxDistance: D.NEAR }).length) return;
  const st = stateOf(queen);
  const now = system.currentTick;
  let hp = getHp(queen, door);

  // --- who is around?
  const enemies = [];
  const friends = [];
  let someone = false; // anybody close enough for the door to slide open
  let intruders = 0; // enemies that are inside the nest already (they dug in)
  const before = st.last; // where each player was at the last look (player id -> its place in the nest's words)
  st.last = new Map();
  for (const e of dim.getEntities({ location: at, maxDistance: deep(nest) + 4, excludeTypes: NOT_MOBS })) {
    const p = rel(nest, e.location);
    const player = e.typeId === "minecraft:player";
    if (player ? mayUse(e, queen) : myAnt(e, queen)) {
      friends.push([e, p, player]);
      if (player) st.last.set(e.id, p);
      // (an ant only opens it while she walks: the guard whose post is right behind the door would hold it open all day)
      if (dist(e.location, at) <= (player ? D.OPEN_NEAR : D.ANT_OPEN_NEAR) && (player || moves(e))) someone = true;
    } else if (inTunnel(nest, p) && isEnemy(e)) enemies.push([e, p]);
    else {
      if (player ? dist(e.location, at) <= D.OPEN_NEAR : atDoor(p, 1.2)) someone = true; // (never show anybody walking through a shut door)
      if (!player && p.f < DOOR_F && p.y < 3 && isEnemy(e)) intruders++;
    }
  }
  st.gate = enemies.length;
  st.calm = enemies.length ? 0 : st.calm + D.THINK;

  // --- shut, open, locked or broken
  const locked = hp > 0 && (enemies.length > 0 || (st.mode === MODE.LOCKED && st.calm < D.UNLOCK_AFTER * 20));
  const mode = hp <= 0 ? MODE.BROKEN : locked ? MODE.LOCKED : someone ? MODE.OPEN : MODE.SHUT;
  const crack = hp <= 0 ? 3 : crackOf(hp, door);
  if (mode !== st.mode || crack !== st.crack) {
    const was = st.mode;
    if (!showDoor(queen, nest, door, st, mode, crack)) return;
    if (mode === MODE.OPEN) st.opens++;
    if (mode === MODE.LOCKED && was !== MODE.LOCKED) {
      st.locks++;
      sound({ dimension: dim, location: at }, door.zap > 0 ? "beacon.activate" : "random.door_close", { pitch: 0.7, volume: 0.8 });
      // nobody of ours is left standing in the doorway when it turns solid
      for (const [e, p] of friends) {
        if (Math.abs(p.f - DOOR_F) < 0.45 && atDoor(p, 0.45)) {
          try {
            e.teleport(mid(cell(nest, DOOR_F - 1, 0, 0), 0.05), { keepVelocity: false });
          } catch {}
        }
      }
    }
  }
  if (st.blocked) return; // (no door in the doorway: nothing more to do)

  if (mode === MODE.LOCKED) {
    // --- raiders chew on it
    const biters = enemies.filter(([e, p]) => e.hasTag("ants_raider") && p.f <= DOOR_F + D.BITE_REACH && mayBite(e)).sort((a, b) => a[1].f - b[1].f).slice(0, D.BITERS);
    const defenders = friends.filter(([e, p, player]) => p.f > DOOR_F && (!player || inSurvival(e)));
    for (const [e] of biters) {
      if (defenders.some(([d]) => dist(d.location, e.location) <= D.FIGHT_NEAR)) continue; // it is busy fighting
      const last = st.bites.get(e.id);
      if (last === undefined) st.bites.set(e.id, now - D.BITE_EVERY * 20 + 10); // (its first bite comes half a second after it arrives)
      else if (now - last >= D.BITE_EVERY * 20) {
        st.bites.set(e.id, now);
        hp = hitDoor(queen, nest, door, st, biteOf(e));
        if (hp <= 0) break;
      }
    }
    // --- the laser zaps
    if (hp > 0 && door.zap > 0 && now - st.zapT >= D.ZAP_EVERY * 20) {
      const victims = enemies.filter(([, p]) => p.f <= DOOR_F + D.ZAP_REACH);
      if (victims.length) {
        st.zapT = now;
        st.zaps++;
        sound({ dimension: dim, location: at }, "random.fizz", { pitch: 1.8, volume: 0.9 });
        for (const [e, p] of victims) {
          try {
            puff(dim, "minecraft:electric_spark_particle", { x: e.location.x, y: e.location.y + 0.3, z: e.location.z }, 6, 0.3);
            // (a push hardly moves anything in the narrow stair, so it is put a few steps up)
            const step = Math.min(deep(nest), Math.max(1, Math.round(p.f - DOOR_F)) + D.ZAP_THROW);
            e.teleport(mid(cell(nest, DOOR_F + step, 0, step), 0.05), { keepVelocity: false });
            e.applyDamage(door.zap, { cause: EntityDamageCause.override });
          } catch {}
        }
      }
    }
    // --- its own people slip through
    if (hp > 0) {
      const waiting = new Set();
      for (const [e, p, player] of friends) {
        if (!atDoor(p, player ? D.SLIP_NEAR : D.ANT_SLIP_NEAR)) continue;
        if (!player) {
          waiting.add(e.id);
          if (!st.wait.has(e.id)) st.wait.set(e.id, now);
        }
        if (now - (st.rest.get(e.id) ?? -999) < (player ? D.SLIP_REST : D.ANT_SLIP_REST) * 20) continue;
        const side = p.f > DOOR_F ? 1 : -1; // 1 = it is outside
        if (player) {
          const v = e.getVelocity();
          const look = flatLook(e);
          // (its speed alone is not enough: a player is stopped dead by the door within two or three ticks, often
          // between two looks. So also: how far it came towards the door since the last look. A teleport is no walk.)
          const was = before.get(e.id);
          const step = was && was.f > DOOR_F === p.f > DOOR_F ? (p.f - was.f) * -side : 0;
          const moving = (v.x * nest.f.x + v.z * nest.f.z) * -side > 0.03 || (step >= D.SLIP_STEP && step < 1.5);
          const pushing = (look.x * nest.f.x + look.z * nest.f.z) * -side > 0.5 && wantsForward(e);
          if (moving || pushing) slipThrough(queen, nest, st, e, p);
        } else if (now - st.wait.get(e.id) >= D.ANT_SLIP_WAIT * 20 && (side < 0 || intruders > 0)) {
          // an ant inside goes out to the enemy in the tunnel; one outside only goes in when an enemy got inside
          if (slipThrough(queen, nest, st, e, p)) st.wait.delete(e.id);
        }
      }
      for (const id of [...st.wait.keys()]) if (!waiting.has(id)) st.wait.delete(id);
    }
  } else {
    if (st.bites.size) st.bites.clear();
    if (st.wait.size) st.wait.clear();
  }

  // --- the laser shimmers a little (the block's own picture shimmers too)
  if (door.zap > 0 && hp > 0 && now % 20 < D.THINK) {
    particle(dim, "minecraft:electric_spark_particle", { x: at.x + (Math.random() - 0.5) * 0.8 * Math.abs(nest.r.x), y: at.y - 0.4 + Math.random() * 1.6, z: at.z + (Math.random() - 0.5) * 0.8 * Math.abs(nest.r.z) });
  }

  // --- mending: a while after the raid, when nobody is at the door
  if (hp < door.hp) {
    if (raidOn(queen) || enemies.length) st.fix = 0;
    else {
      st.fix += D.THINK / 20;
      if (st.fix >= D.REPAIR_AFTER) mend(queen, nest, door, st);
    }
  }
}

system.runInterval(() => {
  const seen = new Set();
  for (const player of world.getAllPlayers()) {
    try {
      const queen = queenOf(player);
      if (!queen || seen.has(queen.id)) continue;
      seen.add(queen.id);
      think(queen);
    } catch (e) {
      console.warn(`[ants] nest door think failed: ${e} ${e?.stack ?? ""}`);
    }
  }
}, D.THINK);

// tapping a door: slip through a locked one, or see how it is doing
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (!DOOR_BLOCKS.has(ev.block.typeId)) return;
  ev.cancel = true; // (so what you hold is not used on it)
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (player.isValid && block.isValid) tapDoor(player, block);
    } catch (e) {
      console.warn(`[ants] tapping a nest door failed: ${e}`);
    }
  });
});

function tapDoor(player, block) {
  for (const other of world.getAllPlayers()) {
    const queen = queenOf(other);
    const nest = queen && queen.dimension.id === block.dimension.id && nestRecord(queen);
    const door = nest && doorOf(queen);
    if (!door || !doorCells(nest).some((p) => p.x === block.x && p.y === block.y && p.z === block.z)) continue;
    const st = stateOf(queen);
    const hp = getHp(queen, door);
    if (st.mode === MODE.LOCKED && mayUse(player, queen) && dist(player.location, doorMid(nest)) <= 3.5) {
      if (slipThrough(queen, nest, st, player, rel(nest, player.location))) return;
    }
    const whose = queen.getDynamicProperty("ants:owner") === player.id ? "Your" : `${queen.getDynamicProperty("ants:owner_name") ?? "Somebody"}'s`;
    actionBar(player, hp <= 0 ? `§c${whose} ${door.name} is broken.§r The ants mend it after the fight.`
      : `§b${whose} ${door.name}§r  ${Math.ceil(hp)}/${door.hp}${st.mode === MODE.LOCKED ? "  §cLOCKED" : ""}`);
    return;
  }
}

// ---- the walls ------------------------------------------------------------------------------
/** The wall blocks that get tougher: the four walls of the queen's chamber (not its corners) and both sides of the stair. */
function wallCells(nest) {
  const out = [];
  for (let f = -3; f <= 3; f++) {
    for (let r = -3; r <= 3; r++) {
      if ((Math.abs(f) === 3) === (Math.abs(r) === 3)) continue; // (inside the chamber, or a corner nobody sees)
      for (let up = 0; up <= 2; up++) out.push(cell(nest, f, r, up));
    }
  }
  for (let k = 1; k < deep(nest); k++) {
    for (const r of [-1, 1]) for (const up of [k, k + 1]) if (up < deep(nest)) out.push(cell(nest, DOOR_F + k, r, up));
  }
  return out;
}

/**
 * Make the nest's walls match the wall level. Only blocks that ARE nest wall (the colony's wall block, see
 * colony.js wallBlock, or one of our own wall blocks) are ever changed: a tunnel you dug or a chest you set
 * into the wall stays as it is. Returns { changed, tough, waiting }.
 */
function buildWalls(queen, nest) {
  const dim = queen.dimension;
  const walls = wallsOf(queen);
  const plain = wallBlock(queen);
  const want = walls ? walls.block : plain;
  let changed = 0;
  let tough = 0;
  let waiting = false;
  for (const p of wallCells(nest)) {
    const block = blockAt(dim, p);
    if (!block) {
      waiting = true;
      continue;
    }
    try {
      const type = block.typeId;
      if (type !== want && (type === plain || WALL_BLOCKS.has(type))) {
        block.setType(want);
        changed++;
      }
      if (walls && block.typeId === want) tough++;
    } catch {}
  }
  if (!waiting) queen.setDynamicProperty("ants:walls_built", walls ? colonyLevel(queen, WALLS_KEY) : undefined);
  return { changed, tough, waiting };
}

// ---- what raids ask (raids.js setRaidDefenses) ---------------------------------------------------
function doorShut(queen) {
  const door = doorOf(queen);
  return !!door && getHp(queen, door) > 0 && !doors.get(queen.id)?.blocked;
}

setRaidDefenses({
  doorShut,
  // walls nobody digs through send diggers to the door at once (see sendToDoor), so no extra waiting then
  digSlow: (queen) => {
    const walls = wallsOf(queen);
    return !walls ? 1 : walls.solid && doorShut(queen) ? 1 : walls.slow;
  },
  sendToDoor: (queen, raider) => {
    const walls = wallsOf(queen);
    const nest = walls?.solid && doorShut(queen) && nestRecord(queen);
    if (!nest) return false;
    const st = stateOf(queen);
    try {
      if (!inTunnel(nest, rel(nest, raider.location))) raider.teleport(mid(cell(nest, DOOR_F + 1 + (st.sent % 2), 0, 1 + (st.sent % 2)), 0.05));
    } catch {
      return false;
    }
    st.sent++;
    return true;
  },
  line: (queen) => {
    const door = doorOf(queen);
    if (!door) return "";
    const hp = getHp(queen, door);
    if (hp <= 0) return " · §cDoor broken";
    return hp < door.hp || doors.get(queen.id)?.mode === MODE.LOCKED ? ` · §bDoor ${Math.ceil((hp / door.hp) * 100)}%` : "";
  },
});

// ---- buying, and keeping things in place ------------------------------------------------------------
onUpgrade((player, key, level) => {
  if (key !== DOOR_KEY && key !== WALLS_KEY) return;
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest) return;
  if (key === DOOR_KEY) {
    const door = DOORS[level - 1];
    if (!door) {
      removeDoor(queen, nest);
      return;
    }
    doors.delete(queen.id);
    const st = stateOf(queen);
    queen.setDynamicProperty("ants:door_hp", undefined); // a new door is a whole door
    showDoor(queen, nest, door, st, MODE.SHUT, 0);
    const at = doorMid(nest);
    sound({ dimension: queen.dimension, location: at }, "random.anvil_use", { pitch: 1.1, volume: 0.8 });
    puff(queen.dimension, "minecraft:villager_happy", at, 8, 0.6);
    if (!st.blocked) {
      tell(player, `§aYour ants put up the ${door.name}!§r It is at the bottom of your nest tunnel. It opens for you and your ants, and locks when raiders come.`
        + (door.zap > 0 ? " §bIt zaps raiders who touch it!" : ""));
    }
  } else {
    const walls = WALLS[level - 1];
    const done = buildWalls(queen, nest);
    if (!walls) return;
    sound({ dimension: queen.dimension, location: mid(nest.c, 1) }, "dig.stone", { pitch: 0.8, volume: 1 });
    for (const p of wallCells(nest).filter((_, i) => i % 6 === 0)) particle(queen.dimension, "minecraft:villager_happy", mid(p, 0.5));
    tell(player, `§aYour ants built ${walls.name} round the queen's chamber!§r `
      + (walls.solid ? "Raiders can't dig through them: they have to break your door." : `Raiders need ${walls.slow} times longer to dig in.`)
      + (done.waiting ? " §7(The rest follows when the whole nest is in sight.)" : ""));
  }
});

// every colony tick (5 s): put the door back if it went missing; now and then look the walls over
const wallTicks = new Map(); // queen id -> colony ticks since the walls were last looked over
onColonyTick((queen) => {
  const nest = nestRecord(queen);
  if (!nest) return;
  const door = doorOf(queen);
  if (door) {
    const st = stateOf(queen);
    const hp = getHp(queen, door);
    const mode = hp <= 0 ? MODE.BROKEN : st.mode === MODE.LOCKED || st.mode === MODE.OPEN ? st.mode : MODE.SHUT;
    showDoor(queen, nest, door, st, mode, hp <= 0 ? 3 : crackOf(hp, door));
  }
  const built = queen.getDynamicProperty("ants:walls_built");
  const level = colonyLevel(queen, WALLS_KEY);
  if (!level && built === undefined) return;
  const n = (wallTicks.get(queen.id) ?? D.WALLS_EVERY) + 1;
  if (n < D.WALLS_EVERY && built === (level || undefined)) {
    wallTicks.set(queen.id, n);
    return;
  }
  wallTicks.set(queen.id, 0);
  buildWalls(queen, nest);
});

// ---- for traps.js: the nest's own words, and who is an enemy ------------------------------------------------
export { DOOR_F, cell, mid, rel, deep, inTunnel, isEnemy, blockAt, puff, myAnt, raidOn };

// ---- the shop's Defenses page ---------------------------------------------------------------------
const ROWS = { [DOOR_KEY]: DOORS, [WALLS_KEY]: WALLS };
const ICON = { [DOOR_KEY]: (row) => `textures/ants/items/door_${row.key}`, [WALLS_KEY]: (row) => `textures/ants/items/wall_${row.key}` };
/** The page's rows, in order: the door, the walls, then whatever traps.js added. */
const rowKeys = () => {
  for (const x of extraRows) {
    ROWS[x.key] = x.rows;
    ICON[x.key] = x.icon;
  }
  return Object.keys(ROWS);
};
const stars = (level, top) => "★".repeat(level) + "☆".repeat(top - level);
const sleep = (ticks) => new Promise((done) => system.runTimeout(done, ticks));
async function show(player, form) {
  for (let tries = 0; tries < 10; tries++) {
    let res;
    try {
      res = await form.show(player);
    } catch {
      return undefined; // test players can't see forms
    }
    if (!res.canceled || res.cancelationReason !== "UserBusy") return res;
    await sleep(10);
  }
  return undefined;
}

/** The words on a row's button. */
function rowButton(player, key) {
  const q = quoteUpgrade(player, key);
  const rows = ROWS[key];
  const have = q.level > 0 ? `${rows[q.level - 1].name} ${stars(q.level, q.top)}` : q.name;
  if (q.maxed) return `${have}\n§6The best!`;
  if (q.needsQueen) return `${have}\n§8Go to your queen`;
  const next = rows[q.next - 1].name;
  return q.missing <= 0 ? `${have}\n§2${q.level > 0 ? "Next" : "Buy"}: ${next} for ${q.cost}` : `${have}\n§8${next} costs ${q.cost}`;
}

/** The words on a row's own screen. */
function rowLines(player, key) {
  const up = UPGRADE_BY_KEY[key];
  const q = quoteUpgrade(player, key);
  const lines = [up.text, "§7For your whole colony.", ""];
  if (q.level > 0) lines.push(`§lNow:§r ${up.levels[q.level - 1].text}`);
  if (q.maxed) return [...lines, "", "§6This is the best one!"];
  lines.push(`§l${q.level > 0 ? "Next" : "First"}:§r ${up.levels[q.next - 1].text}`, "");
  lines.push(`Costs §l${q.cost}§r ${CURRENCY}. You have §l${q.points}§r.`);
  if (q.needsQueen) lines.push("§cGo home to your queen to buy this.§r");
  else if (q.missing > 0) lines.push(`§cYou need ${q.missing} more ${CURRENCY}.§r`, "§7Tip: winning a raid pays lots of points.");
  return lines;
}

function pageBody(player) {
  const queen = queenOf(player);
  const lines = [`You have §l${getPoints(player)} ${CURRENCY}§r.`, "Keep raiders away from your queen!", ""];
  const door = queen && doorOf(queen);
  const walls = queen && wallsOf(queen);
  lines.push(door ? `§lDoor:§r ${door.name} (${Math.ceil(getHp(queen, door))}/${door.hp})` : "§lDoor:§r none yet. Raiders walk straight in.");
  lines.push(walls ? `§lWalls:§r ${walls.name}` : "§lWalls:§r plain mud. Raiders dig through fast.");
  if (queen) {
    for (const x of extraRows) {
      try {
        const line = x.status?.(queen);
        if (line) lines.push(line);
      } catch {}
    }
  }
  return lines.join("\n");
}

async function rowScreen(player, key, back) {
  const up = UPGRADE_BY_KEY[key];
  const q = quoteUpgrade(player, key);
  const rows = ROWS[key];
  const form = new ActionFormData().title(q.level > 0 ? `${rows[q.level - 1].name} ${stars(q.level, q.top)}` : up.name).body(rowLines(player, key).join("\n"));
  const actions = [];
  if (!q.maxed && !q.needsQueen && q.missing <= 0) {
    form.button(`Buy the ${rows[q.next - 1].name}!`, ICON[key](rows[q.next - 1]));
    actions.push(() => {
      const result = buyUpgrade(player, key);
      if (result.ok) {
        try {
          player.onScreenDisplay.setTitle(`§6${rows[result.level - 1].name}!`, { subtitle: "Your ants are building it", fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
          player.playSound("random.levelup", { volume: 0.7, pitch: 1.0 });
        } catch {}
      }
      return defensesScreen(player, back);
    });
  }
  form.button("Back");
  actions.push(() => defensesScreen(player, back));
  const res = await show(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  await actions[res.selection]?.();
}

async function defensesScreen(player, back) {
  const form = new ActionFormData().title("Defenses").body(pageBody(player));
  const actions = [];
  for (const key of rowKeys()) {
    const q = quoteUpgrade(player, key);
    const row = ROWS[key][(q.next ?? q.top) - 1];
    form.button(rowButton(player, key), ICON[key](row));
    actions.push(() => rowScreen(player, key, back));
  }
  form.button("Back");
  actions.push(() => back?.());
  const res = await show(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  await actions[res.selection]?.();
}

const PAGE_LABEL = "Defenses\n§8Doors, walls and traps";
addShopPage({
  label: () => PAGE_LABEL,
  icon: "textures/ants/items/defenses",
  show: (player) => hasColony(player),
  run: (player, back) => defensesScreen(player, back).catch((e) => console.warn(`[ants] defenses page failed: ${e} ${e?.stack ?? ""}`)),
});

// ---- commands ---------------------------------------------------------------------------------------
// /scriptevent ants:defenses            what your nest has
// /scriptevent ants:defenses hit <n>    take n off your door, as raiders would     ... mend    mend it now
// /scriptevent ants:defenses walls      look the walls over right now
// (buying for free: /scriptevent ants:points level door 2   and   ... level walls 3)
addCommand("defenses", (player, words) => {
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest) {
    tell(player, "Your queen is not near.");
    return;
  }
  const door = doorOf(queen);
  if (words[0] === "hit" && door) hitDoor(queen, nest, door, stateOf(queen), Number(words[1]) || 1);
  else if (words[0] === "mend" && door) mend(queen, nest, door, stateOf(queen));
  else if (words[0] === "walls") buildWalls(queen, nest);
  const walls = wallsOf(queen);
  tell(player, `§7Door: ${door ? `${door.name} ${Math.ceil(getHp(queen, door))}/${door.hp}` : "none"} · Walls: ${walls ? walls.name : "plain"}`);
});

// /scriptevent ants:debug defset BITE_EVERY 0.5   change one of the D numbers until the world is closed (tests)
addDebugCommand("defset", (player, words) => {
  if (words[0] in D) D[words[0]] = words[1] === "true" ? true : words[1] === "false" ? false : Number(words[1]);
});

addDebug("defenses", (player) => {
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  const page = { label: PAGE_LABEL, shown: hasColony(player) };
  if (!nest) return { loaded: false, page };
  const door = doorOf(queen);
  const walls = wallsOf(queen);
  const st = doors.get(queen.id);
  const type = (p) => blockAt(queen.dimension, p)?.typeId ?? null;
  const cells = wallCells(nest);
  return {
    loaded: true,
    door: door ? {
      level: colonyLevel(queen, DOOR_KEY), key: door.key, name: door.name, hp: getHp(queen, door), max: door.hp, zap: door.zap,
      mode: st?.mode ?? -1, crack: st?.crack ?? -1, at: doorCells(nest), blocks: doorCells(nest).map(type), blocked: st?.blocked ?? false,
      gate: st?.gate ?? 0, fix: Math.round((st?.fix ?? 0) * 10) / 10, zaps: st?.zaps ?? 0, slipped: st?.slipped ?? 0, sent: st?.sent ?? 0, opens: st?.opens ?? 0, locks: st?.locks ?? 0,
      shut: doorShut(queen),
    } : null,
    walls: {
      level: colonyLevel(queen, WALLS_KEY), key: walls?.key ?? null, name: walls?.name ?? null, slow: walls?.slow ?? 1, solid: walls?.solid ?? false,
      plain: wallBlock(queen), cells: cells.length, tough: cells.filter((p) => WALL_BLOCKS.has(type(p))).length, built: queen.getDynamicProperty("ants:walls_built") ?? 0,
    },
    page: {
      ...page, body: pageBody(player), rows: rowKeys(), buttons: rowKeys().map((k) => rowButton(player, k)),
      screens: Object.fromEntries(rowKeys().map((k) => [k, rowLines(player, k)])),
      quotes: Object.fromEntries(rowKeys().map((k) => [k, quoteUpgrade(player, k)])),
    },
  };
});
