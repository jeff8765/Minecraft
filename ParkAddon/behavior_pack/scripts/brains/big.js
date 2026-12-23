// The big rides (tools/park/things/big.py): the Splash Pad, the Big Splash Bucket, the Dolphin Lagoon and the Ferris
// Wheel - the Fishing Shack water park's rides, as things you buy and build anywhere, turned any of four ways.
//
//   splashpad  the "spots" brain (guests run about on the pad) and jets of water that take turns round the pad
//   bucket     guests wait under the giant bucket; it rings, tips and pours on them (sooner when somebody waits)
//   lagoon     two dolphins swim a loop, leap through the hoops and dive; guests watch from the rim (they walk
//              along it). A player taps a dolphin to ride it: water breathing while riding and in the lagoon;
//              getting off puts you on the rim behind the nearest ladder.
//   wheel      eight gondolas round the wheel. Guests line up on the platform; the wheel stops with a free
//              gondola at the bottom to let one in, takes them right round once and stops again to let them out.
//              It turns only while somebody rides. A player taps the bottom gondola to ride; sneaking gets you
//              off, back on the platform (floating down, never hurt). Sprinklers over the seats spray the riders.
//
// Every place comes from big_table.js in the thing's own squares and goes through pt() / yawOf(), so all four
// turns work. A thing's mobs are found again (and never doubled) by keepMobs; the wheel's angle is kept in the
// thing's record (th.wheel), so after a restart the gondolas go back on their pins.
import { system, world } from "@minecraft/server";
import { OW, pick, rand, randInt, actionBar, title, sound, particle, turn } from "../util.js";
import { PARK, PARTICLES } from "../park_table.js";
import { things, defOf, thingById, saveState } from "../state.js";
import { pt, yawOf } from "../build.js";
import { addBrain, brainOf, rt, mobsOf, spawnMob, backToEntrance, cheer } from "../rides.js";
import { setPose, say, glide, place, face } from "../people.js";
import { addDebug, addDebugCommand, reply } from "../commands.js";
import { BIG, IDS, SAYS, WHEEL, GONDOLA, LAGOON, PAD, BUCKET, DOLPHIN_NAMES, LOOP } from "../big_table.js";

const now = () => system.currentTick;
const DEG = Math.PI / 180;
const valid = (e) => {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
};
const setProp = (e, name, value) => {
  try {
    e?.setProperty(name, value);
  } catch {}
};
const ridersOf = (e) => {
  try {
    return e?.getComponent("minecraft:rideable")?.getRiders() ?? [];
  } catch {
    return [];
  }
};
const playersOn = (e) => ridersOf(e).filter((r) => r.typeId === "minecraft:player");
const ridingOn = (p) => {
  try {
    return p.getComponent("minecraft:riding")?.entityRidingOn;
  } catch {
    return undefined;
  }
};
const effect = (p, id, ticks) => {
  try {
    p.addEffect(id, ticks, { amplifier: 0, showParticles: false });
  } catch {}
};
const breathe = (p) => effect(p, "water_breathing", BIG.BREATHE * 20);
const r2 = (v) => Math.round(v * 100) / 100;
/** A world place -> the thing's own point (the opposite of pt). */
function local(th, pos) {
  const [x, z] = turn(pos.x - th.x - 0.5, pos.z - th.z - 0.5, (4 - th.f) & 3);
  return { x: x + 0.5, y: pos.y - th.y, z: z + 0.5 };
}
/** The thing's own yaw for a way (dx, dz) in its own squares (0 = toward the back). */
const lyaw = (dx, dz) => (Math.atan2(-dx, dz) * 180) / Math.PI;
const at3 = (th, p) => pt(th, p[0], p[1], p[2]);
const spray = (th, id, x, y, z) => particle(OW(), id, pt(th, x, y, z));
const bigOf = (brain) => things().filter((th) => th.built && defOf(th)?.brain === brain);

/** Take a player off whatever they ride. */
function eject(p) {
  try {
    ridingOn(p)?.getComponent("minecraft:rideable")?.ejectRider(p);
  } catch {}
}

/** Make sure a thing has each of its mobs exactly once. wants: [[name, id, at, yaw, props]] -> rt(th).mob */
function keepMobs(th, wants) {
  const r = rt(th);
  r.mob ??= {};
  const want = new Map(wants.map((w) => [w[0], w]));
  const seen = {};
  for (const [n, e] of Object.entries(r.mob)) if (want.has(n) && valid(e)) seen[n] = e;
  for (const e of mobsOf(th)) {
    let n;
    try {
      n = e.getTags().find((t) => t.startsWith("park_m_"))?.slice(7);
    } catch {
      continue;
    }
    if (seen[n]?.id === e.id) continue;
    if (!n || !want.has(n) || seen[n]) {
      // a second copy (or one nothing wants): away with it
      try {
        for (const p of playersOn(e)) e.getComponent("minecraft:rideable").ejectRider(p);
        e.remove();
      } catch {}
      r.removed = (r.removed ?? 0) + 1;
      continue;
    }
    seen[n] = e;
  }
  let made = 0;
  for (const [n, id, atp, yaw, props] of wants) {
    if (!seen[n]) {
      try {
        seen[n] = spawnMob(th, id, n, atp, yaw, props ?? {});
        made++;
      } catch (e) {
        console.warn(`[park] big: ${n}: ${e}`);
      }
    }
  }
  r.mob = seen;
  r.made = (r.made ?? 0) + made;
  return made;
}

// =============================================================================== the Splash Pad
// The core's "spots" brain does the guests (it roams only for brain "spots": it is handed a copy of the def that
// says so); this brain adds the jets.
const spotsBrain = brainOf({ brain: "spots" });
const asSpots = new WeakMap();
const sp = (def) => {
  let d = asSpots.get(def);
  if (!d) asSpots.set(def, (d = { ...def, brain: "spots" }));
  return d;
};
addBrain("splashpad", {
  room: (th, def, g) => spotsBrain.room(th, sp(def), g),
  start: (th, def, g) => spotsBrain.start(th, sp(def), g),
  step: (th, def, g) => spotsBrain.step(th, sp(def), g),
  stop: (th, def, g) => spotsBrain.stop(th, sp(def), g),
  tick(th, def, t) {
    if ((t + th.id) % BIG.PAD_EVERY !== 0) return;
    const r = rt(th);
    const N = PAD.nozzles;
    r.jet = ((r.jet ?? -1) + 1) % N.length;
    const gap = Math.max(1, Math.floor(N.length / BIG.PAD_JETS));
    for (let j = 0; j < BIG.PAD_JETS; j++) {
      const [x, z] = N[(r.jet + j * gap) % N.length];
      spray(th, PARTICLES.fountain, x + 0.5, 1.15, z + 0.5);
      r.jets = (r.jets ?? 0) + 1;
    }
    if ((t + th.id) % 36 === 0) sound(OW(), "random.splash", pt(th, 3.5, 1, 3.5), { pitch: 1.6, volume: 0.25 });
  },
});

// =============================================================================== the Big Splash Bucket
const ticks = (s) => Math.max(1, Math.round(s * 20));
function bucketOf(th) {
  const r = rt(th);
  r.b ??= { phase: "wait", t: 0, next: now() + ticks(BIG.BUCKET_EVERY), tips: 0, pours: 0, soaked: 0, waiting: new Set() };
  return r.b;
}
const hinge = (th) => at3(th, BUCKET.hinge);
const underIt = (th, pos) => {
  const q = local(th, pos);
  const [x0, x1, z0, z1] = BUCKET.under;
  return q.x >= x0 && q.x <= x1 && q.z >= z0 && q.z <= z1 && q.y < 4;
};
function pour(th, b) {
  b.tips++;
  b.pours++;
  const [hx, hy, hz] = BUCKET.hinge;
  sound(OW(), "random.splash", pt(th, hx, 1, hz), { pitch: 0.6, volume: 1 });
  try {
    for (const p of OW().getPlayers({ location: pt(th, hx, 1, hz), maxDistance: 5 })) {
      if (underIt(th, p.location)) title(p, "§bSPLOOOSH!", "§fThe Big Splash Bucket got you!", 30);
    }
  } catch {}
  b.soaked += b.waiting.size;
}
addBrain("bucket", {
  room: (th, def, g) => rt(th).riders.size < def.cap && freeSpot(th, def.spots.length, g) >= 0,
  setup(th) {
    keepMobs(th, [["bucket", IDS.bucket, BUCKET.hinge, 0, { "park:tip": 0 }]]);
  },
  tick(th, def, t) {
    const e = rt(th).mob?.bucket;
    if (!valid(e)) return;
    const b = bucketOf(th);
    const [hx, hy, hz] = BUCKET.hinge;
    if (b.phase === "wait") {
      // somebody is waiting under it: it tips soon
      if (b.waiting.size && b.next > t + ticks(BIG.BUCKET_SOON)) b.next = t + ticks(BIG.BUCKET_SOON);
      if (t >= b.next - ticks(BIG.BUCKET_WARN)) [b.phase, b.t] = ["warn", t];
      return;
    }
    const u = t - b.t;
    if (b.phase === "warn") {
      setProp(e, "park:tip", Math.max(0, 0.04 * Math.sin(u * 0.9)));
      if (u % 10 === 0) sound(OW(), "note.bell", hinge(th), { pitch: 1.2 + (u / 10) * 0.1, volume: 0.8 });
      if (u >= ticks(BIG.BUCKET_WARN)) [b.phase, b.t] = ["tip", t];
      return;
    }
    if (b.phase === "tip") {
      setProp(e, "park:tip", Math.min(1, u / ticks(BIG.BUCKET_TIP)));
      if (u >= ticks(BIG.BUCKET_TIP)) {
        [b.phase, b.t] = ["pour", t];
        pour(th, b);
      }
      return;
    }
    if (b.phase === "pour") {
      if (u % 2 === 0) spray(th, PARTICLES.pour, hx, hy - 1.2, hz);
      if (u % 6 === 0) spray(th, PARTICLES.splash, hx, 1.0, hz);
      if (u >= ticks(BIG.BUCKET_HOLD)) [b.phase, b.t] = ["back", t];
      return;
    }
    setProp(e, "park:tip", Math.max(0, 1 - u / ticks(BIG.BUCKET_BACK)));
    if (u >= ticks(BIG.BUCKET_BACK)) {
      setProp(e, "park:tip", 0);
      b.phase = "wait";
      b.next = t + ticks(b.again ? BIG.BUCKET_WARN : BIG.BUCKET_EVERY);
      b.again = false;
    }
  },
  start(th, def, g) {
    const i = freeSpot(th, def.spots.length, g);
    takeSpot(th, g, i);
    g.use = { spot: i, phase: 0 };
  },
  step(th, def, g) {
    const u = g.use;
    const t = now();
    const b = bucketOf(th);
    if (u.phase === 0) {
      setPose(g, "walk");
      if (!glide(g, at3(th, def.spots[u.spot]))) return false;
      setPose(g, def.pose[g.kid ? "kid" : "big"] ?? "look");
      face(g, yawOf(th, lyaw(BUCKET.hinge[0] - def.spots[u.spot][0], BUCKET.hinge[2] - def.spots[u.spot][2]) || randInt(-180, 180)));
      if (Math.random() < 0.5) say(g, pick(SAYS.wait));
      u.pours = b.pours;
      u.until = t + ticks(BIG.BUCKET_WAIT);
      b.waiting.add(g);
      u.phase = 1;
      return false;
    }
    if (u.phase === 1) {
      if (b.pours > u.pours) {
        b.waiting.delete(g);
        setPose(g, "happy");
        say(g, `§b${pick(SAYS.bucket)}`);
        u.phase = 2;
        u.until = t + randInt(40, 60);
      } else if (t >= u.until) {
        b.waiting.delete(g);
        u.phase = 3;
      }
      return false;
    }
    if (u.phase === 2) {
      if (t >= u.until) u.phase = 3;
      return false;
    }
    takeSpot(th, g, -1);
    return backToEntrance(th, def, g);
  },
  stop(th, def, g) {
    bucketOf(th).waiting.delete(g);
    takeSpot(th, g, -1);
  },
});

// a thing's spots taken by guests (spot number -> guest), for the brains here that use spots of their own
function freeSpot(th, n, g) {
  const taken = rt(th).spots;
  const free = [...Array(n).keys()].filter((i) => !taken.has(i) || taken.get(i) === g);
  return free.length ? pick(free) : -1;
}
function takeSpot(th, g, i) {
  const taken = rt(th).spots;
  for (const [k, who] of taken) if (who === g) taken.delete(k);
  if (i >= 0) taken.set(i, g);
}

// =============================================================================== the Dolphin Lagoon
const DOLPHINS = DOLPHIN_NAMES.length;
function lagoonOf(th) {
  const r = rt(th);
  r.l ??= { t: 0, last: {}, leap: -999, leaps: 0, players: new Map() };
  return r.l;
}
/** Dolphin i's row of the loop now (the dolphins are half a lap apart). */
function dolphinRow(L, i) {
  const n = LOOP.length;
  return LOOP[(((L.t + Math.floor((n * i) / DOLPHINS)) % n) + n) % n];
}
const inPool = (th, pos) => {
  const q = local(th, pos);
  const [x0, x1, z0, z1] = LAGOON.pool;
  return q.x >= x0 && q.x <= x1 + 1 && q.z >= z0 && q.z <= z1 + 1 && q.y < 0.6;
};
function offDolphin(th, p) {
  system.run(() => {
    try {
      if (!valid(p) || ridingOn(p)) return;
      const q = local(th, p.location);
      const best = LAGOON.exits.reduce((a, b) => (Math.hypot(b[0] - q.x, b[2] - q.z) < Math.hypot(a[0] - q.x, a[2] - q.z) ? b : a));
      p.teleport(at3(th, best), { rotation: { x: 0, y: yawOf(th, lyaw(LAGOON.middle[0] - best[0], LAGOON.middle[2] - best[2])) } });
      breathe(p);
    } catch {}
  });
}
addBrain("lagoon", {
  room: (th, def, g) => rt(th).riders.size < def.cap && freeSpot(th, LAGOON.watch.length, g) >= 0,
  setup(th) {
    const L = lagoonOf(th);
    const wants = [];
    for (let i = 0; i < DOLPHINS; i++) {
      const [x, y, z, h] = dolphinRow(L, i);
      wants.push([`d${i}`, IDS.dolphin, [x, y, z], lyaw(Math.cos(h * DEG), Math.sin(h * DEG)), { "park:kind": i }]);
    }
    LAGOON.hoops.forEach(([x, z], i) => wants.push([`h${i}`, IDS.hoop, [x, 0, z], 0]));
    keepMobs(th, wants);
    for (let i = 0; i < DOLPHINS; i++) {
      const e = rt(th).mob[`d${i}`];
      try {
        if (valid(e) && e.nameTag !== DOLPHIN_NAMES[i]) e.nameTag = DOLPHIN_NAMES[i];
      } catch {}
    }
  },
  tick(th, def, t) {
    const m = rt(th).mob;
    if (!m) return;
    const L = lagoonOf(th);
    L.t++;
    for (let i = 0; i < DOLPHINS; i++) {
      const e = m[`d${i}`];
      if (!valid(e)) continue;
      const [x, y, z, h, pitch] = dolphinRow(L, i);
      try {
        e.teleport(pt(th, x, y, z), { rotation: { x: -pitch, y: yawOf(th, lyaw(Math.cos(h * DEG), Math.sin(h * DEG))) } });
      } catch {}
      const was = L.last[i];
      L.last[i] = y;
      if (was === undefined) continue;
      if ((was < 0.05 && y >= 0.05) || (was > 0.05 && y <= 0.05)) {
        const up = was < y;
        spray(th, PARTICLES.splash, x, 0.0, z);
        sound(OW(), up ? "random.swim" : "random.splash", pt(th, x, 0, z), { pitch: 1.1, volume: 0.6 });
        if (up) {
          L.leaps++;
          L.leap = t;
          for (const p of playersOn(e)) actionBar(p, `§b${pick(SAYS.hoop)}§r`);
        }
      }
    }
    // players on the dolphins: on (water breathing), off (onto the rim)
    if (t % 2 === 0) {
      const on = new Map();
      for (let i = 0; i < DOLPHINS; i++) for (const p of playersOn(m[`d${i}`])) on.set(p.id, [p, i]);
      for (const [id, [p]] of L.players) if (!on.has(id)) offDolphin(th, p);
      for (const [id, [p, i]] of on) {
        if (L.players.has(id)) continue;
        breathe(p);
        actionBar(p, `§bYou're riding ${DOLPHIN_NAMES[i]}!§r Sneak to get off.`);
        L.rides = (L.rides ?? 0) + 1;
      }
      L.players = on;
    }
    // in the lagoon (or on a dolphin) you can breathe under water
    if ((t + th.id) % 40 === 0) {
      try {
        for (const p of OW().getPlayers({ location: at3(th, LAGOON.middle), maxDistance: 16 })) {
          if (L.players.has(p.id) || inPool(th, p.location)) breathe(p);
        }
      } catch {}
    }
  },
  start(th, def, g) {
    const i = freeSpot(th, LAGOON.watch.length, g);
    takeSpot(th, g, i);
    g.use = { spot: i, path: LAGOON.watch[i][3], i: 0, phase: "walk" };
  },
  step(th, def, g) {
    const u = g.use;
    const t = now();
    const L = lagoonOf(th);
    const [, , yaw, path] = LAGOON.watch[u.spot];
    if (u.phase === "walk" || u.phase === "back") {
      setPose(g, "walk");
      const [x, z] = path[u.i];
      if (!glide(g, pt(th, x, 1, z), PARK.WALK)) return false;
      if (u.phase === "back") {
        if (--u.i < 0) u.phase = "home";
        return false;
      }
      if (++u.i < path.length) return false;
      u.phase = "watch";
      u.until = t + Math.round(rand(def.time[0], def.time[1]) * 20);
      u.calm = 0;
      u.leap = L.leap;
      setPose(g, "look");
      face(g, yawOf(th, yaw));
      cheer(def, g, 0.3);
      return false;
    }
    if (u.phase === "watch") {
      if (L.leap !== u.leap && t - L.leap < 6) {
        // a dolphin leapt: hooray!
        u.leap = L.leap;
        setPose(g, "happy");
        u.calm = t + 30;
        if (Math.random() < 0.4) say(g, pick(SAYS.dolphin));
        u.cheers = (u.cheers ?? 0) + 1;
        L.cheers = (L.cheers ?? 0) + 1;
      } else if (u.calm && t >= u.calm) {
        u.calm = 0;
        setPose(g, Math.random() < 0.35 ? "point" : "look");
      }
      if (t >= u.until) {
        u.phase = "back";
        u.i = path.length - 2;
        if (u.i < 0) u.phase = "home";
      }
      return false;
    }
    takeSpot(th, g, -1);
    return backToEntrance(th, def, g);
  },
  stop(th, def, g) {
    takeSpot(th, g, -1);
  },
  cleanup(th) {
    const L = lagoonOf(th);
    for (const [, [p]] of L.players) {
      eject(p);
      system.run(() => {
        try {
          if (valid(p)) p.teleport(at3(th, LAGOON.exits[2]));
        } catch {}
      });
    }
    L.players = new Map();
  },
});

// =============================================================================== the Ferris Wheel
const W = WHEEL;
const N = W.n;
function wheelOf(th) {
  const r = rt(th);
  r.w ??= {
    angle: ((th.wheel ?? 0) % 360 + 360) % 360, omega: 0, hold: 0, placed: false, queue: [], seat: {}, leaving: new Set(), players: new Map(),
    sprayed: {}, slots: new Map(), turns: 0, sprays: 0, stops: 0, saved: 0, rides: 0,
  };
  return r.w;
}
/** Gondola k's floor (the thing's own point) and its angle round the axle (degrees; -90 = at the bottom). */
function gondolaAt(k, angle) {
  const a = 90 - 45 * k - angle;
  return { x: W.axle[0] + W.radius * Math.cos(a * DEG), y: W.axle[1] + W.radius * Math.sin(a * DEG) - W.hang, z: W.axle[2], a };
}
const bottomOf = (angle) => (((Math.round((180 - angle) / 45) % N) + N) % N);
const apart = (a, b) => Math.abs(((((a - b) % 360) + 540) % 360) - 180);
const onStop = (angle) => Math.abs(angle / 45 - Math.round(angle / 45)) < 1e-3;
const gondolas = (th) => {
  const m = rt(th).mob;
  return m ? [...Array(N).keys()].map((k) => m[`g${k}`]) : [];
};
/** Where a guest sits in gondola k (a world point). */
function seatAt(th, w, k) {
  const g = gondolaAt(k, w.angle);
  return pt(th, g.x + W.seat[0], g.y + W.seat[1], g.z + W.seat[2]);
}
function moveWheel(th, w) {
  const m = rt(th).mob;
  setProp(m.wheel, "park:angle", Math.round(w.angle * 100) / 100);
  const yaw = yawOf(th, W.gondola_yaw);
  for (let k = 0; k < N; k++) {
    const g = gondolaAt(k, w.angle);
    try {
      m[`g${k}`].teleport(pt(th, g.x, g.y, g.z), { rotation: { x: 0, y: yaw } });
    } catch {}
  }
}
const ridden = (w) => Object.values(w.seat).some((g) => g.use?.phase === "ride") || w.players.size > 0;
const freeGondola = (w, k, gs) => !w.seat[k] && !playersOn(gs[k]).length;
const readyGuest = (w) => w.queue.find((g) => g.use?.phase === "line");
/** Somebody stepping in or out at the bottom: the wheel waits. */
const stepping = (w) => Object.values(w.seat).some((g) => g.use?.phase === "in") || w.leaving.size > 0;

function offGondola(th, p) {
  system.run(() => {
    try {
      if (!valid(p) || ridingOn(p)) return;
      const out = at3(th, W.out);
      const high = p.location.y - out.y > 1.2;
      effect(p, "slow_falling", 60);
      p.teleport(out, { rotation: { x: 0, y: yawOf(th, 180) } });
      if (high) actionBar(p, "§bBack down safe and sound!§r");
    } catch {}
  });
}
function sprinkle(th, w, k, g, guest) {
  const players = w.players.size ? [...w.players.values()].filter((r) => r[1] === k).map((r) => r[0]) : [];
  if (!players.length && !guest) return;
  const top = apart(g.a, 90) <= BIG.TOP;
  const t = now() + k * 5;
  const big = top && !w.sprayed[k];
  if (!big && t % BIG.SPRAY !== 0) return;
  if (top) w.sprayed[k] = true;
  else if (apart(g.a, -90) < 30) w.sprayed[k] = false; // (near the bottom again: a big shower next time at the top)
  for (const [nx, ny, nz] of W.nozzles) for (let n = 0; n < (big ? 3 : 1); n++) spray(th, PARTICLES.spray, g.x + nx, g.y + ny - 0.05, g.z + nz);
  w.sprays++;
  sound(OW(), "random.splash", pt(th, g.x, g.y + 2, g.z), { pitch: big ? 1.3 : 1.8, volume: big ? 0.8 : 0.25 });
  if (big) {
    for (const p of players) actionBar(p, `§b${pick(SAYS.spray)}§r`);
    if (guest) say(guest, `§b${pick(SAYS.spray)}`);
  }
}
/** Should the wheel stop with this angle's bottom gondola at the bottom? */
function wantStop(w, angle, da, gs) {
  const k = bottomOf(angle);
  const g = w.seat[k];
  if (g?.use?.phase === "ride" && g.use.turned + da >= 359) return true; // a guest gets out
  if (!ridden(w)) return true; // nobody on: rest
  return freeGondola(w, k, gs) && !!readyGuest(w); // a guest gets in
}

addBrain("wheel", {
  setup(th) {
    const w = wheelOf(th);
    const wants = [["wheel", IDS.wheel, W.axle, 0, { "park:angle": Math.round(w.angle * 100) / 100, "park:lights": 1 }]];
    for (let k = 0; k < N; k++) {
      const g = gondolaAt(k, w.angle);
      wants.push([`g${k}`, IDS.gondola, [g.x, g.y, g.z], W.gondola_yaw, { "park:colour": k % GONDOLA.colours, "park:lights": 1 }]);
    }
    if (keepMobs(th, wants)) w.placed = false;
  },
  tick(th, def, t) {
    const m = rt(th).mob;
    const gs = gondolas(th);
    if (!m || !valid(m.wheel) || gs.some((e) => !valid(e))) return;
    const w = wheelOf(th);
    if (!w.placed) {
      // (after a restart, or a gondola made again: every gondola where the wheel's angle says)
      w.placed = true;
      moveWheel(th, w);
    }
    // players in the gondolas: getting on, getting off
    const on = new Map();
    for (let k = 0; k < N; k++) for (const p of playersOn(gs[k])) on.set(p.id, [p, k]);
    for (const [id, [p]] of w.players) if (!on.has(id)) offGondola(th, p);
    for (const [id, [p]] of on) {
      if (w.players.has(id)) continue;
      actionBar(p, "§bUp you go!§r Sneak to get off.");
      w.rides++;
    }
    w.players = on;

    const full = 360 / BIG.REV / 20; // degrees a tick
    const acc = full / (BIG.SPIN_UP * 20);
    let stopped = false;
    if (w.omega <= 0) {
      if (t < w.hold || stepping(w)) return;
      const k = bottomOf(w.angle);
      if (onStop(w.angle)) {
        // let a guest out of the bottom gondola, or a waiting guest in
        const g = w.seat[k];
        if (g?.use?.phase === "ride" && g.use.turned >= 359) {
          g.use.phase = "out";
          delete w.seat[k];
          w.leaving.add(g);
          w.hold = t + ticks(BIG.HOLD);
          return;
        }
        const next = readyGuest(w);
        if (next && freeGondola(w, k, gs)) {
          w.queue.splice(w.queue.indexOf(next), 1);
          w.slots.delete(next);
          w.seat[k] = next;
          next.use.phase = "in";
          next.use.k = k;
          w.hold = t + ticks(BIG.HOLD);
          return;
        }
        if (!ridden(w)) return; // nobody on: the wheel rests
      }
      w.omega = acc;
    } else w.omega = Math.min(full, w.omega + acc);
    const before = w.angle;
    let after = before + w.omega;
    if (Math.floor(after / 45) !== Math.floor(before / 45) || onStop(after)) {
      const b = Math.floor(after / 45 + 1e-6) * 45;
      if (b > before + 1e-6 && wantStop(w, b, b - before, gs)) {
        after = b;
        w.omega = 0;
        w.hold = t + ticks(BIG.HOLD);
        w.stops++;
        stopped = true;
      }
    }
    const da = after - before;
    w.angle = ((after % 360) + 360) % 360;
    for (const g of Object.values(w.seat)) if (g.use?.phase === "ride") g.use.turned += da;
    moveWheel(th, w);
    for (let k = 0; k < N; k++) sprinkle(th, w, k, gondolaAt(k, w.angle), w.seat[k]?.use?.phase === "ride" ? w.seat[k] : undefined);
    if (stopped || t - w.saved >= BIG.SAVE) {
      w.saved = t;
      th.wheel = Math.round(w.angle * 1000) / 1000;
      saveState();
    }
  },
  start(th, def, g) {
    const w = wheelOf(th);
    const used = new Set(w.slots.values());
    const slot = W.line.findIndex((_, i) => !used.has(i));
    w.slots.set(g, Math.max(0, slot));
    w.queue.push(g);
    g.use = { phase: "walk", turned: 0 };
  },
  step(th, def, g) {
    const u = g.use;
    const w = wheelOf(th);
    if (u.phase === "walk") {
      setPose(g, "walk");
      if (!glide(g, at3(th, W.line[w.slots.get(g) ?? 0]))) return false;
      u.phase = "line";
      setPose(g, "stand");
      face(g, yawOf(th, 0));
      return false;
    }
    if (u.phase === "line") return false; // (the wheel's tick lets them in)
    if (u.phase === "in") {
      setPose(g, "walk");
      if (!glide(g, seatAt(th, w, u.k))) return false;
      u.phase = "ride";
      u.turned = 0;
      setPose(g, "ride");
      place(g, seatAt(th, w, u.k), yawOf(th, W.gondola_yaw));
      say(g, `§f${pick(SAYS.wheel)}`);
      return false;
    }
    if (u.phase === "ride") {
      place(g, seatAt(th, w, u.k), yawOf(th, W.gondola_yaw));
      return false;
    }
    if (u.phase === "out") {
      setPose(g, "walk");
      if (!glide(g, at3(th, W.out))) return false;
      w.leaving.delete(g);
      u.phase = "home";
      setPose(g, "happy");
      if (Math.random() < 0.6) say(g, pick(SAYS.out));
      u.until = now() + 20;
      return false;
    }
    if (u.phase === "home" && now() < u.until) return false;
    if (!backToEntrance(th, def, g)) return false;
    w.turns++;
    return true;
  },
  stop(th, def, g) {
    const w = wheelOf(th);
    const i = w.queue.indexOf(g);
    if (i >= 0) w.queue.splice(i, 1);
    w.slots.delete(g);
    w.leaving.delete(g);
    for (const [k, who] of Object.entries(w.seat)) if (who === g) delete w.seat[k];
  },
  cleanup(th) {
    const w = wheelOf(th);
    for (const [, [p]] of w.players) {
      eject(p);
      effect(p, "slow_falling", 80);
      system.run(() => {
        try {
          if (valid(p)) p.teleport(at3(th, W.out));
        } catch {}
      });
    }
    w.players = new Map();
  },
});

// A player who left the game up on the wheel comes back where they were, high in the air, with no gondola under
// them: put them back on the platform, floating down.
function rescue(p) {
  for (const th of bigOf("wheel")) {
    const q = local(th, p.location);
    const [w, d] = defOf(th).size;
    if (q.x < -1 || q.x > w + 1 || q.z < -1 || q.z > d + 1 || q.y < 2.5 || ridingOn(p)) continue;
    effect(p, "slow_falling", 80);
    p.teleport(at3(th, W.out), { rotation: { x: 0, y: yawOf(th, 180) } });
    return true;
  }
  return false;
}
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  const p = ev.player;
  system.runTimeout(() => {
    try {
      if (valid(p)) rescue(p);
    } catch {}
  }, 10);
});

// =============================================================================== for tests
addDebug("big", () => {
  const out = {};
  for (const th of things()) {
    const brain = defOf(th)?.brain;
    const r = rt(th);
    const base = { key: th.key, mobs: Object.keys(r.mob ?? {}).length, made: r.made ?? 0, removed: r.removed ?? 0 };
    if (brain === "wheel" && r.w) {
      const w = r.w;
      out[th.id] = {
        ...base, angle: r2(w.angle), omega: r2(w.omega * 20), bottom: bottomOf(w.angle), queue: w.queue.length, players: w.players.size,
        seat: Object.fromEntries(Object.entries(w.seat).map(([k, g]) => [k, [g.use?.phase, r2(g.use?.turned ?? 0)]])),
        turns: w.turns, sprays: w.sprays, stops: w.stops, rides: w.rides,
      };
    } else if (brain === "lagoon" && r.l) out[th.id] = { ...base, t: r.l.t, leaps: r.l.leaps, cheers: r.l.cheers ?? 0, players: r.l.players.size, rides: r.l.rides ?? 0 };
    else if (brain === "bucket" && r.b) out[th.id] = { ...base, phase: r.b.phase, tips: r.b.tips, pours: r.b.pours, soaked: r.b.soaked, waiting: r.b.waiting.size };
    else if (brain === "splashpad") out[th.id] = { ...base, jets: r.jets ?? 0 };
  }
  return out;
});

// big ride <id> [n]   put the player in the bottom gondola (or on dolphin n)
// big off             take the player off what they ride
// big tip <id>        the bucket tips now
// big where <id>      the thing's mobs: name -> [world x, y, z, own x, y, z]  (and the lagoon's loop row)
// big pt <id> x y z   a thing's own point in the world
addDebugCommand("big", (player, words) => {
  const [what, a, b] = words;
  if (what === "off") {
    const on = player && ridingOn(player);
    if (on) eject(player);
    return reply(!!on);
  }
  const th = thingById(Number(a));
  const def = th && defOf(th);
  if (!def) return reply("no such thing");
  const m = rt(th).mob ?? {};
  if (what === "ride") {
    let e;
    if (def.brain === "wheel") e = m[`g${bottomOf(wheelOf(th).angle)}`];
    else if (def.brain === "lagoon") e = m[`d${Number(b ?? 0)}`];
    let ok = false;
    try {
      ok = !!e && !!player && e.getComponent("minecraft:rideable").addRider(player);
    } catch {}
    return reply(ok);
  }
  if (what === "tip") {
    const bk = bucketOf(th);
    if (bk.phase === "wait") bk.next = now() + ticks(BIG.BUCKET_WARN);
    else bk.again = true; // (tipping already: again straight after)
    return reply(bk.phase);
  }
  if (what === "where") {
    const o = {};
    for (const [n, e] of Object.entries(m)) {
      if (!valid(e)) continue;
      const q = local(th, e.location);
      o[n] = [r2(e.location.x), r2(e.location.y), r2(e.location.z), r2(q.x), r2(q.y), r2(q.z)];
    }
    if (def.brain === "lagoon") o.rows = [...Array(DOLPHINS).keys()].map((i) => dolphinRow(lagoonOf(th), i).slice(0, 3));
    if (def.brain === "wheel") o.angle = wheelOf(th).angle;
    return reply(o);
  }
  if (what === "pt") return reply(pt(th, Number(b), Number(words[3]), Number(words[4])));
  reply(`no big command "${what}"`);
});
