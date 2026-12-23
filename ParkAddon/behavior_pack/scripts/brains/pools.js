// What guests do in the pools of tools/park/things/pools.py:
//   "lanes"  the Swimming Pool: grown-ups (and some kids) climb down a ladder and swim lengths along a lane, round and
//            round like real lap swimmers (out on one side of the lane, back on the other); kids splash in the
//            shallow end
//   "dive"   the Diving Pool: wait on the deck, climb the tower, walk out along the board, bounce, jump in an arc,
//            SPLASH, swim to a ladder and climb out (one guest on the tower at a time)
//   "tub"    the Hot Tub: step over the rim, sit on a seat under the water, relax, step out again
//   "waves"  the Wave Pool: wade in from the beach or swim out; every so often the horn blows and waves roll in
//            (a wave mob slides along the pool, foam along its top); guests bob up and jump the waves, and a
//            player in the water gets a push toward the beach
// Every number comes from the thing's own table entry (def.*). Points are in the thing's own squares (x across,
// y up from the ground, z front to back); pt(th, x, y, z) turns them into world points.
import { system, world } from "@minecraft/server";
import { OW, rand, randInt, particle, sound, turn } from "../util.js";
import { PARTICLES } from "../park_table.js";
import { thingById, defOf } from "../state.js";
import { pt, yawOf } from "../build.js";
import { setPose, glide, face, place, yawTo } from "../people.js";
import { addBrain, rt, backToEntrance, cheer, mobNamed, spawnMob } from "../rides.js";
import { addDebugCommand, reply } from "../commands.js";

const now = () => system.currentTick;
const WAVE_ID = "park:wave";
const FOAM = "park:foam";

// ------------------------------------------------------------------------------- a guest's plan: moves done in turn
const go = (p, pose = "walk", speed) => ({ k: "go", p, pose, speed });
const faceTo = (yaw, pose) => ({ k: "face", yaw, pose });
const wait = (ticks, pose, yaw) => ({ k: "wait", ticks, pose, yaw });
const call = (fn) => ({ k: "fn", fn });

/** Do the guest's plan (g.use.plan) a tick at a time. -> true when it is all done */
function runPlan(th, g) {
  const plan = g.use.plan;
  while (plan.length) {
    const m = plan[0];
    if (!doMove(th, g, m)) return false;
    plan.shift();
    if (m.k === "go") return false; // one step a tick: the next move starts next tick
  }
  return true;
}
function doMove(th, g, m) {
  switch (m.k) {
    case "go":
      setPose(g, m.pose);
      return glide(g, pt(th, ...m.p), m.speed);
    case "face":
      if (m.pose) setPose(g, m.pose);
      face(g, yawOf(th, m.yaw));
      return true;
    case "wait":
      if (m.until === undefined) {
        m.until = now() + m.ticks;
        if (m.pose) setPose(g, m.pose);
        if (m.yaw !== undefined) face(g, yawOf(th, m.yaw));
      }
      return now() >= m.until;
    case "fn":
      return m.fn(g, m);
  }
  return true;
}
const goTicks = (def) => Math.round(rand(def.time[0], def.time[1]) * 20);

// ------------------------------------------------------------------------------- places held by one guest at a time
function slots(th) {
  const r = rt(th);
  r.slots ??= new Map();
  for (const [k, who] of r.slots) if (!r.riders.has(who)) r.slots.delete(k); // left over from a guest who was taken away
  return r.slots;
}
const freeOf = (th, keys) => {
  const s = slots(th);
  return keys.filter((k) => !s.has(k));
};
const take = (th, g, key) => slots(th).set(key, g);
function release(th, g, key) {
  const s = rt(th).slots;
  if (!s) return;
  for (const [k, who] of s) if (who === g && (key === undefined || k === key)) s.delete(k);
}
const pickOf = (list) => list[Math.floor(Math.random() * list.length)];
const nearest = (list, x) => list.reduce((a, b) => (Math.abs(b - x) < Math.abs(a - x) ? b : a));
/** Who has been on a thing (tests): how many, how many kids. */
function note(th, g) {
  const r = rt(th);
  r.log ??= { n: 0, kids: 0 };
  r.log.n++;
  if (g.kid) r.log.kids++;
}

/** A world point as a thing's own point. */
export function toLocal(th, p) {
  const [a, b] = turn(p.x - th.x - 0.5, p.z - th.z - 0.5, (4 - th.f) & 3);
  return { x: a + 0.5, y: p.y - th.y, z: b + 0.5 };
}

// ------------------------------------------------------------------------------- "lanes": the Swimming Pool
const laneKeys = (def) => def.lanes.flatMap((_, i) => [`L${i}.0`, `L${i}.1`]);
const shallowKeys = (def) => def.shallow.map((_, i) => `S${i}`);

function swimPlan(th, def, g, key) {
  const [i, k] = key.slice(1).split(".").map(Number);
  const zc = def.lanes[i];
  const [x0, x1] = def.ends;
  const y = def.swim_y;
  const v = def.swim_speed;
  // circle swimming: out along one side of the lane (z - side, toward +x), back along the other (z + side)
  const corners = [[x1, zc - def.lane_side], [x1, zc + def.lane_side], [x0, zc + def.lane_side], [x0, zc - def.lane_side]];
  let c = k === 0 ? 3 : 1; // the corner it starts at (k 0: the west end going east; k 1: the east end going west)
  const start = corners[c];
  const lx = nearest(def.ladders, start[0]);
  const lz = def.ladder_z;
  const plan = [
    go([lx, 1, 0.6]),
    go([lx, 1, lz], "walk", 1.2),
    faceTo(180, "climb"), // turn round and climb down the ladder, facing the wall
    go([lx, y, lz], "climb", 1.0),
    go([start[0], y, start[1]], "swim", v),
    call((g2) => (cheer(def, g2), true)),
  ];
  const lengths = randInt(def.laps[0], def.laps[1]);
  for (let n = 0; n < lengths; n++) {
    c = (c + 1) % 4; // along the lane
    plan.push(go([corners[c][0], y, corners[c][1]], "swim", v));
    c = (c + 1) % 4; // across at the end: the turn
    plan.push(go([corners[c][0], y, corners[c][1]], "swim", v * 0.6));
  }
  plan.push(go([lx, y, lz], "swim", v), faceTo(180, "climb"), go([lx, 1.0, lz], "climb", 1.0), go([lx, 1, 0.6]));
  return plan;
}

function splashPlan(th, def, g, key) {
  const s = def.shallow[Number(key.slice(1))];
  const sx = nearest(def.steps, s[0]);
  return [
    go([sx, 1, 0.6]),
    go([sx, 0.5, 1.5]),
    go(s),
    call((g2) => (cheer(def, g2), true)),
    wait(goTicks(def), "splash", rand(-60, 60)),
    go([sx, 0.5, 1.5]),
    go([sx, 1, 0.6]),
  ];
}

addBrain("lanes", {
  room(th, def, g) {
    if (rt(th).riders.size >= def.cap) return false;
    return freeOf(th, laneKeys(def)).length > 0 || (g.kid && freeOf(th, shallowKeys(def)).length > 0);
  },
  start(th, def, g) {
    note(th, g);
    const lanes = freeOf(th, laneKeys(def));
    const shallow = freeOf(th, shallowKeys(def));
    const splash = g.kid && shallow.length && (!lanes.length || Math.random() < 0.6);
    const key = pickOf(splash ? shallow : lanes);
    take(th, g, key);
    g.use = { key, plan: splash ? splashPlan(th, def, g, key) : swimPlan(th, def, g, key) };
  },
  step(th, def, g) {
    if (!runPlan(th, g)) return false;
    return backToEntrance(th, def, g);
  },
  stop(th, def, g) {
    release(th, g);
  },
});

// ------------------------------------------------------------------------------- "dive": the Diving Pool
const queueKeys = (def) => def.queue.map((_, i) => `Q${i}`);

function bounce(th, def) {
  return call((g, m) => {
    m.t = (m.t ?? 0) + 1;
    const e = pt(th, ...def.board_end);
    place(g, { x: e.x, y: e.y + 0.32 * Math.abs(Math.sin((m.t * Math.PI) / 10)), z: e.z });
    setPose(g, "happy");
    if (m.t % 10 === 1) sound(OW(), "random.pop", e, { volume: 0.5, pitch: 0.55 + m.t / 60 });
    return m.t >= 30;
  });
}

function jump(th, def) {
  // up off the board (def.jump_high blocks), then falling (def.gravity blocks a second each second) into the water,
  // moving out over the pool at the speed that lands it on def.land
  return call((g, m) => {
    const G = def.gravity;
    if (m.t === undefined) {
      m.t = 0;
      m.a = pt(th, ...def.board_end);
      m.b = pt(th, ...def.land);
      m.v = Math.sqrt(2 * G * def.jump_high);
      m.n = ((m.v + Math.sqrt(m.v * m.v + 2 * G * (m.a.y - m.b.y))) / G) * 20; // ticks in the air (and water)
      if (rt(th).tower === g) rt(th).tower = null; // the next diver may climb up
      cheer(def, g, 0.8);
    }
    m.t = Math.min(m.t + 1, m.n);
    const s = m.t / 20;
    const u = m.t / m.n;
    const surf = th.y + def.surface;
    const p = {
      x: m.a.x + (m.b.x - m.a.x) * u,
      y: m.a.y + m.v * s - (G * s * s) / 2,
      z: m.a.z + (m.b.z - m.a.z) * u,
    };
    if (g.pos.y > surf && p.y <= surf) {
      const dim = OW();
      const at = { x: p.x, y: surf + 0.1, z: p.z };
      particle(dim, PARTICLES.splash, at);
      particle(dim, PARTICLES.splash, { x: at.x, y: at.y + 0.2, z: at.z });
      particle(dim, FOAM, at);
      sound(dim, "random.splash", at, { volume: 0.9 });
    }
    place(g, p, g.yaw);
    setPose(g, p.y > surf ? "happy" : "swim");
    return m.t >= m.n;
  });
}

function divePlan(th, def, g) {
  const y = def.swim_y;
  const ex = pickOf(def.exits);
  const ez = def.exit_z;
  return [
    go(def.foot),
    faceTo(0, "climb"),
    go(def.top, "climb", 1.1),
    go(def.platform, "walk", 1.2),
    go(def.board_end, "walk", 1.0),
    wait(8, "look", 0),
    bounce(th, def),
    jump(th, def),
    go([def.land[0], y, def.land[2] + 0.3], "swim", 1.5),
    go([ex, y, ez], "swim", 1.3),
    faceTo(180, "climb"),
    go([ex, 1.0, ez], "climb", 1.1),
    go([ex, 1, 2.5]),
    go([ex, 1, 0.6]),
  ];
}

addBrain("dive", {
  room(th, def, g) {
    return rt(th).riders.size < def.cap && freeOf(th, queueKeys(def)).length > 0;
  },
  start(th, def, g) {
    note(th, g);
    const key = pickOf(freeOf(th, queueKeys(def)));
    take(th, g, key);
    const spot = def.queue[Number(key.slice(1))];
    g.use = { key, stage: "queue", plan: [go(spot), faceTo(0, "look")] };
  },
  step(th, def, g) {
    const u = g.use;
    const r = rt(th);
    if (u.stage === "queue") {
      if (!runPlan(th, g)) return false;
      if (r.tower && r.tower !== g && r.riders.has(r.tower)) return false; // somebody is up there: wait a bit
      r.tower = g;
      release(th, g, u.key);
      u.stage = "dive";
      u.plan = divePlan(th, def, g);
    }
    if (u.stage === "dive") {
      if (!runPlan(th, g)) return false;
      u.stage = "home";
    }
    return backToEntrance(th, def, g);
  },
  stop(th, def, g) {
    release(th, g);
    if (rt(th).tower === g) rt(th).tower = null;
  },
});

// ------------------------------------------------------------------------------- "tub": the Hot Tub
const seatKeys = (def) => def.seats.map((_, i) => `T${i}`);

addBrain("tub", {
  room(th, def, g) {
    return rt(th).riders.size < def.cap && (def.who !== "grownups" || !g.kid) && freeOf(th, seatKeys(def)).length > 0;
  },
  start(th, def, g) {
    note(th, g);
    const key = pickOf(freeOf(th, seatKeys(def)));
    take(th, g, key);
    const seat = def.seats[Number(key.slice(1))];
    const mid = [def.size[0] / 2, seat.at[1], def.size[1] / 2];
    g.use = {
      key,
      plan: [
        ...seat.path.map((p) => go(p, "walk", 1.6)),
        go(seat.at, "walk", 1.2),
        call((g2) => {
          setPose(g2, "sit");
          face(g2, yawTo(pt(th, ...seat.at), pt(th, ...mid)));
          cheer(def, g2);
          return true;
        }),
        wait(goTicks(def), "sit"),
        ...[...seat.path].reverse().map((p) => go(p, "walk", 1.6)),
      ],
    };
  },
  step(th, def, g) {
    if (!runPlan(th, g)) return false;
    return backToEntrance(th, def, g);
  },
  stop(th, def, g) {
    release(th, g);
  },
});

// ------------------------------------------------------------------------------- "waves": the Wave Pool
const wadeKeys = (def) => def.wade.map((_, i) => `W${i}`);
const floatKeys = (def) => def.float.map((_, i) => `F${i}`);
const restAt = (def) => [def.wave_mid, -1.2, def.wave_from];

function waveOf(th, def) {
  const r = rt(th);
  r.w ??= { next: now() + def.wave_first * 20, set: null, crest: null, sets: 0 };
  return r.w;
}
/** How high a guest at the thing's own z is lifted by the wave going past now. */
function bobAt(th, def, z) {
  const c = rt(th).w?.crest;
  if (c === null || c === undefined) return 0;
  const d = z - c;
  return def.bob * Math.exp(-(d * d) / 0.9);
}
function waveMob(th) {
  const r = rt(th);
  if (!r.waveMob?.isValid) r.waveMob = mobNamed(th, "wave");
  return r.waveMob;
}
function showWave(th, def, up, at) {
  const e = waveMob(th);
  if (!e) return;
  try {
    if (e.getProperty("park:up") !== up) e.setProperty("park:up", up);
    e.teleport(pt(th, ...(at ?? restAt(def))), { rotation: { x: 0, y: yawOf(th, 180) } });
  } catch {}
}

function waveTick(th, def, T) {
  const w = waveOf(th, def);
  if (!w.set) {
    if (T < w.next) return;
    w.set = { k: 0, t0: T + 30, pushed: new Set() };
    w.sets++;
    sound(OW(), def.horn, pt(th, def.wave_mid, 2, def.size[1] - 1), { volume: 1.6 });
  }
  const s = w.set;
  if (T < s.t0) {
    w.crest = null;
    return;
  }
  const z = def.wave_from - (def.wave_speed * (T - s.t0)) / 20;
  const dim = OW();
  if (z <= def.wave_to) {
    // the wave breaks on the beach
    for (let x = 1.5; x < def.size[0] - 1; x += 2) particle(dim, FOAM, pt(th, x, 0.95, def.wave_to));
    sound(dim, "random.splash", pt(th, def.wave_mid, 1, def.wave_to), { volume: 0.7, pitch: 0.8 });
    s.k++;
    w.crest = null;
    if (s.k >= def.wave_count) {
      w.set = null;
      w.next = T + Math.round(rand(def.wave_every[0], def.wave_every[1]) * 20);
      showWave(th, def, false);
    } else s.t0 = T + Math.round(def.wave_gap * 20);
    return;
  }
  w.crest = z;
  if (T % 3 === 0) for (let x = 1.5; x < def.size[0] - 1; x += 2) particle(dim, FOAM, pt(th, x + rand(-0.4, 0.4), 0.95, z - 0.4));
  const y = z > 6 ? 0.15 : 0.15 - (6 - z) * 0.25; // the wave sinks as the water gets shallow
  showWave(th, def, true, [def.wave_mid, y, z]);
  // a player swimming in the pool is pushed toward the beach as the wave goes past
  if (T % 2 === 0) {
    const [dx, dz] = turn(0, -1, th.f);
    for (const p of world.getAllPlayers()) {
      try {
        if (p.dimension.id !== "minecraft:overworld") continue;
        const l = toLocal(th, p.location);
        if (l.x < 1 || l.x > def.size[0] - 1 || l.z < def.wave_to || l.z > def.size[1] - 1 || l.y < -3.5 || l.y > 1.6) continue;
        if (Math.abs(l.z - z) > 0.7 || s.pushed.has(`${p.id}:${s.k}`)) continue;
        s.pushed.add(`${p.id}:${s.k}`);
        p.applyKnockback({ x: dx * 0.7, z: dz * 0.7 }, 0.35);
      } catch {}
    }
  }
}

function stay(th, def, spot, swimmer) {
  return call((g, m) => {
    const T = now();
    m.until ??= T + goTicks(def);
    const base = pt(th, ...spot);
    const up = bobAt(th, def, spot[2]);
    place(g, { x: base.x, y: base.y + up, z: base.z });
    if (m.yaw === undefined) {
      m.yaw = true;
      face(g, yawOf(th, swimmer ? rand(-20, 20) : rand(-40, 40)));
    }
    setPose(g, up > 0.12 ? "happy" : swimmer ? "swim" : g.kid ? "splash" : "look");
    const set = rt(th).w?.sets ?? 0;
    if (up > 0.3 && m.cheered !== set) {
      m.cheered = set;
      cheer(def, g, 0.5);
    }
    return T >= m.until && up < 0.05;
  });
}

addBrain("waves", {
  setup(th, def) {
    if (!mobNamed(th, "wave")) {
      const e = spawnMob(th, WAVE_ID, "wave", restAt(def), 180);
      try {
        e.setProperty("park:up", false);
      } catch {}
      rt(th).waveMob = e;
    } else if (!waveOf(th, def).set) showWave(th, def, false);
  },
  tick(th, def, T) {
    waveTick(th, def, T);
  },
  room(th, def, g) {
    return rt(th).riders.size < def.cap && freeOf(th, [...wadeKeys(def), ...floatKeys(def)]).length > 0;
  },
  start(th, def, g) {
    note(th, g);
    const wade = freeOf(th, wadeKeys(def));
    const fl = freeOf(th, floatKeys(def));
    const wading = wade.length && (!fl.length || Math.random() < (g.kid ? 0.8 : 0.5));
    const key = pickOf(wading ? wade : fl);
    take(th, g, key);
    const spot = wading ? def.wade[Number(key.slice(1))] : def.float[Number(key.slice(1))];
    const x = spot[0];
    const y = def.swim_y;
    const plan = [go([x, 1, def.beach_z]), go([x, 0, def.shore_z])];
    if (wading) plan.push(go(spot), stay(th, def, spot, false), go([x, 0, def.shore_z]));
    else
      plan.push(
        go([x, 0, def.wade_to]),
        go([x, y, def.float_from], "swim", 1.2),
        go(spot, "swim", 1.2),
        stay(th, def, spot, true),
        go([x, y, def.float_from], "swim", 1.2),
        go([x, 0, def.wade_to]),
        go([x, 0, def.shore_z])
      );
    plan.push(go([x, 1, def.beach_z]));
    g.use = { key, plan };
  },
  step(th, def, g) {
    if (!runPlan(th, g)) return false;
    return backToEntrance(th, def, g);
  },
  stop(th, def, g) {
    release(th, g);
  },
});

// ------------------------------------------------------------------------------- tests
const r2 = (n) => Math.round(n * 100) / 100;
const POSE_NAMES = ["stand", "walk", "look", "point", "climb", "slide", "happy", "ride", "sit", "eat", "splash", "sad", "swim"];
const poseNo = (name) => POSE_NAMES.indexOf(name);
/** pools <id>: who is on a thing now (own points), its tower, its wave, who has been on it. */
addDebugCommand("pools", (player, words) => {
  const th = thingById(Number(words[0]));
  if (!th) return reply("no such thing");
  const r = rt(th);
  const def = defOf(th);
  const e = def?.brain === "waves" ? waveMob(th) : undefined;
  reply({
    riders: [...r.riders].map((g) => {
      const l = toLocal(th, g.pos);
      return [g.use?.key ?? "", r2(l.x), r2(l.y), r2(l.z), g.pose, g.kid ? 1 : 0];
    }),
    tower: r.tower ? 1 : 0,
    log: r.log ?? { n: 0, kids: 0 },
    wave: r.w ? { set: !!r.w.set, crest: r.w.crest === null ? null : r2(r.w.crest), sets: r.w.sets, next: r.w.next - now() } : null,
    mob: e ? (() => {
      const l = toLocal(th, e.location);
      return [r2(l.x), r2(l.y), r2(l.z), e.getProperty("park:up") ? 1 : 0];
    })() : null,
  });
});
/** track <id> <seconds>: where the guests on a thing go (own points every 5 ticks: x, y, z, pose, on it), and the
 * biggest step any of them took in one tick while on it. Answers when the time is up. */
addDebugCommand("track", (player, words) => {
  const th = thingById(Number(words[0]));
  if (!th) return reply("no such thing");
  const end = now() + Math.round((Number(words[1]) || 10) * 20);
  const rows = new Map();
  const id = system.runInterval(() => {
    for (const g of rt(th).riders) if (!rows.has(g) && rows.size < 5) rows.set(g, { kid: g.kid ? 1 : 0, big: 0, s: [] });
    for (const [g, row] of rows) {
      const on = g.state === "use" && g.dest === th.id;
      const p = g.pos;
      if (on && row.last) row.big = Math.max(row.big, Math.hypot(p.x - row.last.x, p.y - row.last.y, p.z - row.last.z));
      row.last = on ? { ...p } : undefined;
      if (now() % 5 === 0) {
        const l = toLocal(th, p);
        row.s.push([r2(l.x), r2(l.y), r2(l.z), poseNo(g.pose), on ? 1 : 0]);
      }
    }
    if (now() >= end) {
      system.clearRun(id);
      reply([...rows.values()].map((r) => ({ kid: r.kid, big: r2(r.big), s: r.s })));
    }
  }, 1);
});
/** wave <id>: the horn blows now. */
addDebugCommand("wave", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && defOf(th);
  if (!def || def.brain !== "waves") return reply("no such wave pool");
  const w = waveOf(th, def);
  if (!w.set) w.next = now();
  reply("ok");
});
