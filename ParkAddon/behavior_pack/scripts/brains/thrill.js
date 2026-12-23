// The big moving rides (tools/park/things/thrill.py): what happens on them.
//
//   "thrill"   Swinging Pirate Ship, Splash Drop Tower, Spinning Octopus. One big model (a mob of ours: "body") moves
//              the way a table says, a row for every tick (thrill_table.js: RIDES[key].rows, worked out in Python),
//              and seatAt() knows where each place is on every tick. Guests are put in their places every tick (pose
//              "ride"). A player taps a seat (park:thrill_seat: nothing to see, one on every place) and rides it; a seat
//              somebody sits in is moved along. Once somebody sits, the ride waits TH.WAIT ticks (longer while guests
//              are still walking to their seats), then goes; at the end players are put in front of it.
//   "bumper"   Bumper Boats. Seven boats (park:bumper_boat) float about and bump each other and the walls, worked out
//              here. A guest calls a free boat to the dock, rides about for a while and is brought back to the dock. A
//              player taps a boat; it goes where the player looks.
//   "volcano"  Volcano Slide: the "slide" brain of brains/slides.js does the sliding (its numbers are added to that
//              brain's table here: SLIDES.volcano_slide); this adds the rumble and the orange sparkles.
//   Sky Coaster: the "coaster" brain of brains/coasters.js, through its table (COASTERS.sky_coaster).
//
// Sneak to get off: from up high you float down (Slow Falling), and any player falling inside a ride's squares floats
// down too, so nobody is ever hurt by a fall.
import { system, world } from "@minecraft/server";
import { OW, pick, rand, particle, sound, actionBar, ding, turn } from "../util.js";
import { PARTICLES } from "../park_table.js";
import { defOf, thingById } from "../state.js";
import { pt, yawOf, rectOf } from "../build.js";
import { setPose, say, glide, place, face } from "../people.js";
import { addBrain, brainOf, rt, spawnMob, mobsOf, backToEntrance } from "../rides.js";
import { addDebugCommand, reply } from "../commands.js";
import { SLIDES } from "../slides_table.js";
import { COASTERS } from "../coasters_table.js";
import { TH, IDS, PUFF, SOUNDS, SAYS, RIDES, BUMPER, VOLCANO, VOLCANO_TOP, SKY } from "../thrill_table.js";

SLIDES.volcano_slide = VOLCANO;
COASTERS.sky_coaster = SKY;

const now = () => system.currentTick;
const DEG = Math.PI / 180;
const r3 = (n) => Math.round(n * 1000) / 1000;
const valid = (e) => {
  try {
    return !!e?.isValid;
  } catch {
    return false;
  }
};
const W = (th, p) => pt(th, p[0], p[1], p[2]);
function toLocal(th, pos) {
  const [x, z] = turn(pos.x - th.x - 0.5, pos.z - th.z - 0.5, (4 - th.f) & 3);
  return { x: x + 0.5, y: pos.y - th.y, z: z + 0.5 };
}
/** The player sitting in a seat or boat, if any. */
const riderOf = (e) => {
  try {
    return e.getComponent("minecraft:rideable")?.getRiders().find((p) => p.typeId === "minecraft:player");
  } catch {
    return undefined;
  }
};
const ridingOn = (p) => {
  try {
    return p.getComponent("minecraft:riding")?.entityRidingOn;
  } catch {
    return undefined;
  }
};
const eject = (seat, p) => {
  try {
    if (valid(seat) && valid(p)) seat.getComponent("minecraft:rideable").ejectRider(p);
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
/** Anybody falling from up high inside a ride's squares floats down. */
function watchFalls(th, def, [x0, x1, z0, z1]) {
  for (const p of playersAt(th, def)) {
    if (ridingOn(p)) continue;
    try {
      const q = toLocal(th, p.location);
      if (!p.isOnGround && p.getVelocity().y < -0.25 && q.y > TH.SAFE_FALL && q.x >= x0 && q.x <= x1 && q.z >= z0 && q.z <= z1) floatDown(p);
    } catch {}
  }
}
const say0 = (g, list, chance = 0.6) => {
  if (Math.random() < chance) say(g, pick(list));
};
const teleport = (e, pos, yaw) => {
  try {
    e.teleport(pos, { rotation: { x: 0, y: yaw } });
  } catch {}
};
const setProp = (e, id, value) => {
  try {
    e.setProperty(id, value);
  } catch {}
};
/** Walk a guest along legs [[x, y, z], ...]. -> true when all are done */
function legs(th, g, u) {
  if (u.leg >= u.legs.length) return true;
  setPose(g, "walk");
  if (glide(g, W(th, u.legs[u.leg]), TH.WALK)) u.leg++;
  return u.leg >= u.legs.length;
}
const setLegs = (u, list) => {
  u.legs = list;
  u.leg = 0;
};
/** Keep exactly the mobs a ride should have: wants = [[name, id, at, yaw, props]]. -> how many had to be made */
function keep(th, wants) {
  const have = mobsOf(th);
  let made = 0;
  for (const [name, id, at, yaw, props] of wants) {
    const mine = have.filter((e) => e.typeId === id && e.hasTag(`park_m_${name}`));
    for (const extra of mine.slice(1)) kill(extra);
    if (mine[0]) continue;
    spawnMob(th, id, name, at, yaw, props);
    made++;
  }
  return made;
}
const guestLogs = {}; // (for tests) a guest's last whole go on each kind of ride
function logGuest(th, def, g, u) {
  if (!u.log) u.log = { key: def.key, id: th.id, phases: [], samples: [] };
  if (u.log.phases[u.log.phases.length - 1] !== u.phase) u.log.phases.push(u.phase);
  if (u.log.samples.length < 2000) u.log.samples.push([now(), r3(g.pos.x), r3(g.pos.y), r3(g.pos.z), g.pose]);
}
function home(th, def, g) {
  if (!backToEntrance(th, def, g)) return false;
  if (g.use?.log) guestLogs[def.key] = g.use.log;
  return true;
}

// ================================================================================== "thrill"
/** Where place i is with the ride at `row` (the top of its bench): thing's own x, y, z, yaw.
 *  (The same sums as seat_at in tools/park/thrill_models.py.) */
function seatLocal(R, row, i) {
  const s = R.seats[i];
  if (R.pivot) {
    const a = row[0] * DEG;
    const d = R.R - s[1];
    return [R.pivot[0] + d * Math.sin(a) + s[0] * Math.cos(a), R.pivot[1] - d * Math.cos(a) + s[0] * Math.sin(a), R.pivot[2] + s[2], s[3]];
  }
  if (!R.arm) return [R.centre[0] + s[0], R.rest + row[0] + s[1], R.centre[1] + s[2], s[3]];
  const A = R.arm;
  const e = (A.e0 + row[1] * (A.em + A.ea * Math.sin((row[2] + 90 * s[0]) * DEG))) * DEG;
  const r = A.r0 + A.L * Math.cos(e) + s[1] * A.side;
  const b = row[0] + (s[0] * 360) / A.arms;
  return [R.centre[0] + r * Math.cos(b * DEG), 1 + A.h0 + A.L * Math.sin(e) + A.up, R.centre[1] + r * Math.sin(b * DEG), b];
}
function seatAt(th, R, k, i) {
  const [x, y, z, yaw] = seatLocal(R, R.rows[Math.min(k, R.ticks - 1)], i);
  return { pos: pt(th, x, y, z), yaw: yawOf(th, yaw) };
}
function rideRt(th, def = defOf(th)) {
  const r = rt(th);
  if (!r.thrill) {
    const n = RIDES[def.key].seats.length;
    r.thrill = {
      k: 0, running: false, count: -1, held: 0, trip: 0, done: 0, ev: 0, body: undefined, mobs: [], seats: new Array(n).fill(undefined),
      riding: new Map(), again: new Map(), log: null, still: false,
    };
  }
  return r.thrill;
}
function findRide(th, R, v) {
  if (valid(v.body) && v.mobs.length === R.seats.length && v.mobs.every(valid)) return true;
  const have = mobsOf(th);
  const named = (n) => have.find((e) => e.hasTag(`park_m_${n}`));
  v.body = named("body");
  v.mobs = R.seats.map((_, i) => named(`s${i}`));
  v.still = false;
  return valid(v.body) && v.mobs.every(valid);
}
/** Put the big model where it is on tick k. */
function moveBody(th, R, v, k) {
  const row = R.rows[Math.min(k, R.ticks - 1)];
  if (R.pivot) {
    const a = row[0] * DEG;
    teleport(v.body, pt(th, R.pivot[0] + R.R * Math.sin(a), R.pivot[1] - R.R * Math.cos(a), R.pivot[2]), yawOf(th, 0));
    setProp(v.body, "park:swing", row[0]);
  } else if (!R.arm) teleport(v.body, pt(th, R.at[0], R.at[1] + row[0], R.at[2]), yawOf(th, 0));
  else {
    setProp(v.body, "park:spin", row[0]);
    setProp(v.body, "park:lift", row[1]);
    setProp(v.body, "park:wave", row[2]);
  }
}
function moveSeat(th, R, v, k, i) {
  const s = seatAt(th, R, k, i);
  teleport(v.mobs[i], s.pos, s.yaw);
}
/** Everything back in its place at the bottom. */
function rest(th, R, v) {
  moveBody(th, R, v, 0);
  if (R.arm) teleport(v.body, W(th, R.at), yawOf(th, 0));
  for (let i = 0; i < R.seats.length; i++) moveSeat(th, R, v, 0, i);
  v.still = true;
}
/** Who sits where: Map(place -> player). */
function playersOn(v) {
  const out = new Map();
  v.mobs.forEach((e, i) => {
    const p = riderOf(e);
    if (p) out.set(i, p);
  });
  return out;
}
function freeSeat(v, players) {
  const free = v.seats.map((_, i) => i).filter((i) => !v.seats[i] && !players.has(i));
  return free.length ? pick(free) : -1;
}
const phaseCount = (v, phase) => v.seats.filter((g) => g?.use?.phase === phase).length;

const lastTrips = {}; // (for tests) the last whole ride of each kind
function startTrip(th, def, R, v, players) {
  v.running = true;
  v.k = 0;
  v.ev = 0;
  v.trip++;
  v.count = -1;
  v.held = 0;
  v.still = false;
  v.riding = players;
  v.log = { key: def.key, id: th.id, trip: v.trip, samples: [], players: {} };
  play(W(th, R.platform), SOUNDS.go);
  for (const p of players.values()) actionBar(p, SAYS.go);
}
/** A player got off (or the ride is over): not back on at once, and never hurt. */
function gotOff(th, v, p) {
  v.again.set(p.id, now() + TH.AGAIN);
  try {
    if (toLocal(th, p.location).y > TH.SAFE_FALL) floatDown(p);
  } catch {}
}
function endTrip(th, def, R, v) {
  v.running = false;
  v.k = 0;
  v.done++;
  for (const [i, p] of v.riding) {
    eject(v.mobs[i], p);
    v.again.set(p.id, now() + TH.AGAIN);
    system.run(() => {
      try {
        if (valid(p) && !ridingOn(p)) p.teleport(W(th, R.platform), { rotation: { x: 0, y: yawOf(th, 0) } });
      } catch {}
    });
    actionBar(p, pick(SAYS.landed));
    ding(p, SOUNDS.land[0], SOUNDS.land[1], SOUNDS.land[2]);
  }
  v.riding = new Map();
  rest(th, R, v);
  if (v.log) lastTrips[def.key] = v.log;
}
const TUNE = [1, 1.26, 1.5, 1.26, 1.68, 1.5, 1.26, 1.12];
function happen(th, def, R, v, name) {
  const dim = OW();
  if (name === "splash") {
    for (const p of R.splash)
      for (let n = 0; n < 3; n++) particle(dim, PARTICLES.splash, pt(th, p[0] + rand(-0.6, 0.6), p[1] + rand(0, 0.4), p[2] + rand(-0.6, 0.6)));
    play(W(th, R.splash[0]), SOUNDS.splash);
  } else if (name === "squirt") {
    particle(dim, PARTICLES.fountain, W(th, R.splash[0]));
    sound(dim, "random.splash", W(th, R.splash[0]), { pitch: 1.6, volume: 0.4 });
  } else if (name === "tune") {
    const [id, pitch, volume] = SOUNDS.tune;
    sound(dim, id, W(th, R.at), { pitch: pitch * TUNE[v.ev % TUNE.length], volume });
  } else if (name === "cheer") {
    for (const g of v.seats) if (g?.use?.phase === "seated") say0(g, SAYS.cheer[def.key], 0.4);
  } else if (name.startsWith("count")) {
    const n = Number(name[5]);
    for (const p of v.riding.values()) actionBar(p, SAYS.count[n]);
    if (n < 3) sound(dim, "note.hat", v.body.location, { pitch: 1 + n * 0.2, volume: 1 });
  } else if (SOUNDS[name]) play(v.body.location, SOUNDS[name]);
}
function stepTrip(th, def, R, v) {
  v.k++;
  moveBody(th, R, v, v.k);
  for (const [i, p] of [...v.riding]) {
    if (!valid(p) || riderOf(v.mobs[i])?.id !== p.id) {
      v.riding.delete(i); // got off on the way
      if (valid(p)) gotOff(th, v, p);
      moveSeat(th, R, v, 0, i);
      continue;
    }
    moveSeat(th, R, v, v.k, i);
    if (v.log) {
      const l = p.location;
      (v.log.players[p.name] ??= []).push([v.k, r3(l.x), r3(l.y), r3(l.z), i]);
    }
  }
  if (v.log) {
    try {
      const l = v.body.location;
      const row = R.arm ? ["park:spin", "park:lift", "park:wave"] : R.pivot ? ["park:swing"] : [];
      v.log.samples.push([v.k, r3(l.x), r3(l.y), r3(l.z), ...row.map((n) => r3(v.body.getProperty(n)))]);
    } catch {}
  }
  const ev = R.events;
  while (v.ev < ev.length && ev[v.ev][0] <= v.k) {
    try {
      happen(th, def, R, v, ev[v.ev][1]);
    } catch {}
    v.ev++;
  }
  if (v.k >= R.ticks - 1) endTrip(th, def, R, v);
}

function toQueue(R, v, g) {
  const u = g.use;
  for (let i = 0; i < v.seats.length; i++) if (v.seats[i] === g) v.seats[i] = undefined;
  u.seat = -1;
  u.phase = "queue";
  setLegs(u, [R.queue[u.spot % R.queue.length]]);
}
const STEP = 4; // at the bottom the seats are looked at every this many ticks

addBrain("thrill", {
  start(th, def, g) {
    const R = RIDES[def.key];
    // (the first queue place nobody has)
    const taken = new Set([...rt(th).riders].filter((o) => o !== g).map((o) => o.use?.spot));
    let spot = 0;
    while (taken.has(spot)) spot++;
    g.use = { phase: "queue", spot, seat: -1, legs: [R.queue[spot % R.queue.length]], leg: 0 };
  },
  step(th, def, g) {
    const R = RIDES[def.key];
    const v = rideRt(th, def);
    const u = g.use;
    logGuest(th, def, g, u);
    switch (u.phase) {
      case "queue": {
        if (!legs(th, g, u)) return false;
        setPose(g, "stand");
        face(g, yawOf(th, 0));
        if (v.running || (v.count >= 0 && v.count < TH.CLOSE) || !findRide(th, R, v)) return false;
        const i = freeSeat(v, playersOn(v));
        if (i < 0) return false;
        v.seats[i] = g;
        u.seat = i;
        u.phase = "board";
        setLegs(u, R.legs[i]);
        return false;
      }
      case "board": {
        if (v.running) {
          toQueue(R, v, g); // (too late: it went without us)
          return false;
        }
        if (!legs(th, g, u)) return false;
        const s = seatAt(th, R, 0, u.seat);
        setPose(g, "walk");
        if (glide(g, s.pos, TH.WALK)) {
          u.phase = "seated";
          u.trip = v.trip + 1;
          setPose(g, "ride");
          face(g, s.yaw);
          say0(g, SAYS.wait, 0.35);
        }
        return false;
      }
      case "seated": {
        if (!v.running && v.trip >= u.trip) {
          v.seats[u.seat] = undefined;
          u.phase = "off";
          setLegs(u, [...R.legs[u.seat]].reverse());
          return false;
        }
        const s = seatAt(th, R, v.running ? v.k : 0, u.seat);
        setPose(g, "ride");
        place(g, s.pos, s.yaw);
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
    const v = rideRt(th, def);
    for (let i = 0; i < v.seats.length; i++) if (v.seats[i] === g) v.seats[i] = undefined;
  },
  tick(th, def, T) {
    const R = RIDES[def.key];
    const v = rideRt(th, def);
    if (T % 2 === 0) watchFalls(th, def, R.box);
    if (v.running) {
      if (findRide(th, R, v)) stepTrip(th, def, R, v);
      return;
    }
    if ((T + th.id) % STEP !== 0 || !findRide(th, R, v)) return;
    if (!v.still) rest(th, R, v);
    const players = playersOn(v);
    // a player took a guest's place? the guest finds another one (or waits again)
    for (const i of players.keys()) {
      const g = v.seats[i];
      if (!g?.use) continue;
      v.seats[i] = undefined;
      const j = freeSeat(v, players);
      if (j < 0) {
        toQueue(R, v, g);
        continue;
      }
      v.seats[j] = g;
      g.use.seat = j;
      if (g.use.phase === "board") setLegs(g.use, R.legs[j]);
    }
    if (phaseCount(v, "seated") + players.size === 0) {
      v.count = -1;
      return;
    }
    if (v.count < 0) {
      v.count = TH.WAIT;
      v.held = 0;
      for (const p of players.values()) actionBar(p, SAYS.on);
    }
    v.count = Math.max(0, v.count - STEP);
    if (v.count > 0) return;
    if (phaseCount(v, "board") && v.held < TH.HOLD) {
      v.held += STEP; // guests are still on their way to their seats
      return;
    }
    startTrip(th, def, R, v, players);
  },
  setup(th, def) {
    const R = RIDES[def.key];
    const v = rideRt(th, def);
    const wants = [["body", R.mob, R.at, 0, {}]];
    R.seats.forEach((_, i) => {
      const [x, y, z, yaw] = seatLocal(R, R.rows[0], i);
      wants.push([`s${i}`, IDS.seat, [x, y, z], yaw, {}]);
    });
    if (keep(th, wants)) v.mobs = [];
  },
  cleanup(th, def) {
    const v = rideRt(th, def);
    findRide(th, RIDES[def.key], v);
    for (const [i, p] of playersOn(v)) {
      eject(v.mobs[i], p);
      gotOff(th, v, p);
    }
  },
});

// ================================================================================== "bumper"
const B = BUMPER;
const X0 = B.box[0] + B.R, X1 = B.box[1] - B.R, Z0 = B.box[2] + B.R, Z1 = B.box[3] - B.R;
const SEAT_BACK = 0.2; // the seat is a little behind the boat's middle
const firstPlace = (n) => [2.5 + n * 2, n % 2 ? 10.5 : 7.5];
function poolRt(th) {
  const r = rt(th);
  r.pool ??= {
    boats: [...Array(B.boats).keys()].map((n) => {
      const [x, z] = firstPlace(n);
      return { n, x, z, vx: 0, vz: 0, yaw: 0, aim: rand(0, 360), next: 0, g: null, dock: -1, docked: false, p: undefined, e: undefined };
    }),
    docks: new Array(B.docks.length).fill(null), found: false, bumps: 0, lastBump: 0, rides: 0,
  };
  return r.pool;
}
function findBoats(th, v) {
  if (v.found && v.boats.every((b) => valid(b.e))) return true;
  const have = mobsOf(th, IDS.boat);
  for (const b of v.boats) {
    const e = have.find((q) => q.hasTag(`park_m_boat${b.n}`));
    if (e && e !== b.e && !v.found) {
      // (after a restart: go on from where it was)
      const q = toLocal(th, e.location);
      b.x = Math.min(X1, Math.max(X0, q.x));
      b.z = Math.min(Z1, Math.max(Z0, q.z));
    }
    b.e = e;
  }
  v.found = v.boats.every((b) => valid(b.e));
  return v.found;
}
/** Where the guest in a boat sits. */
function boatSeat(th, b) {
  const a = b.yaw * DEG;
  return { pos: pt(th, b.x + Math.sin(a) * SEAT_BACK, 0 + B.top + B.bench, b.z - Math.cos(a) * SEAT_BACK), yaw: yawOf(th, b.yaw) };
}
function letGo(v, g) {
  for (const b of v.boats) {
    if (b.g !== g) continue;
    b.g = null;
    b.dock = -1;
    b.docked = false;
  }
  for (let j = 0; j < v.docks.length; j++) if (v.docks[j] === g) v.docks[j] = null;
}
function bump(th, v, x, z, hard) {
  if (hard < 0.7 || now() - v.lastBump < 8) return; // (only leaning on each other)
  v.bumps++;
  v.lastBump = now();
  const p = pt(th, x, B.top + 0.3, z);
  play(p, SOUNDS.bump);
  particle(OW(), PARTICLES.splash, p);
}
function stepBoats(th, v) {
  const dt = 0.05;
  const T = now();
  for (const b of v.boats) {
    b.x0 = b.x;
    b.z0 = b.z;
    if (b.docked) continue;
    let ax, az, fast;
    if (b.dock >= 0) {
      const [dx, dz] = B.docks[b.dock];
      ax = dx - b.x;
      az = dz - b.z;
      const d = Math.hypot(ax, az);
      if (d < 0.1) {
        b.docked = true;
        b.x = dx;
        b.z = dz;
        b.vx = b.vz = 0;
        continue;
      }
      ax /= d;
      az /= d;
      fast = Math.min(B.DOCK, 0.3 + d * 1.6);
    } else if (b.p) {
      // a player: where they look
      const a = (b.p.getRotation().y - th.f * 90) * DEG;
      ax = -Math.sin(a);
      az = Math.cos(a);
      fast = B.PLAYER;
    } else {
      if (T >= b.next) {
        // a guest steers at another boat (bump!) or anywhere; an empty boat just drifts
        b.next = T + Math.round(rand(25, 60));
        const o = pick(v.boats);
        b.aim = b.g && o !== b && Math.random() < 0.7 ? Math.atan2(-(o.x - b.x), o.z - b.z) / DEG : rand(0, 360);
      }
      ax = -Math.sin(b.aim * DEG);
      az = Math.cos(b.aim * DEG);
      fast = b.g ? B.GUEST : B.DRIFT;
      if (!b.g && b.z < 5.5) az = Math.abs(az) + 0.5; // (empty boats keep away from the dock)
    }
    const px = ax * fast - b.vx, pz = az * fast - b.vz;
    const need = Math.hypot(px, pz);
    const k = need > B.PULL * dt ? (B.PULL * dt) / need : 1;
    b.vx += px * k;
    b.vz += pz * k;
    b.x += b.vx * dt;
    b.z += b.vz * dt;
  }
  // boat against boat: apart again, and their speeds swap over
  for (let i = 0; i < v.boats.length; i++)
    for (let j = i + 1; j < v.boats.length; j++) {
      const a = v.boats[i], b = v.boats[j];
      let nx = b.x - a.x, nz = b.z - a.z;
      let d = Math.hypot(nx, nz);
      if (d >= 2 * B.R) continue;
      if (d < 1e-3) [nx, nz, d] = [1, 0, 1];
      nx /= d;
      nz /= d;
      const ka = a.docked ? 0 : b.docked ? 1 : 0.5;
      const over = 2 * B.R - Math.hypot(b.x - a.x, b.z - a.z) + 0.001;
      a.x -= nx * over * ka;
      a.z -= nz * over * ka;
      b.x += nx * over * (1 - ka);
      b.z += nz * over * (1 - ka);
      const hit = (a.vx - b.vx) * nx + (a.vz - b.vz) * nz;
      if (hit <= 0) continue;
      const push = ((1 + B.BOUNCE) * hit) + B.PUSH * Math.min(1, hit);
      a.vx -= nx * push * ka;
      a.vz -= nz * push * ka;
      b.vx += nx * push * (1 - ka);
      b.vz += nz * push * (1 - ka);
      bump(th, v, (a.x + b.x) / 2, (a.z + b.z) / 2, hit);
      for (const q of [a, b]) {
        q.next = Math.max(q.next, T + 12);
        if (q.g?.use?.phase === "ride") say0(q.g, SAYS.bump, 0.25);
        if (q.p && hit > 1) actionBar(q.p, `§e${pick(SAYS.bump)}`);
      }
    }
  // the walls
  for (const b of v.boats) {
    let hit = 0;
    if (b.x < X0 || b.x > X1) {
      b.x = b.x < X0 ? X0 : X1;
      hit = Math.abs(b.vx);
      b.vx = (b.x === X0 ? 1 : -1) * hit * B.BOUNCE;
    }
    if (b.z < Z0 || b.z > Z1) {
      b.z = b.z < Z0 ? Z0 : Z1;
      hit = Math.max(hit, Math.abs(b.vz));
      b.vz = (b.z === Z0 ? 1 : -1) * Math.abs(b.vz) * B.BOUNCE;
    }
    if (hit > 0.4 && b.dock < 0) {
      bump(th, v, b.x, b.z, hit);
      b.aim = Math.atan2(-(8.5 - b.x), 8 - b.z) / DEG + rand(-60, 60);
      b.next = T + Math.round(rand(20, 40));
    }
    // turn the way it goes (not under a player: their view would turn with it)
    let turned = false;
    if (!b.p && !b.docked && Math.hypot(b.vx, b.vz) > 0.25) {
      const want = Math.atan2(-b.vx, b.vz) / DEG;
      const off = ((want - b.yaw + 540) % 360) - 180;
      const max = B.TURN / 20;
      b.yaw = (b.yaw + Math.max(-max, Math.min(max, off)) + 360) % 360;
      turned = Math.abs(off) > 0.5;
    }
    if (turned || b.x !== b.x0 || b.z !== b.z0 || !b.put) {
      b.put = true;
      teleport(b.e, pt(th, b.x, B.top, b.z), yawOf(th, b.yaw));
    }
  }
}
const boatsAgain = new Map(); // player id -> the tick from which a boat can be tapped again

addBrain("bumper", {
  start(th, def, g) {
    const taken = new Set([...rt(th).riders].filter((o) => o !== g).map((o) => o.use?.spot));
    let spot = 0;
    while (taken.has(spot)) spot++;
    g.use = { phase: "queue", spot, legs: [B.queue[spot % B.queue.length]], leg: 0 };
  },
  step(th, def, g) {
    const v = poolRt(th);
    const u = g.use;
    logGuest(th, def, g, u);
    const T = now();
    const b = u.b;
    const again = () => {
      letGo(v, g);
      u.phase = "queue";
      setLegs(u, [B.queue[u.spot % B.queue.length]]);
    };
    if (b && b.g !== g && (u.phase === "call" || u.phase === "hop" || u.phase === "ride" || u.phase === "back")) {
      // a player took our boat
      const swam = u.phase !== "call";
      again();
      if (swam) setLegs(u, [[8.5, 1, 2.5], u.legs[0]]);
      return false;
    }
    switch (u.phase) {
      case "queue": {
        if (!legs(th, g, u)) return false;
        setPose(g, "stand");
        face(g, yawOf(th, 0));
        // (the last dock is kept for boats that come back)
        const j = v.docks.slice(0, -1).findIndex((o) => !o);
        if (j < 0 || !findBoats(th, v)) return false;
        const [dx, dz] = B.docks[j];
        const free = v.boats.filter((q) => !q.g && !q.p).sort((p, q) => Math.hypot(p.x - dx, p.z - dz) - Math.hypot(q.x - dx, q.z - dz));
        if (!free.length) return false;
        free[0].g = g;
        free[0].dock = j;
        v.docks[j] = g;
        u.b = free[0];
        u.j = j;
        u.phase = "call";
        u.since = T;
        setLegs(u, [B.stand[j]]);
        return false;
      }
      case "call":
        if (T - u.since > B.GIVE_UP) again();
        else if (legs(th, g, u)) {
          setPose(g, "happy");
          face(g, yawOf(th, 0));
          if (b.docked) u.phase = "hop";
        }
        return false;
      case "hop": {
        const s = boatSeat(th, b);
        setPose(g, "walk");
        if (!glide(g, s.pos, TH.WALK)) return false;
        u.phase = "ride";
        u.until = T + Math.round(rand(def.time[0], def.time[1]) * 20);
        v.docks[u.j] = null;
        b.dock = -1;
        b.docked = false;
        b.vz = 1; // (off we go)
        say0(g, SAYS.wait, 0.4);
        return false;
      }
      case "ride":
      case "back": {
        const s = boatSeat(th, b);
        setPose(g, "ride");
        place(g, s.pos, s.yaw);
        if (u.phase === "ride") {
          if (T < u.until) return false;
          const j = v.docks.findLastIndex((o) => !o);
          if (j < 0) return false; // (every dock is busy: round once more)
          v.docks[j] = g;
          u.j = b.dock = j;
          u.phase = "back";
          u.since = T;
        } else if (b.docked || T - u.since > B.GIVE_UP) {
          u.phase = b.docked ? "off" : "swim";
        }
        return false;
      }
      case "off":
      case "swim":
        setPose(g, u.phase === "swim" ? "swim" : "walk");
        if (!glide(g, W(th, B.stand[u.j]), TH.WALK)) return false;
        letGo(v, g);
        v.rides++;
        u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    letGo(poolRt(th), g);
  },
  tick(th, def, T) {
    const v = poolRt(th);
    if (!findBoats(th, v)) return;
    for (const b of v.boats) {
      const was = b.p;
      b.p = riderOf(b.e);
      if (b.p && !was) {
        actionBar(b.p, SAYS.boat);
        if (b.g) letGo(v, b.g);
        b.docked = false;
        b.dock = -1;
      }
      if (was && (!b.p || b.p.id !== was.id)) boatsAgain.set(was.id, T + TH.AGAIN);
    }
    stepBoats(th, v);
  },
  setup(th) {
    const v = poolRt(th);
    keep(th, v.boats.map((b) => [`boat${b.n}`, IDS.boat, [b.x, B.top, b.z], b.yaw, { "park:colour": b.n % B.colours }]));
  },
  cleanup(th) {
    const v = poolRt(th);
    for (const b of v.boats) {
      const p = valid(b.e) && riderOf(b.e);
      if (p) eject(b.e, p);
    }
  },
});

// a ride that is moving can't be got into (and not again at once after a ride)
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const e = ev.target;
  const p = ev.player;
  if (e.typeId === IDS.boat) {
    if (now() < (boatsAgain.get(p.id) ?? 0)) ev.cancel = true;
    return;
  }
  if (e.typeId !== IDS.seat) return;
  const tag = e.getTags().find((t) => t.startsWith("park_t"));
  const th = tag && thingById(Number(tag.slice(6)));
  const v = th && rt(th).thrill;
  if (!v) return;
  if (v.running || now() < (v.again.get(p.id) ?? 0)) {
    ev.cancel = true;
    if (v.running) system.run(() => actionBar(p, SAYS.busy));
  }
});

// ================================================================================== "volcano"
const slide = () => brainOf({ brain: "slide" });
function rumble(th, def) {
  const v = (rt(th).volcano ??= { next: 0, puffs: 0 });
  v.next = now() + Math.round(rand(TH.RUMBLE[0], TH.RUMBLE[1]));
  v.puffs++;
  const top = W(th, VOLCANO_TOP);
  play(top, SOUNDS.rumble);
  particle(OW(), PUFF, top);
  for (const [wait, name] of [[12, "bubble"], [26, "rumble"], [34, "bubble"]]) system.runTimeout(() => play(top, SOUNDS[name]), wait);
  for (const p of playersAt(th, def, 1)) if (!ridingOn(p)) actionBar(p, SAYS.rumble);
}
addBrain("volcano", {
  start: (th, def, g) => slide().start(th, def, g),
  step: (th, def, g) => slide().step(th, def, g),
  stop: (th, def, g) => slide().stop(th, def, g),
  tick(th, def, T) {
    slide().tick(th, def, T);
    const v = (rt(th).volcano ??= { next: T + 100, puffs: 0 });
    if (T >= v.next) rumble(th, def);
  },
  setup: (th, def) => slide().setup(th, def),
  cleanup: (th, def) => slide().cleanup(th, def),
});

// ================================================================================== for tests
// thrill <id>: a ride's state now
addDebugCommand("thrill", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && defOf(th);
  if (def?.brain === "volcano") return reply({ puffs: rt(th).volcano?.puffs ?? 0 });
  if (def?.brain === "bumper") {
    const v = poolRt(th);
    findBoats(th, v);
    return reply({
      bumps: v.bumps, rides: v.rides, docks: v.docks.map((g) => (g ? 1 : 0)),
      boats: v.boats.map((b) => [r3(b.x), r3(b.z), Math.round(b.yaw), b.g ? b.g.use?.phase : b.p ? "player" : "", valid(b.e) ? b.e.id : null]),
    });
  }
  if (def?.brain !== "thrill") return reply(null);
  const v = rideRt(th, def);
  findRide(th, RIDES[def.key], v);
  reply({
    running: v.running, k: v.k, trip: v.trip, count: v.count, done: v.done, body: valid(v.body), riding: [...v.riding.keys()],
    seats: v.seats.map((g) => (g ? g.use?.phase ?? "?" : 0)), mobs: v.mobs.map((e) => (valid(e) ? e.id : null)),
  });
});
// thrilllog <key> <from> <n> [player]: the last whole ride: [tick, x, y, z, properties...] of the big model
// (or [tick, x, y, z, place] of a player who rode); <n> 0 pins the latest ride so that pieces read later match
const pinnedTrip = {};
addDebugCommand("thrilllog", (player, words) => {
  if (!Number(words[2])) pinnedTrip[words[0]] = lastTrips[words[0]];
  const L = pinnedTrip[words[0]];
  if (!L) return reply(null);
  const rows = words[3] ? L.players[words[3]] ?? [] : L.samples;
  const from = Number(words[1]) || 0;
  reply({ key: L.key, id: L.id, trip: L.trip, n: rows.length, players: Object.keys(L.players), rows: rows.slice(from, from + (Number(words[2]) || 0)) });
});
// thrillguest <key> <from> <n>: a guest's last whole go (phases, then its places tick by tick)
const pinnedGuest = {};
addDebugCommand("thrillguest", (player, words) => {
  if (!Number(words[2])) pinnedGuest[words[0]] = guestLogs[words[0]];
  const L = pinnedGuest[words[0]];
  const from = Number(words[1]) || 0;
  reply(L ? { key: L.key, id: L.id, phases: L.phases, n: L.samples.length, samples: L.samples.slice(from, from + (Number(words[2]) || 0)) } : null);
});
