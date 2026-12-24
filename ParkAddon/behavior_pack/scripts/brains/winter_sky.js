// Two rides of Shiverpop Valley (tools/park/things/winter_sky.py): Husky Sled Dash and Snowflake Flyer.
//
//   "husky_sled"   Two sleds and a penguin race three rounds. A racer's place is `s`, blocks along the MIDDLE line of the track (DASH.rows
//                  has a table for every lane, so that whoever has the same s is side by side), and `off`, blocks to the right of its lane's
//                  middle. The huskies run rows[..][5] blocks in front of their sled. Who sits in front steers by looking; "straight on" is
//                  worked out anew every tick, so it is right in the bends too. What lies on the track are numbers in the mob `goodies`.
//   "snow_flyer"   FLYER.rows = one row a tick: [turned, up, swing, free]; twelve chairs hang from the flake (seatOf). free = how much a chair
//                  may go its own way: its rider's look up or down.
// Boarding is the same for both (part "getting on"): seats[] of guests, and players who tap a sled or a chair and take that place.
// Sneak gets you off everywhere; from up high you float down.
import { system, world } from "@minecraft/server";
import { OW, pick, rand, particle, sound, title, actionBar, ding, dist2, turn } from "../util.js";
import { defOf, thingById } from "../state.js";
import { pt, yawOf, rectOf } from "../build.js";
import { setPose, say, glide, place, face } from "../people.js";
import { addBrain, rt, spawnMob, mobsOf, backToEntrance } from "../rides.js";
import { addDebugCommand, reply } from "../commands.js";
import { Steer, side, lift, steerBar } from "./look.js";
import { SK, IDS, FX, TAPPED, SOUNDS, SAYS, DASH, FLYER, GOODIES_AT } from "../winter_sky_table.js";

const now = () => system.currentTick;
const DEG = Math.PI / 180;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const wrap = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
const r3 = (n) => Math.round(n * 1000) / 1000;
const W = (th, p) => pt(th, p[0], p[1], p[2]);
const valid = (e) => {
  try {
    return !!e?.isValid;
  } catch {
    return false;
  }
};
function toLocal(th, pos) {
  const [x, z] = turn(pos.x - th.x - 0.5, pos.z - th.z - 0.5, (4 - th.f) & 3);
  return { x: x + 0.5, y: pos.y - th.y, z: z + 0.5 };
}
const ridersOf = (e) => {
  try {
    return (e.getComponent("minecraft:rideable")?.getRiders() ?? []).filter((p) => p?.typeId === "minecraft:player");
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
const kill = (e) => {
  try {
    if (valid(e)) e.remove();
  } catch {}
};
/** Set a mob's property, but only when it really changed (`by`: how much counts). */
const sent = new WeakMap();
function prop(e, name, v, by = 0) {
  let m = sent.get(e);
  if (!m) sent.set(e, (m = {}));
  if (m[name] !== undefined && (by ? Math.abs(m[name] - v) < by : m[name] === v)) return;
  try {
    e.setProperty(name, v);
    m[name] = v;
  } catch {}
}
const move = (th, e, x, y, z, yaw) => {
  try {
    e.teleport(pt(th, x, y, z), { rotation: { x: 0, y: yawOf(th, yaw) } });
  } catch {}
};
const play = (where, [id, pitch, volume], up = 1) => sound(OW(), id, where, { pitch: pitch * up, volume });
function floatDown(p, ticks = 160) {
  try {
    if (!p.getEffect("slow_falling")) p.addEffect("slow_falling", ticks, { amplifier: 0, showParticles: false });
  } catch {}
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
/** v.mob[name] for all these names. -> true when every one is there */
function find(th, v, names) {
  if (v.mob && names.every((n) => valid(v.mob[n]))) return true;
  const have = mobsOf(th);
  v.mob = Object.fromEntries(names.map((n) => [n, have.find((e) => e.hasTag(`park_m_${n}`))]));
  v.still = false;
  return names.every((n) => valid(v.mob[n]));
}

// ================================================================================== getting on and off (both rides)
// v (a ride's state): seats[i] = the guest who has place i, running, trip, count, held, again. o (what a ride is like):
//   queue [[x, y, z]]   legs(i) the way to place i   at(th, v, i) -> { pos, yaw } of place i now   players(v) -> Map(place -> player)
const guestLogs = {}, playerLogs = {}; // (for tests) the last whole go on each ride
const newBoard = (n) => ({ seats: new Array(n).fill(undefined), running: false, trip: 0, count: -1, held: 0, done: 0, again: new Map(), still: false, mob: undefined });
function walkLegs(th, g, u) {
  if (u.leg >= u.legs.length) return true;
  setPose(g, "walk");
  if (glide(g, W(th, u.legs[u.leg]), SK.WALK)) u.leg++;
  return u.leg >= u.legs.length;
}
const setLegs = (u, list) => {
  u.legs = list;
  u.leg = 0;
};
function leaveSeat(v, g) {
  for (let i = 0; i < v.seats.length; i++) if (v.seats[i] === g) v.seats[i] = undefined;
}
function toQueue(o, v, g) {
  leaveSeat(v, g);
  g.use.seat = -1;
  g.use.phase = "queue";
  setLegs(g.use, [o.queue[g.use.spot % o.queue.length]]);
}
function freeSeat(v, players) {
  const free = v.seats.map((_, i) => i).filter((i) => !v.seats[i] && !players.has(i));
  return free.length ? pick(free) : -1;
}
const phaseCount = (v, phase) => v.seats.filter((g) => g?.use?.phase === phase).length;
function logGuest(th, def, g, u) {
  if (!u.log) u.log = { key: def.key, id: th.id, phases: [], samples: [] };
  if (u.log.phases[u.log.phases.length - 1] !== u.phase) u.log.phases.push(u.phase);
  if (u.log.samples.length < 2400) u.log.samples.push([now(), r3(g.pos.x), r3(g.pos.y), r3(g.pos.z), g.pose]);
}
function guestStart(th, o, g) {
  // (the first queue place nobody has)
  const taken = new Set([...rt(th).riders].filter((q) => q !== g).map((q) => q.use?.spot));
  let spot = 0;
  while (taken.has(spot)) spot++;
  g.use = { phase: "queue", spot, seat: -1, legs: [o.queue[spot % o.queue.length]], leg: 0 };
}
function guestStep(th, def, o, v, g) {
  const u = g.use;
  logGuest(th, def, g, u);
  switch (u.phase) {
    case "queue": {
      if (!walkLegs(th, g, u)) return false;
      setPose(g, "stand");
      face(g, yawOf(th, 0));
      if (v.running || (v.count >= 0 && v.count < SK.CLOSE) || !v.still) return false;
      const i = freeSeat(v, o.players(v));
      if (i < 0) return false;
      v.seats[i] = g;
      u.seat = i;
      u.phase = "board";
      setLegs(u, o.legs(i));
      return false;
    }
    case "board": {
      if (v.running) {
        toQueue(o, v, g); // (too late: it went without us)
        return false;
      }
      if (!walkLegs(th, g, u)) return false;
      const s = o.at(th, v, u.seat);
      setPose(g, "walk");
      if (glide(g, s.pos, SK.WALK)) {
        u.phase = "seated";
        u.trip = v.trip + 1;
        setPose(g, "ride");
        face(g, s.yaw);
        say0(g, o.wait, 0.35);
      }
      return false;
    }
    case "seated": {
      if (!v.running && v.trip >= u.trip) {
        const i = u.seat;
        leaveSeat(v, g);
        u.phase = "off";
        setLegs(u, [...o.legs(i)].reverse());
        return false;
      }
      const s = o.at(th, v, u.seat);
      setPose(g, "ride");
      place(g, s.pos, s.yaw);
      return false;
    }
    case "off":
      if (!walkLegs(th, g, u)) return false;
      u.phase = "home";
      return false;
    default:
      if (!backToEntrance(th, def, g)) return false;
      if (u.log) guestLogs[def.key] = u.log;
      return true;
  }
}
const EVERY = 4; // while it waits, the seats are looked at every this many ticks
/** The waiting. -> the players on it, when it is time to go */
function waiting(o, v) {
  const players = o.players(v);
  // a player took a guest's place? the guest finds another one (or waits again)
  for (const i of players.keys()) {
    const g = v.seats[i];
    if (!g?.use) continue;
    v.seats[i] = undefined;
    const j = freeSeat(v, players);
    if (j < 0) {
      toQueue(o, v, g);
      continue;
    }
    v.seats[j] = g;
    g.use.seat = j;
    if (g.use.phase === "board") setLegs(g.use, o.legs(j));
  }
  if (phaseCount(v, "seated") + players.size === 0) {
    v.count = -1;
    return undefined;
  }
  if (v.count < 0) {
    v.count = SK.WAIT;
    v.held = 0;
  }
  for (const p of players.values()) if (!v.told?.has(p.id)) o.hello(p);
  v.told = new Set([...players.values()].map((p) => p.id));
  v.count = Math.max(0, v.count - EVERY);
  if (v.count > 0) return undefined;
  if (phaseCount(v, "board") && v.held < SK.HOLD) {
    v.held += EVERY; // guests are still on their way to their seats
    return undefined;
  }
  v.count = -1;
  v.running = true;
  v.still = false;
  v.trip++;
  return players;
}

// ================================================================================== Husky Sled Dash
const ROWS = DASH.rows[0].length;
const GOAL = DASH.laps * DASH.lap;
const SLOTS = DASH.slots.length;
/** Where somebody is at s, `off` to the right of the lane's middle: thing's own [x, y, z, yaw, pitch, how far on the huskies are].
 *  (The same sums as row_at in tools/park/winter_sky_models.py.) */
function dashAt(lane, s, off = 0) {
  const rows = DASH.rows[lane];
  const q = (((s % DASH.lap) + DASH.lap) % DASH.lap) / DASH.lap * ROWS;
  const i = Math.floor(q);
  const a = rows[i % ROWS], b = rows[(i + 1) % ROWS], t = q - i;
  const yaw = a[3] + wrap(b[3] - a[3]) * t;
  return [a[0] + (b[0] - a[0]) * t - Math.cos(yaw * DEG) * off, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - Math.sin(yaw * DEG) * off, wrap(yaw), a[4] + (b[4] - a[4]) * t, a[5]];
}
function dashRt(th) {
  const r = rt(th);
  r.dash ??= {
    ...newBoard(4), phase: "rest", t: 0, order: [], raced: 0,
    // what lies at a slot: 0 nothing, 1/2 a biscuit left/right, 3/4 a heap left/right, 5/6 biscuit left/right and a heap on the other side
    slots: [new Array(SLOTS).fill(0), new Array(SLOTS).fill(0)],
    teams: [0, 1].map((n) => ({ n, s: 0, v: 0, off: 0, dogs: 0, want: 0, boost: 0, slow: 0, got: 0, heaps: 0, nb: 0, nh: 0, thought: -1, front: undefined, steer: new Steer(DASH.STEER), petted: 0 })),
    pen: { s: 0, v: 0, nap: -1, napAt: 0, wave: 0 },
  };
  return r.dash;
}
const DASH_MOBS = ["goodies", "sled0", "sled1", "team0", "team1", "penguin"];
const dashOpt = {
  queue: DASH.queue, wait: SAYS.sled_wait,
  legs: (i) => DASH.legs[i >> 1],
  at(th, v, i) {
    const m = v.teams[i >> 1];
    const f = DASH.places[i & 1];
    const [x, y, z, yaw, pitch] = dashAt(m.n, m.s, m.off);
    const a = yaw * DEG;
    return { pos: pt(th, x - Math.sin(a) * f, y + DASH.bench + f * Math.sin(pitch * DEG), z + Math.cos(a) * f), yaw: yawOf(th, yaw) };
  },
  players(v) {
    const out = new Map();
    for (const n of [0, 1]) ridersOf(v.mob?.[`sled${n}`]).forEach((p, j) => j < 2 && out.set(n * 2 + j, p));
    return out;
  },
  hello: (p) => actionBar(p, SAYS.sled_on),
};
const LEFT = { 1: "b", 3: "h", 5: "b", 6: "h" }, RIGHT = { 2: "b", 4: "h", 6: "b", 5: "h" };
const sideOf = (code, kind) => (LEFT[code] === kind ? -1 : RIGHT[code] === kind ? 1 : 0);
const without = (code, kind) => (kind === "b" ? { 5: 4, 6: 3 } : { 5: 1, 6: 2 })[code] ?? 0;
function newSlot() {
  const right = Math.random() < 0.5 ? 1 : 0;
  const what = Math.random();
  return (what < 0.42 ? 1 : what < 0.56 ? 3 : 5) + right;
}
const slotAt = (j) => DASH.slots[j % SLOTS] + Math.floor(j / SLOTS) * DASH.lap;
function showSlots(v) {
  for (const lane of [0, 1])
    for (const half of [0, 1]) {
      let sum = 0;
      for (let i = 4; i >= 0; i--) sum = sum * 7 + v.slots[lane][half * 5 + i];
      prop(v.mob.goodies, `park:g${lane * 2 + half}`, sum);
    }
}
function showTeam(th, v, m) {
  const sled = v.mob[`sled${m.n}`], team = v.mob[`team${m.n}`];
  const p = dashAt(m.n, m.s, m.off);
  const d = dashAt(m.n, m.s + p[5], m.dogs);
  move(th, sled, p[0], p[1], p[2], p[3]);
  move(th, team, d[0], d[1], d[2], d[3]);
  prop(sled, "park:pitch", clamp(p[4], -60, 60), 0.6);
  prop(team, "park:pitch", clamp(d[4], -60, 60), 0.6);
  prop(sled, "park:rope", clamp(wrap(Math.atan2(-(d[0] - p[0]), d[2] - p[2]) / DEG - p[3]), -60, 60), 0.8);
  return p;
}
function restDash(th, v) {
  v.phase = "rest";
  for (const m of v.teams) {
    m.s = m.off = m.dogs = m.v = 0;
    showTeam(th, v, m);
    prop(v.mob[`sled${m.n}`], "park:lean", 0);
    prop(v.mob[`team${m.n}`], "park:run", 0);
    prop(v.mob[`team${m.n}`], "park:act", 0);
  }
  v.pen.s = v.pen.v = 0;
  showPenguin(th, v, 0);
  v.slots = [0, 1].map(() => DASH.slots.map(newSlot));
  showSlots(v);
  v.still = true;
}
function showPenguin(th, v, act) {
  const p = dashAt(2, v.pen.s);
  move(th, v.mob.penguin, p[0], p[1], p[2], p[3]);
  prop(v.mob.penguin, "park:act", act);
  prop(v.mob.penguin, "park:pitch", clamp(p[4], -60, 60), 0.6);
  return p;
}
const dashPlayers = (v) => [...dashOpt.players(v).values()];
const mobAt = (e) => (valid(e) ? e.location : { x: 0, y: -100, z: 0 });
function bark(v, n, what = "bark", up = 1) {
  play(mobAt(v.mob[`team${n}`]), SOUNDS[what], up * rand(0.94, 1.08));
}

function startRace(th, v) {
  v.phase = "count";
  v.t = 0;
  v.order = [];
  v.nr = Math.random() < DASH.NAP[0];
  Object.assign(v.pen, { s: 0, v: 0, nap: -1, napAt: v.nr ? (DASH.laps - 1 + rand(0.15, 0.4)) * DASH.lap : -1, wave: rand(0, 6) });
  v.log = { key: "husky_sled", id: th.id, trip: v.trip, players: {}, order: v.order };
  for (const m of v.teams) {
    Object.assign(m, { s: 0, v: 0, off: 0, dogs: 0, want: 0, boost: 0, slow: 0, got: 0, heaps: 0, nb: 0, nh: 0, thought: -1, lap: 0, petted: 0, steer: new Steer(DASH.STEER) });
    prop(v.mob[`team${m.n}`], "park:act", 1);
    // whoever sits in front may be looking anywhere: turn them the way the sled goes
    for (const p of ridersOf(v.mob[`sled${m.n}`])) {
      try {
        p.setRotation({ x: 8, y: yawOf(th, dashAt(m.n, 0)[3]) });
      } catch {}
    }
  }
  v.mob.penguin && prop(v.mob.penguin, "park:act", 1);
}
/** What the one in front wants: -1 (left) .. 1 (right). */
function steering(th, v, m, front) {
  if (front) {
    // "straight on": from the sled to the middle of its lane a little way ahead
    const a = dashAt(m.n, m.s), b = dashAt(m.n, m.s + DASH.LOOK);
    const heading = yawOf(th, Math.atan2(-(b[0] - a[0]), b[2] - a[2]) / DEG);
    if (Math.abs(side(front, heading)) > 95) m.steer.value *= 0.85; // (looking somewhere else altogether)
    else m.steer.read(front, heading);
    return (m.want = m.steer.value);
  }
  // guests (and huskies who go alone) think once about everything that lies ahead
  if (m.nb < SLOTS * DASH.laps && m.thought !== m.nb && slotAt(m.nb) - m.s < 7.5) {
    m.thought = m.nb;
    const code = v.slots[m.n][m.nb % SLOTS];
    const good = sideOf(code, "b") || -sideOf(code, "h");
    m.want = Math.random() < DASH.GUEST ? good : pick([0, -good]);
  }
  return m.want;
}
function eaten(th, v, m, front) {
  m.got++;
  m.boost = now() + DASH.BOOST[1];
  m.slow = 0;
  const at = mobAt(v.mob[`team${m.n}`]);
  particle(OW(), FX.crumbs, { x: at.x, y: at.y + 0.7, z: at.z });
  play(at, SOUNDS.munch);
  bark(v, m.n, "yip");
  if (front) {
    actionBar(front, `${pick(SAYS.biscuit)} §r§7x${m.got}`);
    ding(front, "note.pling", 1 + Math.min(m.got, 14) * 0.06, 0.7);
  } else if (v.seats[m.n * 2]?.use?.phase === "seated") say0(v.seats[m.n * 2], SAYS.sled_g, 0.15);
}
function pooff(th, v, m) {
  m.heaps++;
  m.slow = now() + DASH.SLOW[1];
  m.boost = 0;
  const at = mobAt(v.mob[`sled${m.n}`]);
  particle(OW(), FX.poof, { x: at.x, y: at.y + 0.4, z: at.z });
  play(at, SOUNDS.poof);
  play(at, SOUNDS.poof2);
  for (const p of ridersOf(v.mob[`sled${m.n}`])) title(p, " ", SAYS.heap, 10);
  for (const i of [0, 1]) if (v.seats[m.n * 2 + i]?.use?.phase === "seated") say0(v.seats[m.n * 2 + i], SAYS.sled_heap, 0.3);
}
function stepTeam(th, v, m, T) {
  const riders = ridersOf(v.mob[`sled${m.n}`]);
  const front = riders[0];
  const finished = m.s >= GOAL - DASH.FIN;
  const want = finished ? 0 : steering(th, v, m, front);
  // the huskies go to the side, the sled follows them
  const most = DASH.SIDE / 20;
  m.dogs = clamp(m.dogs + clamp(want * DASH.off - m.dogs, -most, most), -DASH.off, DASH.off);
  const was = m.off;
  m.off += (m.dogs - m.off) * 0.22;
  // how fast
  const other = v.teams[1 - m.n];
  let fast = DASH.V * (T < m.boost ? DASH.BOOST[0] : T < m.slow ? DASH.SLOW[0] : 1) * (1 + clamp((other.s - m.s) * DASH.PULL[0], 0, DASH.PULL[1]));
  if (finished) fast = Math.min(fast, 0.5 + (GOAL - m.s) * 1.1);
  m.v += (fast - m.v) * 0.16;
  m.s = Math.min(GOAL, m.s + m.v / 20);
  const p = showTeam(th, v, m);
  prop(v.mob[`sled${m.n}`], "park:lean", clamp(-(m.off - was) * 130, -14, 14), 1); // (it leans the way it goes)
  prop(v.mob[`team${m.n}`], "park:run", m.s >= GOAL ? 0 : clamp(m.v / DASH.V, 0.25, 1.7), 0.08);
  // what lies there: the huskies' noses get the biscuits, the runners the snow
  const all = SLOTS * DASH.laps;
  const nose = m.s + p[5] + 0.4;
  while (m.nb < all && nose >= slotAt(m.nb)) {
    const i = m.nb % SLOTS;
    const where = sideOf(v.slots[m.n][i], "b");
    if (where && Math.abs(where * DASH.off - m.dogs) < DASH.CATCH) {
      v.slots[m.n][i] = without(v.slots[m.n][i], "b");
      eaten(th, v, m, front);
      showSlots(v);
    }
    m.nb++;
  }
  while (m.nh < all && m.s + 0.6 >= slotAt(m.nh)) {
    const i = m.nh % SLOTS;
    const where = sideOf(v.slots[m.n][i], "h");
    if (where && Math.abs(where * DASH.off - m.off) < DASH.CATCH) {
      v.slots[m.n][i] = without(v.slots[m.n][i], "h");
      pooff(th, v, m);
      showSlots(v);
    }
    m.nh++;
  }
  // (new things for the next round)
  m.laid ??= 0;
  while (m.laid + SLOTS < all && m.s >= slotAt(m.laid) + DASH.REFILL) {
    v.slots[m.n][m.laid % SLOTS] = newSlot();
    m.laid++;
    showSlots(v);
  }
  const lap = Math.floor((m.s + DASH.FIN) / DASH.lap);
  if (lap > m.lap) {
    m.lap = lap;
    if (lap < DASH.laps) for (const q of riders) {
      title(q, " ", SAYS.lap[lap], 24);
      ding(q, ...SOUNDS.go);
    }
    else crossed(v, m.n);
  }
  if (T % 4 === m.n * 2 && m.v > 1.5) particle(OW(), FX.dust, pt(th, p[0], p[1] + 0.1, p[2]));
  if (T % 12 === m.n * 5) play(pt(th, p[0], p[1], p[2]), SOUNDS.swish);
  if (T % 74 === m.n * 31) bark(v, m.n, "pant");
  if (T % 170 === 40 + m.n * 60) for (const i of [0, 1]) if (v.seats[m.n * 2 + i]?.use?.phase === "seated") say0(v.seats[m.n * 2 + i], SAYS.sled_g, 0.3);
  if (front && v.log) {
    if (T % 4 === 0 && T >= m.boost - DASH.BOOST[1] + 12) actionBar(front, `${steerBar(want)}   §r§6${m.got} biscuits`);
    const l = front.location;
    (v.log.players[front.name] ??= []).push([v.t, r3(l.x), r3(l.y), r3(l.z), m.n, r3(m.s), r3(m.off), r3(want), m.got, m.heaps]);
  }
}
function crossed(v, who) {
  if (v.order.includes(who)) return;
  v.order.push(who);
  if (v.order.length === 1) {
    play(mobAt(v.mob[who === 2 ? "penguin" : `sled${who}`]), SOUNDS.win);
    particle(OW(), FX.confetti, mobAt(v.mob[who === 2 ? "penguin" : `sled${who}`]));
  }
}
function stepPenguin(th, v, T) {
  const b = v.pen;
  if (b.napAt > 0 && b.s >= b.napAt) {
    b.napAt = -1;
    b.nap = T + DASH.NAP[1];
    for (const p of dashPlayers(v)) actionBar(p, SAYS.nap);
    play(mobAt(v.mob.penguin), SOUNDS.snore);
  }
  const asleep = T < b.nap;
  const lead = Math.max(v.teams[0].s, v.teams[1].s);
  const done = b.s >= GOAL - DASH.FIN;
  let fast = asleep ? 0 : DASH.V * (0.98 + 0.12 * Math.sin(T / 37 + b.wave)) * (1 + clamp((lead - b.s) * 0.025, -0.08, 0.16));
  if (done) fast = Math.min(fast, 0.5 + (GOAL - b.s) * 1.1);
  b.v += (fast - b.v) * 0.16;
  b.s = Math.min(GOAL, b.s + b.v / 20);
  const p = showPenguin(th, v, b.s >= GOAL ? 0 : asleep ? 2 : 1);
  if (b.s >= GOAL - DASH.FIN) crossed(v, 2);
  if (T % 6 === 0 && b.v > 1.5) particle(OW(), FX.dust, pt(th, p[0], p[1] + 0.1, p[2]));
}
function treat(th, v) {
  v.phase = "treat";
  v.t = 0;
  for (const m of v.teams) {
    prop(v.mob[`team${m.n}`], "park:act", 2);
    const rank = Math.max(0, v.order.indexOf(m.n));
    for (const p of ridersOf(v.mob[`sled${m.n}`])) {
      title(p, ...SAYS.place[rank], 50);
      ding(p, ...SOUNDS[rank ? "tada" : "win"]);
      actionBar(p, `${SAYS.treat} §6${m.got}`);
    }
    bark(v, m.n);
    for (const i of [0, 1]) if (v.seats[m.n * 2 + i]?.use?.phase === "seated") say0(v.seats[m.n * 2 + i], SAYS.sled_end, 0.5);
  }
}
function endRace(th, v) {
  const spots = [...DASH.exit];
  for (const m of v.teams) {
    const e = v.mob[`sled${m.n}`];
    for (const p of ridersOf(e)) {
      v.again.set(p.id, now() + SK.AGAIN);
      putAt(th, e, p, spots.shift() ?? DASH.exit[0], 0);
      actionBar(p, pick(SAYS.off));
    }
    m.laid = undefined;
  }
  v.running = false;
  v.done++;
  v.log.got = v.teams.map((m) => m.got);
  v.log.heaps = v.teams.map((m) => m.heaps);
  playerLogs.husky_sled = v.log;
  restDash(th, v);
}
addBrain("husky_sled", {
  start: (th, def, g) => guestStart(th, dashOpt, g),
  step: (th, def, g) => guestStep(th, def, dashOpt, dashRt(th), g),
  stop: (th, def, g) => leaveSeat(dashRt(th), g),
  tick(th, def, T) {
    const v = dashRt(th);
    if (!find(th, v, DASH_MOBS)) return;
    if (!v.running) {
      if (!v.still) restDash(th, v);
      for (const m of v.teams) {
        prop(v.mob[`team${m.n}`], "park:act", T < m.petted ? 3 : 0);
        if ((T + th.id * 11) % 320 === m.n * 140) bark(v, m.n, pick(["pant", "whine", "yip"]));
      }
      if ((T + th.id) % EVERY === 0 && waiting(dashOpt, v)) startRace(th, v);
      return;
    }
    v.t++;
    if (v.phase === "count") {
      const n = (v.t - 1) / DASH.COUNT;
      const all = dashPlayers(v);
      if (v.t === 2) for (const p of all) actionBar(p, SAYS.sled_how);
      if (n < 3 && Number.isInteger(n)) {
        for (const p of all) title(p, SAYS.count[n], SAYS.teams.join(" - "), 12);
        play(mobAt(v.mob.sled0), SOUNDS.tick, 1 + n * 0.12);
      }
      if (n >= 3) {
        v.phase = "race";
        v.t = 0;
        for (const p of all) title(p, SAYS.go, SAYS.go2, 16);
        play(mobAt(v.mob.sled0), SOUNDS.go);
        for (const k of [0, 1]) system.runTimeout(() => valid(v.mob?.[`team${k}`]) && bark(v, k), k * 5);
      }
      return;
    }
    if (v.phase === "race") {
      for (const m of v.teams) if (m.s < GOAL) stepTeam(th, v, m, T);
      if (v.pen.s < GOAL) stepPenguin(th, v, T);
      // (a sled that is home already waits; its huskies sit down)
      for (const m of v.teams) if (m.s >= GOAL) prop(v.mob[`team${m.n}`], "park:act", T < m.petted ? 3 : 0);
      if (v.teams.every((m) => m.s >= GOAL) && v.pen.s >= GOAL) treat(th, v);
      return;
    }
    if (v.t % 14 === 0) for (const n of [0, 1]) play(mobAt(v.mob[`team${n}`]), SOUNDS.munch, rand(0.9, 1.15));
    if (v.t >= DASH.TREAT) endRace(th, v);
  },
  setup(th) {
    const v = dashRt(th);
    const at = (lane, more = 0) => dashAt(lane, more);
    const wants = [["goodies", IDS.goodies, GOODIES_AT, 0, {}]];
    for (const n of [0, 1]) {
      const p = at(n);
      const d = at(n, p[5]);
      wants.push([`sled${n}`, IDS.sled, p.slice(0, 3), p[3], { "park:colour": n }], [`team${n}`, IDS.team, d.slice(0, 3), d[3], { "park:colour": n }]);
    }
    const p = at(2);
    wants.push(["penguin", IDS.penguin, p.slice(0, 3), p[3], {}]);
    if (keep(th, wants)) v.mob = undefined;
  },
  cleanup(th) {
    const v = dashRt(th);
    find(th, v, DASH_MOBS);
    for (const n of [0, 1]) for (const p of ridersOf(v.mob[`sled${n}`])) putAt(th, v.mob[`sled${n}`], p, DASH.exit[n], 180);
  },
});

// ---------------------------------------------------------------- tap a husky
const thingOf = (e) => {
  const tag = e.getTags().find((t) => t.startsWith("park_t"));
  return tag && thingById(Number(tag.slice(6)));
};
const lastTap = new Map(); // player id -> tick (a tap can come in more than one way at once)
function pet(e, player) {
  if (!valid(e) || e.typeId !== IDS.team || player?.typeId !== "minecraft:player") return;
  if (now() - (lastTap.get(player.id) ?? -100) < SK.TAP_REST) return;
  lastTap.set(player.id, now());
  try {
    const th = thingOf(e);
    if (!th?.built) return;
    const v = dashRt(th);
    const n = e.hasTag("park_m_team1") ? 1 : 0;
    // which of the two: the one on the player's side (0 runs on the left)
    const q = toLocal(th, e.location), p = toLocal(th, player.location);
    const yaw = e.getRotation().y - th.f * 90;
    const left = (p.x - q.x) * Math.cos(yaw * DEG) + (p.z - q.z) * Math.sin(yaw * DEG) > 0;
    v.teams[n].petted = now() + 44;
    v.pets = (v.pets ?? 0) + 1;
    const at = e.location;
    for (let i = 0; i < 4; i++) particle(OW(), FX.heart, { x: at.x + rand(-0.6, 0.6), y: at.y + rand(1, 1.6), z: at.z + rand(-0.6, 0.6) });
    bark(v, n, pick(["yip", "whine", "bark"]));
    actionBar(player, `§d${pick(SAYS.pet_say).replace("%s", SAYS.pet[n][left ? 0 : 1])}`);
  } catch (err) {
    console.warn(`[park] husky tap: ${err}`);
  }
}
world.afterEvents.playerInteractWithEntity.subscribe((ev) => pet(ev.target, ev.player));
world.afterEvents.entityHitEntity.subscribe((ev) => pet(ev.hitEntity, ev.damagingEntity));
world.afterEvents.dataDrivenEntityTrigger.subscribe((ev) => {
  if (ev.eventId !== TAPPED) return;
  const e = ev.entity;
  system.run(() => {
    if (!valid(e)) return;
    pet(e, world.getAllPlayers().filter((p) => p.dimension.id === e.dimension.id).sort((a, b) => dist2(a.location, e.location) - dist2(b.location, e.location))[0]);
  });
});

// ================================================================================== Snowflake Flyer
const F = FLYER;
const SEATS = F.angles.length;
const LAST = F.rows.length - 1;
const TOP = Math.max(...F.rows.map((r) => r[1]));
/** Where chair i is (the top of its seat): thing's own x, y, z, yaw, swing, length of its chains. own -1..1: what its rider wants.
 *  (The same sums as flyer_seat in tools/park/winter_sky_models.py.) */
function seatOf(k, i, own = 0) {
  const [spin, up, swing, free] = F.rows[Math.min(k, LAST)];
  const q = own > 0 ? F.UP : F.DOWN;
  const th = swing + free * Math.abs(own) * q[0];
  const L = F.L + free * Math.abs(own) * q[1];
  const b = spin + F.angles[i];
  const r = F.r + L * Math.sin(th * DEG);
  return [F.centre[0] + r * Math.cos(b * DEG), F.rest + F.L + up - L * Math.cos(th * DEG), F.centre[1] + r * Math.sin(b * DEG), wrap(b), th, L];
}
const FLY_MOBS = ["flake", ...F.angles.map((_, i) => `c${i}`)];
function flyRt(th) {
  const r = rt(th);
  r.fly ??= { ...newBoard(SEATS), k: 0, own: new Array(SEATS).fill(0), riding: new Map(), glitter: 0 };
  return r.fly;
}
const flyOpt = {
  queue: F.queue, wait: SAYS.fly_wait,
  legs: (i) => F.legs[i],
  at(th, v, i) {
    const [x, y, z, yaw] = seatOf(v.running ? v.k : 0, i, v.own[i]);
    return { pos: pt(th, x, y, z), yaw: yawOf(th, yaw) };
  },
  players(v) {
    const out = new Map();
    for (let i = 0; i < SEATS; i++) {
      const p = ridersOf(v.mob?.[`c${i}`])[0];
      if (p) out.set(i, p);
    }
    return out;
  },
  hello: (p) => actionBar(p, SAYS.fly_on),
};
function showFlake(th, v, k) {
  const row = F.rows[Math.min(k, LAST)];
  move(th, v.mob.flake, F.centre[0] + F.off[0], F.rest + F.L + row[1] + F.off[1], F.centre[1] + F.off[2], 0);
  prop(v.mob.flake, "park:spin", row[0]);
}
function showChair(th, v, k, i) {
  const [x, y, z, yaw, swing, len] = seatOf(k, i, v.own[i]);
  const e = v.mob[`c${i}`];
  move(th, e, x, y, z, yaw);
  prop(e, "park:swing", clamp(swing, -10, 70), k ? 0.4 : 0);
  prop(e, "park:len", clamp(len, 1, 6), k ? 0.02 : 0);
}
function restFly(th, v) {
  v.k = 0;
  v.own.fill(0);
  showFlake(th, v, 0);
  for (let i = 0; i < SEATS; i++) showChair(th, v, 0, i);
  v.still = true;
}
function gotOff(th, v, p) {
  v.again.set(p.id, now() + SK.AGAIN);
  try {
    if (toLocal(th, p.location).y > SK.SAFE_FALL) floatDown(p);
  } catch {}
}
function startFlight(th, v, players) {
  v.k = 0;
  v.own.fill(0);
  v.riding = players;
  v.note = 0;
  v.noteAt = 10;
  v.topped = false;
  v.log = { key: "snow_flyer", id: th.id, trip: v.trip, players: {} };
  play(W(th, F.platform), SOUNDS.wheee);
  for (const p of players.values()) actionBar(p, SAYS.fly_go);
}
function stepFlight(th, v, T) {
  v.k++;
  const row = F.rows[Math.min(v.k, LAST)];
  showFlake(th, v, v.k);
  const middle = pt(th, F.centre[0], F.rest + F.L + row[1], F.centre[1]);
  for (const [i, p] of [...v.riding]) {
    if (valid(p) && ridersOf(v.mob[`c${i}`])[0]?.id === p.id) continue;
    v.riding.delete(i); // got off on the way
    if (valid(p)) gotOff(th, v, p);
  }
  for (let i = 0; i < SEATS; i++) {
    const p = v.riding.get(i);
    const guest = v.seats[i]?.use?.phase === "seated";
    const wish = p ? lift(p, { dead: 7, full: 38 }) : guest ? 0.75 * Math.sin(T / 34 + i * 1.9) : 0;
    v.own[i] += (wish - v.own[i]) * F.WISH;
    showChair(th, v, v.k, i);
    if (!p) continue;
    if (row[3] > 0.5 && v.k % 4 === 0 && v.k % 200 > 60) actionBar(p, steerBar(v.own[i], SAYS.low, SAYS.high));
    const l = p.location;
    (v.log.players[p.name] ??= []).push([v.k, r3(l.x), r3(l.y), r3(l.z), i, r3(v.own[i])]);
  }
  // the tune goes round and round
  if (v.k >= v.noteAt && v.k < LAST - 20) {
    const [, tone] = F.tune[v.note % F.tune.length];
    play(middle, SOUNDS.chime, 2 ** (tone / 12));
    v.note++;
    v.noteAt += F.tune[v.note % F.tune.length][0] || 16;
  }
  if (row[1] > TOP * 0.93) {
    if (!v.topped) {
      v.topped = true;
      for (const p of v.riding.values()) title(p, ...SAYS.fly_top, 40);
      play(middle, SOUNDS.twinkle);
      for (const g of v.seats) if (g?.use?.phase === "seated") say0(g, SAYS.fly_glitter, 0.45);
    }
    if (v.k % 8 === 0) {
      particle(OW(), FX.glitter, { x: middle.x, y: middle.y + 1.6, z: middle.z });
      v.glitter++;
    }
    if (v.k % 60 === 0) play(middle, SOUNDS.bell, rand(1, 1.5));
  }
  if (v.k % 110 === 70) for (const g of v.seats) if (g?.use?.phase === "seated") say0(g, SAYS.fly_g, 0.35);
  if (v.k < LAST) return;
  v.running = false;
  v.done++;
  let n = 0;
  for (const [i, p] of v.riding) {
    v.again.set(p.id, now() + SK.AGAIN);
    putAt(th, v.mob[`c${i}`], p, [F.platform[0] + [0, -1.2, 1.2, -2.4, 2.4][n++ % 5], F.platform[1], F.platform[2]], 0);
    actionBar(p, pick(SAYS.fly_off));
    ding(p, ...SOUNDS.tada);
  }
  v.riding = new Map();
  playerLogs.snow_flyer = v.log;
  restFly(th, v);
}
/** Anybody falling from up high inside the ride's squares floats down. */
function watchFalls(th, def) {
  const r = rectOf(th, def, 2);
  for (const p of world.getAllPlayers()) {
    try {
      const l = p.location;
      if (p.dimension.id !== "minecraft:overworld" || l.x < r.x0 || l.x > r.x1 + 1 || l.z < r.z0 || l.z > r.z1 + 1) continue;
      if (l.y > th.y + SK.SAFE_FALL && l.y < th.y + def.high + 6 && !p.isOnGround && !ridingOn(p) && p.getVelocity().y < -0.25) floatDown(p);
    } catch {}
  }
}
addBrain("snow_flyer", {
  start: (th, def, g) => guestStart(th, flyOpt, g),
  step: (th, def, g) => guestStep(th, def, flyOpt, flyRt(th), g),
  stop: (th, def, g) => leaveSeat(flyRt(th), g),
  tick(th, def, T) {
    const v = flyRt(th);
    if (T % 2 === 0) watchFalls(th, def);
    if (!find(th, v, FLY_MOBS)) return;
    if (v.running) return stepFlight(th, v, T);
    if (!v.still) restFly(th, v);
    if ((T + th.id) % EVERY !== 0) return;
    const players = waiting(flyOpt, v);
    if (players) startFlight(th, v, players);
  },
  setup(th) {
    const v = flyRt(th);
    const wants = [["flake", IDS.flake, [F.centre[0] + F.off[0], F.rest + F.L + F.off[1], F.centre[1] + F.off[2]], 0, {}]];
    for (let i = 0; i < SEATS; i++) {
      const [x, y, z, yaw] = seatOf(0, i);
      wants.push([`c${i}`, IDS.chair, [x, y, z], yaw, { "park:colour": (i >> 1) % F.colours }]);
    }
    if (keep(th, wants)) v.mob = undefined;
  },
  cleanup(th) {
    const v = flyRt(th);
    find(th, v, FLY_MOBS);
    for (const [i, p] of flyOpt.players(v)) {
      eject(v.mob[`c${i}`], p);
      gotOff(th, v, p);
    }
  },
});

// a ride that is moving can't be got into (and not again at once after a ride)
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const e = ev.target;
  if (e.typeId !== IDS.sled && e.typeId !== IDS.chair) return;
  const p = ev.player;
  const th = thingOf(e);
  const v = th && (rt(th).dash ?? rt(th).fly);
  if (!v || (!v.running && now() >= (v.again.get(p.id) ?? 0))) return;
  ev.cancel = true;
  if (v.running) system.run(() => actionBar(p, SAYS.busy));
});

// ================================================================================== for tests
// sky <id>: a ride's state now
addDebugCommand("sky", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && defOf(th);
  const base = (v) => ({ running: v.running, trip: v.trip, count: v.count, done: v.done, still: v.still, seats: v.seats.map((g) => (g ? g.use?.phase ?? "?" : 0)), mobs: Object.values(v.mob ?? {}).map((e) => (valid(e) ? e.id : null)) });
  if (def?.brain === "husky_sled") {
    const v = dashRt(th);
    return reply({ ...base(v), phase: v.phase, order: v.order, pets: v.pets ?? 0, slots: v.slots, pen: [r3(v.pen.s), T0(v.pen.nap)], goal: r3(GOAL),
      teams: v.teams.map((m) => ({ s: r3(m.s), off: r3(m.off), got: m.got, heaps: m.heaps, nb: m.nb, nh: m.nh })), riding: [...dashOpt.players(v)].map(([i, p]) => [i, p.name]) });
  }
  if (def?.brain === "snow_flyer") {
    const v = flyRt(th);
    return reply({ ...base(v), k: v.k, last: LAST, glitter: v.glitter, own: v.own.map(r3), riding: [...flyOpt.players(v)].map(([i, p]) => [i, p.name]) });
  }
  reply(null);
});
const T0 = (t) => (t > now() ? t - now() : 0);
// skylog <key> <from> <n> [player]: the last whole ride of a player; skyguest <key> <from> <n>: of a guest  (n = 0 pins the newest one)
const pinned = {};
addDebugCommand("skylog", (player, words) => {
  if (!Number(words[2])) pinned[words[0]] = playerLogs[words[0]];
  const L = pinned[words[0]];
  if (!L) return reply(null);
  const rows = (words[3] ? L.players[words[3]] : Object.values(L.players)[0]) ?? [];
  const from = Number(words[1]) || 0;
  reply({ id: L.id, trip: L.trip, order: L.order, got: L.got, heaps: L.heaps, who: Object.keys(L.players), n: rows.length, rows: rows.slice(from, from + (Number(words[2]) || 0)) });
});
const pinnedGuest = {};
addDebugCommand("skyguest", (player, words) => {
  if (!Number(words[2])) pinnedGuest[words[0]] = guestLogs[words[0]];
  const L = pinnedGuest[words[0]];
  const from = Number(words[1]) || 0;
  reply(L ? { id: L.id, phases: L.phases, n: L.samples.length, samples: L.samples.slice(from, from + (Number(words[2]) || 0)) } : null);
});
