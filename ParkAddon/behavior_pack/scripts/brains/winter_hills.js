// The snowy hills of Shiverpop Valley (tools/park/things/winter_hills.py): Tumble Tube Hill, Ski Lift & Slalom, Avalanche Express.
//
//   "tube_hill"   Three lanes. A player who steps into a lane at the top sits on a rubber tube; for a moment a look to the left or
//                 right moves the tube to the next lane, then it goes (a look leans it a little) and ends in a snow pile: POOF.
//   "ski_slalom"  Chairs go round and round (track[] = one place a tick). Whoever stands on the red mat is scooped up by the next free
//                 chair; at the top the skis wait. Down the hill the skier goes where they look; each gate they pass dings one note
//                 higher; then over the ducking penguins, and the score.
//   "avalanche"   The coasters' brain plays the train (COASTERS.avalanche); this file adds the yeti, the avalanche that chases the
//                 train, the snow at the end and the FORK: the ride's list of frames holds way a (Ice Cave) and way b (Big Jump) one
//                 behind the other, and `v.k` jumps from one to the other at the fork.
// Steering by looking: brains/look.js. Sneak gets you off everywhere, and from up high you float down.
import { system, world } from "@minecraft/server";
import { OW, pick, rand, particle, sound, title, actionBar, ding, turn } from "../util.js";
import { defOf, thingById } from "../state.js";
import { pt, yawOf, rectOf } from "../build.js";
import { setPose, say, glide, place, face } from "../people.js";
import { addBrain, brainOf, rt, spawnMob, mobsOf, backToEntrance } from "../rides.js";
import { addDebugCommand, reply } from "../commands.js";
import { COASTERS, CO } from "../coasters_table.js";
import { tripHooks } from "./coasters.js";
import { Steer, Choice, choose, steerBar } from "./look.js";
import { WH, IDS, FX, SOUNDS, SAYS, TUBES, SKI, TRAIN, AVALANCHE } from "../winter_hills_table.js";

const now = () => system.currentTick;
const valid = (e) => {
  try {
    return !!e?.isValid;
  } catch {
    return false;
  }
};
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const r3 = (n) => Math.round(n * 1000) / 1000;
const W = (th, p) => pt(th, p[0], p[1], p[2]);
function toLocal(th, pos) {
  const [x, z] = turn(pos.x - th.x - 0.5, pos.z - th.z - 0.5, (4 - th.f) & 3);
  return { x: x + 0.5, y: pos.y - th.y, z: z + 0.5 };
}
const ridersOf = (e) => {
  try {
    return e.getComponent("minecraft:rideable")?.getRiders() ?? [];
  } catch {
    return [];
  }
};
const ridingOn = (p) => {
  try {
    return p.getComponent("minecraft:riding")?.entityRidingOn;
  } catch {
    return undefined;
  }
};
const eject = (e, p) => {
  try {
    if (valid(e) && valid(p)) e.getComponent("minecraft:rideable").ejectRider(p);
  } catch {}
};
const seat = (e, p) => {
  try {
    return e.getComponent("minecraft:rideable").addRider(p);
  } catch {
    return false;
  }
};
const kill = (e) => {
  try {
    if (valid(e)) e.remove();
  } catch {}
};
const prop = (e, name, v) => {
  try {
    e.setProperty(name, v);
  } catch {}
};
const move = (th, e, p, yaw) => {
  try {
    e.teleport(W(th, p), { rotation: { x: 0, y: yawOf(th, yaw) } });
  } catch {}
};
const play = (where, [id, pitch, volume], up = 1) => sound(OW(), id, where, { pitch: pitch * up, volume });
function floatDown(p, ticks = 160) {
  try {
    if (!p.getEffect("slow_falling")) p.addEffect("slow_falling", ticks, { amplifier: 0, showParticles: false });
  } catch {}
}
function whiteOut(p, hold = 0.35, out = 0.9) {
  try {
    p.camera.fade({ fadeTime: { fadeInTime: 0.1, holdTime: hold, fadeOutTime: out }, fadeColor: { red: 1, green: 1, blue: 1 } });
  } catch {}
}
function shake(p, how, seconds) {
  try {
    p.runCommand(`camerashake add @s ${how} ${seconds} positional`);
  } catch {}
}
function playersAt(th, def, grow = 1) {
  const r = rectOf(th, def, grow);
  return world.getAllPlayers().filter((p) => {
    try {
      const l = p.location;
      return p.dimension.id === "minecraft:overworld" && l.x >= r.x0 && l.x < r.x1 + 1 && l.z >= r.z0 && l.z < r.z1 + 1 && l.y >= th.y - 6 && l.y <= th.y + def.high + 4;
    } catch {
      return false;
    }
  });
}
const say0 = (g, list, chance = 0.6) => {
  if (Math.random() < chance) say(g, pick(list));
};
/** Get a player off `e` and put them at a point of the thing's own (a tick later: a move in the same tick does not stick). */
function putAt(th, e, p, spot, yaw) {
  eject(e, p);
  system.run(() => {
    try {
      if (valid(p) && !ridingOn(p)) p.teleport(W(th, spot), { rotation: { x: 0, y: yawOf(th, yaw) } });
    } catch {}
  });
}
/** Anybody falling from up high inside a ride's squares floats down. */
function watchFall(p, q) {
  try {
    if (q.y > WH.SAFE_FALL && !p.isOnGround && p.getVelocity().y < -0.25) floatDown(p);
  } catch {}
}
function legs(th, g, u) {
  const L = u.legs;
  if (u.leg >= L.length) return true;
  const [x, y, z, pose] = L[u.leg];
  setPose(g, pose ?? "walk");
  if (glide(g, W(th, [x, y, z]), WH.WALK)) u.leg++;
  return u.leg >= L.length;
}
const go = (u, phase, list) => {
  u.phase = phase;
  u.legs = list;
  u.leg = 0;
};

/** A heap of snow on a guest's head for about ten seconds (park:hat, tools/park/people.py: 3 = snow, 0 = nothing). */
const SNOW_HAT = 3;
const snowy = new Map(); // guest mob -> until
function snowOn(g) {
  if (!g || g.party || !valid(g.e)) return; // (party hats stay on)
  prop(g.e, "park:hat", SNOW_HAT);
  snowy.set(g.e, now() + 200);
}
system.runInterval(() => {
  for (const [e, until] of snowy) {
    if (valid(e) && now() < until) continue;
    snowy.delete(e);
    try {
      if (valid(e) && e.getProperty("park:hat") === SNOW_HAT) e.setProperty("park:hat", 0);
    } catch {}
  }
}, 10);

// (for tests) the last whole go of a guest and the last go of a player on each ride
const guestLogs = {}, playerLogs = {};
function logGuest(th, def, g, u) {
  if (!u.log) u.log = { key: def.key, id: th.id, phases: [], samples: [] };
  if (u.log.phases[u.log.phases.length - 1] !== u.phase) u.log.phases.push(u.phase);
  if (u.log.samples.length < 1500) u.log.samples.push([now(), r3(g.pos.x), r3(g.pos.y), r3(g.pos.z), g.pose]);
}
function home(th, def, g) {
  if (!backToEntrance(th, def, g)) return false;
  rt(th).done = (rt(th).done ?? 0) + 1;
  if (g.use?.log) guestLogs[def.key] = g.use.log;
  return true;
}

// ================================================================================== Tumble Tube Hill
const inLane = (q) => TUBES.lanes.findIndex((x) => Math.abs(q.x - x) < 0.95);
function tubeRt(th) {
  const r = rt(th);
  if (!r.tube) r.tube = { last: [-999, -999, -999], hold: [null, null, null], rides: new Map(), guests: new Set(), again: new Map(), told: new Map() };
  return r.tube;
}
const laneFree = (s, n) => now() - s.last[n] >= WH.GAP && !s.hold[n];
function newTube(th, n) {
  return spawnMob(th, IDS.tube, "tube", [TUBES.lanes[n], TUBES.deck, TUBES.top_z], TUBES.yaw, { "park:colour": Math.floor(Math.random() * TUBES.colours) });
}
/** A tube at step i of lane n (sway: blocks toward +x): moves the mob and tips it. -> its own [x, y, z] */
function moveTube(th, m) {
  const [z, y, pitch] = TUBES.tracks[m.lane][Math.min(m.i, TUBES.tracks[m.lane].length - 1)];
  const at = [TUBES.lanes[m.lane] + (m.sway ?? 0), y, z];
  move(th, m.e, at, TUBES.yaw);
  if (m.pitch !== pitch) prop(m.e, "park:pitch", (m.pitch = pitch));
  if (m.lane === 2) m.spin = (m.spin + 13) % 360;
  else m.spin = (((m.sway ?? 0) * 90) % 360 + 360) % 360;
  prop(m.e, "park:spin", m.spin);
  if (m.i % 3 === 0) {
    const p = W(th, [at[0], at[1] + 0.1, at[2] + 0.5]);
    particle(OW(), FX.dust, p);
    if (m.i % 9 === 0) play(p, SOUNDS.swish);
  }
  if (m.lane === 1 && m.i > 4 && m.was < 0 !== pitch < 0 && pitch < 0) play(W(th, at), SOUNDS.bump);
  m.was = pitch;
  return at;
}
function pileOf(th, n) {
  return W(th, [TUBES.lanes[n], 1 + TUBES.pile[1] * 0.75, TUBES.pile[0]]);
}
function plop(th, n) {
  const p = pileOf(th, n);
  particle(OW(), FX.poof, p);
  play(p, SOUNDS.poof);
  play(p, SOUNDS.poof2);
}

function startTube(th, def, player, lane) {
  const s = tubeRt(th);
  let e;
  try {
    e = newTube(th, lane);
  } catch (err) {
    console.warn(`[park] ${def.key}: no tube: ${err}`);
    return;
  }
  if (!seat(e, player)) {
    kill(e);
    return;
  }
  const m = { e, player, lane, phase: "pick", until: now() + WH.PICK, switches: 0, from: TUBES.lanes[lane], moved: -99, i: 0, sway: 0, spin: 0, t0: now(), steer: new Steer(),
    log: { key: def.key, id: th.id, who: player.name, ok: null, lanes: [lane], samples: [] } };
  s.rides.set(player.id, m);
  s.hold[lane] = m;
  play(player.location, SOUNDS.pop);
}
function endTube(th, def, m, ok) {
  const s = tubeRt(th);
  s.rides.delete(m.player.id);
  for (let n = 0; n < 3; n++) if (s.hold[n] === m) s.hold[n] = null;
  s.again.set(m.player.id, now() + WH.AGAIN);
  m.log.ok = ok;
  m.log.ticks = now() - m.t0;
  playerLogs[def.key] = m.log;
  const p = m.player;
  if (!valid(p)) return kill(m.e);
  if (ok) {
    whiteOut(p);
    putAt(th, m.e, p, [TUBES.lanes[m.lane], 1, TUBES.out_z], 180);
    title(p, SAYS.poof, "", 14);
    actionBar(p, pick(SAYS.tube_end));
    ding(p, ...SOUNDS.win);
  } else {
    eject(m.e, p);
    try {
      if (toLocal(th, p.location).y > WH.SAFE_FALL) floatDown(p);
    } catch {}
  }
  kill(m.e);
}
function stepTubes(th, def) {
  const s = tubeRt(th);
  const T = now();
  const heading = yawOf(th, TUBES.yaw);
  for (const m of [...s.rides.values()]) {
    if (!valid(m.e) || !valid(m.player) || (T - m.t0 > 3 && ridingOn(m.player)?.id !== m.e.id)) {
      endTube(th, def, m, false);
      continue;
    }
    const v = m.steer.read(m.player, heading);
    try {
      const l = m.player.location;
      m.log.samples.push([T - m.t0, r3(l.x), r3(l.y), r3(l.z), m.phase === "pick" ? 0 : 1, m.lane, r3(v)]);
    } catch {}
    if (m.phase === "pick") {
      const t = (T - m.moved) / WH.MOVE;
      const x = t < 1 ? m.from + (TUBES.lanes[m.lane] - m.from) * t * t * (3 - 2 * t) : TUBES.lanes[m.lane];
      move(th, m.e, [x, TUBES.deck + (t < 1 ? 0.45 * Math.sin(Math.PI * t) : 0), TUBES.top_z], TUBES.yaw);
      if (T - m.moved > WH.MOVE + 6 && m.switches < WH.SWITCH) {
        const way = choose(m.player, heading, 14);
        const n = m.lane + (way === "left" ? -1 : way === "right" ? 1 : 0);
        if (n !== m.lane && n >= 0 && n <= 2 && !s.hold[n]) {
          if (s.hold[m.lane] === m) s.hold[m.lane] = null;
          s.hold[n] = m;
          m.from = TUBES.lanes[m.lane];
          m.lane = n;
          m.log.lanes.push(n);
          m.moved = T;
          m.switches++;
          m.until = T + WH.PICK;
          play(m.player.location, SOUNDS.tick, 0.8 + n * 0.3);
        }
      }
      if ((T - m.t0) % 4 === 1) actionBar(m.player, `${SAYS.tube_pick.map((w, i) => (i === m.lane ? `§l> ${w}§r§l <§r` : `§7${w.slice(2)}§r`)).join("   ")}`);
      if (T >= m.until && T - s.last[m.lane] >= WH.GAP) {
        m.phase = "go";
        s.last[m.lane] = T;
        s.hold[m.lane] = null;
        actionBar(m.player, SAYS.tube_go[m.lane]);
        play(m.player.location, SOUNDS.wheee);
      }
      continue;
    }
    if (++m.i >= TUBES.tracks[m.lane].length) {
      plop(th, m.lane);
      endTube(th, def, m, true);
      continue;
    }
    m.sway = v * WH.SWAY * Math.min(1, m.i / 10); // (looking right = toward +x here)
    moveTube(th, m);
  }
}
addBrain("tube_hill", {
  start(th, def, g) {
    const n = [...rt(th).riders].filter((o) => o !== g && o.use?.phase === "queue").length;
    g.use = { lane: -1 };
    go(g.use, "queue", [TUBES.queue[n % TUBES.queue.length]]);
  },
  step(th, def, g) {
    const s = tubeRt(th);
    const u = g.use;
    logGuest(th, def, g, u);
    switch (u.phase) {
      case "queue": {
        if (!legs(th, g, u)) return false;
        setPose(g, "stand");
        face(g, yawOf(th, 0));
        const free = [0, 1, 2].filter((n) => !s.guestAt?.[n]);
        if (!free.length || now() < (s.next ?? 0)) return false;
        s.next = now() + 18;
        u.lane = pick(free);
        (s.guestAt ??= [null, null, null])[u.lane] = g;
        go(u, "up", [...TUBES.up, [TUBES.lanes[u.lane], TUBES.deck, TUBES.back_z, "walk"]]);
        return false;
      }
      case "up":
        if (!legs(th, g, u)) return false;
        setPose(g, "happy");
        face(g, yawOf(th, TUBES.yaw));
        if (!u.told) say0(g, SAYS.tube_wait, 0.5);
        u.told = true;
        if (!laneFree(s, u.lane)) return false;
        s.hold[u.lane] = u;
        u.phase = "board";
        return false;
      case "board": {
        setPose(g, "walk");
        if (!glide(g, W(th, [TUBES.lanes[u.lane], TUBES.deck, TUBES.top_z]), WH.WALK)) return false;
        try {
          u.m = { e: newTube(th, u.lane), lane: u.lane, i: 0, spin: 0, sway: 0, lean: rand(-1, 1) };
        } catch {
          return false;
        }
        s.guests.add(u.m);
        s.last[u.lane] = now();
        s.hold[u.lane] = null;
        s.guestAt[u.lane] = null;
        u.phase = "slide";
        setPose(g, "sit");
        play(g.pos, SOUNDS.wheee);
        say0(g, SAYS.tube_wheee[u.lane], 0.7);
        return false;
      }
      case "slide": {
        const m = u.m;
        m.sway = Math.sin(m.i / 9 + m.lean * 3) * WH.SWAY * Math.min(1, m.i / 10);
        const at = moveTube(th, m);
        setPose(g, "sit");
        place(g, W(th, [at[0], at[1] + WH.TUBE_SEAT, at[2]]), yawOf(th, TUBES.yaw + (m.lane === 2 ? m.spin : 0)));
        if (++m.i < TUBES.tracks[m.lane].length) return false;
        plop(th, u.lane);
        s.guests.delete(m);
        kill(m.e);
        u.m = undefined;
        u.phase = "pile";
        u.until = now() + WH.PILE;
        snowOn(g);
        return false;
      }
      case "pile": {
        // only a bit of the head (and the hat) looks out of the snow
        setPose(g, "stand");
        const to = W(th, [TUBES.lanes[u.lane], 1 + TUBES.pile[1] - (g.kid ? 1.44 : 2.0) + 0.42, TUBES.pile[0]]);
        glide(g, to, 5);
        if (u.until - now() === Math.floor(WH.PILE / 2)) say0(g, SAYS.tube_pile, 0.7);
        if (now() < u.until) return false;
        plop(th, u.lane);
        say0(g, SAYS.tube_out, 0.5);
        go(u, "out", [[TUBES.lanes[u.lane], 1, TUBES.out_z, "happy"]]);
        return false;
      }
      case "out":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    const s = tubeRt(th);
    const u = g.use;
    if (!u) return;
    for (let n = 0; n < 3; n++) {
      if (s.hold[n] === u) s.hold[n] = null;
      if (s.guestAt?.[n] === g) s.guestAt[n] = null;
    }
    if (u.m) {
      s.guests.delete(u.m);
      kill(u.m.e);
      u.m = undefined;
    }
  },
  tick(th, def) {
    const s = tubeRt(th);
    stepTubes(th, def);
    const T = now();
    for (const p of playersAt(th, def)) {
      if (ridingOn(p)) continue;
      let q;
      try {
        q = toLocal(th, p.location);
      } catch {
        continue;
      }
      watchFall(p, q);
      if (p.isSneaking || T < (s.again.get(p.id) ?? 0) || q.y < TUBES.deck - 0.5 || q.y > TUBES.deck + 1.5 || q.z < TUBES.mouth[0] || q.z > TUBES.mouth[1]) continue;
      const n = inLane(q);
      if (n < 0) continue;
      if (s.hold[n]) {
        if (T - (s.told.get(p.id) ?? -99) > 40) actionBar(p, SAYS.tube_busy);
        if (T - (s.told.get(p.id) ?? -99) > 40) s.told.set(p.id, T);
        continue;
      }
      startTube(th, def, p, n);
    }
  },
  setup(th) {
    // tubes nobody sits on any more (the world was closed in the middle of a go)
    const s = tubeRt(th);
    const used = new Set([...[...s.rides.values()].map((m) => m.e.id), ...[...s.guests].map((m) => m.e.id)]);
    for (const e of mobsOf(th, IDS.tube)) if (!used.has(e.id)) kill(e);
  },
  cleanup(th, def) {
    for (const m of [...tubeRt(th).rides.values()]) endTube(th, def, m, false);
  },
});

// ================================================================================== Ski Lift & Slalom
const LEN = SKI.track.length;
const passes = (x) => SKI.track.findIndex((p, i) => p[2] > SKI.up_z - 0.01 && p[0] < x && SKI.track[(i + 1) % LEN][0] >= x);
const AT_MAT = passes(SKI.board_x), AT_TOP = passes(SKI.off_x);
const heightAt = (x) => {
  const i = clamp(x * 10, 0, SKI.height.length - 1.001);
  const k = Math.floor(i);
  return SKI.height[k] + (SKI.height[k + 1] - SKI.height[k]) * (i - k);
};
const FLIGHT = (() => {
  const y0 = heightAt(SKI.lip_x + 0.001) - 1;
  return (SKI.JUMP + Math.sqrt(SKI.JUMP ** 2 + 2 * SKI.G * y0)) / SKI.G; // seconds in the air
})();
function skiRt(th) {
  const r = rt(th);
  if (!r.ski) r.ski = { t: 0, chairs: Array.from({ length: SKI.chairs }, () => ({ e: null, guest: null, hold: null, on: new Set() })), runs: new Set(), again: new Map(), told: new Map(), duck: 0, last: -99 };
  return r.ski;
}
const chairIndex = (s, n) => (s.t + Math.round((n * LEN) / SKI.chairs)) % LEN;
const until = (i, target) => (((target - i) % LEN) + LEN) % LEN;
const playersOf = (e) => ridersOf(e).filter((p) => p.typeId === "minecraft:player");

function findChairs(th, s) {
  if (s.chairs.every((c) => valid(c.e))) return true;
  const have = mobsOf(th, IDS.chair);
  s.chairs.forEach((c, n) => (c.e = have.find((e) => e.hasTag(`park_m_chair${n}`)) ?? null));
  return s.chairs.every((c) => c.e);
}
const chairSeat = (n, s, j) => {
  const [x, y, z, yaw] = SKI.track[chairIndex(s, n)];
  const a = (yaw * Math.PI) / 180;
  const l = SKI.places[j]; // (how far to the right)
  return { at: [x - Math.cos(a) * l, y - 0.02, z - Math.sin(a) * l], yaw };
};
function skiAway(th, def, s, m) {
  s.runs.delete(m);
  if (m.player) playerLogs[def.key] = m.log;
  kill(m.e);
}
const startFree = (s) => ![...s.runs].some((m) => m.phase === "count" || now() - m.t0 < SKI.APART);
function newRun(th, s, who) {
  const e = spawnMob(th, IDS.skis, "skis", [SKI.start[0], SKI.deck, SKI.start[1]], SKI.yaw, { "park:sit": !!who.player });
  const m = { ...who, e, phase: "count", t0: now(), x: SKI.start[0], z: SKI.start[1], y: SKI.deck, v: 0, vy: 0, a: 0, gate: 0, hits: 0, steer: new Steer({ dead: 4, full: 38 }), aim: 0,
    log: { id: th.id, who: who.player?.name ?? "", ok: null, gates: [], samples: [] } };
  s.runs.add(m);
  return m;
}
/** One tick of somebody skiing. -> true when they have stopped at the bottom */
function skiStep(th, s, m) {
  const T = now() - m.t0;
  const p = m.player;
  if (m.phase === "count") {
    const n = T / SKI.COUNT;
    if (p && T === 0) actionBar(p, SAYS.ski_ready);
    if (Number.isInteger(n) && n < 3) {
      if (p) title(p, SAYS.ski_count[n], "", 8);
      play(W(th, [m.x, m.y, m.z]), SOUNDS.tick);
    }
    if (n >= 3) {
      m.phase = "ski";
      if (p) title(p, SAYS.ski_go, "", 12);
      play(W(th, [m.x, m.y, m.z]), SOUNDS.go);
    }
    move(th, m.e, [m.x, m.y, m.z], SKI.yaw);
    return false;
  }
  const dt = 0.05;
  const gates = SKI.gates;
  if (m.phase === "ski") {
    m.v = Math.min(SKI.SPEED, m.v + 0.13);
    const next = gates[m.gate];
    let turn;
    if (p) turn = m.steer.read(p, yawOf(th, SKI.yaw));
    else {
      // a guest looks where the next gate is (and now and then somewhere else)
      if (m.aimed !== m.gate) {
        m.aimed = m.gate;
        m.aim = Math.random() < SKI.MISS ? (Math.random() < 0.5 ? -1 : 1) * (SKI.half + 0.75) : rand(-0.5, 0.5);
      }
      const goal = next ? next[1] + m.aim : 11;
      const far = Math.max(0.5, m.x - (next ? next[0] : SKI.lip_x));
      turn = clamp((Math.atan2(m.z - goal, far) * 180) / Math.PI / SKI.TURN, -1, 1);
    }
    m.a += (turn * SKI.TURN - m.a) * (p ? 0.6 : 0.3);
    const a = (m.a * Math.PI) / 180;
    let vz = -m.v * Math.sin(a);
    if (p && next) vz += clamp(next[1] - m.z, -1, 1) * SKI.HELP;
    m.x -= m.v * Math.max(0.72, Math.cos(a)) * dt;
    m.z = clamp(m.z + vz * dt, SKI.z[0], SKI.z[1]);
    m.y = heightAt(Math.max(m.x, SKI.lip_x + 0.001));
    m.pitch = (Math.atan2(heightAt(m.x + 0.3) - heightAt(Math.max(SKI.lip_x + 0.001, m.x - 0.3)), 0.6) * -180) / Math.PI;
    if (next && m.x <= next[0]) {
      const ok = Math.abs(m.z - next[1]) < SKI.half + 0.1;
      const at = W(th, [next[0], m.y + 1, next[1]]);
      if (ok) {
        play(at, SOUNDS.gate, 0.75 * 2 ** (SKI.notes[m.hits] / 12));
        particle(OW(), "minecraft:villager_happy", at);
        m.hits++;
      } else play(at, SOUNDS.bump);
      m.log.gates.push(ok ? 1 : 0);
      m.gate++;
      if (p) title(p, " ", ok ? `§e${"§e*".repeat(m.hits)}` : "§7oops!", 8);
    }
    if (p && T % 4 === 0) actionBar(p, `${steerBar(turn)}   §b${m.hits}§7 / ${gates.length}`);
    if (T % 3 === 0) particle(OW(), FX.dust, W(th, [m.x + 0.4, m.y + 0.1, m.z]));
    if (T % 10 === 0) play(W(th, [m.x, m.y, m.z]), SOUNDS.swish);
    if (m.x <= SKI.lip_x) {
      m.phase = "jump";
      m.vy = SKI.JUMP;
      m.v = (SKI.lip_x - SKI.land_x) / FLIGHT;
      m.pitch = 20;
      play(W(th, [m.x, m.y, m.z]), SOUNDS.wheee);
      play(W(th, [SKI.penguin_x, 1, 11]), SOUNDS.duck);
      if (p) title(p, " ", SAYS.duck, 16);
    }
  } else if (m.phase === "jump") {
    m.a *= 0.85;
    m.y += m.vy * dt - (SKI.G * dt * dt) / 2;
    m.vy -= SKI.G * dt;
    m.x -= m.v * dt;
    m.pitch = clamp(m.vy * 6, -30, 25);
    if (m.y <= 1) {
      m.y = 1;
      m.pitch = 0;
      m.phase = "stop";
      m.stop = 0;
      particle(OW(), FX.poof, W(th, [m.x, 1.3, m.z]));
      play(W(th, [m.x, 1, m.z]), SOUNDS.poof);
    }
  } else {
    m.stop++;
    m.x += (SKI.stop_x - m.x) * 0.16;
    if (m.stop >= 16) return true;
  }
  move(th, m.e, [m.x, m.y, m.z], SKI.yaw);
  prop(m.e, "park:pitch", clamp(m.pitch, -90, 90));
  prop(m.e, "park:lean", clamp(m.a * 0.55, -45, 45));
  return false;
}
function endSkiPlayer(th, def, s, m, ok) {
  const p = m.player;
  m.log.ok = ok;
  m.log.hits = m.hits;
  s.again.set(p.id, now() + WH.AGAIN);
  if (valid(p)) {
    if (ok) {
      putAt(th, m.e, p, SKI.land, 180);
      const [, big, small] = SAYS.ski_words.find(([n]) => m.hits >= n);
      title(p, big, `§f${m.hits} / ${SKI.gates.length}  §7${small}`, 60);
      ding(p, ...SOUNDS.win);
      if (m.hits === SKI.gates.length) particle(OW(), "park:confetti", W(th, [SKI.stop_x, 2.5, m.z]));
    } else {
      eject(m.e, p);
      if (m.y > WH.SAFE_FALL) floatDown(p);
    }
  }
  skiAway(th, def, s, m);
}
function stepLift(th, def, s) {
  s.t = (s.t + 1) % LEN;
  const mat = SKI.mat;
  s.chairs.forEach((c, n) => {
    const i = chairIndex(s, n);
    const [x, y, z, yaw] = SKI.track[i];
    move(th, c.e, [x, y, z], yaw);
    const riding = playersOf(c.e);
    // whoever slipped off up high floats down
    const ids = new Set(riding.map((p) => p.id));
    for (const id of c.on) {
      if (ids.has(id)) continue;
      const p = world.getAllPlayers().find((q) => q.id === id);
      if (p && y > WH.SAFE_FALL) floatDown(p);
      if (p) s.again.set(id, now() + WH.AGAIN);
    }
    c.on = ids;
    if (i === AT_MAT && !riding.length && !c.guest) {
      const here = playersAt(th, def).filter((p) => {
        const q = toLocal(th, p.location);
        return !ridingOn(p) && !p.isSneaking && now() >= (s.again.get(p.id) ?? 0) && q.y < 2.5 && q.y > 0.5 && q.x > mat[0] && q.x < mat[1] && q.z > mat[2] && q.z < mat[3];
      });
      for (const p of here.slice(0, SKI.places.length)) {
        if (!seat(c.e, p)) continue;
        c.on.add(p.id);
        actionBar(p, SAYS.chair);
        play(p.location, SOUNDS.pop);
      }
      if (c.hold?.use?.phase === "mat") {
        const g = c.hold;
        if (c.on.size) go(g.use, "queue", [SKI.queue[0]]); // (players first: the guest takes the next one)
        else {
          c.guest = g;
          g.use.phase = "chair";
          say0(g, SAYS.chair_g, 0.5);
          play(g.pos, SOUNDS.pop);
        }
      }
      c.hold = null;
    }
    if (i === AT_TOP) {
      for (const p of riding) {
        c.on.delete(p.id);
        putAt(th, c.e, p, [...SKI.off[SKI.off.length - 1]], SKI.yaw);
      }
      if (c.guest) {
        const g = c.guest;
        c.guest = null;
        if (g.use?.phase === "chair") go(g.use, "deck", SKI.off);
      }
    }
    if (i % 60 === 0 && i < AT_TOP) play(W(th, [x, y, z]), SOUNDS.chair);
  });
}
addBrain("ski_slalom", {
  start(th, def, g) {
    const n = [...rt(th).riders].filter((o) => o !== g && o.use?.phase === "queue").length;
    g.use = {};
    go(g.use, "queue", [...SKI.in, SKI.queue[n % SKI.queue.length]]);
  },
  step(th, def, g) {
    const s = skiRt(th);
    const u = g.use;
    logGuest(th, def, g, u);
    switch (u.phase) {
      case "queue": {
        if (!legs(th, g, u)) return false;
        setPose(g, "stand");
        face(g, yawOf(th, -90));
        if (!s.chairs[0].e || [...rt(th).riders].some((o) => o.use?.phase === "mat")) return false;
        const ticks = (Math.hypot(...[0, 2].map((k) => W(th, SKI.wait)[k ? "z" : "x"] - g.pos[k ? "z" : "x"])) / WH.WALK) * 20;
        const c = s.chairs.find((c, n) => {
          const left = until(chairIndex(s, n), AT_MAT);
          return !c.guest && !c.hold && !c.on.size && left > ticks + 3 && left < ticks + 14;
        });
        if (!c) return false;
        c.hold = g;
        go(u, "mat", [SKI.wait]);
        return false;
      }
      case "mat":
        if (legs(th, g, u)) {
          setPose(g, "look");
          face(g, yawOf(th, -90));
          if (!s.chairs.some((c) => c.hold === g || c.guest === g)) go(u, "queue", [SKI.queue[0]]);
        }
        return false;
      case "chair": {
        const n = s.chairs.findIndex((c) => c.guest === g);
        if (n < 0) return false;
        const { at, yaw } = chairSeat(n, s, 0);
        const to = W(th, at);
        setPose(g, "ride");
        // (hop up onto it, then sit still)
        if (!u.up) {
          u.up = glide(g, to, 6);
          face(g, yawOf(th, yaw));
        } else place(g, to, yawOf(th, yaw));
        return false;
      }
      case "deck":
        if (!legs(th, g, u)) {
          u.up = false;
          return false;
        }
        setPose(g, "happy");
        face(g, yawOf(th, SKI.yaw));
        if (!startFree(s)) return false;
        try {
          u.m = newRun(th, s, { g });
        } catch {
          return false;
        }
        u.phase = "ski";
        return false;
      case "ski": {
        const m = u.m;
        const done = skiStep(th, s, m);
        setPose(g, m.phase === "jump" || m.phase === "stop" ? "happy" : "stand");
        place(g, W(th, [m.x, m.y + 0.08, m.z]), yawOf(th, SKI.yaw) + m.a * 0.7);
        if (m.gate === 4 && !u.told) {
          u.told = true;
          say0(g, SAYS.ski_g, 0.6);
        }
        if (!done) return false;
        (rt(th).scores ??= []).push(m.hits);
        say(g, `${m.hits} / ${SKI.gates.length}!`);
        skiAway(th, def, s, m);
        u.m = undefined;
        go(u, "out", SKI.out);
        return false;
      }
      case "out":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    const s = skiRt(th);
    for (const c of s.chairs) {
      if (c.guest === g) c.guest = null;
      if (c.hold === g) c.hold = null;
    }
    if (g.use?.m) skiAway(th, def, s, g.use.m);
    if (g.use) g.use.m = undefined;
  },
  tick(th, def) {
    const s = skiRt(th);
    if (findChairs(th, s)) stepLift(th, def, s);
    for (const m of [...s.runs]) {
      if (!m.player) continue;
      if (!valid(m.e) || !valid(m.player) || (now() - m.t0 > 3 && ridingOn(m.player)?.id !== m.e.id)) {
        endSkiPlayer(th, def, s, m, false);
        continue;
      }
      const done = skiStep(th, s, m);
      try {
        const l = m.player.location;
        if (m.log.samples.length < 900) m.log.samples.push([now() - m.t0, r3(l.x), r3(l.y), r3(l.z), r3(m.x), r3(m.y), r3(m.z), m.hits]);
      } catch {}
      if (done) endSkiPlayer(th, def, s, m, true);
    }
    // the penguins duck while somebody flies over them
    const duck = [...s.runs].some((m) => m.x < SKI.lip_x + 1.2 && m.x > SKI.penguin_x - 1) ? 1 : 0;
    if (duck !== s.duck) {
      s.duck = duck;
      for (const e of mobsOf(th, IDS.penguins)) prop(e, "park:duck", duck);
    }
    const [x0, x1, z0, z1] = SKI.start_box;
    for (const p of playersAt(th, def)) {
      if (ridingOn(p)) continue;
      let q;
      try {
        q = toLocal(th, p.location);
      } catch {
        continue;
      }
      watchFall(p, q);
      if (p.isSneaking || now() < (s.again.get(p.id) ?? 0) || q.y < SKI.deck - 0.3 || q.y > SKI.deck + 1.5 || q.x < x0 || q.x > x1 || q.z < z0 || q.z > z1 || !startFree(s)) continue;
      try {
        const m = newRun(th, s, { player: p });
        if (!seat(m.e, p)) skiAway(th, def, s, m);
      } catch (e) {
        console.warn(`[park] ${def.key}: no skis: ${e}`);
      }
    }
  },
  setup(th) {
    const s = skiRt(th);
    const have = mobsOf(th, IDS.chair);
    for (let n = 0; n < SKI.chairs; n++) {
      const mine = have.filter((e) => e.hasTag(`park_m_chair${n}`));
      for (const extra of mine.slice(1)) kill(extra);
      if (!mine[0]) {
        const [x, y, z, yaw] = SKI.track[chairIndex(s, n)];
        spawnMob(th, IDS.chair, `chair${n}`, [x, y, z], yaw);
      }
    }
    if (!mobsOf(th, IDS.penguins).length) spawnMob(th, IDS.penguins, "penguins", [SKI.penguin_x, 1, 11], -90);
    const used = new Set([...s.runs].map((m) => m.e.id));
    for (const e of mobsOf(th, IDS.skis)) if (!used.has(e.id)) kill(e);
  },
  cleanup(th, def) {
    const s = skiRt(th);
    for (const m of [...s.runs]) if (m.player) endSkiPlayer(th, def, s, m, false);
    for (const c of s.chairs) {
      if (!valid(c.e)) continue;
      const high = toLocal(th, c.e.location).y > WH.SAFE_FALL;
      for (const p of playersOf(c.e)) {
        eject(c.e, p);
        if (high) floatDown(p);
      }
    }
  },
});
// tapping a chair: only an empty one that is just about to go up (or has just left the mat)
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const e = ev.target;
  if (e.typeId !== IDS.chair) return;
  const tag = e.getTags().find((t) => t.startsWith("park_t"));
  const th = tag && thingById(Number(tag.slice(6)));
  const s = th && rt(th).ski;
  if (!s) return;
  const n = s.chairs.findIndex((c) => c.e?.id === e.id);
  const i = chairIndex(s, n);
  if (n < 0 || s.chairs[n].guest || i < AT_MAT - 25 || i > AT_MAT + 25) ev.cancel = true;
});

// ================================================================================== Avalanche Express
COASTERS.avalanche = TRAIN;
const coaster = brainOf({ brain: "coaster" });
const A = AVALANCHE;
/** Where somebody in seat i of the train sits on tick k (as in coasters.js). */
function trainSeat(th, k, i) {
  const n = Math.floor(i / TRAIN.per_car);
  const [l, f] = TRAIN.places[i % TRAIN.per_car];
  const fr = TRAIN.frames[Math.min(k, TRAIN.ticks - 1)][n];
  const e = W(th, fr);
  const yaw = yawOf(th, fr[3]);
  const a = (yaw * Math.PI) / 180;
  const fx = -Math.sin(a), fz = Math.cos(a);
  return { pos: { x: e.x + fz * l + fx * f, y: e.y + CO.BENCH, z: e.z - fx * l + fz * f }, yaw };
}
function avRt(th) {
  const r = rt(th);
  if (!r.av) r.av = { e: null, size: 0, coats: [], ask: null, way: "", act: -1, choices: [] };
  return r.av;
}
const trainPlayers = (v) => v.cars.flatMap((e, n) => (valid(e) ? playersOf(e).map((p) => [p, n]) : []));
function yetiDoes(th, s, act) {
  if (s.act === act) return;
  for (const e of mobsOf(th, IDS.yeti)) {
    prop(e, "park:act", act);
    s.act = act;
  }
}
const cry = (v, list, chance = 0.6) => {
  for (const g of v.seats) if (g?.use?.phase === "seated") say0(g, list, chance);
};
function dropCoats(th, s, poof) {
  for (const c of s.coats) {
    if (poof) snowOn(c.g); // (the coat falls off, a heap stays on the head)
    if (poof && valid(c.e)) {
      try {
        const l = c.e.location;
        particle(OW(), FX.dust, { x: l.x, y: l.y + 0.8, z: l.z });
      } catch {}
    }
    kill(c.e);
  }
  s.coats = [];
}
function endAvalanche(th, s) {
  kill(s.e);
  s.e = null;
  s.ask = null;
}
/** The question at the fork: the one who sits furthest in front decides; without a player the train does as it likes. */
function askWay(th, s, v, k) {
  const [first] = trainPlayers(v).sort((a, b) => a[1] - b[1]);
  if (!first) return;
  const p = first[0];
  if (!s.ask || s.ask.p.id !== p.id) s.ask = { p, c: new Choice(p, yawOf(th, TRAIN.frames[A.ask[0]][0][3])) };
  if (!valid(p)) return;
  s.ask.way = s.ask.c.read();
  if ((k - A.ask[0]) % 4 === 0) actionBar(p, steerBar(s.ask.c.value, "§bIce Cave", "§6Big Jump"));
}
function chooseWay(th, s, v) {
  s.way = s.ask?.way || (Math.random() < 0.5 ? "left" : "right");
  s.choices.push([s.way, s.ask?.way ? "player" : "chance"]);
  for (const [p] of trainPlayers(v)) title(p, SAYS.way[s.way], "", 22);
  cry(v, SAYS.av_g[s.way], 0.7);
  s.ask = null;
}
/** Everything that happens on tick k of the ride. */
function story(th, v, s, k) {
  const all = trainPlayers(v).map(([p]) => p);
  const lead = v.cars[0]?.isValid ? v.cars[0].location : undefined;
  if (!lead) return;
  const nose = W(th, [A.yeti[0], A.yeti[1] + 4, A.yeti[2] - 1.5]);
  const t = k - A.stop;
  // beside the yeti: shhh...
  if (t === 4) {
    for (const p of all) title(p, " ", SAYS.shh[0], 36);
    cry(v, SAYS.av_g.shh, 0.5);
  }
  if (t === 8) play(nose, SOUNDS.snore);
  if (t === 46) {
    yetiDoes(th, s, 1);
    play(nose, SOUNDS.sniff);
    for (const p of all) title(p, " ", SAYS.shh[1], 34);
  }
  if (t === 84) {
    play(nose, SOUNDS.sniff, 1.35);
    for (const p of all) title(p, " ", SAYS.shh[2], 26);
  }
  if (t === 112) {
    yetiDoes(th, s, 2);
    play(nose, SOUNDS.achoo);
    play(nose, SOUNDS.boom);
    play(nose, SOUNDS.roar);
    particle(OW(), FX.boom, nose);
    for (const p of all) {
      title(p, SAYS.shh[3], "", 24);
      shake(p, 0.5, 1.2);
    }
    cry(v, SAYS.av_g.achoo, 0.7);
  }
  if (t === A.wait + 2) {
    for (const p of all) title(p, SAYS.run, "", 30);
    play(lead, SOUNDS.horn);
    cry(v, SAYS.av_g.run, 0.8);
  }
  if (t === A.wait + 8) yetiDoes(th, s, 3);
  // the avalanche
  const row = A.ava[k];
  if (row) {
    if (!valid(s.e)) {
      try {
        s.e = spawnMob(th, IDS.avalanche, "avalanche", row.slice(0, 3), row[3], { "park:size": row[4] });
      } catch {}
    }
    if (valid(s.e)) {
      move(th, s.e, row.slice(0, 3), row[3]);
      if (s.size !== row[4]) prop(s.e, "park:size", (s.size = row[4]));
      const c = s.e.location;
      if (k % 2 === 0) particle(OW(), FX.dust, { x: c.x + rand(-1.2, 1.2), y: c.y + 0.4, z: c.z + rand(-1.2, 1.2) });
      if (k % 9 === 0) play(c, SOUNDS.rumble);
      if (k % 20 === 0) for (const p of all) shake(p, 0.08, 1);
    }
  } else if (s.e) endAvalanche(th, s);
  // which way?
  if (k === A.ask[0]) {
    for (const p of all) title(p, SAYS.ask, SAYS.ask2, 34);
    play(lead, SOUNDS.go);
    cry(v, SAYS.av_g.ask, 0.6);
  }
  if (k >= A.ask[0] && k < A.ask[1]) askWay(th, s, v, k);
  const M = A.marks;
  if (k >= M.cave && k <= M.cave_out && k % 3 === 0) {
    particle(OW(), FX.glint, { x: lead.x, y: lead.y + 1.4, z: lead.z });
    if (k < M.burst && k % 6 === 0) play(lead, SOUNDS.twinkle);
  }
  if (k === M.cave) for (const p of all) title(p, " ", SAYS.hush, 18);
  if (k === M.burst) {
    const c = valid(s.e) ? s.e.location : lead;
    particle(OW(), FX.poof, { x: c.x, y: c.y + 1, z: c.z });
    play(lead, SOUNDS.crack);
    play(lead, SOUNDS.roar);
    for (const p of all) {
      title(p, " ", SAYS.crash, 24);
      shake(p, 0.3, 1);
    }
  }
  if (k === M.fly) {
    for (const p of all) title(p, SAYS.fly, "", 16);
    play(lead, SOUNDS.wheee);
  }
  if (k === M.land) {
    particle(OW(), FX.poof, { x: lead.x, y: lead.y + 0.3, z: lead.z });
    play(lead, SOUNDS.poof);
  }
  // POOF: snow on everybody
  if (A.poof.includes(k)) {
    const taken = v.seats.map((g, i) => (g?.use?.phase === "seated" ? i : -1)).filter((i) => i >= 0);
    v.cars.forEach((e, n) => playersOf(e).forEach((_, j) => taken.push(n * TRAIN.per_car + j)));
    for (const e of v.cars) particle(OW(), FX.boom, e.location);
    play(lead, SOUNDS.boom);
    play(lead, SOUNDS.poof);
    for (const i of new Set(taken)) {
      const at = trainSeat(th, k, i);
      try {
        const c = spawnMob(th, IDS.coat, `coat${i}`, TRAIN.frames[k][0].slice(0, 3));
        c.teleport(at.pos, { rotation: { x: 0, y: at.yaw } });
        s.coats.push({ e: c, i, g: v.seats[i] });
      } catch {}
    }
    for (const p of all) {
      whiteOut(p, 0.5, 1.2);
      title(p, SAYS.poof, SAYS.poof2, 40);
    }
    cry(v, SAYS.av_g.poof, 0.7);
  }
  for (const c of s.coats) {
    const at = trainSeat(th, k, c.i);
    try {
      c.e.teleport(at.pos, { rotation: { x: 0, y: at.yaw } });
    } catch {}
  }
}
const busyThings = new WeakMap(); // the coaster's state -> the thing it belongs to
tripHooks.avalanche = (v) => {
  const th = busyThings.get(v);
  if (th) story(th, v, avRt(th), v.k);
};
addBrain("avalanche", {
  ...coaster,
  tick(th, def, T) {
    const s = avRt(th);
    const v = rt(th).co;
    if (v) busyThings.set(v, th);
    if (v?.running) {
      if (v.k === A.fork) {
        chooseWay(th, s, v);
        if (s.way === "right") v.k = A.b0 - 1;
      } else if (v.k === A.end_a) v.k = TRAIN.ticks - 2; // (way a ends at the station too)
    }
    coaster.tick(th, def, T);
    if (!v?.running) {
      if (s.e) endAvalanche(th, s);
      if (s.coats.length) dropCoats(th, s, true);
      yetiDoes(th, s, 0);
      if (T % 100 === (th.id * 7) % 100) play(W(th, A.yeti), SOUNDS.snore);
    }
  },
  setup(th, def) {
    coaster.setup(th, def);
    const s = avRt(th);
    const yetis = mobsOf(th, IDS.yeti);
    for (const extra of yetis.slice(1)) kill(extra);
    if (!yetis.length) {
      spawnMob(th, IDS.yeti, "yeti", A.yeti, 180);
      s.act = 0;
    }
    if (!rt(th).co?.running) for (const type of [IDS.avalanche, IDS.coat]) for (const e of mobsOf(th, type)) kill(e);
  },
  cleanup(th, def) {
    const v = rt(th).co;
    if (v?.running) for (const [p] of trainPlayers(v)) if (toLocal(th, p.location).y > WH.SAFE_FALL) floatDown(p);
    coaster.cleanup(th, def);
  },
});

// ---------------------------------------------------------------- for tests
// hills <id>: a ride's state now
addDebugCommand("hills", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && defOf(th);
  if (!def) return reply(null);
  const r = rt(th);
  if (r.tube) return reply({ rides: [...r.tube.rides.values()].map((m) => [m.player.name, m.phase, m.lane, m.i]), hold: r.tube.hold.map((h) => !!h), tubes: mobsOf(th, IDS.tube).length, done: r.done ?? 0 });
  if (r.ski)
    return reply({ t: r.ski.t, mat: AT_MAT, top: AT_TOP, len: LEN, chairs: r.ski.chairs.map((c, n) => [chairIndex(r.ski, n), valid(c.e) ? 1 : 0, c.guest ? 1 : 0, c.on.size]),
      runs: [...r.ski.runs].map((m) => [m.player?.name ?? "", m.phase, r3(m.x), r3(m.y), r3(m.z), m.hits]), scores: r.scores ?? [], duck: r.ski.duck, skis: mobsOf(th, IDS.skis).length, done: r.done ?? 0 });
  if (r.av)
    return reply({ k: r.co?.k, running: !!r.co?.running, act: r.av.act, choices: r.av.choices, coats: r.av.coats.length, ava: valid(r.av.e) ? [r3(r.av.e.location.x), r3(r.av.e.location.y), r3(r.av.e.location.z)] : null,
      gap: valid(r.av.e) && valid(r.co?.cars[TRAIN.cars - 1]) ? r3(Math.hypot(...["x", "y", "z"].map((a) => r.av.e.location[a] - r.co.cars[TRAIN.cars - 1].location[a]))) : null, done: r.done ?? 0 });
  return reply({});
});
// hillslog <key> <from> <n>: the last go of a player; hillsguest <key> <from> <n>: of a guest  (n = 0 pins the newest one)
const pinned = {};
for (const [name, from] of [["hillslog", playerLogs], ["hillsguest", guestLogs]]) {
  addDebugCommand(name, (player, words) => {
    const id = `${name}:${words[0]}`;
    if (!Number(words[2])) pinned[id] = from[words[0]];
    const L = pinned[id];
    const a = Number(words[1]) || 0;
    reply(L ? { ...L, n: L.samples.length, samples: L.samples.slice(a, a + (Number(words[2]) || 0)) } : null);
  });
}
