// Slides and the Lazy River (tools/park/things/slides.py): what guests and players do on them.
//
//   "slide"  Little Slide, Twister Slide. Guests wait at the foot of the ladder, climb up one at a time, sit down and
//            go down a path worked out tick by tick in Python (slides_table.js: SLIDES[key].track, one place a tick
//            in the thing's own squares), splash into the pool, swim to the side and walk back to the entrance.
//            A PLAYER who steps onto the top sits down on an invisible seat (park:slide_seat) that is moved down the
//            very same path every tick (teleporting a ridden mob carries its rider); at the bottom they are put in the
//            pool. Sneak to get off on the way: from up high you float down (Slow Falling). A player falling inside
//            a slide's squares always floats down, so nobody is ever hurt by a fall.
//   "river"  Lazy River. Rubber rings (park:tube) float round the channel all the time. A guest waits at the dock,
//            steps into a free ring as it comes past, floats round once and steps out at the dock again. A player
//            taps a ring to sit in it: round twice, then they are put on the dock (or sneak to get off).
//
// The chutes themselves are mobs too (park:little_chute, park:twister_chute: models only), listed in the things'
// `mobs`, so the core puts them there and takes them away.
import { system, world } from "@minecraft/server";
import { OW, playersNow, pick, particle, sound, actionBar, ding, turn } from "../util.js";
import { PARTICLES } from "../park_table.js";
import { things, defOf, thingById } from "../state.js";
import { pt, yawOf, rectOf } from "../build.js";
import { setPose, say, glide, place, face, yawTo } from "../people.js";
import { addBrain, rt, spawnMob, mobsOf, backToEntrance } from "../rides.js";
import { addDebug, addDebugCommand, reply } from "../commands.js";
import { SL, IDS, SOUNDS, SAYS, TUBE_COLOURS, WATER_TOP, SLIDES, RIVERS } from "../slides_table.js";

const now = () => system.currentTick;
const valid = (e) => {
  try {
    return !!e?.isValid;
  } catch {
    return false;
  }
};
const r3 = (n) => Math.round(n * 1000) / 1000;
/** A point of the thing's own ([x, y, z]) in the world. */
const W = (th, p) => pt(th, p[0], p[1], p[2]);
/** A world place in the thing's own squares (the other way round from pt). */
function toLocal(th, pos) {
  const [x, z] = turn(pos.x - th.x - 0.5, pos.z - th.z - 0.5, (4 - th.f) & 3);
  return { x: x + 0.5, y: pos.y - th.y, z: z + 0.5 };
}
const inBox = (q, b) => q.x >= b[0] && q.x <= b[1] && q.z >= b[2] && q.z <= b[3] && q.y >= b[4] && q.y <= b[5];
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
/** Players near a thing (inside its squares, `grow` more all round). */
function playersAt(th, def, grow = 2) {
  const r = rectOf(th, def, grow);
  return playersNow().filter(({ l }) => l.x >= r.x0 && l.x < r.x1 + 1 && l.z >= r.z0 && l.z < r.z1 + 1 && l.y >= th.y - 6 && l.y <= th.y + def.high + 4).map(({ p }) => p);
}
function floatDown(p, ticks = 120) {
  try {
    if (!p.getEffect("slow_falling")) p.addEffect("slow_falling", ticks, { amplifier: 0, showParticles: false });
  } catch {}
}
/** The last bit of a go: back to the entrance (counted for tests). */
function home(th, def, g) {
  if (!backToEntrance(th, def, g)) return false;
  rt(th).done = (rt(th).done ?? 0) + 1;
  if (g.use?.log) guestLogs[def.key] = g.use.log;
  return true;
}
const guestLogs = {}; // (for tests) a guest's last whole go on each kind of thing: [[tick, x, y, z, pose]] (world)
function logGuest(th, def, g, u) {
  if (!u.log) {
    u.log = { key: def.key, id: th.id, phases: [], samples: [] };
  }
  if (u.log.phases[u.log.phases.length - 1] !== u.phase) u.log.phases.push(u.phase);
  if (u.log.samples.length < 3000) u.log.samples.push([now(), r3(g.pos.x), r3(g.pos.y), r3(g.pos.z), g.pose]);
}
const say0 = (g, list, chance = 0.6) => {
  if (Math.random() < chance) say(g, pick(list));
};

/** A path of a thing's own points (one a tick) in the world, with the way to face at each. */
function worldPath(th, pts) {
  const w = pts.map((p) => W(th, p));
  return w.map((p, i) => {
    const a = w[Math.max(0, i - 1)];
    const b = w[Math.min(w.length - 1, i + 1)];
    return { x: p.x, y: p.y, z: p.z, yaw: (b.x - a.x) ** 2 + (b.z - a.z) ** 2 > 1e-6 ? yawTo(a, b) : yawOf(th, 0) };
  });
}

/** Walk a guest along legs [[x, y, z, pose, speed name], ...] (one leg after another). -> true when all are done */
function legs(th, g, u) {
  const L = u.legs;
  if (u.leg >= L.length) return true;
  const [x, y, z, pose, speed] = L[u.leg];
  setPose(g, pose);
  if (glide(g, W(th, [x, y, z]), SL[speed] ?? SL.WALK)) u.leg++;
  return u.leg >= L.length;
}

// ================================================================================== slides
function slideRt(th) {
  const r = rt(th);
  if (!r.slide) {
    const S = SLIDES[defOf(th).key];
    r.slide = { path: worldPath(th, S.track), last: -999, top: null, rides: new Map(), again: new Map(), told: new Map() };
  }
  return r.slide;
}
const chuteFree = (s) => now() - s.last >= SL.GAP;
const lastRides = {}; // (for tests) the last player ride on each kind of slide
let lastRide = null;

function splashAt(p) {
  particle(OW(), PARTICLES.splash, { x: p.x, y: p.y + 0.4, z: p.z });
  play(p, SOUNDS.splash);
}

/** Sit a player on the top of a slide and send them down it. -> started? */
function startRide(th, def, player) {
  const S = SLIDES[def.key];
  const s = slideRt(th);
  const p0 = s.path[0];
  let seat;
  try {
    seat = spawnMob(th, IDS.seat, "seat", [S.track[0][0], S.track[0][1] + SL.SEAT_UP, S.track[0][2]]);
    seat.teleport({ x: p0.x, y: p0.y + SL.SEAT_UP, z: p0.z }, { rotation: { x: 0, y: p0.yaw } });
  } catch (e) {
    console.warn(`[park] ${def.key}: no seat: ${e}`);
    return false;
  }
  let sat = false;
  try {
    sat = seat.getComponent("minecraft:rideable").addRider(player);
  } catch {}
  if (!sat) {
    kill(seat);
    return false;
  }
  s.last = now();
  const m = { seat, player, i: 0, t0: now(), log: { key: def.key, id: th.id, ok: null, samples: [] } };
  lastRide = lastRides[def.key] = m.log;
  s.rides.set(player.id, m);
  play(player.location, SOUNDS.wheee);
  actionBar(player, S.say ?? (def.key === "twister_slide" ? SAYS.on_twister : SAYS.on_little));
  S.onStart?.(th, def, m);
  return true;
}

function endRide(th, def, m, ok) {
  const S = SLIDES[def.key];
  const s = slideRt(th);
  s.rides.delete(m.player.id);
  m.log.ok = ok;
  m.log.ticks = now() - m.t0;
  eject(m.seat, m.player);
  kill(m.seat);
  s.again.set(m.player.id, now() + SL.AGAIN);
  const player = m.player;
  if (!valid(player)) return;
  if (ok) {
    const land = W(th, S.land);
    // (get off first; the move a tick later - a move in the same tick does not stick)
    system.run(() => {
      try {
        if (valid(player) && !ridingOn(player)) player.teleport(land);
      } catch {}
    });
    if (!S.onLand?.(th, def, m)) actionBar(player, pick(SAYS.landed));
    ding(player, SOUNDS.land[0], SOUNDS.land[1], SOUNDS.land[2]);
  } else {
    try {
      if (toLocal(th, player.location).y > SL.SAFE_FALL) floatDown(player);
    } catch {}
  }
}

function stepRides(th, def) {
  const S = SLIDES[def.key];
  const s = slideRt(th);
  for (const m of [...s.rides.values()]) {
    if (!valid(m.seat) || !valid(m.player)) {
      endRide(th, def, m, false);
      continue;
    }
    // got off (sneaked): the ride stops  (the first ticks: getting on may take a moment)
    if (now() - m.t0 > 3 && !ridersOf(m.seat).some((r) => r.id === m.player.id)) {
      endRide(th, def, m, false);
      continue;
    }
    try {
      const l = m.player.location;
      m.log.samples.push([now() - m.t0, r3(l.x), r3(l.y), r3(l.z), r3(s.path[m.i].y + SL.SEAT_UP)]);
    } catch {}
    if (m.i >= s.path.length - 1) {
      endRide(th, def, m, true);
      continue;
    }
    const from = m.i;
    m.i += S.lean && faster(m) && m.i < s.path.length - 2 ? 2 : 1;
    const p = s.path[m.i];
    try {
      m.seat.teleport({ x: p.x, y: p.y + SL.SEAT_UP, z: p.z }, { rotation: { x: 0, y: p.yaw } });
    } catch {}
    if (from < S.hit && m.i >= S.hit) splashAt(p);
    if (S.cues) for (let i = from + 1; i <= m.i; i++) if (S.cues[i]) cue(S.cues[i], p, m.player);
  }
}
/** On a slide with `lean`: looking down makes you faster (every third tick counts double). */
function faster(m) {
  try {
    return now() % 3 === 0 && m.player.getRotation().x > SL.LEAN;
  } catch {
    return false;
  }
}
/** Something that happens on the way down (tubes.py: cues): { s: sound, t: big words, a: small words }. */
function cue(c, where, player) {
  if (c.s) play(where, c.s);
  try {
    if (c.t) player.onScreenDisplay.setTitle(" ", { subtitle: c.t, fadeInDuration: 2, stayDuration: 18, fadeOutDuration: 6 });
  } catch {}
  if (c.a) actionBar(player, c.a);
}

function watchPlayers(th, def) {
  const S = SLIDES[def.key];
  const s = slideRt(th);
  const T = now();
  for (const p of playersAt(th, def)) {
    if (ridingOn(p)) continue;
    let q, vy = 0, ground = true;
    try {
      q = toLocal(th, p.location);
      vy = p.getVelocity().y;
      ground = p.isOnGround;
    } catch {
      continue;
    }
    // falling from up high inside the slide's squares: float down
    const [x0, x1, z0, z1] = S.box;
    if (!ground && vy < -0.25 && q.y > SL.SAFE_FALL && q.x >= x0 && q.x <= x1 && q.z >= z0 && q.z <= z1) floatDown(p);
    if (p.isSneaking || T < (s.again.get(p.id) ?? 0) || !inBox(q, S.start)) continue;
    if (!chuteFree(s)) {
      if (T - (s.told.get(p.id) ?? -99) > 40) {
        s.told.set(p.id, T);
        actionBar(p, SAYS.busy);
      }
      continue;
    }
    startRide(th, def, p);
  }
}

// a guest's go:  queue -> up (walk to the ladder, climb, walk to the chute's mouth) -> top (wait for the chute)
//   -> board -> slide -> splash -> out (swim to the side, climb out, walk round) -> back to the entrance
const slide = {
  start(th, def, g) {
    const S = SLIDES[def.key];
    const s = slideRt(th);
    const queued = [...rt(th).riders].filter((o) => o !== g && o.use?.phase === "queue").length;
    const q = S.queue[queued % S.queue.length];
    g.use = { phase: "queue", legs: [[...q, "walk", "WALK"]], leg: 0 };
    if (s.top === null || s.top === g) slide.climb(th, def, g);
  },
  climb(th, def, g) {
    const S = SLIDES[def.key];
    slideRt(th).top = g;
    g.use = { phase: "up", legs: S.in, leg: 0, log: g.use?.log };
    say0(g, SAYS.climb, 0.4);
  },
  step(th, def, g) {
    const S = SLIDES[def.key];
    const s = slideRt(th);
    const u = g.use;
    logGuest(th, def, g, u);
    switch (u.phase) {
      case "queue":
        legs(th, g, u);
        if (u.leg >= u.legs.length) {
          setPose(g, "stand");
          face(g, yawOf(th, 0));
        }
        if (s.top === null || !rt(th).riders.has(s.top)) slide.climb(th, def, g);
        return false;
      case "up":
        if (legs(th, g, u)) {
          u.phase = "top";
          setPose(g, "happy");
          face(g, yawOf(th, S.wait_yaw));
        }
        return false;
      case "top":
        if (!chuteFree(s)) return false;
        s.last = now();
        s.top = null;
        u.phase = "board";
        return false;
      case "board": {
        setPose(g, "walk");
        const p0 = s.path[0];
        if (glide(g, p0, SL.WALK)) {
          u.phase = "slide";
          u.i = 0;
          s.last = now();
          setPose(g, "slide");
          say0(g, SAYS.slide, 0.7);
          play(p0, SOUNDS.wheee);
        }
        return false;
      }
      case "slide": {
        const p = s.path[Math.min(u.i, s.path.length - 1)];
        setPose(g, "slide");
        place(g, p, p.yaw);
        if (u.i === S.hit) splashAt(p);
        if (++u.i >= s.path.length) {
          u.phase = "splash";
          u.until = now() + SL.SPLASH;
          setPose(g, "swim");
          say0(g, SAYS.splash, 0.6);
        }
        return false;
      }
      case "splash":
        if (now() >= u.until) {
          u.phase = "out";
          u.legs = S.out;
          u.leg = 0;
        }
        return false;
      case "out":
        if (!legs(th, g, u)) return false;
        u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    const s = slideRt(th);
    if (s.top === g) s.top = null;
  },
  tick(th, def) {
    stepRides(th, def);
    watchPlayers(th, def);
  },
  setup(th, def) {
    // seats nobody rides any more (after a restart...) go away
    const s = slideRt(th);
    const busy = new Set([...s.rides.values()].map((m) => m.seat.id));
    for (const e of mobsOf(th, IDS.seat)) if (!busy.has(e.id)) kill(e);
  },
  cleanup(th, def) {
    const s = slideRt(th);
    for (const m of [...s.rides.values()]) endRide(th, def, m, false);
  },
};
addBrain("slide", slide);

// ================================================================================== the Lazy River
function riverRt(th, def = defOf(th)) {
  const r = rt(th);
  if (!r.river) {
    const R = RIVERS[def.key];
    const path = R.track.map(([x, z, yaw]) => ({ ...W(th, [x, WATER_TOP, z]), yaw: yawOf(th, yaw) }));
    r.river = { path, k: 0, tubes: [], guest: [], players: new Map() };
  }
  return r.river;
}
/** Where ring n is on the river's path now (its place in the path). */
const tubeIndex = (v, R, n) => (v.k + Math.floor((n * v.path.length) / R.tubes)) % v.path.length;
const tubeOf = (v, n) => (valid(v.tubes[n]) ? v.tubes[n] : undefined);
const takenByGuest = (v, n) => !!v.guest[n];

function tubeNumber(e) {
  const tag = e.getTags().find((t) => t.startsWith("park_m_tube"));
  return tag ? Number(tag.slice(11)) : -1;
}

function stepRiver(th, def) {
  const R = RIVERS[def.key];
  const v = riverRt(th, def);
  v.k++;
  const N = v.path.length;
  for (let n = 0; n < R.tubes; n++) {
    const e = tubeOf(v, n);
    if (!e) continue;
    const p = v.path[tubeIndex(v, R, n)];
    try {
      e.teleport({ x: p.x, y: p.y, z: p.z }, { rotation: { x: 0, y: p.yaw } });
    } catch {}
  }
  if (v.k % 4 !== 0) return;
  // players in the rings: twice round, then off at the dock
  const seen = new Set();
  for (let n = 0; n < R.tubes; n++) {
    const e = tubeOf(v, n);
    if (!e) continue;
    for (const p of ridersOf(e)) {
      if (p.typeId !== "minecraft:player") continue;
      seen.add(p.id);
      let m = v.players.get(p.id);
      if (!m || m.n !== n) {
        let toDock = (N - tubeIndex(v, R, n)) % N;
        if (toDock < N / 4) toDock += N;
        m = { n, player: p, end: v.k + toDock + (SL.LAPS_PLAYER - 1) * N, t0: v.k };
        v.players.set(p.id, m);
        actionBar(p, SAYS.on_river);
      }
      if (v.k >= m.end) {
        eject(e, p);
        v.players.delete(p.id);
        const dock = W(th, R.dock);
        system.run(() => {
          try {
            if (valid(p) && !ridingOn(p)) p.teleport(dock, { rotation: { x: 0, y: yawOf(th, 180) } });
          } catch {}
        });
        actionBar(p, SAYS.river_done);
        ding(p, SOUNDS.land[0], SOUNDS.land[1], SOUNDS.land[2]);
      }
    }
  }
  for (const id of [...v.players.keys()]) if (!seen.has(id)) v.players.delete(id);
}

// a guest's go: dock (walk there, wait for a free ring) -> hop (step toward it as it comes) -> ride (round once)
//   -> off (step out onto the dock) -> back to the entrance
const river = {
  start(th, def, g) {
    const R = RIVERS[def.key];
    g.use = { phase: "dock", legs: [[...R.dock, "walk", "WALK"]], leg: 0 };
  },
  step(th, def, g) {
    const R = RIVERS[def.key];
    const v = riverRt(th, def);
    const N = v.path.length;
    const u = g.use;
    logGuest(th, def, g, u);
    switch (u.phase) {
      case "dock": {
        if (!legs(th, g, u)) return false;
        setPose(g, "stand");
        face(g, yawOf(th, 0));
        for (let n = 0; n < R.tubes; n++) {
          if (takenByGuest(v, n) || !tubeOf(v, n) || ridersOf(tubeOf(v, n)).length) continue;
          const toDock = (N - tubeIndex(v, R, n)) % N;
          if (toDock >= 4 && toDock <= SL.BOARD) {
            v.guest[n] = g;
            u.tube = n;
            u.board = v.k + toDock;
            u.phase = "hop";
            break;
          }
        }
        return false;
      }
      case "hop": {
        const to = W(th, R.board);
        const left = Math.max(1, u.board - v.k);
        const d = Math.hypot(to.x - g.pos.x, to.y - g.pos.y, to.z - g.pos.z);
        setPose(g, "walk");
        glide(g, to, Math.max(0.5, (d / left) * 20));
        if (v.k >= u.board) {
          u.phase = "ride";
          u.until = u.board + SL.LAPS_GUEST * N;
          setPose(g, "sit");
        }
        return false;
      }
      case "ride": {
        const p = v.path[tubeIndex(v, R, u.tube)];
        setPose(g, "sit");
        place(g, { x: p.x, y: p.y + SL.TUBE_UP, z: p.z }, p.yaw);
        if (v.k === u.board + Math.floor(N / 2)) say0(g, SAYS.river, 0.7);
        if (v.k >= u.until) {
          v.guest[u.tube] = undefined;
          u.phase = "off";
          u.legs = [[...R.dock, "walk", "WALK"]];
          u.leg = 0;
        }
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
    const v = riverRt(th, def);
    for (let n = 0; n < v.guest.length; n++) if (v.guest[n] === g) v.guest[n] = undefined;
  },
  tick(th, def) {
    stepRiver(th, def);
  },
  setup(th, def) {
    const R = RIVERS[def.key];
    const v = riverRt(th, def);
    const have = mobsOf(th, IDS.tube);
    for (let n = 0; n < R.tubes; n++) {
      const mine = have.filter((e) => tubeNumber(e) === n);
      for (const extra of mine.slice(1)) kill(extra); // (never two of the same ring)
      let e = mine[0];
      if (!e) {
        const [x, z, yaw] = R.track[tubeIndex(v, R, n)];
        e = spawnMob(th, IDS.tube, `tube${n}`, [x, WATER_TOP, z], yaw, { "park:colour": n % TUBE_COLOURS });
      }
      v.tubes[n] = e;
    }
  },
  cleanup(th, def) {
    const v = riverRt(th, def);
    for (const e of v.tubes) for (const p of ridersOf(e)) eject(e, p);
    v.players.clear();
  },
};
addBrain("river", river);

// a player taps a ring: the game sits them in it (rideable); one with a guest in it is taken
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const t = ev.target;
  if (t?.typeId !== IDS.tube) return;
  let th, n;
  try {
    const tag = t.getTags().find((x) => /^park_t\d+$/.test(x));
    th = tag && thingById(Number(tag.slice(6)));
    n = tubeNumber(t);
  } catch {}
  const v = th && rt(th).river;
  const player = ev.player;
  if (v && n >= 0 && takenByGuest(v, n)) {
    ev.cancel = true;
    system.run(() => actionBar(player, SAYS.river_taken));
    return;
  }
  // (if the game did not sit them down by itself, do it)
  system.runTimeout(() => {
    try {
      if (valid(player) && valid(t) && !ridingOn(player) && !ridersOf(t).length) t.getComponent("minecraft:rideable").addRider(player);
    } catch {}
  }, 3);
});

// ================================================================================== tests
addDebug("slides", () => {
  const out = {};
  for (const th of things()) {
    const def = defOf(th);
    if (!def || !(def.key in SLIDES || def.key in RIVERS)) continue;
    const r = rt(th);
    if (def.key in SLIDES) {
      const s = r.slide;
      out[th.id] = { key: def.key, done: r.done ?? 0, rides: s ? s.rides.size : 0, top: s?.top ? 1 : 0, last: s ? now() - s.last : null,
                     riders: r.riders.size };
    } else {
      const v = r.river;
      out[th.id] = { key: def.key, done: r.done ?? 0, k: v?.k ?? 0, tubes: v ? v.tubes.filter(valid).length : 0, guests: v ? v.guest.filter(Boolean).length : 0,
                     players: v ? [...v.players.values()].map((m) => [m.n, m.end - v.k]) : [], riders: r.riders.size };
    }
  }
  return out;
});
// guestlog <key>: a guest's last go on a thing: the phases it went through and its places, every tick
const pinned = {};
addDebugCommand("guestlog", (player, words) => {
  // (asking for 0 samples pins the latest finished go, so its pieces read later all come from the same go)
  if (!Number(words[2])) pinned[words[0]] = guestLogs[words[0]];
  const L = pinned[words[0]];
  // (guestlog <key> <from> <n>: n samples from `from` on; a console line can't hold them all)
  const from = Number(words[1]) || 0;
  reply(L ? { key: L.key, id: L.id, phases: L.phases, n: L.samples.length, samples: L.samples.slice(from, from + (Number(words[2]) || 0)) } : null);
});
// slideset <name> <number>: change one of SL's numbers (tests)
addDebugCommand("slideset", (player, words) => {
  SL[words[0]] = Number(words[1]);
  reply(SL[words[0]]);
});
// slidelog [key]: the last player ride down a slide (samples: [tick, x, y, z, seat height]) - world coordinates
addDebugCommand("slidelog", (player, words) => reply(words[0] ? lastRides[words[0]] ?? null : lastRide));
// slidepath <thing id>: the world path of a slide (every 4th place) and where you land
addDebugCommand("slidepath", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && defOf(th);
  if (!def || !SLIDES[def.key]) return reply(null);
  const s = slideRt(th);
  reply({ n: s.path.length, hit: SLIDES[def.key].hit, pts: s.path.filter((_, i) => i % 4 === 0 || i === s.path.length - 1).map((p) => [r3(p.x), r3(p.y), r3(p.z)]),
          start: W(th, SLIDES[def.key].track[0]), land: W(th, SLIDES[def.key].land) });
});
// riverat <thing id>: where each ring is (world), whether it has a rider, the dock and the river's tick
addDebugCommand("riverat", (player, words) => {
  const th = thingById(Number(words[0]));
  const def = th && defOf(th);
  if (!def || !RIVERS[def.key]) return reply(null);
  const v = riverRt(th, def);
  const R = RIVERS[def.key];
  reply({ k: v.k, n: v.path.length, dock: W(th, R.dock), board: W(th, R.board),
          tubes: v.tubes.map((e, n) => (valid(e) ? [n, r3(e.location.x), r3(e.location.y), r3(e.location.z), ridersOf(e).length, tubeIndex(v, R, n), takenByGuest(v, n) ? 1 : 0, e.id] : [n])) });
});
