// What happens in the places of tools/park/things/more.py:
//   the brain "visit": guests walk in along the thing's own paths (def.nodes, def.links), stop here and there
//            (def.stops) and walk out the way they came; with def.tour they do the stops one after the other
//   def.friends   mobs that wander round a loop of points: penguins, fish
//   def.shows     effects: a puff of particles, the foam cannon, the lighthouse's beam, the fireworks. Only
//                 particles and soft sounds: nothing burns, nothing is hurt, no block changes
// Points are in the thing's own squares; pt(th, x, y, z) turns them into world points.
import { system, MolangVariableMap } from "@minecraft/server";
import { OW, pick, rand, randInt, particle, sound, turn } from "../util.js";
import { SPECS } from "../things_table.js";
import { things, thingById, defOf } from "../state.js";
import { pt, at, yawOf, isBusy } from "../build.js";
import { setPose, glide, face, yawTo } from "../people.js";
import { addBrain, rt, backToEntrance, cheer, mobNamed } from "../rides.js";
import { anyActive } from "../guests.js";
import { addDebugCommand, reply } from "../commands.js";

const now = () => system.currentTick;

// ------------------------------------------------------------------------------- "visit": walk in, look, walk out
const maps = new Map(); // thing key -> for each node, the links out of it: [{ to, pose, speed }]
function linksOf(def) {
  let m = maps.get(def.key);
  if (!m) {
    m = def.nodes.map(() => []);
    for (const [a, b, pose, speed, oneWay] of def.links) {
      m[a].push({ to: b, pose, speed });
      if (!oneWay) m[b].push({ to: a, pose, speed });
    }
    maps.set(def.key, m);
  }
  return m;
}
/** The links to follow from one node to another (the fewest). */
function wayTo(def, from, to) {
  const m = linksOf(def);
  const by = new Map([[from, null]]);
  const queue = [from];
  for (const n of queue) {
    if (n === to) break;
    for (const ln of m[n]) {
      if (by.has(ln.to)) continue;
      by.set(ln.to, { n, ln });
      queue.push(ln.to);
    }
  }
  const way = [];
  for (let n = to; by.get(n); n = by.get(n).n) way.unshift(by.get(n).ln);
  return way;
}

const held = (th) => rt(th).spots; // stop number -> the guest at it
function letGo(th, g) {
  for (const [k, who] of held(th)) if (who === g) held(th).delete(k);
}
const freeStops = (th, def) => def.stops.map((_, i) => i).filter((i) => !held(th).has(i));

/** Choose the guest's next stop (or the way home) and set it walking. */
function onward(th, def, g) {
  const u = g.use;
  letGo(th, g);
  let next = -1;
  if (u.left > 0) {
    const free = freeStops(th, def);
    if (def.tour) next = free.find((i) => i > u.last) ?? -1;
    else if (free.length) next = pick(free.filter((i) => i !== u.last && !u.seen.includes(i)).concat(free.length < 3 ? free : [])) ?? -1;
  }
  u.stop = next;
  u.till = 0;
  if (next < 0) {
    u.home = true;
    u.way = wayTo(def, u.at, 0);
    return;
  }
  held(th).set(next, g);
  u.last = next;
  u.seen.push(next);
  u.left--;
  u.way = wayTo(def, u.at, def.stops[next].n);
}

addBrain("visit", {
  room: (th, def) => rt(th).riders.size < def.cap && (def.tour || freeStops(th, def).length > 0),
  start(th, def, g) {
    const r = rt(th);
    r.log = (r.log ?? 0) + 1;
    const left = def.tour ? def.stops.length : randInt(...(def.visits ?? [3, 4]));
    g.use = { at: -1, way: [{ to: 0 }], stop: -1, last: -1, seen: [], till: 0, left, home: false };
    // (a go lasts about def.time: share it out over the stops, after the walking)
    g.use.stay = (rand(def.time[0], def.time[1]) * 20 * 0.6) / left;
  },
  step(th, def, g) {
    const u = g.use;
    if (u.way.length) {
      const ln = u.way[0];
      setPose(g, ln.pose ?? "walk");
      if (!glide(g, pt(th, ...def.nodes[ln.to]), ln.speed ?? undefined)) return false;
      u.at = ln.to;
      u.way.shift();
      return false;
    }
    if (u.home) {
      if (!backToEntrance(th, def, g)) return false;
      rt(th).out = (rt(th).out ?? 0) + 1; // (for the tests)
      return true;
    }
    if (u.stop >= 0) {
      const s = def.stops[u.stop];
      if (!u.till) {
        u.till = now() + Math.max(24, Math.round(u.stay * rand(0.7, 1.3)));
        setPose(g, s[g.kid ? "kid" : "big"] ?? "happy");
        if (s.yaw !== undefined && s.yaw !== null) face(g, yawOf(th, s.yaw));
        else if (s.mid) face(g, yawTo(g.pos, pt(th, def.size[0] / 2, 0, def.size[1] / 2)));
        cheer(def, g, 0.35);
      }
      if (now() < u.till) return false;
    }
    onward(th, def, g);
    return false;
  },
  stop: letGo,
  // before it is packed up: take the water out first, so it can't run about while the walls come down
  cleanup(th, def) {
    const dim = OW();
    for (const [si, x0, y0, z0, x1, y1, z1] of def.blocks) {
      if (SPECS[si].id !== "minecraft:water" || y1 < 1) continue;
      for (let y = Math.max(1, y0); y <= y1; y++)
        for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) dim.getBlock(at(th, x, y, z))?.setType("minecraft:air");
    }
  },
});

// ------------------------------------------------------------------------------- the friends
const PACE = 2; // ticks between a friend's little steps
function moveFriends(th, def) {
  const r = rt(th);
  r.friends ??= def.friends.map(() => ({}));
  def.friends.forEach((f, i) => {
    const s = r.friends[i];
    if (!s.e?.isValid) {
      if (now() < (s.look ?? 0)) return; // (it comes back with ensureMobs)
      s.look = now() + 40;
      s.e = mobNamed(th, String(f.mob));
      if (!s.e) return;
    }
    if (!s.p) {
      s.p = [...f.path[0]];
      s.k = 1 % f.path.length;
    }
    if (now() < (s.rest ?? 0)) return;
    const to = f.path[s.k];
    const d = [to[0] - s.p[0], to[1] - s.p[1], to[2] - s.p[2]];
    const far = Math.hypot(...d);
    const step = (f.speed * PACE) / 20;
    if (far <= step) {
      s.p = [...to];
      s.k = (s.k + 1) % f.path.length;
      if (f.pause && Math.random() < 0.5) s.rest = now() + randInt(...f.pause);
    } else s.p = s.p.map((v, j) => v + (d[j] / far) * step);
    const a = pt(th, ...s.p);
    // turn a little at a time, so it swims round a corner
    const want = yawTo(a, pt(th, ...f.path[s.k]));
    if (s.yaw === undefined) s.yaw = want;
    let turnBy = ((want - s.yaw + 540) % 360) - 180;
    turnBy = Math.max(-14, Math.min(14, turnBy));
    s.yaw = ((s.yaw + turnBy + 540) % 360) - 180;
    s.e.teleport(a, { rotation: { x: 0, y: s.yaw } });
  });
}

// ------------------------------------------------------------------------------- the shows
function puffWith(id, p, vars) {
  const m = new MolangVariableMap();
  for (const [k, v] of Object.entries(vars)) m.setFloat(`variable.${k}`, v);
  try {
    OW().spawnParticle(id, p, m);
  } catch {}
}
const COLOURS = [[1, 0.3, 0.3], [1, 0.65, 0.2], [1, 0.95, 0.35], [0.45, 1, 0.45], [0.4, 0.85, 1], [0.75, 0.5, 1], [1, 0.55, 0.9], [1, 1, 1]];
const say = (id, p, volume, pitch) => sound(OW(), id, p, { volume, pitch });

const SHOWS = {
  /** a puff of particles every so many ticks; sound: [id, volume, pitch, every so many puffs] */
  puff(th, show, s, T) {
    if ((T + th.id * 3) % show.every !== 0) return;
    const p = pt(th, ...show.at);
    particle(OW(), show.id, p);
    s.n = (s.n ?? 0) + 1;
    if (show.sound && s.n % (show.sound[3] ?? 1) === 0) say(show.sound[0], p, show.sound[1], show.sound[2]);
  },
  /** foam out of the cannon toward the front, for a while, then a rest */
  cannon(th, show, s, T) {
    const [on, off] = show.on;
    const k = (T + th.id * 31) % (on + off);
    if (k >= on || k % show.every !== 0) return;
    const [dx, dz] = turn(rand(-0.5, 0.5), -1, th.f);
    const p = pt(th, ...show.at);
    puffWith(show.id, p, { dx, dz });
    s.n = (s.n ?? 0) + 1;
    if (show.sound && k % (show.every * 3) === 0) say(show.sound[0], p, show.sound[1], show.sound[2]);
  },
  /** a lighthouse's beam: two rows of soft dots that go round */
  beam(th, show, s, T) {
    if (T % show.every !== 0) return;
    s.a = ((s.a ?? 0) + show.turn) % 360;
    s.n = (s.n ?? 0) + 1;
    const p = pt(th, ...show.at);
    const c = Math.cos((s.a * Math.PI) / 180);
    const z = Math.sin((s.a * Math.PI) / 180);
    for (let d = 2.4; d <= show.long; d += 1.3)
      for (const side of [1, -1]) particle(OW(), show.id, { x: p.x + c * d * side, y: p.y, z: p.z + z * d * side });
  },
  /** rockets fly up out of the tubes and open in stars of many colours */
  fireworks(th, show, s, T) {
    s.next ??= T + show.first;
    s.up ??= [];
    if (T >= s.next) {
      s.next = T + randInt(...show.gap);
      s.sets = (s.sets ?? 0) + 1;
      const n = randInt(...show.rockets);
      for (let i = 0; i < n; i++) {
        const from = pt(th, ...pick(show.at));
        const to = { x: from.x + rand(-show.side, show.side), y: th.y + rand(...show.high), z: from.z + rand(-show.side, show.side) };
        s.up.push({ t0: T + i * randInt(9, 16), ticks: randInt(20, 28), from, to });
      }
    }
    if (!s.up.length) return;
    s.up = s.up.filter((r) => {
      const k = (T - r.t0) / r.ticks;
      if (k < 0) return true;
      const e = 1 - (1 - Math.min(1, k)) ** 1.6;
      const p = { x: r.from.x + (r.to.x - r.from.x) * e, y: r.from.y + (r.to.y - r.from.y) * e, z: r.from.z + (r.to.z - r.from.z) * e };
      if (k === 0) say("firework.launch", p, 0.35, rand(0.95, 1.15));
      if (k < 1) {
        particle(OW(), "park:more_trail", p);
        return true;
      }
      const [red, g, b] = pick(COLOURS);
      puffWith("park:more_burst", p, { r: red, g, b });
      s.n = (s.n ?? 0) + 1;
      if (Math.random() < 0.4) {
        const [r2, g2, b2] = pick(COLOURS);
        puffWith("park:more_burst", p, { r: r2, g: g2, b: b2 });
      }
      say("firework.blast", p, 0.45, rand(0.9, 1.2));
      if (Math.random() < 0.5) say("firework.twinkle", p, 0.35, 1);
      return false;
    });
  },
};

// (decorations have no brain, or guests would queue for them: so the friends and the shows keep their own clock)
system.runInterval(() => {
  if (!anyActive()) return;
  const T = now();
  for (const th of things()) {
    if (!th.built || isBusy(th)) continue;
    const def = defOf(th);
    if (!def?.friends && !def?.shows) continue;
    try {
      if (def.friends && T % PACE === 0) moveFriends(th, def);
      if (def.shows) {
        const r = rt(th);
        r.shows ??= def.shows.map(() => ({}));
        def.shows.forEach((show, i) => SHOWS[show.k]?.(th, show, r.shows[i], T));
      }
    } catch (e) {
      console.warn(`[park] ${def.key} show: ${e}`);
    }
  }
}, 1);

// ------------------------------------------------------------------------------- tests
const r2 = (n) => Math.round(n * 100) / 100;
/** A world point as a thing's own point. */
function own(th, p) {
  const [a, b] = turn(p.x - th.x - 0.5, p.z - th.z - 0.5, (4 - th.f) & 3);
  return [r2(a + 0.5), r2(p.y - th.y), r2(b + 0.5)];
}
/** visit <id>: who is in a place now: [x, y, z (own points), pose, stop, on the way home], how many have been, and
 *  the friends' and the shows' counters. */
addDebugCommand("visit", (player, words) => {
  const th = thingById(Number(words[0]));
  if (!th) return reply("no such thing");
  const r = rt(th);
  reply({
    riders: [...r.riders].map((g) => [...own(th, g.pos), g.pose, g.use?.stop ?? -1, g.use?.home ? 1 : 0]),
    log: r.log ?? 0,
    out: r.out ?? 0,
    friends: (r.friends ?? []).map((f) => (f.e?.isValid ? own(th, f.e.location) : null)),
    shows: (r.shows ?? []).map((s) => s.n ?? 0),
  });
});
/** seen <id> <seconds>: watch a place: the stops guests stood at, the biggest step anybody took in a tick, how often
 *  a guest's tummy or head was inside a solid block. */
addDebugCommand("seen", (player, words) => {
  const th = thingById(Number(words[0]));
  if (!th) return reply("no such thing");
  const end = now() + Math.round((Number(words[1]) || 20) * 20);
  const stops = {};
  const last = new Map();
  const walls = {};
  let big = 0;
  const id = system.runInterval(() => {
    const on = rt(th).riders;
    for (const g of last.keys()) if (!on.has(g)) last.delete(g);
    for (const g of on) {
      const p = g.pos;
      const q = last.get(g);
      if (q) big = Math.max(big, Math.hypot(p.x - q.x, p.y - q.y, p.z - q.z));
      last.set(g, { ...p });
      if (g.use?.till) stops[g.use.stop] = g.pose;
      for (const up of [0.6, 1.6]) {
        const b = OW().getBlock({ x: Math.floor(p.x), y: Math.floor(p.y + up), z: Math.floor(p.z) });
        if (b && !b.isAir && !b.isLiquid && !/stairs|carpet|ride_sign/.test(b.typeId)) walls[`${b.typeId} ${own(th, p)}`] = 1;
      }
    }
    if (now() < end) return;
    system.clearRun(id);
    reply({ stops, big: r2(big), walls: Object.keys(walls).slice(0, 5) });
  }, 1);
});
/** bang <id>: the fireworks start now. */
addDebugCommand("bang", (player, words) => {
  const th = thingById(Number(words[0]));
  const s = th && rt(th).shows?.[0];
  if (s) s.next = now();
  reply(s ? "ok" : "no such show");
});
