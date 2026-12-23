// Coasters (tools/park/things/coasters.py): the Spiral Slide, the Loop Coaster and the Tall Water Coaster.
//
//   Spiral Slide  played by the "slide" brain of brains/slides.js: its numbers (path, legs, start box) are added to
//                 that brain's table here (SLIDES.spiral_slide).
//   "coaster"     Loop Coaster, Tall Water Coaster. The cars (park:coaster_raft, park:coaster_car: rideable mobs)
//                 wait at the station. Once somebody sits in one (a guest, or a player who tapped it) the train
//                 waits CO.WAIT ticks for more, then goes: every tick each car is moved to its place on the ride
//                 (coasters_table.js: frames[tick][car] = [x, y, z, yaw, pitch, roll] in the thing's own squares,
//                 worked out in Python with a little physics) and tipped with the track (properties park:pitch,
//                 park:roll turn the model's bones). Guests ride along (placed in their seats every tick, pose
//                 "ride"); players ride in the car's seats. Back at the station players are put on the platform
//                 and guests walk off. Sneak to get off on the way: from up high you float down (Slow Falling),
//                 and any player falling inside a coaster's squares floats down too: nobody is hurt by a fall.
//
// The track itself is a mob too (park:loop_track, park:tall_track: a model only), listed in the things' `mobs`.
import { system, world } from "@minecraft/server";
import { OW, pick, particle, sound, actionBar, ding, turn } from "../util.js";
import { PARTICLES } from "../park_table.js";
import { defOf, thingById } from "../state.js";
import { pt, yawOf, rectOf } from "../build.js";
import { setPose, say, glide, place, face } from "../people.js";
import { addBrain, rt, spawnMob, mobsOf, backToEntrance } from "../rides.js";
import { addDebugCommand, reply } from "../commands.js";
import { SLIDES } from "../slides_table.js";
import { CO, IDS, SOUNDS, SAYS, SPIRAL, COASTERS } from "../coasters_table.js";

// the Spiral Slide is a slide like the others
SLIDES.spiral_slide = SPIRAL;

const now = () => system.currentTick;
const valid = (e) => {
  try {
    return !!e?.isValid;
  } catch {
    return false;
  }
};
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
const eject = (car, p) => {
  try {
    if (valid(car) && valid(p)) car.getComponent("minecraft:rideable").ejectRider(p);
  } catch {}
};
const kill = (e) => {
  try {
    if (valid(e)) e.remove();
  } catch {}
};
const play = (where, [id, pitch, volume]) => sound(OW(), id, where, { pitch, volume });
function floatDown(p, ticks = 160) {
  try {
    if (!p.getEffect("slow_falling")) p.addEffect("slow_falling", ticks, { amplifier: 0, showParticles: false });
  } catch {}
}
function playersAt(th, def, grow = 2) {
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

// ---------------------------------------------------------------- a coaster's state while the game runs
function coRt(th, def = defOf(th)) {
  const r = rt(th);
  if (!r.co) {
    const C = COASTERS[def.key];
    r.co = {
      k: 0, running: false, count: -1, trip: 0, cars: [], seats: new Array(C.cars * C.per_car).fill(undefined),
      aboard: new Set(), again: new Map(), last: [], log: null, done: 0,
    };
  }
  return r.co;
}
const carName = (n) => `car${n}`;
function findCars(th, C, v) {
  if (v.cars.length === C.cars && v.cars.every(valid)) return true;
  const have = mobsOf(th, C.car);
  v.cars = [];
  for (let n = 0; n < C.cars; n++) v.cars[n] = have.find((e) => e.hasTag(`park_m_${carName(n)}`));
  v.last = [];
  return v.cars.every(valid);
}
/** Put every car at its place on tick k of the ride. */
function placeCars(th, C, v, k) {
  const row = C.frames[Math.min(k, C.ticks - 1)];
  for (let n = 0; n < C.cars; n++) {
    const e = v.cars[n];
    if (!valid(e)) continue;
    const [x, y, z, yaw, pitch, roll] = row[n];
    try {
      e.teleport(pt(th, x, y, z), { rotation: { x: 0, y: yawOf(th, yaw) } });
      const last = v.last[n] ?? [];
      if (last[0] !== pitch) e.setProperty("park:pitch", pitch);
      if (last[1] !== roll) e.setProperty("park:roll", roll);
      v.last[n] = [pitch, roll];
    } catch {}
  }
}
/** Where a guest in seat `i` sits on tick k (a world point) and which way it looks. */
function seatAt(th, C, k, i) {
  const n = Math.floor(i / C.per_car);
  const [l, f] = C.places[i % C.per_car];
  const fr = C.frames[Math.min(k, C.ticks - 1)][n];
  const e = pt(th, fr[0], fr[1], fr[2]);
  const yaw = yawOf(th, fr[3]);
  const a = (yaw * Math.PI) / 180;
  const fx = -Math.sin(a), fz = Math.cos(a);
  return { pos: { x: e.x + fz * l + fx * f, y: e.y + CO.BENCH, z: e.z - fx * l + fz * f }, yaw };
}
/** Seats players sit in: a car's riders take its first seats. */
function playerSeats(C, v) {
  const taken = new Set();
  for (let n = 0; n < C.cars; n++) {
    const k = ridersOf(v.cars[n]).filter((p) => p.typeId === "minecraft:player").length;
    for (let j = 0; j < k; j++) taken.add(n * C.per_car + j);
  }
  return taken;
}
function freeSeat(C, v) {
  const players = playerSeats(C, v);
  for (let i = 0; i < v.seats.length; i++) if (!v.seats[i] && !players.has(i)) return i;
  return -1;
}
function playersOn(C, v) {
  const out = [];
  for (const e of v.cars) for (const p of ridersOf(e)) if (p.typeId === "minecraft:player") out.push([p, e]);
  return out;
}

function startTrip(th, def, C, v) {
  v.running = true;
  v.k = 0;
  v.trip++;
  v.count = -1;
  v.aboard = new Set(playersOn(C, v).map(([p]) => p.id));
  v.log = { key: def.key, id: th.id, trip: v.trip, samples: [], players: {} };
  try {
    play(v.cars[0].location, SOUNDS.go);
  } catch {}
  for (const [p] of playersOn(C, v)) actionBar(p, SAYS.go);
}

function endTrip(th, def, C, v) {
  v.running = false;
  v.count = -1;
  v.k = 0;
  v.done++;
  placeCars(th, C, v, 0);
  const spot = W(th, C.platform);
  for (const [p, e] of playersOn(C, v)) {
    eject(e, p);
    v.again.set(p.id, now() + CO.AGAIN);
    system.run(() => {
      try {
        if (valid(p) && !ridingOn(p)) p.teleport(spot, { rotation: { x: 0, y: yawOf(th, 180) } });
      } catch {}
    });
    actionBar(p, pick(SAYS.landed));
    ding(p, SOUNDS.land[0], SOUNDS.land[1], SOUNDS.land[2]);
  }
  v.aboard.clear();
  if (v.log) lastTrips[def.key] = v.log;
}

const lastTrips = {}; // (for tests) the last whole ride of each kind of coaster

function splashAt(where) {
  const dim = OW();
  for (let i = 0; i < CO.SPLASH_N; i++) {
    const a = (i / CO.SPLASH_N) * Math.PI * 2;
    const r = 0.4 + (i % 3) * 0.35;
    particle(dim, PARTICLES.splash, { x: where.x + Math.cos(a) * r, y: where.y + 0.4 + (i % 2) * 0.3, z: where.z + Math.sin(a) * r });
  }
  play(where, SOUNDS.splash);
}

/** A coaster's own extras, called every tick of its ride: tripHooks[key] = (state, players sitting in it) => {} */
export const tripHooks = {};

function stepTrip(th, def, C, v) {
  v.k++;
  placeCars(th, C, v, v.k);
  try {
    tripHooks[def.key]?.(v, playersOn(C, v).map(([p]) => p));
  } catch (e) {
    console.warn(`[park] ${def.key}: ${e}`);
  }
  const lead = v.cars[0];
  let here;
  try {
    here = lead.location;
  } catch {}
  // (for tests) where the front car and its players are, every tick
  if (v.log && here && v.log.samples.length < 2000) {
    const fr = C.frames[Math.min(v.k, C.ticks - 1)][0];
    v.log.samples.push([v.k, r3(here.x), r3(here.y), r3(here.z), fr[4], fr[5]]);
    for (const [p] of playersOn(C, v)) {
      const l = p.location;
      (v.log.players[p.name] ??= []).push([v.k, r3(l.x), r3(l.y), r3(l.z)]);
    }
  }
  if (here && v.k >= C.lift[0] && v.k <= C.lift[1] && v.k % CO.CLACK === 0) play(here, SOUNDS.clack);
  if (here && v.k === C.drop) play(here, SOUNDS.wheee);
  for (const [k, n] of C.splash) {
    if (k !== v.k) continue;
    const fr = C.frames[k][n];
    splashAt(pt(th, fr[0], fr[1], fr[2]));
  }
  // players who got off on the way: from up high they float down
  const on = new Set();
  for (const [p] of playersOn(C, v)) {
    on.add(p.id);
    v.aboard.add(p.id);
  }
  for (const id of [...v.aboard]) {
    if (on.has(id)) continue;
    v.aboard.delete(id);
    const p = world.getAllPlayers().find((q) => q.id === id);
    if (!p) continue;
    v.again.set(p.id, now() + CO.AGAIN);
    try {
      if (toLocal(th, p.location).y > CO.SAFE_FALL) floatDown(p);
    } catch {}
  }
  if (v.k >= C.ticks - 1) endTrip(th, def, C, v);
}

/** Anybody falling from up high inside a coaster's squares floats down. */
function watchFalls(th, def, C) {
  const [x0, x1, z0, z1] = C.box;
  for (const p of playersAt(th, def)) {
    if (ridingOn(p)) continue;
    try {
      const q = toLocal(th, p.location);
      if (!p.isOnGround && p.getVelocity().y < -0.25 && q.y > CO.SAFE_FALL && q.x >= x0 && q.x <= x1 && q.z >= z0 && q.z <= z1) floatDown(p);
    } catch {}
  }
}

// ---------------------------------------------------------------- guests: queue -> board -> seated -> off -> home
function home(th, def, g) {
  if (!backToEntrance(th, def, g)) return false;
  rt(th).done = (rt(th).done ?? 0) + 1;
  if (g.use?.log) guestLogs[def.key] = g.use.log;
  return true;
}
const guestLogs = {};
function logGuest(th, def, g, u) {
  if (!u.log) u.log = { key: def.key, id: th.id, phases: [], samples: [], paid: 0 };
  if (u.log.phases[u.log.phases.length - 1] !== u.phase) u.log.phases.push(u.phase);
  if (u.log.samples.length < 1500) u.log.samples.push([now(), r3(g.pos.x), r3(g.pos.y), r3(g.pos.z), g.pose]);
}
function freeGuestSeat(v, g) {
  for (let i = 0; i < v.seats.length; i++) if (v.seats[i] === g) v.seats[i] = undefined;
}
function backToQueue(th, C, v, g) {
  const u = g.use;
  freeGuestSeat(v, g);
  u.seat = -1;
  u.phase = "queue";
  u.legs = [[...C.queue[u.spot % C.queue.length], "walk"]];
  u.leg = 0;
}
function legs(th, g, u) {
  const L = u.legs;
  if (u.leg >= L.length) return true;
  const [x, y, z, pose] = L[u.leg];
  setPose(g, pose);
  if (glide(g, W(th, [x, y, z]), CO.WALK)) u.leg++;
  return u.leg >= L.length;
}

const coaster = {
  start(th, def, g) {
    const C = COASTERS[def.key];
    const spot = rt(th).riders.size;
    g.use = { phase: "queue", spot, seat: -1, legs: [[...C.queue[spot % C.queue.length], "walk"]], leg: 0 };
  },
  step(th, def, g) {
    const C = COASTERS[def.key];
    const v = coRt(th, def);
    const u = g.use;
    logGuest(th, def, g, u);
    switch (u.phase) {
      case "queue": {
        if (!legs(th, g, u)) return false;
        setPose(g, "stand");
        face(g, yawOf(th, 0));
        if (v.running || (v.count >= 0 && v.count < CO.CLOSE) || !findCars(th, C, v)) return false;
        const i = freeSeat(C, v);
        if (i < 0) return false;
        v.seats[i] = g;
        u.seat = i;
        u.phase = "board";
        return false;
      }
      case "board": {
        if (v.running) {
          backToQueue(th, C, v, g); // (too late: it went without us)
          return false;
        }
        const s = seatAt(th, C, 0, u.seat);
        setPose(g, "walk");
        if (glide(g, s.pos, CO.WALK)) {
          u.phase = "seated";
          u.trip = v.trip + 1;
          setPose(g, "ride");
          face(g, s.yaw);
          say0(g, SAYS.wait, 0.4);
        }
        return false;
      }
      case "seated": {
        if (!v.running && v.trip >= u.trip) {
          freeGuestSeat(v, g);
          u.phase = "off";
          u.legs = [[...C.exit, "walk"]];
          u.leg = 0;
          return false;
        }
        const s = seatAt(th, C, v.running ? v.k : 0, u.seat);
        setPose(g, "ride");
        place(g, s.pos, s.yaw);
        if (v.running && v.k === C.drop) say0(g, SAYS.cheer, 0.8);
        if (v.running && C.ring && v.k === C.ring[0] + 20) say0(g, SAYS.ring, 0.6);
        if (v.running && C.splash.some(([k, n]) => k === v.k && n === Math.floor(u.seat / C.per_car))) say0(g, SAYS.splash, 0.6);
        return false;
      }
      case "off":
        if (!legs(th, g, u)) return false;
        u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    freeGuestSeat(coRt(th, def), g);
  },
  tick(th, def) {
    const C = COASTERS[def.key];
    const v = coRt(th, def);
    watchFalls(th, def, C);
    if (!findCars(th, C, v)) return;
    if (v.running) {
      stepTrip(th, def, C, v);
      return;
    }
    // at the station: players took seats a guest had? the guest finds another one (or waits again)
    const players = playerSeats(C, v);
    for (let i = 0; i < v.seats.length; i++) {
      const g = v.seats[i];
      if (!g || !players.has(i) || !g.use) continue;
      v.seats[i] = undefined;
      const j = freeSeat(C, v);
      if (j >= 0) {
        v.seats[j] = g;
        g.use.seat = j;
      } else backToQueue(th, C, v, g);
    }
    const seated = v.seats.filter((g) => g?.use?.phase === "seated").length + players.size;
    if (seated === 0) {
      v.count = -1;
      if (now() % 20 === 0) placeCars(th, C, v, 0);
      return;
    }
    placeCars(th, C, v, 0);
    if (v.count < 0) {
      v.count = CO.WAIT;
      for (const [p] of playersOn(C, v)) actionBar(p, SAYS.on);
    }
    if (--v.count <= 0) startTrip(th, def, C, v);
  },
  setup(th, def) {
    const C = COASTERS[def.key];
    const v = coRt(th, def);
    const have = mobsOf(th, C.car);
    for (let n = 0; n < C.cars; n++) {
      const mine = have.filter((e) => e.hasTag(`park_m_${carName(n)}`));
      for (const extra of mine.slice(1)) kill(extra); // (never two of the same car)
      if (!mine[0]) {
        const fr = C.frames[0][n];
        spawnMob(th, C.car, carName(n), [fr[0], fr[1], fr[2]], fr[3], { "park:colour": n % C.colours });
      }
    }
    v.cars = [];
  },
  cleanup(th, def) {
    const C = COASTERS[def.key];
    const v = coRt(th, def);
    findCars(th, C, v);
    for (const [p, e] of playersOn(C, v)) eject(e, p);
  },
};
addBrain("coaster", coaster);

// a car that is out on the track can't be got into
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const e = ev.target;
  if (!Object.values(COASTERS).some((C) => C.car === e.typeId)) return;
  const tag = e.getTags().find((t) => t.startsWith("park_t"));
  const th = tag && thingById(Number(tag.slice(6)));
  if (!th) return;
  const v = rt(th).co;
  const p = ev.player;
  if ((v && v.running) || now() < (v?.again.get(p.id) ?? 0)) {
    ev.cancel = true;
    if (v?.running) system.run(() => actionBar(p, SAYS.busy));
  }
});

// ---------------------------------------------------------------- for tests
// coaster <id>: its state now
addDebugCommand("coaster", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && defOf(th);
  if (!def || !COASTERS[def.key]) return reply(null);
  const C = COASTERS[def.key];
  const v = coRt(th, def);
  findCars(th, C, v);
  reply({
    running: v.running, k: v.k, trip: v.trip, count: v.count, done: v.done, ticks: C.ticks,
    cars: v.cars.map((e) => (valid(e) ? [r3(e.location.x), r3(e.location.y), r3(e.location.z), Math.round(e.getRotation().y), e.getProperty("park:pitch"), e.getProperty("park:roll"), ridersOf(e).length, e.id] : null)),
    seats: v.seats.map((g) => (g ? g.use?.phase ?? "?" : 0)),
  });
});
// coasterlog <key> <from> <n> [player name]: the last whole ride: [tick, x, y, z, pitch, roll] of the front car
// (or [tick, x, y, z] of a player who rode); <n> 0 pins the latest ride so that pieces read later match
const pinnedTrip = {};
addDebugCommand("coasterlog", (player, words) => {
  if (!Number(words[2])) pinnedTrip[words[0]] = lastTrips[words[0]];
  const L = pinnedTrip[words[0]];
  if (!L) return reply(null);
  const rows = words[3] ? L.players[words[3]] ?? [] : L.samples;
  const from = Number(words[1]) || 0;
  reply({ key: L.key, id: L.id, trip: L.trip, n: rows.length, players: Object.keys(L.players), rows: rows.slice(from, from + (Number(words[2]) || 0)) });
});
// coasterguest <key> <from> <n>: a guest's last whole go (phases, then its places tick by tick)
const pinnedGuest = {};
addDebugCommand("coasterguest", (player, words) => {
  if (!Number(words[2])) pinnedGuest[words[0]] = guestLogs[words[0]];
  const L = pinnedGuest[words[0]];
  const from = Number(words[1]) || 0;
  reply(L ? { key: L.key, id: L.id, phases: L.phases, n: L.samples.length, samples: L.samples.slice(from, from + (Number(words[2]) || 0)) } : null);
});
