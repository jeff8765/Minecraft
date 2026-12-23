// Boss battles: sea bosses you call on purpose and fight with the Harpoon.
//
//   Big Pinch (giant crab)     Crab Rattle        in shallow sea water
//   Old Gnasher (giant shark)  Giant Shark Lure   out at sea (7+ deep)      - after Big Pinch is beaten
//   The Kraken (and its arms)  Kraken Horn        over deep water (12+)     - after Old Gnasher is beaten
//   ...and three hard ones after the Kraken: Prickles the giant pufferfish, the Foggy Dutchman (a ghost ship) and
//   Stormcoil the sea serpent. Their fights are in boss_more.js; everything they share with the first three (calling,
//   the fight's clock, hurting and tossing players, winning, the Shack Desk page) is here.
//
// Buy the call item at the Shack Desk ("Boss Battles"), go to the right kind of water and use it: the boss
// comes up in front of you. One boss at a time. Every number is in tools/ocean/boss_gen.py (-> boss_table.js).
//
// How a boss works: it has no mind of its own in the game - THIS file moves it every tick (teleport) and
// decides what it does (a little state machine for each boss: BRAIN). The entity property ocean:act tells the
// game which move to show; ocean:shield makes it safe from every hit (the crab's spin, the Kraken's arms out).
// Every attack gives a warning first (a move you can see, bubbles, a sound), and after its big attacks a boss
// is TIRED for a few seconds: harpoon hits count double then.
//
// Kind rules: a boss never comes by itself. Everybody in the fight can breathe under water. It can't kill you: a hit that would is turned into being tossed
// out of the fight (toss) - you land back at your shack (or far away on the water) with half your hearts, and
// the boss gets a little health back. A boss left alone goes home and the call item comes back.
//
// Cheats / tests:  /scriptevent ocean:boss crab|shark|kraken   call one here (free, any order)
//                  /scriptevent ocean:boss stop                send it home
import { world, system, ItemStack, GameMode, EntityDamageCause } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { FIGHT, BOSSES, ORDER, ARM, BOSS_BY_ID, BOSS_BY_CALL } from "./boss_table.js";
import { state, saveState, me, saveMe, addMoney, spend, money, upgradeLevel, $ } from "./state.js";
import { tell, tellAll, actionBar, title, sound, ding, particle, blockAt, isWater, isSeaAt, giveItem, takeItem, OW, rand } from "./util.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";
import { addDeskButton } from "./desk.js";
import { shackSite, spot } from "./shack.js";
import { onHarpoonHit, onHarpoonPath } from "./dive.js";
import { showForm } from "./ui.js";

export const T = (seconds) => Math.round(seconds * 20);
export const now = () => system.currentTick;
export const DEG = 180 / Math.PI;
export const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
export const yawTo = (from, to) => Math.atan2(-(to.x - from.x), to.z - from.z) * DEG; // the way a mob at `from` turns to look at `to`
export const ahead = (yaw) => ({ x: -Math.sin(yaw / DEG), z: Math.cos(yaw / DEG) }); // one step forward for that turn
export const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
export const between = (pair) => rand(pair[0], pair[1]);
export const mid = (player) => ({ x: player.location.x, y: player.location.y + 0.9, z: player.location.z });
/** Turn a toward b by at most `step` degrees. */
export function turnTo(a, b, step) {
  const d = ((b - a + 540) % 360) - 180;
  return a + clamp(d, -step, step);
}

let fight = null; // the one fight going on: see startFight
const last = { ended: null }; // how the last fight ended (for tests)
let lastLog = []; // ...and what happened in it
let frozen = false; // tests: the boss does nothing by itself
let calm = false; // tests: the boss moves about but never starts an attack by itself
let anyWater = false; // tests: any water counts as the sea (the flat test world has no sea biome)

// ------------------------------------------------------------------------------- water
const WET = /kelp|seagrass|bubble_column|sea_pickle|coral|ocean:.*(plant|crop|weed)/;
export const wet = (b) => !!b && (isWater(b) || b.isWaterlogged || WET.test(b.typeId));
export const solid = (b) => !!b && !b.isAir && !wet(b);

/** The water at a place: { sea: y of the surface, depth: blocks of water, floor: y of the sea floor's top }, or
 * undefined (no water near that height, or not loaded). */
export function column(dim, x, z, yHint) {
  let y = Math.floor(yHint) + 10;
  const low = y - 44;
  let b = blockAt(dim, { x, y, z });
  if (!b) return undefined;
  while (y > low && !wet(b)) {
    y--;
    b = blockAt(dim, { x, y, z });
    if (!b) return undefined;
  }
  if (!wet(b)) return undefined;
  const top = y;
  let depth = 0;
  while (depth < 90 && wet(blockAt(dim, { x, y: top - depth, z }))) depth++;
  return { sea: top + 0.9, depth, floor: top - depth + 1 };
}

/** The top of the ground under a walker near height y (undefined: a wall, a pit, or not loaded). */
function floorAt(dim, x, z, y) {
  for (let yy = Math.floor(y) + 2; yy >= Math.floor(y) - 4; yy--) {
    const b = blockAt(dim, { x, y: yy, z });
    if (!b) return undefined;
    if (solid(b)) return yy + 1;
  }
  return undefined;
}

// ------------------------------------------------------------------------------- the fight
export const health = (e) => {
  const h = e.getComponent("minecraft:health");
  return { h, cur: h.currentValue, max: h.effectiveMax };
};
export const note = (f, what, more) => {
  f.log.push({ t: now() - f.t0, what, ...more });
  if (f.log.length > 400) f.log.shift();
};

/** Show a move (an animation name from the boss's acts list). */
export function show(f, act, who = f) {
  if (who.act === act) return;
  who.act = act;
  const list = who === f ? f.cfg.acts : ARM.acts;
  try {
    (who === f ? f.boss : who.e).setProperty("ocean:act", Math.max(0, list.indexOf(act)));
  } catch {}
}
/** Go to a state of the boss's brain (and show its move). */
export function go(f, state_, act) {
  f.state = state_;
  f.since = now();
  if (act) show(f, act);
  note(f, "state", { state: state_ });
}
export function setShield(f, on) {
  f.shield = on;
  try {
    f.boss.setProperty("ocean:shield", on);
  } catch {}
}
/** Put the boss where the script says it is. */
function place(f) {
  const p = f.pos;
  const pitch = f.pitch ?? 0; // (the sea serpent's head tips up and down as it swims)
  if (f.put && f.put.x === p.x && f.put.y === p.y && f.put.z === p.z && f.put.yaw === f.yaw && f.put.pitch === pitch) return;
  f.put = { x: p.x, y: p.y, z: p.z, yaw: f.yaw, pitch };
  try {
    f.boss.teleport(p, { rotation: { x: pitch, y: f.yaw } });
  } catch {}
}
export const face = (f, to, step = 12) => (f.yaw = turnTo(f.yaw, yawTo(f.pos, to), step));

function fighters(f) {
  try {
    return f.dim
      .getPlayers({ location: f.pos, maxDistance: FIGHT.range })
      .filter((p) => p.getGameMode() !== GameMode.Spectator && p.getComponent("minecraft:health").currentValue > 0);
  } catch {
    return [];
  }
}
/** The player nearest to a point (flat), of those in the fight. */
export function nearest(f, to = f.pos) {
  let best, bd = Infinity;
  for (const p of f.players) {
    if (!p.isValid) continue;
    const d = flat(p.location, to);
    if (d < bd) (bd = d), (best = p);
  }
  return best;
}

function startFight(key, at, sea, yaw, caller) {
  const cfg = BOSSES[key];
  const dim = OW();
  const boss = dim.spawnEntity(cfg.id, at);
  fight = {
    key, cfg, dim, boss, id: boss.id, t0: now(), pos: { ...at }, yaw, home: { ...at }, sea,
    caller: caller?.name ?? null, state: "", since: now(), phase: 1, alone: 0, players: [], log: [],
    rest: 0, n: 0, tired: false, shield: false, arms: [], bubbles: [], tossed: 0, act: null, extra: [],
  };
  world.setDynamicProperty("ocean:boss", JSON.stringify({ key, home: fight.home, sea, caller: fight.caller }));
  place(fight);
  BRAIN[key].start(fight);
  return fight;
}

/** After a restart (or a boss somebody summoned): take up the fight with a boss that is already there. */
function adopt() {
  let found;
  try {
    for (const e of OW().getEntities({ families: ["ocean_boss"] })) {
      if (health(e).cur <= 0) continue; // (a beaten boss, still falling over)
      if (BOSS_BY_ID[e.typeId] && !found) found = e;
      else e.remove(); // a second boss, or arms / body pieces / shots left over
    }
  } catch {
    return;
  }
  if (!found) return;
  let saved = {};
  try {
    saved = JSON.parse(world.getDynamicProperty("ocean:boss") ?? "{}");
  } catch {}
  const cfg = BOSS_BY_ID[found.typeId];
  const at = found.location;
  const col = column(found.dimension, at.x, at.z, at.y + 6);
  fight = {
    key: cfg.key, cfg, dim: found.dimension, boss: found, id: found.id, t0: now(), pos: { ...at }, yaw: found.getRotation().y,
    home: saved.key === cfg.key && saved.home ? saved.home : { ...at }, sea: saved.key === cfg.key && saved.sea ? saved.sea : col?.sea ?? at.y + 5,
    caller: saved.caller ?? null, state: "", since: now(), phase: 1, alone: 0, players: [], log: [],
    rest: 0, n: 0, tired: false, shield: false, arms: [], bubbles: [], tossed: 0, act: null, extra: [],
  };
  BRAIN[cfg.key].start(fight, true);
}

function endFight(how) {
  const f = fight;
  fight = null;
  last.ended = { how, key: f?.key, tick: now() };
  if (f) lastLog = f.log;
  world.setDynamicProperty("ocean:boss", undefined);
  if (!f) return;
  // its arms, the pieces of its body, the things it shot: all gone with it
  for (const e of [...f.arms.map((a) => a.e), ...f.extra]) {
    try {
      if (e.isValid) e.remove();
    } catch {}
  }
}

/** The boss goes home (nobody is there, or the fight took too long): the call item comes back. */
function leave(f, how) {
  try {
    if (f.boss.isValid) {
      particle(f.dim, "minecraft:water_splash_particle_manual", f.pos);
      sound(f.dim, "random.splash", f.pos, { volume: 1.5, pitch: 0.6 });
      f.boss.remove();
    }
  } catch {}
  const back = world.getAllPlayers().find((p) => p.name === f.caller);
  if (back && how !== "stop") {
    giveItem(back, new ItemStack(f.cfg.call.item, 1));
    tell(back, `§7${f.cfg.name} went back into the sea. You got your §f${f.cfg.call.name}§7 back - call it again when you're ready!`);
  }
  endFight(how);
}

/** Beaten! Trophies, Sand Dollars, records. */
function win(f) {
  const cfg = f.cfg;
  const secs = Math.max(1, Math.round((now() - f.t0) / 20));
  const time = `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, "0")}`;
  const s = state();
  s.bosses ??= {};
  const first = !s.bosses[f.key];
  s.bosses[f.key] = (s.bosses[f.key] ?? 0) + 1;
  saveState();
  const prize = cfg.prize * (first ? 2 : 1);
  addMoney(prize);
  let winners = [];
  try {
    winners = f.dim.getPlayers({ location: f.pos, maxDistance: FIGHT.range + 16 });
  } catch {}
  for (const p of winners) {
    giveItem(p, new ItemStack(cfg.trophy.item, 1));
    const rec = me(p);
    rec.bosses ??= {};
    const r = rec.bosses[f.key] ?? { wins: 0 };
    r.wins++;
    r.best = Math.min(r.best ?? 1e9, secs);
    rec.bosses[f.key] = r;
    saveMe(p, rec);
    title(p, `§6§l${cfg.name} is beaten!`, `in ${time} - you won §f${cfg.trophy.name}`, 70);
    ding(p, "random.levelup", 0.8);
  }
  for (let i = 0; i < 6; i++) particle(f.dim, "minecraft:totem_particle", { x: f.pos.x + rand(-2, 2), y: f.pos.y + rand(0.5, 3), z: f.pos.z + rand(-2, 2) });
  sound(f.dim, "random.totem", f.pos, { volume: 1 });
  const next = ORDER[ORDER.indexOf(f.key) + 1];
  tellAll(
    `§6§l${cfg.name} is beaten!§r ${winners.map((p) => p.name).join(" and ") || "Somebody"} won in ${time}. The shack gets ${$(prize)}${first ? " (double for the first time!)" : ""}.` +
      (first && next ? ` §dA new boss is waiting at the Shack Desk: ${BOSSES[next].name}!` : "")
  );
  last.win = { key: f.key, secs, prize, first, winners: winners.map((p) => p.name) };
  endFight("won");
}

world.afterEvents.entityDie.subscribe((ev) => {
  if (!fight || ev.deadEntity?.id !== fight.id) return;
  try {
    win(fight);
  } catch (e) {
    console.warn(`[ocean] boss win: ${e}`);
    endFight("error");
  }
});

// ------------------------------------------------------------------------------- hurting players (never to death)
/** A boss attack lands on a player: damage and a shove away from `from`; a hit that would kill tosses them out. */
export function hurt(f, player, damage, from, push = 1, what = "hit") {
  if (!player?.isValid) return false;
  const mode = player.getGameMode();
  note(f, "hurt", { who: player.name, damage, by: what });
  if (mode === GameMode.Creative || mode === GameMode.Spectator) return false;
  const hp = player.getComponent("minecraft:health");
  if (hp.currentValue - damage < 1) {
    toss(f, player);
    return true;
  }
  player.applyDamage(damage, { cause: EntityDamageCause.entityAttack, damagingEntity: f.boss });
  const dx = player.location.x - from.x,
    dz = player.location.z - from.z;
  const d = Math.hypot(dx, dz) || 1;
  try {
    player.applyKnockback({ x: (dx / d) * push, z: (dz / d) * push }, 0.3 * push);
  } catch {}
  return true;
}

/** Out of the fight instead of dying: back to the shack (or far off on the water), healed a bit. */
function toss(f, player) {
  f.tossed++;
  let to;
  try {
    const home = shackSite() ? spot("arrive") : null;
    if (home && flat(home, player.location) < 250) to = { x: home.x, y: home.y, z: home.z };
  } catch {}
  if (!to) {
    let dx = player.location.x - f.pos.x,
      dz = player.location.z - f.pos.z;
    const d = Math.hypot(dx, dz);
    if (d < 0.1) (dx = 1), (dz = 0);
    else (dx /= d), (dz /= d);
    for (const far of [FIGHT.toss_far, FIGHT.toss_far * 0.7, FIGHT.toss_far * 0.4, 0]) {
      const x = f.pos.x + dx * far,
        z = f.pos.z + dz * far;
      const col = column(f.dim, x, z, f.sea);
      if (col) {
        to = { x, y: col.sea + 0.1, z };
        break;
      }
      // dry land there: stand on it
      for (let y = Math.floor(f.sea) + 8; y > f.sea - 6 && !to; y--) {
        const b = blockAt(f.dim, { x, y, z });
        if (!b) break;
        if (solid(b)) to = { x, y: y + 1, z };
      }
      if (to) break;
    }
    to ??= { ...player.location };
  }
  try {
    player.teleport(to, { dimension: f.dim });
    const hp = player.getComponent("minecraft:health");
    hp.setCurrentValue(Math.max(hp.currentValue, FIGHT.toss_health));
    player.addEffect("resistance", T(6), { amplifier: 3, showParticles: false });
    player.addEffect("water_breathing", T(30), { amplifier: 0, showParticles: false });
    player.extinguishFire?.();
  } catch (e) {
    console.warn(`[ocean] boss toss: ${e}`);
  }
  title(player, "§cSplash!", `${f.cfg.name} tossed you out of the fight`, 60);
  tell(player, `§c${f.cfg.name} tossed you out of the fight!§r Catch your breath, then go and get it. §7(${f.cfg.tip})`);
  ding(player, "random.splash", 0.7);
  try {
    const b = health(f.boss);
    b.h.setCurrentValue(Math.min(b.max, b.cur + b.max * FIGHT.toss_heals));
  } catch {}
  f.rest = Math.max(f.rest, T(4));
  note(f, "toss", { who: player.name, to });
}

// ------------------------------------------------------------------------------- the harpoon (and fists) on a boss
const SHIELD_SAYS = {
  crab: "§7Clang! It's spinning too fast - wait until it is dizzy!",
  kraken: "§7The Kraken shrugs it off - beat its arms first!",
  puffer: "§7Boing! Puffed up, nothing gets through - wait until it lets its air out!",
  ship: "§7It's under the waves - wait until it comes up!",
};

/** A harpoon bolt hit a boss (`damage`: instead of the harpoon's own, e.g. for a hit on a piece of its body). */
export function bossHit(player, boss, damage_) {
  const f = fight?.id === boss.id ? fight : null;
  let shielded = false;
  try {
    shielded = !!boss.getProperty("ocean:shield");
  } catch {}
  if (shielded) {
    sound(boss.dimension, "item.shield.block", boss.location, { volume: 0.8, pitch: 1.3 });
    actionBar(player, SHIELD_SAYS[f?.key] ?? "§7It shrugs it off!");
    if (f) note(f, "blocked", { who: player.name });
    return "shield";
  }
  const damage = (damage_ ?? FIGHT.harpoon) * (f?.tired ? FIGHT.tired_times : 1);
  system.run(() => {
    try {
      if (!boss.isValid) return;
      boss.applyDamage(damage, { cause: EntityDamageCause.entityAttack, damagingEntity: player });
      particle(boss.dimension, "minecraft:critical_hit_emitter", { x: boss.location.x, y: boss.location.y + 1.2, z: boss.location.z });
    } catch (e) {
      console.warn(`[ocean] boss hit: ${e}`);
    }
  });
  if (f?.tired) actionBar(player, "§6§lGreat hit!§r It counts double while it is tired!");
  if (f) note(f, "harpoon", { who: player.name, damage });
  return "boss";
}

// creatures that belong to a boss (pieces of its body, things it shoots): what a bolt - or a fist - does to one
const partHits = {};
/** addPartHit(typeId, (player, entity, fight) => "what happened") */
export const addPartHit = (typeId, fn) => (partHits[typeId] = fn);

onHarpoonHit((player, target) => {
  if (target.typeId === ARM.id) return armHit(player, target) ?? "arm";
  if (BOSS_BY_ID[target.typeId]) return bossHit(player, target);
  if (partHits[target.typeId]) return partHits[target.typeId](player, target, fight) ?? "part";
  return undefined;
});
// a long boss with a small box: a bolt that passes close to its body anywhere from nose to tail hits
onHarpoonPath((dim, a, b) => {
  const f = fight;
  if (!f || !f.boss.isValid) return undefined;
  if (f.cfg.hull) {
    // the ghost ship: anywhere along its hull, from under its keel up into its lower sails
    if (f.hidden) return undefined;
    const dir = ahead(f.yaw);
    const { r, low, high } = f.cfg.hull;
    for (let i = 0; i <= 4; i++) {
      const t = i / 4;
      const p = { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, z: a.z + (b.z - a.z) * t };
      const rx = p.x - f.pos.x,
        rz = p.z - f.pos.z;
      const along = rx * dir.x + rz * dir.z;
      if (Math.abs(along) <= f.cfg.long / 2 && Math.abs(rx * dir.z - rz * dir.x) <= r && p.y - f.pos.y >= low && p.y - f.pos.y <= high) return f.boss;
    }
    return undefined;
  }
  if (f.cfg.head_hit) {
    // the sea serpent: its head is the hit that counts, and it swims fast - a near miss on it (anywhere from
    // the middle of its head to the tip of its snout) is a hit
    const dir = ahead(f.yaw);
    const { r, snout } = f.cfg.head_hit;
    for (let i = 0; i <= 4; i++) {
      const t = i / 4;
      const rx = a.x + (b.x - a.x) * t - f.pos.x,
        rz = a.z + (b.z - a.z) * t - f.pos.z;
      const along = clamp(rx * dir.x + rz * dir.z, 0, snout);
      if (Math.hypot(rx - dir.x * along, a.y + (b.y - a.y) * t - (f.pos.y + 1.2), rz - dir.z * along) <= r) return f.boss;
    }
    return undefined;
  }
  if (f.key !== "shark") return undefined;
  const dir = ahead(f.yaw);
  const half = f.cfg.long / 2 - 0.6;
  for (let i = 0; i <= 4; i++) {
    const t = i / 4;
    const p = { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, z: a.z + (b.z - a.z) * t };
    const rx = p.x - f.pos.x,
      rz = p.z - f.pos.z;
    const along = clamp(rx * dir.x + rz * dir.z, -half, half);
    if (Math.hypot(rx - dir.x * along, p.y - (f.pos.y + 1.1), rz - dir.z * along) <= 1.3) return f.boss;
  }
  return undefined;
});
// arms (and other parts) can be punched too (a hit is a hit)
world.afterEvents.entityHitEntity.subscribe((ev) => {
  const id = ev.hitEntity?.typeId;
  if ((id !== ARM.id && !partHits[id]) || ev.damagingEntity?.typeId !== "minecraft:player") return;
  try {
    if (id === ARM.id) armHit(ev.damagingEntity, ev.hitEntity);
    else partHits[id](ev.damagingEntity, ev.hitEntity, fight, true);
  } catch {}
});

// ------------------------------------------------------------------------------- Big Pinch, the giant crab
/** Walk along the sea floor toward a point. Returns false if the way is blocked. */
function crabWalk(f, to, speed, stopAt = 0) {
  const dx = to.x - f.pos.x,
    dz = to.z - f.pos.z;
  const d = Math.hypot(dx, dz);
  const step = Math.min(speed, d - stopAt);
  if (step <= 0.001) return true;
  const nx = f.pos.x + (dx / d) * step,
    nz = f.pos.z + (dz / d) * step;
  if (flat({ x: nx, z: nz }, f.home) > f.cfg.leash) return false;
  const fy = floorAt(f.dim, nx, nz, f.pos.y);
  if (fy === undefined || fy - f.pos.y > 1.6) return false;
  f.pos = { x: nx, y: f.pos.y + clamp(fy - f.pos.y, -0.3, 0.3), z: nz };
  return true;
}

function crabRest(f) {
  f.rest = T(f.phase === 2 ? f.cfg.fast_rest : f.cfg.rest);
  go(f, "chase", "idle");
}
export function tire(f, seconds) {
  f.tired = true;
  f.tiredFor = T(seconds);
  go(f, "tired", "tired");
  sound(f.dim, "mob.ravager.stun", f.pos, { volume: 1.2 });
  for (const p of f.players) actionBar(p, `§e§l${f.cfg.name} is tired - hit it now!`);
}

const crab = {
  start(f) {
    f.close = 0;
    go(f, "come", "idle");
    sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.5, pitch: 1.2 });
  },
  angry(f) {
    sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.5, pitch: 1.4 });
    for (const p of f.players) actionBar(p, `§c${f.cfg.name} is angry! Watch out - now it can spin!`);
  },
  step(f) {
    const c = f.cfg;
    const age = now() - f.since;
    const tgt = nearest(f);
    switch (f.state) {
      case "come":
        if (age % 4 === 0) particle(f.dim, "minecraft:basic_bubble_particle_manual", { x: f.pos.x + rand(-1.5, 1.5), y: f.pos.y + 1, z: f.pos.z + rand(-1.5, 1.5) });
        if (age >= T(1.5)) crabRest(f);
        break;
      case "chase": {
        if (!tgt) return show(f, "idle");
        const d = flat(tgt.location, f.pos);
        const up = tgt.location.y - f.pos.y;
        face(f, tgt.location);
        let blocked = false;
        if (d > 3.2) blocked = !crabWalk(f, tgt.location, f.phase === 2 ? c.fast : c.speed, 3.0);
        show(f, d > 3.2 && !blocked ? "walk" : "idle");
        if (f.rest > 0) return;
        if (f.phase === 2 && f.n % 4 === 3) {
          f.n++;
          setShield(f, true);
          go(f, "spin_windup", "spin");
          sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.2, pitch: 1.6 });
        } else if (d <= c.pinch.reach) {
          f.n++;
          const high = up > 3 || up < -2.5;
          if (f.close++ % 3 === 2 || high) go(f, "slam_windup", "slam_windup");
          else go(f, "pinch_windup", "pinch_windup");
        } else if (d >= c.spit.from || blocked) {
          f.n++;
          f.spat = 0;
          go(f, "spit", "spit");
        }
        break;
      }
      case "pinch_windup":
        if (tgt) face(f, tgt.location, 6);
        if (age >= T(c.pinch.windup)) {
          go(f, "pinch", "pinch");
          const dir = ahead(f.yaw);
          sound(f.dim, "mob.turtle.egg.break", f.pos, { volume: 1.5, pitch: 0.6 });
          for (const p of f.players) {
            const rx = p.location.x - f.pos.x,
              rz = p.location.z - f.pos.z;
            const d = Math.hypot(rx, rz);
            const up = p.location.y - f.pos.y;
            if (d <= c.pinch.reach + 0.3 && up <= 3 && up >= -2.5 && (d < 1.5 || (rx * dir.x + rz * dir.z) / d > 0.2)) hurt(f, p, c.pinch.damage, f.pos, c.pinch.push, "pinch");
          }
        }
        break;
      case "pinch":
        if (age >= T(c.pinch.hit)) crabRest(f);
        break;
      case "slam_windup":
        if (age % 5 === 0) {
          // a ring of bubbles shows how far the slam reaches
          for (let i = 0; i < 10; i++) {
            const a = (i / 10) * 6.283 + age;
            particle(f.dim, "minecraft:basic_bubble_particle_manual", { x: f.pos.x + Math.cos(a) * c.slam.reach, y: f.pos.y + 0.4, z: f.pos.z + Math.sin(a) * c.slam.reach });
          }
        }
        if (age === 2) for (const p of f.players) actionBar(p, "§c§lIt's going to slam! Swim up!");
        if (age >= T(c.slam.windup)) {
          go(f, "slam", "slam");
          f.struck = false;
        }
        break;
      case "slam":
        if (!f.struck && age >= T(0.2)) {
          f.struck = true;
          sound(f.dim, "random.explode", f.pos, { volume: 0.7, pitch: 0.7 });
          particle(f.dim, "minecraft:large_explosion", { x: f.pos.x, y: f.pos.y + 0.5, z: f.pos.z });
          for (const p of f.players) {
            const up = p.location.y - f.pos.y;
            if (flat(p.location, f.pos) <= c.slam.reach && up <= c.slam.high && up >= -3) hurt(f, p, c.slam.damage, f.pos, c.slam.push, "slam");
            else if (flat(p.location, f.pos) <= c.slam.reach) note(f, "dodged", { who: p.name, by: "slam" });
          }
        }
        if (age >= T(c.slam.hit)) tire(f, c.slam.tired);
        break;
      case "tired":
        if (age >= f.tiredFor) {
          f.tired = false;
          crabRest(f);
        }
        break;
      case "spit":
        if (tgt) face(f, tgt.location);
        if (tgt && f.spat < c.spit.bubbles && age >= T(0.3 + c.spit.every * f.spat)) {
          f.spat++;
          const from = { x: f.pos.x + ahead(f.yaw).x * 1.6, y: f.pos.y + 1.3, z: f.pos.z + ahead(f.yaw).z * 1.6 };
          const to = mid(tgt);
          const d = Math.hypot(to.x - from.x, to.y - from.y, to.z - from.z) || 1;
          f.bubbles.push({ pos: from, vel: { x: ((to.x - from.x) / d) * c.spit.speed, y: ((to.y - from.y) / d) * c.spit.speed, z: ((to.z - from.z) / d) * c.spit.speed }, born: now() });
          sound(f.dim, "bubble.pop", from, { volume: 1.5, pitch: 0.6 });
        }
        if (age >= T(0.3 + c.spit.every * c.spit.bubbles + 0.4)) crabRest(f);
        break;
      case "spin_windup":
        if (age >= T(c.spin.windup)) {
          go(f, "spin", "spin");
          f.spun = {};
        }
        break;
      case "spin": {
        if (tgt) crabWalk(f, tgt.location, c.spin.speed, 0);
        if (age % 3 === 0) particle(f.dim, "minecraft:basic_bubble_particle_manual", { x: f.pos.x + rand(-2, 2), y: f.pos.y + 0.6, z: f.pos.z + rand(-2, 2) });
        for (const p of f.players) {
          const up = p.location.y - f.pos.y;
          if (flat(p.location, f.pos) <= c.spin.reach && up <= 3 && up >= -2.5 && now() - (f.spun[p.id] ?? -100) >= 20) {
            f.spun[p.id] = now();
            hurt(f, p, c.spin.damage, f.pos, c.spin.push, "spin");
          }
        }
        if (age >= T(c.spin.time)) {
          setShield(f, false);
          tire(f, c.spin.tired);
        }
        break;
      }
    }
  },
};

/** The crab's bubbles fly on by themselves. */
function stepBubbles(f) {
  if (!f.bubbles.length) return;
  const c = f.cfg.spit;
  f.bubbles = f.bubbles.filter((b) => {
    b.pos = { x: b.pos.x + b.vel.x, y: b.pos.y + b.vel.y, z: b.pos.z + b.vel.z };
    particle(f.dim, "minecraft:basic_bubble_particle_manual", b.pos);
    particle(f.dim, "minecraft:water_splash_particle_manual", b.pos);
    if (now() - b.born > T(c.life) || solid(blockAt(f.dim, b.pos))) return false;
    for (const p of f.players) {
      const m = mid(p);
      if (Math.hypot(m.x - b.pos.x, m.y - b.pos.y, m.z - b.pos.z) <= c.reach) {
        hurt(f, p, c.damage, { x: b.pos.x - b.vel.x, y: b.pos.y, z: b.pos.z - b.vel.z }, 0.6, "bubble");
        sound(f.dim, "bubble.pop", b.pos, { volume: 1.2 });
        return false;
      }
    }
    return true;
  });
}

// ------------------------------------------------------------------------------- Old Gnasher, the giant shark
/** Swim toward a point (stays in the water, its feet at least `under` blocks below the surface). */
export function swimTo(f, to, speed, under = 2.4, turn = 14) {
  const dx = to.x - f.pos.x,
    dy = to.y - f.pos.y,
    dz = to.z - f.pos.z;
  const d = Math.hypot(dx, dy, dz);
  if (d < 0.02) return false;
  const step = Math.min(speed, d);
  return swimBy(f, (dx / d) * step, (dy / d) * step, (dz / d) * step, under, turn);
}
export function swimBy(f, sx, sy, sz, under = 2.4, turn = 14) {
  let nx = f.pos.x + sx,
    ny = Math.min(f.pos.y + sy, f.sea - under),
    nz = f.pos.z + sz;
  const here = blockAt(f.dim, { x: nx, y: ny + 0.9, z: nz });
  if (!here || !wet(here)) {
    // land (or the edge of the loaded world) ahead: don't go there, rise a little instead
    if (!wet(blockAt(f.dim, { x: f.pos.x, y: ny + 0.9, z: f.pos.z }))) ny = Math.min(f.pos.y + 0.2, f.sea - under);
    f.pos = { x: f.pos.x, y: ny, z: f.pos.z };
    return false;
  }
  if (!wet(blockAt(f.dim, { x: nx, y: ny - 0.4, z: nz }))) ny = Math.min(Math.floor(ny - 0.4) + 1.4, f.sea - under); // the sea floor: stay just over it
  if (Math.hypot(sx, sz) > 0.02) f.yaw = turnTo(f.yaw, Math.atan2(-sx, sz) * DEG, turn);
  f.pos = { x: nx, y: ny, z: nz };
  return true;
}

const shark = {
  start(f) {
    f.ang = rand(0, 6.283);
    f.charges = 0;
    f.cycle = 0;
    f.swipeAt = now() + T(3);
    this.circle(f, 2.5);
    sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.5, pitch: 0.7 });
  },
  angry(f) {
    sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.5, pitch: 0.9 });
    for (const p of f.players) actionBar(p, `§c${f.cfg.name} is angry! It makes whirlpools now!`);
  },
  circle(f, seconds) {
    f.until = now() + T(seconds ?? between(f.phase === 2 ? f.cfg.circle.fast_time : f.cfg.circle.time));
    go(f, "circle", "swim");
  },
  step(f) {
    const c = f.cfg;
    const age = now() - f.since;
    const tgt = nearest(f);
    switch (f.state) {
      case "circle": {
        if (!tgt) return;
        const R = c.circle.far;
        f.ang += c.circle.speed / R;
        swimTo(f, { x: tgt.location.x + Math.cos(f.ang) * R, y: tgt.location.y - 0.6, z: tgt.location.z + Math.sin(f.ang) * R }, c.circle.speed * 1.3);
        if (f.rest > 0) return;
        if (now() >= f.swipeAt && f.players.some((p) => Math.hypot(p.location.x - f.pos.x, p.location.y - f.pos.y, p.location.z - f.pos.z) <= c.swipe.reach)) {
          f.struck = false;
          return go(f, "swipe", "swipe");
        }
        if (now() >= f.until) {
          if (f.phase === 2 && f.cycle % 2 === 1 && !f.whirled) {
            f.whirled = true;
            f.wc = { ...tgt.location };
            f.ang = Math.atan2(f.pos.z - f.wc.z, f.pos.x - f.wc.x);
            for (const p of f.players) actionBar(p, "§c§lA whirlpool! Swim out of it!");
            return go(f, "whirl", "whirl");
          }
          sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.0, pitch: 0.8 });
          for (const p of f.players) actionBar(p, "§c§lIt's going to charge! Swim sideways!");
          go(f, "windup", "windup");
        }
        break;
      }
      case "windup":
        if (tgt) face(f, tgt.location, 20);
        if (age % 4 === 0) particle(f.dim, "minecraft:villager_angry", { x: f.pos.x + ahead(f.yaw).x * 3, y: f.pos.y + 1.6, z: f.pos.z + ahead(f.yaw).z * 3 });
        if (age >= T(c.charge.windup)) {
          const to = tgt ? mid(tgt) : { x: f.pos.x + ahead(f.yaw).x, y: f.pos.y, z: f.pos.z + ahead(f.yaw).z };
          const dx = to.x - f.pos.x,
            dy = to.y - 1.1 - f.pos.y,
            dz = to.z - f.pos.z;
          const d = Math.hypot(dx, dz) || 1;
          f.dir = { x: dx / d, y: clamp(dy / d, -0.4, 0.4), z: dz / d };
          f.yaw = Math.atan2(-f.dir.x, f.dir.z) * DEG;
          f.gone = 0;
          f.hitOnce = {};
          go(f, "charge", "charge");
        }
        break;
      case "charge": {
        const sp = c.charge.speed;
        const moved = swimBy(f, f.dir.x * sp, f.dir.y * sp, f.dir.z * sp);
        f.gone += sp;
        const nose = { x: f.pos.x + f.dir.x * 3.4, y: f.pos.y + 1.1, z: f.pos.z + f.dir.z * 3.4 };
        if (age % 2 === 0) particle(f.dim, "minecraft:basic_bubble_particle_manual", nose);
        for (const p of f.players) {
          if (f.hitOnce[p.id]) continue;
          const m = mid(p);
          const near = Math.min(Math.hypot(m.x - nose.x, m.y - nose.y, m.z - nose.z), Math.hypot(m.x - f.pos.x, m.y - (f.pos.y + 1.1), m.z - f.pos.z));
          if (near <= c.charge.reach) {
            f.hitOnce[p.id] = true;
            // shoved forward and to one side of its path
            const side = Math.random() < 0.5 ? 1 : -1;
            hurt(f, p, c.charge.damage, { x: m.x - f.dir.x + f.dir.z * side, y: m.y, z: m.z - f.dir.z - f.dir.x * side }, c.charge.push, "charge");
          }
        }
        if (!moved || f.gone >= c.charge.far) {
          f.charges++;
          if (!Object.keys(f.hitOnce).length) for (const p of f.players) if (flat(p.location, f.pos) < 30) note(f, "dodged", { who: p.name, by: "charge" });
          if (f.charges >= c.charge.count) {
            f.charges = 0;
            f.cycle++;
            f.whirled = false;
            tire(f, c.charge.tired);
          } else this.circle(f, f.phase === 2 ? rand(0.6, 1.0) : rand(1.0, 1.6));
        }
        break;
      }
      case "tired":
        swimBy(f, 0, 0.01, 0);
        if (age >= f.tiredFor) {
          f.tired = false;
          this.circle(f);
        }
        break;
      case "swipe":
        if (!f.struck && age >= T(c.swipe.windup)) {
          f.struck = true;
          sound(f.dim, "random.splash", f.pos, { volume: 1.2, pitch: 0.8 });
          for (const p of f.players) if (Math.hypot(p.location.x - f.pos.x, p.location.y - f.pos.y, p.location.z - f.pos.z) <= c.swipe.reach + 0.4) hurt(f, p, c.swipe.damage, f.pos, c.swipe.push, "swipe");
        }
        if (age >= T(c.swipe.time)) {
          f.swipeAt = now() + T(c.swipe.rest);
          f.state = "circle";
          f.since = now();
          show(f, "swim");
        }
        break;
      case "whirl": {
        const w = c.whirl;
        f.ang += w.speed / w.far;
        swimTo(f, { x: f.wc.x + Math.cos(f.ang) * w.far, y: f.wc.y - 0.6, z: f.wc.z + Math.sin(f.ang) * w.far }, w.speed * 1.3);
        if (age % 4 === 0) {
          for (let i = 0; i < 6; i++) {
            const a = rand(0, 6.283),
              r = rand(1, w.pull_from * 0.6);
            particle(f.dim, "minecraft:basic_bubble_particle_manual", { x: f.wc.x + Math.cos(a) * r, y: f.wc.y + rand(-1, 1.5), z: f.wc.z + Math.sin(a) * r });
          }
          for (const p of f.players) {
            const dx = f.wc.x - p.location.x,
              dz = f.wc.z - p.location.z;
            const d = Math.hypot(dx, dz);
            if (d > 2 && d <= w.pull_from && p.getGameMode() !== GameMode.Creative) {
              try {
                p.applyKnockback({ x: (dx / d) * w.pull, z: (dz / d) * w.pull }, 0);
              } catch {}
              note(f, "pull", { who: p.name });
            }
          }
        }
        if (age >= T(w.time)) {
          sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.0, pitch: 0.8 });
          go(f, "windup", "windup");
        }
        break;
      }
    }
  },
};

// ------------------------------------------------------------------------------- the Kraken and its arms
function armSpot(f, taken) {
  const players = f.players.filter((p) => p.isValid);
  for (let tries = 0; tries < 24; tries++) {
    const p = players.length ? players[(taken.length + tries) % players.length] : null;
    const c = p && tries < 16 ? p.location : f.pos;
    const a = rand(0, 6.283);
    const r = p && tries < 16 ? between(ARM.near) : rand(5, 9);
    const x = c.x + Math.cos(a) * r,
      z = c.z + Math.sin(a) * r;
    if (flat({ x, z }, f.pos) < 3.5 || taken.some((t) => flat(t, { x, z }) < 2.5)) continue;
    const col = column(f.dim, x, z, f.sea);
    if (!col || col.depth < ARM.under + 0.5 || Math.abs(col.sea - f.sea) > 1.5) continue;
    return { x, y: f.sea - ARM.under, z };
  }
  return undefined;
}

function armUp(f, at) {
  let e;
  try {
    e = f.dim.spawnEntity(ARM.id, at);
    e.setProperty("ocean:shield", true); // boss.js counts its hits
  } catch (err) {
    console.warn(`[ocean] kraken arm: ${err}`);
    return undefined;
  }
  const a = { e, id: e.id, pos: at, yaw: yawTo(at, nearest(f, at)?.location ?? f.pos), state: "rise", since: now(), hits: 0, next: 0, lonely: 0, act: null };
  try {
    e.teleport(at, { rotation: { x: 0, y: a.yaw } });
  } catch {}
  show(f, "rise", a);
  sound(f.dim, "random.splash", at, { volume: 1.2, pitch: 0.7 });
  f.arms.push(a);
  return a;
}

function armGo(f, a, state_, act) {
  a.state = state_;
  a.since = now();
  show(f, act ?? state_, a);
}

function stepArm(f, a) {
  if (!a.e.isValid) return false;
  const age = now() - a.since;
  const p = nearest(f, a.pos);
  const d = p ? flat(p.location, a.pos) : Infinity;
  const turn = () => {
    if (!p) return;
    const yaw = turnTo(a.yaw, yawTo(a.pos, p.location), 8);
    if (Math.abs(yaw - a.yaw) > 1) {
      a.yaw = yaw;
      try {
        a.e.setRotation({ x: 0, y: yaw });
      } catch {}
    }
  };
  switch (a.state) {
    case "rise":
      if (age >= T(ARM.rise)) {
        a.next = now() + T(between(ARM.first));
        armGo(f, a, "sway");
      }
      break;
    case "sway":
      turn();
      a.lonely = d > 10 ? a.lonely + 1 : 0;
      if (a.lonely > T(ARM.bored)) {
        a.again = true;
        return armGo(f, a, "sink"), true;
      }
      if (now() >= a.next && f.rest <= 0 && p && d <= ARM.reach && p.location.y >= f.sea - 5.5 && p.location.y <= f.sea + 3) {
        a.yaw = yawTo(a.pos, p.location);
        try {
          a.e.setRotation({ x: 0, y: a.yaw });
        } catch {}
        armGo(f, a, "windup");
      }
      break;
    case "windup":
      if (age >= T(ARM.windup)) {
        a.struck = false;
        armGo(f, a, "slam");
      }
      break;
    case "slam":
      if (!a.struck && age >= T(ARM.hit_at)) {
        a.struck = true;
        const dir = ahead(a.yaw);
        sound(f.dim, "random.splash", { x: a.pos.x + dir.x * 3, y: f.sea, z: a.pos.z + dir.z * 3 }, { volume: 1.5, pitch: 0.6 });
        for (let i = 1; i <= ARM.long; i += 1.2) particle(f.dim, "minecraft:water_splash_particle_manual", { x: a.pos.x + dir.x * i, y: f.sea + 0.2, z: a.pos.z + dir.z * i });
        for (const q of f.players) {
          const rx = q.location.x - a.pos.x,
            rz = q.location.z - a.pos.z;
          const along = rx * dir.x + rz * dir.z;
          const side = Math.abs(rx * dir.z - rz * dir.x);
          const inReach = along >= -0.3 && along <= ARM.long && side <= ARM.wide && q.location.y >= f.sea - 4.5 && q.location.y <= f.sea + 3;
          if (inReach) hurt(f, q, ARM.damage, a.pos, ARM.push, "arm");
          else if (flat(q.location, a.pos) <= ARM.reach + 1) note(f, "dodged", { who: q.name, by: "arm" });
        }
      }
      if (age >= T(ARM.slam) + 8) armGo(f, a, "recover");
      break;
    case "recover":
      if (age >= T(ARM.recover)) {
        a.next = now() + T(between(ARM.every) * (f.phase === 2 ? 0.75 : 1));
        armGo(f, a, "sway");
      }
      break;
    case "sink":
      if (age >= T(ARM.sink)) {
        try {
          a.e.remove();
        } catch {}
        if (a.again) f.reborn.push(a); // it comes up again near a player (see kraken.step)
        return false;
      }
      break;
  }
  return true;
}

/** A hit on one of the Kraken's arms (harpoon or fist). */
function armHit(player, entity) {
  const f = fight;
  const a = f?.arms.find((o) => o.id === entity.id);
  if (!a) {
    try {
      entity.remove(); // an arm with no Kraken
    } catch {}
    return "arm";
  }
  if (a.state === "sink" || a.state === "rise") return "arm";
  a.hits++;
  note(f, "arm_hit", { who: player.name, hits: a.hits });
  particle(f.dim, "minecraft:critical_hit_emitter", { x: a.pos.x, y: f.sea + 1, z: a.pos.z });
  sound(f.dim, "mob.squid.hurt", a.pos, { volume: 1.5, pitch: 0.7 });
  if (a.hits >= FIGHT.arm_hits) {
    a.again = false;
    armGo(f, a, "sink");
    try {
      const b = health(f.boss);
      b.h.setCurrentValue(Math.max(1, b.cur - f.cfg.arm_hurts));
    } catch {}
    const left = f.arms.filter((o) => o !== a && o.state !== "sink").length;
    actionBar(player, left ? `§eArm beaten! ${left} to go.` : "§e§lAll its arms are beaten!");
    note(f, "arm_beaten", { who: player.name, left });
  } else actionBar(player, "§eGood hit! Once more!");
  return "arm";
}

const kraken = {
  start(f, again) {
    f.wave = 0;
    f.reborn = [];
    f.pos = { x: f.pos.x, y: f.sea - f.cfg.under, z: f.pos.z };
    setShield(f, true);
    if (again) return this.call(f);
    go(f, "rise", "rise");
    sound(f.dim, "mob.elderguardian.curse", f.pos, { volume: 1.5, pitch: 0.8 });
  },
  angry(f) {
    for (const p of f.players) actionBar(p, "§cThe Kraken is angry! More arms - and ink!");
  },
  /** A new wave of arms: bubbles show where they will come up. */
  call(f) {
    f.wave++;
    f.spots = [];
    const n = f.phase === 2 ? f.cfg.more_arms : f.cfg.arms;
    for (let i = 0; i < n; i++) {
      const at = armSpot(f, f.spots);
      if (at) f.spots.push(at);
    }
    setShield(f, true);
    go(f, "roar", "roar");
    sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.5, pitch: 0.6 });
    for (const p of f.players) actionBar(p, "§c§lThe Kraken's arms are coming up - watch the bubbles!");
  },
  step(f) {
    const c = f.cfg;
    const age = now() - f.since;
    const tgt = nearest(f);
    if (tgt && f.state !== "rise") face(f, tgt.location, 3);
    f.arms = f.arms.filter((a) => stepArm(f, a));
    for (const old of f.reborn.splice(0)) {
      const at = armSpot(f, f.arms.map((o) => o.pos));
      if (at) armUp(f, at);
    }
    switch (f.state) {
      case "rise":
        if (age % 3 === 0) particle(f.dim, "minecraft:basic_bubble_particle_manual", { x: f.pos.x + rand(-2, 2), y: f.sea - 0.5, z: f.pos.z + rand(-2, 2) });
        if (age >= T(c.rise)) this.call(f);
        break;
      case "roar":
        if (age % 4 === 0) for (const s of f.spots) for (let i = 0; i < 3; i++) particle(f.dim, "minecraft:basic_bubble_particle_manual", { x: s.x + rand(-0.6, 0.6), y: f.sea - rand(0.2, 2), z: s.z + rand(-0.6, 0.6) });
        if (age >= T(c.roar)) {
          for (const s of f.spots) armUp(f, s);
          go(f, "arms", "idle");
        }
        break;
      case "arms":
        if (!f.arms.length) {
          setShield(f, false);
          f.tired = true;
          f.tiredFor = T(f.phase === 2 ? c.fast_dizzy : c.dizzy);
          go(f, "dizzy", "dizzy");
          sound(f.dim, "mob.ravager.stun", f.pos, { volume: 1.5, pitch: 0.7 });
          for (const p of f.players) actionBar(p, "§e§lThe Kraken is dizzy - hit it now!");
        }
        break;
      case "dizzy":
        if (age >= f.tiredFor) {
          f.tired = false;
          setShield(f, true);
          if (f.phase === 2) {
            f.struck = false;
            go(f, "ink", "ink");
          } else this.call(f);
        }
        break;
      case "ink":
        if (!f.struck && age >= T(c.ink.time / 2)) {
          f.struck = true;
          sound(f.dim, "mob.squid.hurt", f.pos, { volume: 1.5, pitch: 0.5 });
          for (let i = 0; i < 8; i++) particle(f.dim, "minecraft:ink_emitter", { x: f.pos.x + rand(-3, 3), y: f.pos.y + rand(1, 5), z: f.pos.z + rand(-3, 3) });
          for (const p of f.players) {
            if (flat(p.location, f.pos) > c.ink.reach || p.getGameMode() === GameMode.Creative) continue;
            try {
              p.addEffect("blindness", T(c.ink.blind), { amplifier: 0, showParticles: false });
            } catch (e) {
              console.warn(`[ocean] boss ink: ${e}`);
            }
            note(f, "ink", { who: p.name });
            actionBar(p, "§8Ink! You can't see for a moment...");
          }
        }
        if (age >= T(c.ink.time)) this.call(f);
        break;
    }
  },
};

const BRAIN = { crab, shark, kraken };
/** The hard bosses (boss_more.js) add their own: { start(f, again), angry(f), step(f), and if they like
 * riseAt(cfg, col) -> the height it comes up at, debugState(f, state, words), debug(f, what, words), dump(f) }. */
export const addBrain = (key, brain) => (BRAIN[key] = brain);
/** The fight going on (or null). */
export const theFight = () => fight;

// ------------------------------------------------------------------------------- every tick
let warned = 0;
function tick() {
  if (!fight) {
    if (now() % 40 === 7) adopt();
    return;
  }
  const f = fight;
  if (!f.boss.isValid) {
    // beaten (entityDie ends the fight) - or its place isn't loaded any more
    f.lost = (f.lost ?? 0) + 1;
    if (f.lost > T(30)) endFight("lost");
    return;
  }
  f.lost = 0;
  f.players = fighters(f);
  if (!f.players.length) {
    if (++f.alone > T(FIGHT.leave_after)) return leave(f, "alone");
  } else f.alone = 0;
  if (now() - f.t0 > T(FIGHT.longest)) return leave(f, "long");
  if (now() % 40 === 3) {
    // nobody drowns in a boss fight
    for (const p of f.players) {
      try {
        p.addEffect("water_breathing", T(FIGHT.breath), { amplifier: 0, showParticles: false });
      } catch {}
    }
  }
  if (frozen) return place(f);
  const b = health(f.boss);
  if (f.phase === 1 && b.cur <= b.max / 2) {
    f.phase = 2;
    note(f, "angry");
    BRAIN[f.key].angry(f);
  }
  if (calm) f.rest = Math.max(f.rest, 40);
  else if (f.rest > 0) f.rest--;
  BRAIN[f.key].step(f);
  if (f.key === "crab") stepBubbles(f);
  place(f);
}
system.runInterval(() => {
  try {
    tick();
  } catch (e) {
    if (warned++ < 20) console.warn(`[ocean] boss: ${e} ${e?.stack ?? ""}`);
  }
}, 1);

// ------------------------------------------------------------------------------- calling a boss
/** Where a boss could come up in front of a player: { x, z, col } or { why }. */
function findSpot(player, cfg) {
  const dim = player.dimension;
  const at = player.location;
  const view = player.getViewDirection();
  const a0 = Math.atan2(view.z, view.x);
  const [lo, hi] = cfg.depth;
  let water = false,
    deepest = 0,
    shallowest = 999;
  for (const far of [cfg.ahead, cfg.ahead + 4, cfg.ahead - 3, cfg.ahead + 8, cfg.ahead + 13]) {
    for (const turn of [0, 0.5, -0.5, 1, -1, 1.6, -1.6, 2.4, -2.4, 3.14]) {
      const x = at.x + Math.cos(a0 + turn) * far,
        z = at.z + Math.sin(a0 + turn) * far;
      const col = column(dim, x, z, at.y);
      if (!col || !(anyWater || isSeaAt(dim, { x, y: col.sea - 1, z }))) continue;
      water = true;
      deepest = Math.max(deepest, col.depth);
      shallowest = Math.min(shallowest, col.depth);
      if (col.depth < lo || (hi && col.depth > hi)) continue;
      return { x, z, col };
    }
  }
  if (!water) return { why: `§7${cfg.name} lives in the sea: use the ${cfg.call.name} ${cfg.where}.` };
  if (deepest < lo) return { why: `§7The water here is too shallow for ${cfg.name} (${deepest} deep). Use the ${cfg.call.name} ${cfg.where}.` };
  return { why: `§7The water here is too deep for ${cfg.name} (${shallowest} deep). Use the ${cfg.call.name} ${cfg.where}.` };
}

// places no boss may be called (other scripts add theirs: the Water Park): (location, cfg) => what to say, or nothing
const callBans = [];
export const addCallBan = (fn) => callBans.push(fn);
const banned = (location, cfg) => {
  for (const fn of callBans) {
    try {
      const why = fn(location, cfg);
      if (why) return why;
    } catch {}
  }
  return null;
};

/** Call a boss in front of a player. Returns null (it is coming) or what to say. */
export function callBoss(player, key) {
  const cfg = BOSSES[key];
  if (!cfg) return "No such boss.";
  if (fight) return `§7${fight.cfg.name} is already out there - one boss at a time!`;
  if (player.dimension.id !== "minecraft:overworld") return `§7${cfg.name} lives in the sea.`;
  const ban = banned(player.location, cfg);
  if (ban) return ban;
  const s = findSpot(player, cfg);
  if (s.why) return s.why;
  const ban2 = banned({ x: s.x, y: player.location.y, z: s.z }, cfg);
  if (ban2) return ban2;
  const y = BRAIN[key].riseAt ? BRAIN[key].riseAt(cfg, s.col) : key === "crab" ? s.col.floor : key === "shark" ? Math.max(s.col.floor + 1, s.col.sea - 4.5) : s.col.sea - cfg.under;
  const at = { x: s.x, y, z: s.z };
  let f;
  try {
    f = startFight(key, at, s.col.sea, yawTo(at, player.location), player);
  } catch (e) {
    console.warn(`[ocean] boss call: ${e}`);
    fight = null;
    return "§7Nothing came. Try again in a moment.";
  }
  for (const p of fighters(f)) {
    title(p, `§c§l${cfg.name}`, cfg.what, 60);
    tell(p, `§c§l${cfg.name}, ${cfg.what}, is here!§r Use your Harpoon. §7${cfg.tip}`);
  }
  return null;
}

world.afterEvents.itemUse.subscribe((ev) => {
  const cfg = BOSS_BY_CALL[ev.itemStack?.typeId];
  if (!cfg) return;
  const player = ev.source;
  const why = callBoss(player, cfg.key);
  if (why) return tell(player, why);
  if (player.getGameMode() !== GameMode.Creative) takeItem(player, cfg.call.item, 1);
});

// ------------------------------------------------------------------------------- the Shack Desk: Boss Battles
const unlocked = (cfg) => !cfg.needs || !!state().bosses?.[cfg.needs];
const fmt = (secs) => `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, "0")}`;

/** Buy a boss's call item with the shack's Sand Dollars. Returns what to say (null = bought). */
export function buyCall(player, key) {
  const cfg = BOSSES[key];
  if (!cfg) return "No such boss.";
  if (!unlocked(cfg)) return `§7Beat ${BOSSES[cfg.needs].name} first!`;
  if (!upgradeLevel("harpoon")) return "§7You fight bosses with a Harpoon: buy the Harpoon upgrade first.";
  if (!spend(cfg.call.price)) return `§cNot enough Sand Dollars.§r The ${cfg.call.name} costs ${$(cfg.call.price)}; the shack has ${$(money())}.`;
  giveItem(player, new ItemStack(cfg.call.item, 1));
  tell(player, `§aYou bought a ${cfg.call.name}!§r Use it ${cfg.where}, and ${cfg.name} will come. Bring your Harpoon!`);
  ding(player, "random.orb");
  return null;
}

async function bossPage(player) {
  const mine = me(player).bosses ?? {};
  const form = new ActionFormData()
    .title("Boss Battles")
    .body(
      "Six sea bosses are waiting for a brave fisher - each one harder than the one before! Buy a boss's call here, go to the right kind of water and use it. Fight with your §bHarpoon§r.\n\n" +
        "Every boss shows what it is about to do - watch it and get out of the way. When it is §etired§r, your hits count double.\n\n" +
        "§7A boss can't really hurt you: lose your hearts and you are just tossed out of the fight. And while a boss is out, everybody near it can breathe under water."
    );
  for (const key of ORDER) {
    const cfg = BOSSES[key];
    const r = mine[key];
    if (!unlocked(cfg)) form.button(`§8???\n§8Beat ${BOSSES[cfg.needs].name} first`, "textures/ocean/items/unknown");
    else form.button(`${cfg.name}\n§8${r ? `beaten ${r.wins} time${r.wins === 1 ? "" : "s"} - best ${fmt(r.best)}` : cfg.what}`, `textures/ocean/items/${cfg.call.item.split(":")[1]}`);
  }
  form.button("Back");
  const a = await showForm(player, form);
  if (!a || a.canceled || a.selection === undefined || a.selection >= ORDER.length) return;
  const cfg = BOSSES[ORDER[a.selection]];
  if (!unlocked(cfg)) {
    tell(player, `§7Beat ${BOSSES[cfg.needs].name} first!`);
    return bossPage(player);
  }
  const r = mine[cfg.key];
  const text =
    `§l${cfg.name}§r, ${cfg.what}\n\n` +
    `Call it with the §f${cfg.call.name}§r ${cfg.where}.\n\n` +
    `§eTip:§r ${cfg.tip}\n\n` +
    `Prize: ${$(cfg.prize)} for the shack (double the first time) and §f${cfg.trophy.name}§r for everyone in the fight.\n\n` +
    (r ? `You have beaten it §l${r.wins}§r time${r.wins === 1 ? "" : "s"}. Your best time: §l${fmt(r.best)}§r` : "You haven't beaten it yet.");
  const page = new ActionFormData().title(cfg.name).body(text).button(`Buy a ${cfg.call.name}\n${cfg.call.price} Sand Dollars`, `textures/ocean/items/${cfg.call.item.split(":")[1]}`).button("Back");
  const b = await showForm(player, page);
  if (b && !b.canceled && b.selection === 0) {
    const why = buyCall(player, cfg.key);
    if (why) tell(player, why);
    return;
  }
  return bossPage(player);
}
addDeskButton({ label: "Boss Battles", icon: "textures/ocean/items/kraken_eye", open: bossPage });

// ------------------------------------------------------------------------------- cheats and tests
addCommand("boss", (player, words) => {
  if (words[0] === "stop") {
    if (fight) leave(fight, "stop");
    return tell(player, "§7The boss went home.");
  }
  if (!BOSSES[words[0]]) return tell(player, `§7/scriptevent ocean:boss ${ORDER.join(" | ")} | stop`);
  const why = callBoss(player, words[0]);
  if (why) tell(player, why);
});

const round = (v) => Math.round(v * 100) / 100;
addDebug("boss", () => {
  const f = fight;
  if (!f) return { on: false, last, wins: state().bosses ?? {}, errors: warned };
  let hp = null;
  try {
    const b = health(f.boss);
    hp = [round(b.cur), b.max];
  } catch {}
  return {
    on: true, key: f.key, id: f.id, valid: f.boss.isValid, state: f.state, act: f.act, phase: f.phase, hp, tired: f.tired, shield: f.shield,
    pos: { x: round(f.pos.x), y: round(f.pos.y), z: round(f.pos.z) }, yaw: round(f.yaw), home: f.home, sea: f.sea, rest: f.rest,
    age: now() - f.t0, since: now() - f.since, alone: f.alone, tossed: f.tossed, players: f.players.map((p) => p.name), frozen, calm,
    arms: f.arms.map((a) => ({ id: a.id, state: a.state, hits: a.hits, yaw: round(a.yaw), pos: { x: round(a.pos.x), y: round(a.pos.y), z: round(a.pos.z) } })),
    bubbles: f.bubbles.length, log: f.log.slice(-10), last, wins: state().bosses ?? {}, errors: warned,
    wave: f.wave ?? null, charges: f.charges ?? null, extra: f.extra.filter((e) => e.isValid).length,
    ...(BRAIN[f.key].dump?.(f) ?? {}),
  };
});
// debug boss ...   (for tests)
addDebugCommand("boss", (player, words) => {
  const f = fight;
  const [what, ...rest] = words;
  if (what === "call") return reply(callBoss(player, rest[0]));
  if (what === "buy") return reply(buyCall(player, rest[0]));
  if (what === "freeze") return reply((frozen = rest[0] !== "off"));
  if (what === "calm") return reply((calm = rest[0] !== "off"));
  if (what === "anywater") return reply((anyWater = rest[0] !== "off"));
  if (what === "wins") {
    state().bosses = rest[0] ? Object.fromEntries(rest.map((k) => [k, 1])) : {};
    saveState();
    return reply(state().bosses);
  }
  if (what === "log") return reply((f ? f.log : lastLog).filter((l) => !rest[0] || l.what === rest[0]).slice(-25));
  if (!f) return reply(null);
  if (what === "stop") return reply(leave(f, rest[0] ?? "stop") ?? "left");
  if (what === "state") {
    // go to a state of the boss's brain (with its move, if it has one of that name)
    f.tired = false;
    if (rest[0] === "tired") tire(f, Number(rest[1]) || 5);
    else if (rest[0] === "dizzy") {
      // (the Kraken's own "tired")
      for (const a of f.arms.splice(0)) a.e.remove();
      setShield(f, false);
      f.tired = true;
      f.tiredFor = T(Number(rest[1]) || 5);
      go(f, "dizzy", "dizzy");
    } else go(f, rest[0], f.cfg.acts.includes(rest[0]) ? rest[0] : undefined);
    if (rest[0] === "whirl") (f.wc = { ...f.pos }), (f.ang = 0), (f.pos = { x: f.pos.x + f.cfg.whirl.far, y: f.pos.y, z: f.pos.z });
    if (rest[0] === "spin" || rest[0] === "spin_windup") (f.spun = {}), setShield(f, true);
    if (rest[0] === "slam" || rest[0] === "swipe") f.struck = false;
    if (rest[0] === "spit") f.spat = 0;
    BRAIN[f.key].debugState?.(f, rest[0], rest);
    return reply(f.state);
  }
  if (what === "rest") return reply((f.rest = Number(rest[0]) || 0));
  if (what === "n") return reply((f.n = Number(rest[0]) || 0));
  if (what === "hp") {
    const b = health(f.boss);
    b.h.setCurrentValue(Math.min(b.max, Number(rest[0])));
    return reply(health(f.boss).cur);
  }
  if (what === "hit") return reply(bossHit(player, f.boss));
  if (what === "armhit") {
    const a = f.arms[Number(rest[0]) || 0];
    return reply(a ? armHit(player, a.e) && { hits: a.hits, state: a.state } : null);
  }
  if (what === "put") {
    f.pos = { x: Number(rest[0]), y: Number(rest[1]), z: Number(rest[2]) };
    if (rest[3] !== undefined) f.yaw = Number(rest[3]);
    place(f);
    return reply(f.pos);
  }
  if (what === "toss") return reply(toss(f, player) ?? f.tossed);
  if (what === "alone") return reply((f.alone = Number(rest[0]) || 0));
  const more = BRAIN[f.key].debug?.(f, what, rest, player);
  if (more !== undefined) return reply(more);
  reply(`no debug boss ${what}`);
});
