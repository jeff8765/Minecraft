// The three HARD bosses, after the Kraken (the son, 2026-12-09: "more, harder, bosses"):
//
//   Prickles (giant pufferfish)   Bubble Whistle   out at sea (8+ deep)    - after the Kraken is beaten
//   The Foggy Dutchman (a ghost ship)  Ghost Lantern  out at sea (10+ deep) - after Prickles
//   Stormcoil (the sea serpent)   Storm Conch      over the deep sea (14+)  - after the Foggy Dutchman
//
// Everything a boss fight shares is in boss.js (calling, the fight's clock, hurting and tossing players - a boss
// never kills -, winning, the Shack Desk page). This file is only what these three DO: one little state machine
// each (added with addBrain), the things they shoot, and the pieces of the serpent's body.
// Every number is in tools/ocean/boss_gen.py (-> boss_table.js). Design notes: OceanAddon/design/bosses.md.
//
// What makes them hard: more health, harder hits, shorter rests - and each has two or three different attacks
// that want a different way out (up or down, sideways, away from a ring on the water, out of a coil).
// Every attack still gives a warning first, and after its big attack each boss is tired: hits count double.
import { GameMode } from "@minecraft/server";
import { PARTS } from "./boss_table.js";
import { T, now, DEG, flat, yawTo, ahead, clamp, between, mid, turnTo, wet, solid, note, show, go, setShield, face, nearest, hurt, tire, swimTo, swimBy, addBrain, addPartHit, bossHit } from "./boss.js";
import { actionBar, sound, particle, blockAt, rand } from "./util.js";

const BUBBLE = "minecraft:basic_bubble_particle_manual";
const SPLASH = "minecraft:water_splash_particle_manual";
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const lerp = (a, b, k) => ({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, z: a.z + (b.z - a.z) * k });
const yawOf = (dx, dz) => Math.atan2(-dx, dz) * DEG;
const pitchOf = (dx, dy, dz) => -Math.atan2(dy, Math.hypot(dx, dz)) * DEG; // (looking up is a minus pitch)
const say = (f, text) => {
  for (const p of f.players) actionBar(p, text);
};
/** A ring of particles lying flat. */
function ring(dim, id, c, r, n, turn = 0) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * 6.283 + turn;
    particle(dim, id, { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r });
  }
}
/** Where a player will be in `ticks` ticks if they keep swimming the way they are (at most `most` blocks on).
 * Somebody who isn't going anywhere: a spot a few blocks beside them instead (never two hits on one place). */
function swimmingTo(player, ticks, most = 8) {
  let v = { x: 0, y: 0, z: 0 };
  try {
    v = player.getVelocity();
  } catch {}
  const far = Math.hypot(v.x, v.z) * ticks;
  if (far < 2.8) return beside(player, 3, 5.5);
  const k = far > most ? (most / far) * ticks : ticks;
  return { x: player.location.x + v.x * k, y: player.location.y, z: player.location.z + v.z * k };
}
function beside(player, lo, hi) {
  const a = rand(0, 6.283),
    r = rand(lo, hi);
  return { x: player.location.x + Math.cos(a) * r, y: player.location.y, z: player.location.z + Math.sin(a) * r };
}

// ------------------------------------------------------------------------------- creatures that belong to a boss
let warned = 0;
/** A piece of a boss's body, or a thing it shot: a creature of its own that this file moves. It goes when the
 * fight ends (boss.js endFight takes away everything in f.extra). */
function addPart(f, part, at, act, rot) {
  let e;
  try {
    e = f.dim.spawnEntity(part.id, at);
    if (act) e.setProperty("ocean:act", Math.max(0, part.acts.indexOf(act)));
    if (rot) e.teleport(at, { rotation: rot });
  } catch (err) {
    if (warned++ < 10) console.warn(`[ocean] boss part ${part.id}: ${err}`);
    try {
      e?.remove();
    } catch {}
    return undefined;
  }
  f.extra.push(e);
  return e;
}
function dropPart(f, e) {
  const i = f.extra.indexOf(e);
  if (i >= 0) f.extra.splice(i, 1);
  try {
    if (e.isValid) e.remove();
  } catch {}
}
const setAct = (e, part, act) => {
  try {
    e.setProperty("ocean:act", Math.max(0, part.acts.indexOf(act)));
  } catch {}
};

// ---- things that fly in a straight line (the pufferfish's spikes)
/** o: { life (ticks), damage, reach, by, push } */
function fire(f, look, from, vel, o) {
  const yaw = yawOf(vel.x, vel.z),
    pitch = pitchOf(vel.x, vel.y, vel.z);
  const e = addPart(f, PARTS.shot, from, look, { x: pitch, y: yaw });
  if (e) f.shots.push({ e, pos: { ...from }, vel, yaw, pitch, born: now(), ...o });
}
function stepShots(f) {
  if (!f.shots.length) return;
  f.shots = f.shots.filter((s) => {
    s.pos = { x: s.pos.x + s.vel.x, y: s.pos.y + s.vel.y, z: s.pos.z + s.vel.z };
    const age = now() - s.born;
    if (age > s.life || !s.e.isValid || solid(blockAt(f.dim, s.pos))) return dropPart(f, s.e), false;
    try {
      s.e.teleport(s.pos, { rotation: { x: s.pitch, y: s.yaw } });
    } catch {}
    if (age % 3 === 0) particle(f.dim, BUBBLE, s.pos);
    for (const p of f.players) {
      const m = mid(p);
      if (Math.hypot(m.x - s.pos.x, m.y - s.pos.y, m.z - s.pos.z) > s.reach) continue;
      hurt(f, p, s.damage, { x: s.pos.x - s.vel.x, y: s.pos.y, z: s.pos.z - s.vel.z }, s.push ?? 0.5, s.by);
      return dropPart(f, s.e), false;
    }
    return true;
  });
}

// ================================================================================ Prickles, the giant pufferfish
// swim (keeps its distance, level with you) -> aim + shoot a fan of spikes, a few rounds -> puff up (nothing hurts
// it) -> burst: a ring of spikes -> bounce: rolls after you like a spiky ball -> lets its air out: TIRED.
const PUFFER_UNDER = 3.4; // its feet stay this far under the surface (it is 3 blocks tall, more puffed up)
const PUFFED = ["puff", "burst", "bounce"];
const puffMid = (f) => ({ x: f.pos.x, y: f.pos.y + (PUFFED.includes(f.state) ? f.cfg.puffed_mid : f.cfg.mid), z: f.pos.z });

/** A fan of spikes toward a player. */
function spikeFan(f, tgt) {
  const c = f.cfg.shoot;
  const n = f.phase === 2 ? c.more : c.spikes;
  const fwd = ahead(f.yaw);
  const [out, up_] = f.cfg.mouth;
  const from = { x: f.pos.x + fwd.x * out, y: f.pos.y + up_, z: f.pos.z + fwd.z * out };
  const to = tgt ? mid(tgt) : { x: from.x + fwd.x, y: from.y, z: from.z + fwd.z };
  const dx = to.x - from.x,
    dy = to.y - from.y,
    dz = to.z - from.z;
  const d = Math.hypot(dx, dy, dz) || 1;
  const base = Math.atan2(dz, dx);
  const up = clamp(dy / d, -0.75, 0.75),
    level = Math.sqrt(1 - up * up);
  for (let i = 0; i < n; i++) {
    const a = base + ((i / (n - 1) - 0.5) * c.fan) / DEG;
    fire(f, "spike", from, { x: Math.cos(a) * level * c.speed, y: up * c.speed, z: Math.sin(a) * level * c.speed }, { life: T(c.life), damage: c.damage, reach: c.reach, by: "spike", push: 0.5 });
  }
  sound(f.dim, "mob.llama.spit", from, { volume: 1.5, pitch: 0.7 });
  note(f, "fan", { n });
}
/** A ring of spikes all round it, tilted up by `tilt` degrees (0 = flat, at its own height). */
function spikeRing(f, tilt) {
  const c = f.cfg.burst;
  const m = puffMid(f);
  const up = Math.sin(tilt / DEG),
    level = Math.cos(tilt / DEG);
  const turn = rand(0, 6.283);
  for (let i = 0; i < c.spikes; i++) {
    const a = (i / c.spikes) * 6.283 + turn;
    const dir = { x: Math.cos(a) * level, y: up, z: Math.sin(a) * level };
    fire(f, "spike", { x: m.x + dir.x * 2.3, y: m.y + dir.y * 2.3, z: m.z + dir.z * 2.3 }, { x: dir.x * c.speed, y: dir.y * c.speed, z: dir.z * c.speed }, { life: T(c.life), damage: c.damage, reach: c.reach, by: "burst", push: 0.8 });
  }
}

const puffer = {
  riseAt: (cfg, col) => Math.max(col.floor + 0.5, col.sea - 6),
  start(f) {
    f.shots = [];
    f.rounds = 0;
    f.side = Math.random() < 0.5 ? 1 : -1;
    f.rest = T(1.5);
    go(f, "swim", "swim");
    sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.5, pitch: 1.5 });
  },
  angry(f) {
    sound(f.dim, "mob.ravager.roar", f.pos, { volume: 1.5, pitch: 1.7 });
    say(f, `§c${f.cfg.name} is angry! More spikes - and it puffs up twice!`);
  },
  rest(f) {
    f.rest = T(f.phase === 2 ? f.cfg.fast_rest : f.cfg.rest);
    go(f, "swim", "swim");
  },
  puff(f) {
    setShield(f, true);
    go(f, "puff", "puff");
    sound(f.dim, "mob.elderguardian.curse", f.pos, { volume: 1.0, pitch: 1.6 });
    say(f, f.bursts ? "§c§lIt's puffing up again! Stay level with it this time!" : "§c§lIt's puffing up! Swim up or down!");
  },
  step(f) {
    const c = f.cfg;
    const age = now() - f.since;
    const tgt = nearest(f);
    stepShots(f);
    switch (f.state) {
      case "swim": {
        if (!tgt) return;
        // keep its distance, level with the player, drifting slowly round them
        const a = Math.atan2(f.pos.z - tgt.location.z, f.pos.x - tgt.location.x) + f.side * 0.012;
        swimTo(f, { x: tgt.location.x + Math.cos(a) * c.keep, y: tgt.location.y - 0.6, z: tgt.location.z + Math.sin(a) * c.keep }, f.phase === 2 ? c.fast : c.speed, PUFFER_UNDER, 0);
        face(f, tgt.location, 10);
        if (f.rest > 0) return;
        if (f.rounds >= c.shoot.before_puff) {
          f.rounds = 0;
          f.bursts = 0;
          return this.puff(f);
        }
        f.rounds++;
        f.volley = 0;
        say(f, "§c§lIt's taking aim! Swim out of the way!");
        go(f, "aim", "aim");
        break;
      }
      case "aim":
        if (tgt) face(f, tgt.location, 8);
        if (age >= T(c.shoot.windup * (f.volley ? 0.6 : 1))) {
          spikeFan(f, tgt);
          go(f, "shoot", "shoot");
        }
        break;
      case "shoot": {
        // angry: another fan after a moment
        const again = f.volley + 1 < (f.phase === 2 ? c.shoot.more_volleys : c.shoot.volleys);
        if (age < T(c.shoot.time + (again ? c.shoot.between : 0))) break;
        if (again) {
          f.volley++;
          go(f, "aim", "aim");
        } else this.rest(f);
        break;
      }
      case "puff":
        if (age >= T(c.puff.windup)) {
          f.struck = false;
          go(f, "burst", "burst");
        }
        break;
      case "burst":
        if (!f.struck && age >= T(c.burst.at)) {
          f.struck = true;
          // the first burst is flat (get above or below it); the angry second one goes up and down (stay level)
          if (f.bursts === 0) spikeRing(f, 0);
          else for (const tilt of [c.burst.tilt, -c.burst.tilt]) spikeRing(f, tilt);
          sound(f.dim, "firework.blast", f.pos, { volume: 2, pitch: 0.7 });
          note(f, "burst", { n: f.bursts });
        }
        if (age >= T(c.burst.time)) {
          f.bursts++;
          if (f.phase === 2 && f.bursts < 2) return this.puff(f);
          f.bumped = {};
          go(f, "bounce", "bounce");
          say(f, "§c§lHere it comes, rolling - swim away!");
        }
        break;
      case "bounce": {
        const b = c.bounce;
        if (tgt) swimTo(f, { x: tgt.location.x, y: tgt.location.y + 0.9 - c.puffed_mid, z: tgt.location.z }, f.phase === 2 ? b.fast : b.speed, PUFFER_UNDER, 20);
        if (age % 8 === 0) sound(f.dim, "mob.slime.big", f.pos, { volume: 1.2, pitch: 0.8 });
        if (age % 3 === 0) particle(f.dim, BUBBLE, { x: f.pos.x + rand(-2, 2), y: f.pos.y + rand(0, 3), z: f.pos.z + rand(-2, 2) });
        const m = puffMid(f);
        for (const p of f.players) {
          if (dist(mid(p), m) > b.reach || now() - (f.bumped[p.id] ?? -100) < T(b.again)) continue;
          f.bumped[p.id] = now();
          if (hurt(f, p, b.damage, f.pos, b.push, "bounce")) {
            try {
              p.addEffect("slowness", T(b.slow), { amplifier: 1, showParticles: false });
            } catch {}
          }
        }
        if (age >= T(b.time)) {
          setShield(f, false);
          sound(f.dim, "random.fizz", f.pos, { volume: 1.5, pitch: 0.6 });
          tire(f, f.phase === 2 ? c.fast_tired : c.tired);
        }
        break;
      }
      case "tired":
        if (age % 6 === 0) particle(f.dim, BUBBLE, { x: f.pos.x + rand(-0.5, 0.5), y: f.pos.y + 2.4, z: f.pos.z + rand(-0.5, 0.5) });
        if (age >= f.tiredFor) {
          f.tired = false;
          this.rest(f);
        }
        break;
    }
  },
  dump: (f) => ({ shots: f.shots.length, rounds: f.rounds, bursts: f.bursts ?? 0 }),
  debugState(f, state) {
    if (state === "puff") (f.bursts = 0), setShield(f, true);
    if (state === "puff2") (f.bursts = 1), this.puff(f); // (the angry second puff)
    if (state === "burst") (f.bursts ??= 0), (f.struck = false), setShield(f, true);
    if (state === "bounce") (f.bumped = {}), setShield(f, true);
    if (state === "aim") f.volley = 0;
    if (state === "swim") setShield(f, false);
  },
  debug(f, what, words) {
    if (what === "rounds") return (f.rounds = Number(words[0]) || 0);
    return undefined;
  },
};
addBrain("puffer", puffer);

// ================================================================================ the Foggy Dutchman, a ghost ship
// sail (circles you on the surface) -> aim + fire: cannonballs come down on rings marked on the water -> after a
// few broadsides it SINKS, follows you from below (bubbles show where) and bursts up under you -> stuck: TIRED.
// Angry: more cannonballs, it goes down twice, and it sends ghost wisps after you (a harpoon bolt pops one).
const hullY = (f) => f.sea - f.cfg.draft;

/** Sail toward a point on the surface (never over water too shallow for its keel). */
function sail(f, to, speed) {
  const dx = to.x - f.pos.x,
    dz = to.z - f.pos.z;
  const d = Math.hypot(dx, dz);
  if (d < 0.02) return true;
  const step = Math.min(speed, d);
  const nx = f.pos.x + (dx / d) * step,
    nz = f.pos.z + (dz / d) * step;
  if (!wet(blockAt(f.dim, { x: nx, y: f.sea - 1.4, z: nz }))) return false;
  f.yaw = turnTo(f.yaw, yawOf(dx, dz), 4);
  f.pos = { x: nx, y: hullY(f), z: nz };
  return true;
}
/** Sail a circle round a player. */
function shipCircle(f, tgt, slow = 1) {
  if (!tgt) return;
  const c = f.cfg.circle;
  const speed = (f.phase === 2 ? c.fast : c.speed) * slow;
  f.ang += speed / c.far;
  if (!sail(f, { x: tgt.location.x + Math.cos(f.ang) * c.far, y: 0, z: tgt.location.z + Math.sin(f.ang) * c.far }, speed * 1.3)) f.ang += 0.06; // (land that way: further round)
}

/** A broadside: rings on the water, and a cannonball on its way to each. */
function broadside(f) {
  const c = f.cfg.broadside;
  const players = f.players.filter((p) => p.isValid && p.getGameMode() !== GameMode.Spectator);
  if (!players.length) return;
  const n = f.phase === 2 ? c.more : c.balls;
  const fwd = ahead(f.yaw);
  const left = { x: fwd.z, z: -fwd.x };
  for (let i = 0; i < n; i++) {
    const p = players[i % players.length];
    // one on the player, one where they are swimming to, the rest scattered round them
    let to;
    if (i < players.length) to = { x: p.location.x, z: p.location.z };
    else if (i < players.length * 2) to = swimmingTo(p, T(c.fly));
    else to = beside(p, 3, c.spread);
    to = { x: to.x, y: f.sea, z: to.z };
    const side = (to.x - f.pos.x) * left.x + (to.z - f.pos.z) * left.z >= 0 ? 1 : -1;
    const mz = f.cfg.muzzles;
    const along = mz.along[i % mz.along.length];
    const from = { x: f.pos.x + left.x * side * mz.out + fwd.x * along, y: f.pos.y + mz.high, z: f.pos.z + left.z * side * mz.out + fwd.z * along };
    const e = addPart(f, PARTS.shot, from, "ball");
    if (!e) continue;
    f.balls.push({ e, from, to, born: now(), fly: T(c.fly) });
    particle(f.dim, "minecraft:large_explosion", from);
  }
  sound(f.dim, "random.explode", f.pos, { volume: 2, pitch: 1.3 });
  note(f, "broadside", { n: f.balls.length });
}
function stepBalls(f) {
  if (!f.balls.length) return;
  const c = f.cfg.broadside;
  f.balls = f.balls.filter((b) => {
    const age = now() - b.born;
    const k = age / b.fly;
    if (age % 4 === 0) {
      // the ring where it will land - seen from a boat, and from under the water
      ring(f.dim, "minecraft:basic_flame_particle", { x: b.to.x, y: f.sea + 0.3, z: b.to.z }, c.reach, 8, age / 9);
      ring(f.dim, BUBBLE, { x: b.to.x, y: f.sea - 1.2, z: b.to.z }, c.reach, 6, -age / 9);
    }
    if (k < 1) {
      const at = lerp(b.from, b.to, k);
      at.y += c.arc * 4 * k * (1 - k);
      try {
        b.e.teleport(at);
      } catch {}
      return true;
    }
    // splash!
    particle(f.dim, "minecraft:large_explosion", { x: b.to.x, y: f.sea + 0.5, z: b.to.z });
    for (let i = 0; i < 4; i++) particle(f.dim, SPLASH, { x: b.to.x + rand(-1.5, 1.5), y: f.sea + 0.2, z: b.to.z + rand(-1.5, 1.5) });
    sound(f.dim, "random.explode", b.to, { volume: 1.2, pitch: 0.8 });
    for (const p of f.players) {
      if (flat(p.location, b.to) > c.reach) continue;
      if (p.location.y + 0.9 >= f.sea - c.deep) hurt(f, p, c.damage, b.to, c.push, "cannon");
      else note(f, "dodged", { who: p.name, by: "cannon" });
    }
    note(f, "splash", { x: Math.round(b.to.x * 10) / 10, z: Math.round(b.to.z * 10) / 10 });
    dropPart(f, b.e);
    return false;
  });
}

// ---- ghost wisps: slow, but they keep coming
function sendWisps(f) {
  const c = f.cfg.wisps;
  for (let i = 0; i < c.count; i++) {
    const a = rand(0, 6.283);
    const at = { x: f.pos.x + Math.cos(a) * 2, y: f.pos.y + 4 + rand(0, 2), z: f.pos.z + Math.sin(a) * 2 };
    const e = addPart(f, PARTS.wisp, at, "float");
    if (e) f.wisps.push({ e, id: e.id, pos: at, born: now(), yaw: 0 });
  }
  sound(f.dim, "mob.vex.charge", f.pos, { volume: 2, pitch: 0.6 });
  say(f, "§a§lGhost wisps! Pop them with your harpoon - or swim away from them!");
  note(f, "wisps", { n: f.wisps.length });
}
function popWisp(f, w) {
  if (w.popped) return;
  w.popped = now();
  setAct(w.e, PARTS.wisp, "pop");
  sound(f.dim, "bubble.pop", w.pos, { volume: 1.5, pitch: 1.4 });
}
function stepWisps(f) {
  if (!f.wisps.length) return;
  const c = f.cfg.wisps;
  f.wisps = f.wisps.filter((w) => {
    if (!w.e.isValid) return dropPart(f, w.e), false;
    if (w.popped) return now() - w.popped < 7 ? true : (dropPart(f, w.e), false);
    if (now() - w.born > T(c.life)) return popWisp(f, w), true;
    const p = nearest(f, w.pos);
    if (!p) return true;
    const m = mid(p);
    const d = dist(m, w.pos);
    if (d <= c.reach) {
      hurt(f, p, c.damage, w.pos, c.push, "wisp");
      return popWisp(f, w), true;
    }
    const step = Math.min(c.speed, d);
    w.pos = { x: w.pos.x + ((m.x - w.pos.x) / d) * step, y: w.pos.y + ((m.y - w.pos.y) / d) * step, z: w.pos.z + ((m.z - w.pos.z) / d) * step };
    w.yaw = turnTo(w.yaw, yawOf(m.x - w.pos.x, m.z - w.pos.z), 10);
    try {
      w.e.teleport(w.pos, { rotation: { x: 0, y: w.yaw } });
    } catch {}
    return true;
  });
}
addPartHit(PARTS.wisp.id, (player, e, f) => {
  const w = f?.wisps?.find((o) => o.id === e.id);
  if (!w) {
    try {
      e.remove(); // a wisp with no ship
    } catch {}
    return "wisp";
  }
  popWisp(f, w);
  note(f, "wisp_popped", { who: player.name });
  actionBar(player, "§aPop! The wisp is gone.");
  return "wisp";
});
addPartHit(PARTS.shot.id, () => "shot"); // (a bolt that happens to meet a spike or a cannonball: nothing)

const ship = {
  riseAt: (cfg, col) => col.sea - cfg.draft,
  start(f) {
    f.balls = [];
    f.wisps = [];
    f.salvos = 0;
    f.dives = 0;
    f.hidden = false;
    f.pos = { x: f.pos.x, y: hullY(f), z: f.pos.z };
    const tgt = nearest(f) ?? f.boss.dimension.getPlayers({ location: f.pos, closest: 1 })[0];
    f.ang = tgt ? Math.atan2(f.pos.z - tgt.location.z, f.pos.x - tgt.location.x) : rand(0, 6.283);
    f.next = now() + T(3);
    f.wispAt = now() + T(5);
    go(f, "sail", "sail");
    sound(f.dim, "mob.elderguardian.curse", f.pos, { volume: 1.5, pitch: 0.6 });
  },
  angry(f) {
    sound(f.dim, "mob.ghast.moan", f.pos, { volume: 2, pitch: 0.6 });
    say(f, `§c${f.cfg.name} is angry! More cannons, ghost wisps - and it comes up twice!`);
    f.wispAt = now() + T(2);
  },
  sink(f) {
    setShield(f, true);
    go(f, "sink", "sink");
    sound(f.dim, "bubble.down", f.pos, { volume: 2, pitch: 0.6 });
    say(f, f.dives ? "§c§lDown it goes again - keep moving!" : "§c§lIt's sinking under the waves... watch the bubbles!");
  },
  step(f) {
    const c = f.cfg;
    const age = now() - f.since;
    const tgt = nearest(f);
    stepBalls(f);
    stepWisps(f);
    switch (f.state) {
      case "sail":
        shipCircle(f, tgt);
        if (f.rest > 0 || !tgt) return;
        if (f.phase === 2 && now() >= f.wispAt) {
          f.wispAt = now() + T(c.wisps.every);
          sendWisps(f);
        }
        if (now() < f.next) return;
        if (f.salvos >= c.broadside.before_dive) {
          f.salvos = 0;
          f.dives = 0;
          return this.sink(f);
        }
        f.salvos++;
        say(f, "§c§lCannons! Get away from the rings on the water!");
        sound(f.dim, "mob.ghast.charge", f.pos, { volume: 1.5, pitch: 0.7 });
        go(f, "aim", "aim");
        break;
      case "aim":
        shipCircle(f, tgt, 0.5);
        if (age >= T(c.broadside.windup)) {
          broadside(f);
          go(f, "fire", "fire");
        }
        break;
      case "fire":
        shipCircle(f, tgt, 0.5);
        if (age >= T(c.broadside.time)) {
          f.next = now() + T(between(f.phase === 2 ? c.broadside.fast_every : c.broadside.every));
          go(f, "sail", "sail");
        }
        break;
      case "sink":
        if (age % 3 === 0) for (let i = 0; i < 3; i++) particle(f.dim, BUBBLE, { x: f.pos.x + rand(-4, 4), y: f.sea - 0.5, z: f.pos.z + rand(-4, 4) });
        if (age >= T(c.dive.sink)) {
          f.hidden = true;
          go(f, "under", "under");
        }
        break;
      case "under": {
        const d = c.dive;
        const follow = T(f.dives ? d.follow * 0.6 : d.follow);
        const lock = T(f.dives ? d.twice_lock : d.lock);
        if (age < follow && tgt) {
          // under the waves it slides beneath a player (as far as its keel has water)
          const dx = tgt.location.x - f.pos.x,
            dz = tgt.location.z - f.pos.z;
          const far = Math.hypot(dx, dz);
          if (far > 0.05) {
            const step = Math.min(0.7, far);
            const nx = f.pos.x + (dx / far) * step,
              nz = f.pos.z + (dz / far) * step;
            if (wet(blockAt(f.dim, { x: nx, y: f.sea - 1.4, z: nz }))) f.pos = { x: nx, y: hullY(f), z: nz };
          }
        }
        if (age === follow) {
          sound(f.dim, "mob.elderguardian.curse", f.pos, { volume: 1.5, pitch: 1.2 });
          say(f, "§c§lIt's coming up - get away from the bubbles!");
        }
        // bubbles show where it will come up: a ring as wide as its hit, boiling harder once it has stopped
        if (age % (age < follow ? 4 : 2) === 0) {
          ring(f.dim, BUBBLE, { x: f.pos.x, y: f.sea - 0.3, z: f.pos.z }, d.reach, 12, age / 7);
          ring(f.dim, BUBBLE, { x: f.pos.x, y: f.sea - 2.5, z: f.pos.z }, d.reach * 0.6, 8, -age / 7);
          if (age >= follow) ring(f.dim, SPLASH, { x: f.pos.x, y: f.sea + 0.2, z: f.pos.z }, d.reach * 0.5, 6, age / 5);
        }
        if (age >= follow + lock) {
          f.hidden = false;
          f.struck = false;
          if (tgt) f.yaw = yawTo(f.pos, tgt.location) + 90; // (side on to them when it is up)
          go(f, "rise", "rise");
        }
        break;
      }
      case "rise": {
        const d = c.dive;
        if (!f.struck && age >= T(d.hit_at)) {
          f.struck = true;
          sound(f.dim, "random.explode", f.pos, { volume: 2, pitch: 0.6 });
          for (let i = 0; i < 10; i++) particle(f.dim, SPLASH, { x: f.pos.x + rand(-4, 4), y: f.sea + 0.3, z: f.pos.z + rand(-4, 4) });
          particle(f.dim, "minecraft:huge_explosion_emitter", { x: f.pos.x, y: f.sea + 1, z: f.pos.z });
          for (const p of f.players) {
            if (flat(p.location, f.pos) > d.reach) continue;
            if (p.location.y + 0.9 >= f.sea - d.deep) hurt(f, p, d.damage, f.pos, d.push, "burst");
            else note(f, "dodged", { who: p.name, by: "burst" });
          }
          note(f, "rose", {});
        }
        if (age >= T(d.rise)) {
          f.dives++;
          if (f.phase === 2 && f.dives < 2) return this.sink(f);
          setShield(f, false);
          tire(f, f.phase === 2 ? d.fast_tired : d.tired);
          say(f, `§e§l${c.name} is stuck - hit it now!`);
        }
        break;
      }
      case "tired":
        if (age % 5 === 0) particle(f.dim, SPLASH, { x: f.pos.x + rand(-3, 3), y: f.sea + 0.2, z: f.pos.z + rand(-3, 3) });
        if (age >= f.tiredFor) {
          f.tired = false;
          if (tgt) f.ang = Math.atan2(f.pos.z - tgt.location.z, f.pos.x - tgt.location.x);
          f.next = now() + T(2);
          go(f, "sail", "sail");
        }
        break;
    }
  },
  dump: (f) => ({ balls: f.balls.map((b) => ({ to: { x: Math.round(b.to.x * 10) / 10, z: Math.round(b.to.z * 10) / 10 }, left: b.born + b.fly - now() })), wisps: f.wisps.map((w) => ({ id: w.id, popped: !!w.popped, pos: { x: Math.round(w.pos.x * 10) / 10, y: Math.round(w.pos.y * 10) / 10, z: Math.round(w.pos.z * 10) / 10 } })), salvos: f.salvos, dives: f.dives, hidden: f.hidden, next: f.next - now() }),
  debugState(f, state) {
    f.hidden = state === "under";
    setShield(f, ["sink", "under", "rise"].includes(state));
    if (state === "sink" || state === "under") f.dives = 0;
    if (state === "rise") f.struck = false;
    if (state === "sail") f.next = now() + T(600);
  },
  debug(f, what, words) {
    if (what === "next") return (f.next = now() + (Number(words[0]) || 0));
    if (what === "salvos") return (f.salvos = Number(words[0]) || 0);
    if (what === "wisps") return sendWisps(f), f.wisps.length;
    if (what === "ang") return (f.ang = Number(words[0]) || 0);
    return undefined;
  },
};
addBrain("ship", ship);

// ================================================================================ Stormcoil, the sea serpent
// Its head is the boss; its body is 10 pieces and a tail, creatures of their own that follow the way the head
// swam. A bolt on the body takes only a little; AIM FOR THE HEAD.
// weave (a wavy circle round you) -> lunges (windup, then straight at where you were; a few in a row) -> TIRED
// -> weave -> coil: a ring round you, then it squeezes; get out (up, down, or through) and it ties itself in a
// knot: TIRED for a long time. Angry: after that it also puts its head out of the water and calls lightning down
// on rings on the water (dive deep, or keep moving).
const BODY = PARTS.serpent_body,
  TAIL = PARTS.serpent_tail;
const SERPENT_UNDER = 3.0; // its head's feet stay this far under the surface (except in the storm)
const headMid = (f) => ({ x: f.pos.x, y: f.pos.y + 1.2, z: f.pos.z });

/** Its body, laid out straight behind the head (a new fight, or after a restart). */
function layBody(f) {
  const c = f.cfg;
  const back = ahead(f.yaw);
  f.parts = [];
  for (let k = 0; k <= c.pieces; k++) {
    const tail = k === c.pieces;
    const at = c.neck + c.gap * Math.min(k, c.pieces - 1) + (tail ? c.tail_gap : 0);
    const pos = { x: f.pos.x - back.x * at, y: f.pos.y, z: f.pos.z - back.z * at };
    const part = tail ? TAIL : BODY;
    const e = addPart(f, part, pos, "swim", { x: 0, y: f.yaw });
    if (e) f.parts.push({ e, part, at, pos, yaw: f.yaw, pitch: 0 });
  }
  f.long = c.neck + c.gap * (c.pieces - 1) + c.tail_gap;
  f.trail = [];
  for (let s = 0.5; s <= f.long + 3; s += 0.5) f.trail.push({ x: f.pos.x - back.x * s, y: f.pos.y, z: f.pos.z - back.z * s });
  f.partsAct = "swim";
}
/** Every tick: remember where the head has been, and string the body along that way. */
function stepBody(f) {
  const t = f.trail;
  if (dist(f.pos, t[0]) >= 0.3) {
    t.unshift({ ...f.pos });
    let len = 0,
      i = 1;
    for (; i < t.length; i++) {
      len += dist(t[i - 1], t[i]);
      if (len > f.long + 3) break;
    }
    t.length = Math.min(t.length, i + 1);
  }
  let prev = f.pos,
    i = 0,
    walked = 0,
    front = f.pos; // (the thing ahead of this piece: it looks that way)
  for (const p of f.parts) {
    let seg = 0;
    while (i < t.length) {
      seg = dist(prev, t[i]);
      if (walked + seg >= p.at) break;
      walked += seg;
      prev = t[i];
      i++;
    }
    const pos = i < t.length && seg > 1e-6 ? lerp(prev, t[i], (p.at - walked) / seg) : { ...prev };
    const dx = front.x - pos.x,
      dy = front.y - pos.y,
      dz = front.z - pos.z;
    front = pos;
    if (Math.hypot(dx, dy, dz) > 0.05) {
      p.yaw = yawOf(dx, dz);
      p.pitch = clamp(pitchOf(dx, dy, dz), -70, 70);
    }
    if (dist(pos, p.pos) < 0.01 && p.putYaw === p.yaw && p.putPitch === p.pitch) continue;
    p.pos = pos;
    p.putYaw = p.yaw;
    p.putPitch = p.pitch;
    try {
      p.e.teleport(pos, { rotation: { x: p.pitch, y: p.yaw } });
    } catch {}
  }
  const act = f.tired ? "tired" : "swim";
  if (f.partsAct !== act) {
    f.partsAct = act;
    for (const p of f.parts) setAct(p.e, p.part, act);
  }
}
/** Swim the head toward a point; its head tips up and down the way it goes. */
function snake(f, to, speed, under = SERPENT_UNDER) {
  const from = f.pos;
  // (after the storm its head is at the surface: it goes back under little by little, not in one jump)
  const ok = swimTo(f, to, speed, Math.min(under, f.sea - f.pos.y + 0.2), 30);
  aimHead(f, from);
  return ok;
}
function aimHead(f, from) {
  const dx = f.pos.x - from.x,
    dy = f.pos.y - from.y,
    dz = f.pos.z - from.z;
  const want = Math.hypot(dx, dy, dz) > 0.03 ? clamp(pitchOf(dx, dy, dz), -60, 60) : 0;
  f.pitch = Math.round(turnTo(f.pitch ?? 0, want, 6) * 10) / 10;
}

// a bolt (or a fist) on its body: only a little - aim for the head
for (const part of [BODY, TAIL]) {
  addPartHit(part.id, (player, e, f, punched) => {
    if (!f || f.key !== "serpent" || !f.parts?.some((p) => p.e.id === e.id)) {
      try {
        e.remove(); // a piece with no serpent
      } catch {}
      return "part";
    }
    const what = bossHit(player, f.boss, punched ? 1 : f.cfg.body_hit);
    if (what === "boss" && !f.tired) actionBar(player, "§7A hit on its body... §eaim for its head!");
    return what === "boss" ? "body" : what;
  });
}

const serpent = {
  riseAt: (cfg, col) => Math.max(col.floor + 1, col.sea - 7),
  start(f) {
    f.pitch = 0;
    f.marks = [];
    f.turn = 0; // which attack comes next
    f.ang = rand(0, 6.283);
    f.wob = rand(0, 6.283);
    layBody(f);
    this.weave(f, 3);
    sound(f.dim, "mob.enderdragon.growl", f.pos, { volume: 2, pitch: 0.8 });
    sound(f.dim, "ambient.weather.thunder", f.pos, { volume: 2 });
  },
  angry(f) {
    sound(f.dim, "mob.enderdragon.growl", f.pos, { volume: 2, pitch: 1.0 });
    sound(f.dim, "ambient.weather.thunder", f.pos, { volume: 2 });
    say(f, `§c${f.cfg.name} is angry! It lunges more - and calls the lightning!`);
  },
  weave(f, seconds) {
    f.until = now() + T(seconds ?? between(f.phase === 2 ? f.cfg.weave.fast_time : f.cfg.weave.time));
    go(f, "weave", "swim");
  },
  /** A wavy circle round a player. */
  swimRound(f, tgt, slow = 1) {
    const w = f.cfg.weave;
    const speed = (f.phase === 2 ? w.fast : w.speed) * slow;
    f.ang += speed / w.far;
    f.wob += 0.09;
    snake(f, { x: tgt.location.x + Math.cos(f.ang) * w.far, y: tgt.location.y - 0.3 + Math.sin(f.wob) * w.wave, z: tgt.location.z + Math.sin(f.ang) * w.far }, speed * 1.25);
  },
  /** What it does next: lunges, a coil, and (angry) a storm, by turns. */
  attack(f, tgt) {
    const kinds = f.phase === 2 ? ["lunge", "coil", "lunge", "storm"] : ["lunge", "coil"];
    const kind = kinds[f.turn++ % kinds.length];
    if (kind === "lunge") {
      f.lunges = 0;
      return this.windup(f);
    }
    if (kind === "coil") {
      f.wc = mid(tgt);
      // (the ring stays well under the surface: somebody floating on top is above it - "up" always works)
      f.wc.y = Math.min(f.wc.y, f.sea - f.cfg.coil.high - 0.8);
      f.ca = Math.atan2(f.pos.z - f.wc.z, f.pos.x - f.wc.x);
      say(f, "§c§lIt's coiling round you! Swim up or down, out of its ring!");
      sound(f.dim, "mob.elderguardian.curse", f.pos, { volume: 1.5, pitch: 1.4 });
      return go(f, "coil", "coil");
    }
    say(f, "§c§lIt's calling the lightning! Dive deep - or keep moving!");
    sound(f.dim, "ambient.weather.thunder", f.pos, { volume: 2 });
    go(f, "storm_rise", "swim");
  },
  windup(f) {
    sound(f.dim, "mob.enderdragon.growl", f.pos, { volume: 1.2, pitch: 1.4 });
    say(f, "§c§lIt's going to lunge! Swim sideways!");
    go(f, "windup", "windup");
  },
  step(f) {
    const c = f.cfg;
    const age = now() - f.since;
    const tgt = nearest(f);
    this.lightning(f);
    switch (f.state) {
      case "weave":
        if (!tgt) break;
        this.swimRound(f, tgt);
        if (f.rest <= 0 && now() >= f.until) this.attack(f, tgt);
        break;
      case "windup": {
        const from = f.pos;
        if (tgt) {
          face(f, tgt.location, 25);
          const m = mid(tgt);
          f.pitch = Math.round(turnTo(f.pitch ?? 0, clamp(pitchOf(m.x - f.pos.x, m.y - (f.pos.y + 1.2), m.z - f.pos.z), -50, 50), 8) * 10) / 10;
        }
        if (age % 4 === 0) particle(f.dim, "minecraft:villager_angry", { x: from.x + ahead(f.yaw).x * 2, y: from.y + 2.4, z: from.z + ahead(f.yaw).z * 2 });
        if (age >= T(c.lunge.windup)) {
          const to = tgt ? mid(tgt) : { x: f.pos.x + ahead(f.yaw).x, y: f.pos.y + 1.2, z: f.pos.z + ahead(f.yaw).z };
          const dx = to.x - f.pos.x,
            dy = to.y - (f.pos.y + 1.2),
            dz = to.z - f.pos.z;
          const d = Math.hypot(dx, dy, dz) || 1;
          f.dir = { x: dx / d, y: clamp(dy / d, -0.6, 0.6), z: dz / d };
          f.yaw = yawOf(f.dir.x, f.dir.z);
          f.gone = 0;
          f.hitOnce = {};
          go(f, "lunge", "lunge");
        }
        break;
      }
      case "lunge": {
        const L = c.lunge;
        const from = f.pos;
        const moved = swimBy(f, f.dir.x * L.speed, f.dir.y * L.speed, f.dir.z * L.speed, 1.2, 30);
        aimHead(f, from);
        f.gone += L.speed;
        const h = headMid(f);
        const nose = { x: h.x + f.dir.x * 1.8, y: h.y + f.dir.y * 1.8, z: h.z + f.dir.z * 1.8 };
        if (age % 2 === 0) particle(f.dim, BUBBLE, nose);
        for (const p of f.players) {
          if (f.hitOnce[p.id]) continue;
          const m = mid(p);
          if (Math.min(dist(m, nose), dist(m, h)) > L.reach) continue;
          f.hitOnce[p.id] = true;
          const side = Math.random() < 0.5 ? 1 : -1;
          hurt(f, p, L.damage, { x: m.x - f.dir.x + f.dir.z * side, y: m.y, z: m.z - f.dir.z - f.dir.x * side }, L.push, "lunge");
        }
        if (!moved || f.gone >= L.far) {
          f.lunges++;
          if (!Object.keys(f.hitOnce).length) for (const p of f.players) if (flat(p.location, f.pos) < 30) note(f, "dodged", { who: p.name, by: "lunge" });
          if (f.lunges >= (f.phase === 2 ? L.more : L.count)) tire(f, L.tired);
          else {
            f.until = now() + T(between(f.phase === 2 ? L.fast_between : L.between));
            go(f, "between", "swim");
          }
        }
        break;
      }
      case "between":
        if (tgt) this.swimRound(f, tgt, 0.8);
        if (now() >= f.until) this.windup(f);
        break;
      case "coil": {
        const k = c.coil;
        // round and round (the middle on its left), its body closing the ring behind it
        f.ca -= k.speed / k.far;
        snake(f, { x: f.wc.x + Math.cos(f.ca) * k.far, y: f.wc.y - 1.2, z: f.wc.z + Math.sin(f.ca) * k.far }, k.speed * 1.3, 1.6);
        if (age % 4 === 0) ring(f.dim, BUBBLE, f.wc, k.reach * 0.55, 6, age / 6);
        const time = T(f.phase === 2 ? k.fast_time : k.time);
        if (age === time - 14) sound(f.dim, "mob.enderdragon.growl", f.pos, { volume: 1.5, pitch: 1.6 });
        if (age >= time) {
          let caught = 0;
          for (const p of f.players) {
            const m = mid(p);
            if (flat(m, f.wc) > k.reach) continue;
            if (Math.abs(m.y - f.wc.y) <= k.high) caught += hurt(f, p, k.damage, f.wc, k.push, "coil") ? 1 : 0;
            else note(f, "dodged", { who: p.name, by: "coil" });
          }
          sound(f.dim, "mob.ravager.bite", f.wc, { volume: 2, pitch: 0.6 });
          note(f, "squeeze", { caught });
          if (caught) tire(f, k.caught_tired);
          else {
            tire(f, k.knot_tired);
            say(f, `§e§l${c.name} tied itself in a knot - hit its head!`);
          }
        }
        break;
      }
      case "storm_rise":
        // up to the surface: its head comes out of the water
        snake(f, { x: f.pos.x + ahead(f.yaw).x * 3, y: f.sea - 1.0, z: f.pos.z + ahead(f.yaw).z * 3 }, 0.4, 1.0);
        if (f.pos.y >= f.sea - 1.3 || age >= T(2.5)) {
          f.markAt = now() + T(0.3);
          f.pitch = 0;
          go(f, "storm", "roar");
        }
        break;
      case "storm": {
        const s = c.storm;
        if (tgt) face(f, tgt.location, 3);
        if (now() >= f.markAt) {
          f.markAt = now() + T(s.every);
          // a ring on every player - and one where somebody is swimming to
          const players = f.players.filter((p) => p.isValid);
          for (const p of players) f.marks.push({ x: p.location.x, z: p.location.z, at: now() + T(s.delay) });
          if (players.length) {
            const to = swimmingTo(players[Math.floor(rand(0, players.length))], T(s.delay), 7);
            f.marks.push({ x: to.x, z: to.z, at: now() + T(s.delay) });
          }
        }
        if (age >= T(s.time)) this.weave(f);
        break;
      }
      case "tired":
        f.pitch = Math.round(turnTo(f.pitch ?? 0, 0, 4) * 10) / 10;
        if (age >= f.tiredFor) {
          f.tired = false;
          this.weave(f);
        }
        break;
    }
    stepBody(f);
  },
  /** The storm's rings on the water, and the bolts that strike them. */
  lightning(f) {
    if (!f.marks.length) return;
    const s = f.cfg.storm;
    const t = now();
    f.marks = f.marks.filter((m) => {
      if (t < m.at) {
        if ((m.at - t) % 3 === 0) {
          ring(f.dim, "minecraft:endrod", { x: m.x, y: f.sea + 0.3, z: m.z }, s.reach, 8, t / 5);
          ring(f.dim, BUBBLE, { x: m.x, y: f.sea - 1.5, z: m.z }, s.reach, 6, -t / 5);
        }
        return true;
      }
      // crack! (no real lightning: nothing catches fire, and it never kills)
      for (let y = f.sea + 14; y > f.sea - s.deep; y -= 1.2) particle(f.dim, "minecraft:endrod", { x: m.x + rand(-0.4, 0.4), y, z: m.z + rand(-0.4, 0.4) });
      particle(f.dim, "minecraft:large_explosion", { x: m.x, y: f.sea + 0.5, z: m.z });
      sound(f.dim, "ambient.weather.lightning.impact", { x: m.x, y: f.sea, z: m.z }, { volume: 2 });
      for (const p of f.players) {
        if (flat(p.location, m) > s.reach) continue;
        if (p.location.y + 0.9 >= f.sea - s.deep) hurt(f, p, s.damage, { x: m.x, y: f.sea, z: m.z }, s.push, "lightning");
        else note(f, "dodged", { who: p.name, by: "lightning" });
      }
      note(f, "strike", { x: Math.round(m.x * 10) / 10, z: Math.round(m.z * 10) / 10 });
      return false;
    });
  },
  dump: (f) => ({
    parts: f.parts.map((p) => ({ id: p.e.id, kind: p.part === TAIL ? "tail" : "body", valid: p.e.isValid, pos: { x: Math.round(p.pos.x * 100) / 100, y: Math.round(p.pos.y * 100) / 100, z: Math.round(p.pos.z * 100) / 100 } })),
    marks: f.marks.length, lunges: f.lunges ?? 0, turn: f.turn, pitch: f.pitch, until: (f.until ?? 0) - now(),
  }),
  debugState(f, state, words) {
    const tgt = nearest(f);
    if (state === "weave") f.until = now() + T(Number(words[1]) || 600);
    if (state === "windup") f.lunges = Number(words[1]) || 0;
    if (state === "coil") {
      f.wc = tgt ? mid(tgt) : headMid(f);
      f.ca = Math.atan2(f.pos.z - f.wc.z, f.pos.x - f.wc.x);
    }
    if (state === "storm") (f.markAt = now() + 4), show(f, "roar");
    if (state === "between") f.until = now() + T(1);
  },
  debug(f, what, words) {
    if (what === "turn") return (f.turn = Number(words[0]) || 0);
    if (what === "until") return (f.until = now() + (Number(words[0]) || 0));
    return undefined;
  },
};
addBrain("serpent", serpent);
