// The kids' rides (tools/park/things/kids.py): the Fishing Shack Aquarium's five rides as things you buy and build
// anywhere, turned any of four ways.
//
//   "trampoline"  Jelly Trampoline. A kid hops K.HOPS times on a pad of their own. A PLAYER standing on a pad is
//                 thrown up (K.BOUNCE: about 2.5 blocks, too little to hurt); sneaking stops it.
//   "whales"      Rocking Whales. A kid climbs onto a free whale and rocks for K.KID_ROCK seconds. A player taps a
//                 whale to sit on it. A whale rocks only while somebody sits on it.
//   "carousel"    Seahorse Carousel. A guest steps onto a free seahorse and goes K.ROUNDS times round. A player taps
//                 a seahorse. It turns (and the music box plays) only while somebody rides; it speeds up and slows
//                 down gently. Where it stopped is kept in the thing's record (th.carousel).
//   "kidslide"    Playground Slide (two lanes) and Rainbow Slide (one). Guests wait at the foot, climb, wait for
//                 their lane, then slide down a path worked out tick by tick in Python (kids_table.js: SLIDES[key]
//                 .lanes[n].track, the thing's own squares) and sit a moment on the mat. A PLAYER who steps onto a
//                 lane's top sits on an invisible seat (park:kids_seat) moved down the same path; sneaking gets
//                 you off (from up high you float down), and anybody falling inside a slide floats down too.
//
// Every place goes through pt() / yawOf(), so all four turns work. The whales and seahorses are found again (never
// doubled) by keepMobs; the chutes are the things' own `mobs` (the core keeps those).
import { system, world } from "@minecraft/server";
import { OW, pick, actionBar, ding, sound, turn } from "../util.js";
import { things, defOf, thingById, saveState } from "../state.js";
import { pt, yawOf, rectOf } from "../build.js";
import { addBrain, rt, mobsOf, spawnMob, backToEntrance } from "../rides.js";
import { setPose, say, glide, place, face, yawTo } from "../people.js";
import { addDebug, addDebugCommand, reply } from "../commands.js";
import { K, IDS, SOUNDS, MUSIC, SAYS, TRAMP, WHALES, CAROUSEL, SLIDES } from "../kids_table.js";

const now = () => system.currentTick;
const DEG = Math.PI / 180;
const valid = (e) => {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
};
const r3 = (n) => Math.round(n * 1000) / 1000;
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
const ejectFrom = (e, p) => {
  try {
    if (valid(e) && valid(p)) e.getComponent("minecraft:rideable").ejectRider(p);
  } catch {}
};
const kill = (e) => {
  try {
    if (valid(e)) e.remove();
  } catch {}
};
/** A point of the thing's own ([x, y, z]) in the world. */
const W = (th, p) => pt(th, p[0], p[1], p[2]);
/** A world place -> the thing's own point (the opposite of pt). */
function local(th, pos) {
  const [x, z] = turn(pos.x - th.x - 0.5, pos.z - th.z - 0.5, (4 - th.f) & 3);
  return { x: x + 0.5, y: pos.y - th.y, z: z + 0.5 };
}
/** The thing's own yaw for a way (dx, dz) in its own squares (0 = toward the back). */
const lyaw = (dx, dz) => (Math.atan2(-dx, dz) * 180) / Math.PI;
const inBox = (q, b) => q.x >= b[0] && q.x <= b[1] && q.z >= b[2] && q.z <= b[3] && q.y >= b[4] && q.y <= b[5];
const play = (where, [id, pitch, volume], more = 0) => sound(OW(), id, where, { pitch: pitch + more, volume });
const say0 = (g, list, chance = 0.6) => {
  if (Math.random() < chance) say(g, pick(list));
};
/** Counters for tests: rt(th).st */
const stat = (th, name, n = 1) => {
  const r = rt(th);
  r.st ??= {};
  r.st[name] = (r.st[name] ?? 0) + n;
};
/** Players near a thing (inside its squares, `grow` more all round). */
function playersAt(th, def, grow = 2) {
  const r = rectOf(th, def, grow);
  return world.getAllPlayers().filter((p) => {
    try {
      const l = p.location;
      return p.dimension.id === "minecraft:overworld" && l.x >= r.x0 && l.x < r.x1 + 1 && l.z >= r.z0 && l.z < r.z1 + 1 && l.y >= th.y - 4 && l.y <= th.y + def.high + 6;
    } catch {
      return false;
    }
  });
}
function floatDown(p, ticks = 120) {
  try {
    if (!p.getEffect("slow_falling")) p.addEffect("slow_falling", ticks, { amplifier: 0, showParticles: false });
  } catch {}
}
/** Walk a guest along legs [[x, y, z, pose, speed name], ...] (one leg after another). -> true when all are done */
function legs(th, g, u) {
  const L = u.legs;
  if (u.leg >= L.length) return true;
  const [x, y, z, pose, speed] = L[u.leg];
  setPose(g, pose);
  if (glide(g, W(th, [x, y, z]), K[speed] ?? K.WALK)) u.leg++;
  return u.leg >= L.length;
}
const walkTo = (p) => [[...p, "walk", "WALK"]];
/** The last bit of a go: back to the entrance (counted for tests). */
function home(th, def, g) {
  if (!backToEntrance(th, def, g)) return false;
  stat(th, "done");
  return true;
}
/** Who starts a go (tests: nobody grown-up on a kids' ride). */
const started = (th, g) => stat(th, g.kid ? "kids" : "bigs");

/** Make sure a thing has each of its mobs exactly once. wants: [[name, id, at, yaw, props]] -> rt(th).mob */
function keepMobs(th, wants) {
  const r = rt(th);
  r.mob ??= {};
  const want = new Map(wants.map((w) => [w[0], w]));
  const seen = {};
  for (const [n, e] of Object.entries(r.mob)) if (want.has(n) && valid(e)) seen[n] = e;
  for (const e of mobsOf(th)) {
    if (e.typeId !== IDS.whale && e.typeId !== IDS.seahorse) continue;
    let n;
    try {
      n = e.getTags().find((t) => t.startsWith("park_m_"))?.slice(7);
    } catch {
      continue;
    }
    if (seen[n]?.id === e.id) continue;
    if (!n || !want.has(n) || seen[n]) {
      // a second copy (or one nothing wants): away with it
      for (const p of playersOn(e)) ejectFrom(e, p);
      kill(e);
      stat(th, "removed");
      continue;
    }
    seen[n] = e;
  }
  for (const [n, id, atp, yaw, props] of wants) {
    if (seen[n]) continue;
    try {
      seen[n] = spawnMob(th, id, n, atp, yaw, props ?? {});
      stat(th, "made");
    } catch (e) {
      console.warn(`[park] kids: ${n}: ${e}`);
    }
  }
  r.mob = seen;
}
const mobOf = (th, name) => (valid(rt(th).mob?.[name]) ? rt(th).mob[name] : undefined);

// =============================================================================== Jelly Trampoline
function trRt(th) {
  const r = rt(th);
  r.tr ??= { pads: new Map(), bounced: new Map() };
  return r.tr;
}
function bouncePlayers(th, def) {
  const t = trRt(th);
  const [x0, x1, z0, z1] = TRAMP.box;
  for (const p of playersAt(th, def, 1)) {
    if (ridingOn(p)) continue;
    let q, vy = 0, sneak = false;
    try {
      q = local(th, p.location);
      vy = p.getVelocity().y;
      sneak = p.isSneaking;
    } catch {
      continue;
    }
    if (q.x < x0 || q.x > x1 || q.z < z0 || q.z > z1) continue;
    if (sneak || q.y < TRAMP.top - 0.05 || q.y > TRAMP.top + 0.12 || vy > 0.05) continue;
    if (now() - (t.bounced.get(p.id) ?? -99) < K.BOUNCE_EVERY) continue;
    t.bounced.set(p.id, now());
    try {
      p.applyKnockback({ x: 0, z: 0 }, K.BOUNCE);
    } catch (e) {
      console.warn(`[park] kids: bounce: ${e}`);
    }
    stat(th, "bounces");
    ding(p, SOUNDS.boing[0], SOUNDS.boing[1] + Math.random() * 0.3, SOUNDS.boing[2]);
    if (Math.random() < 0.3) actionBar(p, pick(SAYS.boing));
  }
}
addBrain("trampoline", {
  start(th, def, g) {
    const t = trRt(th);
    started(th, g);
    const taken = new Set([...t.pads.values()].map(String));
    const free = TRAMP.pads.filter((p) => !taken.has(String(p)));
    const pad = pick(free.length ? free : TRAMP.pads);
    t.pads.set(g, pad);
    g.use = { phase: "in", legs: [...walkTo(TRAMP.gate), [pad[0] + 0.5, TRAMP.top, pad[1] + 0.5, "walk", "WALK"]], leg: 0, pad, t: 0, high: 0,
              yaw: Math.random() * 360 - 180 };
  },
  step(th, def, g) {
    const u = g.use;
    switch (u.phase) {
      case "in":
        if (legs(th, g, u)) {
          u.phase = "hop";
          say0(g, SAYS.kid_bounce, 0.6);
        }
        return false;
      case "hop": {
        const each = Math.round(K.HOP_TIME * 20);
        u.t++;
        const f = (u.t % each) / each;
        const y = TRAMP.top + 4 * K.HOP_HIGH * f * (1 - f);
        u.high = Math.max(u.high, y - TRAMP.top);
        setPose(g, "happy");
        place(g, W(th, [u.pad[0] + 0.5, y, u.pad[1] + 0.5]), yawOf(th, u.yaw));
        if (u.t % each === 0) {
          stat(th, "hops");
          if (Math.random() < 0.5) play(g.pos, SOUNDS.boing, 0.3);
        }
        if (u.t >= each * K.HOPS) {
          const r = rt(th);
          r.st ??= {};
          r.st.high = Math.max(r.st.high ?? 0, r3(u.high));
          trRt(th).pads.delete(g);
          u.phase = "out";
          u.legs = walkTo(TRAMP.gate);
          u.leg = 0;
        }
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
    trRt(th).pads.delete(g);
  },
  tick(th, def) {
    bouncePlayers(th, def);
  },
});

// =============================================================================== Rocking Whales
function whRt(th) {
  const r = rt(th);
  r.wh ??= WHALES.whales.map(() => ({ t: 0, pitch: 0, kid: null, on: false, pos: null }));
  return r.wh;
}
function whalePlace(th, i) {
  const [x, y, z, yaw] = WHALES.whales[i];
  return { ...W(th, [x, y, z]), yaw: yawOf(th, yaw) };
}
const whaleFree = (th, i) => !whRt(th)[i].kid && !!mobOf(th, `whale${i}`) && !playersOn(mobOf(th, `whale${i}`)).length;
const freeWhale = (th) => WHALES.whales.findIndex((_, i) => whaleFree(th, i));
addBrain("whales", {
  room: (th, def, g) => rt(th).riders.size < def.cap && freeWhale(th) >= 0,
  start(th, def, g) {
    started(th, g);
    const i = Math.max(0, freeWhale(th));
    whRt(th)[i].kid = g;
    g.use = { phase: "walk", i, legs: walkTo(WHALES.sides[i]), leg: 0 };
  },
  step(th, def, g) {
    const u = g.use;
    const w = whRt(th)[u.i];
    switch (u.phase) {
      case "walk":
        if (legs(th, g, u)) {
          u.phase = "ride";
          u.until = now() + Math.round(K.KID_ROCK * 20);
          w.on = true;
          say0(g, SAYS.kid_whale, 0.6);
        }
        return false;
      case "ride": {
        const p = w.pos ?? whalePlace(th, u.i);
        setPose(g, "ride");
        place(g, { x: p.x, y: p.y + WHALES.kid_up, z: p.z }, p.yaw);
        if (now() >= u.until) {
          w.kid = null;
          w.on = false;
          stat(th, "rocks");
          place(g, W(th, WHALES.sides[u.i]));
          u.phase = "off";
          u.legs = walkTo(WHALES.sides[u.i]);
          u.leg = 0;
        }
        return false;
      }
      case "off":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    for (const w of whRt(th)) {
      if (w.kid === g) {
        w.kid = null;
        w.on = false;
      }
    }
  },
  tick(th, def) {
    whRt(th).forEach((w, i) => {
      const e = mobOf(th, `whale${i}`);
      if (!e) return;
      const ridden = w.on || playersOn(e).length > 0;
      if (ridden) {
        w.t += 1 / 20;
        w.pitch = K.ROCK * Math.sin((2 * Math.PI * w.t) / K.ROCK_TIME);
      } else if (w.pitch !== 0) {
        w.pitch *= 0.85;
        if (Math.abs(w.pitch) < 0.3) {
          w.pitch = 0;
          w.t = 0;
        }
      } else {
        w.pos = null;
        return;
      }
      const p = whalePlace(th, i);
      const bob = Math.abs(Math.sin(w.pitch * DEG)) * 0.12;
      w.pos = { x: p.x, y: p.y + bob, z: p.z, yaw: p.yaw };
      const r = rt(th);
      r.st ??= {};
      r.st.pitch = Math.max(r.st.pitch ?? 0, r3(Math.abs(w.pitch)));
      try {
        e.teleport({ x: p.x, y: p.y + bob, z: p.z }, { rotation: { x: w.pitch, y: p.yaw } });
      } catch {}
    });
  },
  setup(th, def) {
    keepMobs(th, WHALES.whales.map((w, i) => [`whale${i}`, IDS.whale, [w[0], w[1], w[2]], w[3]]));
  },
  cleanup(th, def) {
    for (let i = 0; i < WHALES.whales.length; i++) for (const p of playersOn(mobOf(th, `whale${i}`))) ejectFrom(mobOf(th, `whale${i}`), p);
  },
});

// =============================================================================== Seahorse Carousel
const N = CAROUSEL.n;
function caRt(th) {
  const r = rt(th);
  r.ca ??= { angle: th.carousel ?? 0, omega: 0, note: 0, moved: false, kids: Array(N).fill(null), on: Array(N).fill(false), pos: [], saved: now() };
  return r.ca;
}
/** Where seahorse i is at the carousel's angle (world), and its own point (lx, ly, lz). */
function horsePlace(th, c, i) {
  const a = (c.angle + (i * 360) / N) * DEG;
  const bob = Math.sin((c.angle * 3 + i * 90) * DEG) * K.BOB;
  const lx = CAROUSEL.centre[0] + CAROUSEL.radius * Math.cos(a);
  const lz = CAROUSEL.centre[1] + CAROUSEL.radius * Math.sin(a);
  const ly = CAROUSEL.base + bob;
  return { ...W(th, [lx, ly, lz]), yaw: yawOf(th, lyaw(-Math.sin(a), Math.cos(a))), lyaw: lyaw(-Math.sin(a), Math.cos(a)), lx, ly, lz };
}
const horseFree = (th, i) => !caRt(th).kids[i] && !!mobOf(th, `horse${i}`) && !playersOn(mobOf(th, `horse${i}`)).length;
function freeHorse(th) {
  for (let i = 0; i < N; i++) if (horseFree(th, i)) return i;
  return -1;
}
function stepCarousel(th) {
  const c = caRt(th);
  const horses = [...Array(N).keys()].map((i) => mobOf(th, `horse${i}`));
  if (horses.some((e) => !e)) return;
  const riders = c.on.some(Boolean) || horses.some((e) => playersOn(e).length);
  const want = riders ? K.SPIN : 0;
  const step = K.SPIN_UP / 20;
  c.omega = c.omega < want ? Math.min(want, c.omega + step) : Math.max(want, c.omega - step);
  if (c.omega <= 0 && !riders) {
    if (c.moved) {
      // (stopped: remember where, so that after a restart they go on from there)
      c.moved = false;
      th.carousel = r3(c.angle);
      saveState();
    }
    c.pos = horses.map((_, i) => horsePlace(th, c, i));
    return;
  }
  c.moved = true;
  c.angle = (c.angle + c.omega / 20) % 360;
  stat(th, "degrees", c.omega / 20);
  if (now() - c.saved > 100) {
    c.saved = now();
    th.carousel = r3(c.angle);
    saveState();
  }
  horses.forEach((e, i) => {
    const p = horsePlace(th, c, i);
    c.pos[i] = p;
    try {
      e.teleport({ x: p.x, y: p.y, z: p.z }, { rotation: { x: 0, y: p.yaw } });
    } catch {}
  });
  // the music box
  if (c.omega > K.SPIN * 0.3 && (now() + th.id) % K.NOTE_EVERY === 0) {
    const n = MUSIC[c.note++ % MUSIC.length];
    if (n !== null && n !== undefined) {
      try {
        OW().playSound(SOUNDS.music[0], W(th, CAROUSEL.music), { pitch: 2 ** ((n - 12) / 12), volume: SOUNDS.music[2] });
      } catch {}
      stat(th, "notes");
    }
  }
}
addBrain("carousel", {
  room: (th, def, g) => rt(th).riders.size < def.cap && freeHorse(th) >= 0,
  start(th, def, g) {
    started(th, g);
    const c = caRt(th);
    const i = Math.max(0, freeHorse(th));
    c.kids[i] = g;
    g.use = { phase: "walk", i, legs: walkTo(CAROUSEL.gate), leg: 0, turned: 0 };
  },
  step(th, def, g) {
    const u = g.use;
    const c = caRt(th);
    const p = c.pos[u.i] ?? horsePlace(th, c, u.i);
    const seat = { x: p.x, y: p.y + CAROUSEL.kid_up, z: p.z };
    switch (u.phase) {
      case "walk":
        if (legs(th, g, u)) u.phase = "hop";
        return false;
      case "hop":
        // (onto the seahorse: it may be moving round with other riders)
        setPose(g, "walk");
        if (glide(g, seat, K.HOP_ON)) {
          u.phase = "ride";
          c.on[u.i] = true;
          say0(g, g.kid ? SAYS.kid_carousel : SAYS.big_carousel, 0.6);
        }
        return false;
      case "ride":
        setPose(g, "ride");
        place(g, seat, p.yaw);
        u.turned += c.omega / 20;
        if (u.turned >= K.ROUNDS * 360) {
          c.on[u.i] = false;
          c.kids[u.i] = null;
          stat(th, "rounds");
          place(g, { x: p.x, y: th.y + 1, z: p.z });
          u.phase = "off";
          u.legs = walkTo(CAROUSEL.gate);
          u.leg = 0;
        }
        return false;
      case "off":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        return home(th, def, g);
    }
  },
  stop(th, def, g) {
    const c = caRt(th);
    for (let i = 0; i < N; i++) {
      if (c.kids[i] === g) {
        c.kids[i] = null;
        c.on[i] = false;
      }
    }
  },
  tick(th, def) {
    stepCarousel(th);
  },
  setup(th, def) {
    const c = caRt(th);
    keepMobs(th, [...Array(N).keys()].map((i) => {
      const p = horsePlace(th, c, i);
      return [`horse${i}`, IDS.seahorse, [p.lx, p.ly, p.lz], p.lyaw, { "park:colour": i }];
    }));
    // (standing still: every seahorse exactly where the angle says - after a restart too)
    if (c.omega <= 0) {
      for (let i = 0; i < N; i++) {
        const e = mobOf(th, `horse${i}`);
        if (!e || playersOn(e).length) continue;
        const p = horsePlace(th, c, i);
        try {
          e.teleport({ x: p.x, y: p.y, z: p.z }, { rotation: { x: 0, y: p.yaw } });
        } catch {}
      }
    }
  },
  cleanup(th, def) {
    for (let i = 0; i < N; i++) for (const p of playersOn(mobOf(th, `horse${i}`))) ejectFrom(mobOf(th, `horse${i}`), p);
  },
});

// a player taps a whale or a seahorse: the game sits them on it (rideable); one with a guest on it is taken
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const t = ev.target;
  if (t?.typeId !== IDS.whale && t?.typeId !== IDS.seahorse) return;
  let th, name;
  try {
    const tag = t.getTags().find((x) => /^park_t\d+$/.test(x));
    th = tag && thingById(Number(tag.slice(6)));
    name = t.getTags().find((x) => x.startsWith("park_m_"))?.slice(7);
  } catch {}
  const player = ev.player;
  const whale = t.typeId === IDS.whale;
  const i = Number(String(name ?? "").replace(/\D/g, ""));
  const taken = th && (whale ? !!rt(th).wh?.[i]?.kid : !!rt(th).ca?.kids[i]);
  if (taken) {
    ev.cancel = true;
    system.run(() => actionBar(player, SAYS.taken));
    return;
  }
  system.run(() => {
    if (!valid(player)) return;
    actionBar(player, whale ? SAYS.on_whale : SAYS.on_carousel);
    // (if the game did not sit them down by itself, do it)
    system.runTimeout(() => {
      try {
        if (valid(player) && valid(t) && !ridingOn(player) && !ridersOf(t).length) t.getComponent("minecraft:rideable").addRider(player);
      } catch {}
    }, 3);
  });
});

// =============================================================================== the slides
/** A path of a thing's own points (one a tick) in the world, with the way to face at each. */
function worldPath(th, pts) {
  const w = pts.map((p) => W(th, p));
  return w.map((p, i) => {
    const a = w[Math.max(0, i - 1)];
    const b = w[Math.min(w.length - 1, i + 1)];
    return { x: p.x, y: p.y, z: p.z, yaw: (b.x - a.x) ** 2 + (b.z - a.z) ** 2 > 1e-6 ? yawTo(a, b) : yawOf(th, 0) };
  });
}
function slRt(th) {
  const r = rt(th);
  if (!r.sl) {
    const S = SLIDES[defOf(th).key];
    r.sl = { lanes: S.lanes.map((L) => ({ path: worldPath(th, L.track), last: -999, top: null })), rides: new Map(), again: new Map(), told: new Map() };
  }
  return r.sl;
}
const laneFree = (lane) => now() - lane.last >= K.GAP;
const lastRides = {}; // (for tests) the last player ride down each kind of slide
const guestLogs = {}; // (for tests) a guest's last whole go down each kind of slide

function startRide(th, def, player, n) {
  const S = SLIDES[def.key];
  const s = slRt(th);
  const lane = s.lanes[n];
  const p0 = lane.path[0];
  let seat;
  try {
    const t0 = S.lanes[n].track[0];
    seat = spawnMob(th, IDS.seat, "seat", [t0[0], t0[1] + K.SEAT_UP, t0[2]]);
    seat.teleport({ x: p0.x, y: p0.y + K.SEAT_UP, z: p0.z }, { rotation: { x: 0, y: p0.yaw } });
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
  lane.last = now();
  const m = { seat, player, n, i: 0, t0: now(), log: { key: def.key, id: th.id, lane: n, ok: null, samples: [] } };
  lastRides[def.key] = m.log;
  s.rides.set(player.id, m);
  play(player.location, SOUNDS.wheee);
  actionBar(player, def.key === "rainbow_slide" ? SAYS.on_rainbow : SAYS.on_kiddie);
  stat(th, "player_rides");
  return true;
}
function endRide(th, def, m, ok) {
  const S = SLIDES[def.key];
  const s = slRt(th);
  s.rides.delete(m.player.id);
  m.log.ok = ok;
  m.log.ticks = now() - m.t0;
  ejectFrom(m.seat, m.player);
  kill(m.seat);
  s.again.set(m.player.id, now() + K.AGAIN);
  const player = m.player;
  if (!valid(player)) return;
  if (ok) {
    const land = W(th, S.lanes[m.n].land);
    // (get off first; the move a tick later - a move in the same tick does not stick)
    system.run(() => {
      try {
        if (valid(player) && !ridingOn(player)) player.teleport(land);
      } catch {}
    });
    actionBar(player, pick(SAYS.landed));
    ding(player, SOUNDS.land[0], SOUNDS.land[1], SOUNDS.land[2]);
  } else {
    try {
      if (local(th, player.location).y > K.SAFE_FALL) floatDown(player);
    } catch {}
  }
}
function stepRides(th, def) {
  const S = SLIDES[def.key];
  const s = slRt(th);
  for (const m of [...s.rides.values()]) {
    if (!valid(m.seat) || !valid(m.player)) {
      endRide(th, def, m, false);
      continue;
    }
    // got off (sneaked): the ride stops (the first ticks: getting on may take a moment)
    if (now() - m.t0 > 3 && !ridersOf(m.seat).some((r) => r.id === m.player.id)) {
      endRide(th, def, m, false);
      continue;
    }
    const path = s.lanes[m.n].path;
    try {
      const l = m.player.location;
      if (m.log.samples.length < 400) m.log.samples.push([now() - m.t0, r3(l.x), r3(l.y), r3(l.z), r3(path[m.i].y + K.SEAT_UP)]);
    } catch {}
    if (m.i >= path.length - 1) {
      endRide(th, def, m, true);
      continue;
    }
    m.i++;
    const p = path[m.i];
    try {
      m.seat.teleport({ x: p.x, y: p.y + K.SEAT_UP, z: p.z }, { rotation: { x: 0, y: p.yaw } });
    } catch {}
    if (m.i === S.lanes[m.n].hit) play(p, SOUNDS.land);
  }
}
function watchPlayers(th, def) {
  const S = SLIDES[def.key];
  const s = slRt(th);
  const T = now();
  for (const p of playersAt(th, def)) {
    if (ridingOn(p)) continue;
    let q, vy = 0, ground = true;
    try {
      q = local(th, p.location);
      vy = p.getVelocity().y;
      ground = p.isOnGround;
    } catch {
      continue;
    }
    // falling from up high inside the slide's squares: float down
    const [x0, x1, z0, z1] = S.box;
    if (!ground && vy < -0.25 && q.y > K.SAFE_FALL && q.x >= x0 && q.x <= x1 && q.z >= z0 && q.z <= z1) floatDown(p);
    if (p.isSneaking || T < (s.again.get(p.id) ?? 0)) continue;
    const n = S.lanes.findIndex((L) => inBox(q, L.start));
    if (n < 0) continue;
    if (!laneFree(s.lanes[n])) {
      if (T - (s.told.get(p.id) ?? -99) > 40) {
        s.told.set(p.id, T);
        actionBar(p, SAYS.busy);
      }
      continue;
    }
    startRide(th, def, p, n);
  }
}
function logGuest(def, g, u) {
  u.log ??= { key: def.key, phases: [], samples: [] };
  if (u.log.phases[u.log.phases.length - 1] !== u.phase) u.log.phases.push(u.phase);
  if (u.log.samples.length < 600) u.log.samples.push([now(), r3(g.pos.x), r3(g.pos.y), r3(g.pos.z), g.pose]);
}

// a guest's go:  queue -> up (to the ladder, climb, onto the top) -> top (wait for the lane) -> board -> slide
//   -> land (a moment on the mat) -> out (off the mat, round to the front) -> back to the entrance
function climb(th, def, g, n) {
  const S = SLIDES[def.key];
  slRt(th).lanes[n].top = g;
  g.use = { phase: "up", n, legs: S.lanes[n].in, leg: 0, log: g.use?.log };
  say0(g, SAYS.kid_climb, 0.4);
}
const freeTop = (th) => slRt(th).lanes.findIndex((L) => L.top === null || !rt(th).riders.has(L.top));
addBrain("kidslide", {
  start(th, def, g) {
    started(th, g);
    const S = SLIDES[def.key];
    const queued = [...rt(th).riders].filter((o) => o !== g && o.use?.phase === "queue").length;
    g.use = { phase: "queue", legs: walkTo(S.queue[queued % S.queue.length]), leg: 0 };
  },
  step(th, def, g) {
    const S = SLIDES[def.key];
    const s = slRt(th);
    const u = g.use;
    logGuest(def, g, u);
    switch (u.phase) {
      case "queue": {
        legs(th, g, u);
        if (u.leg >= u.legs.length) {
          setPose(g, "stand");
          face(g, yawOf(th, 0));
        }
        const n = freeTop(th);
        if (n >= 0) climb(th, def, g, n);
        return false;
      }
      case "up":
        if (legs(th, g, u)) {
          u.phase = "top";
          setPose(g, "happy");
          face(g, yawOf(th, 0));
        }
        return false;
      case "top": {
        const lane = s.lanes[u.n];
        if (!laneFree(lane)) return false;
        lane.last = now();
        lane.top = null;
        u.phase = "board";
        return false;
      }
      case "board": {
        const lane = s.lanes[u.n];
        setPose(g, "walk");
        if (glide(g, lane.path[0], K.WALK)) {
          u.phase = "slide";
          u.i = 0;
          lane.last = now();
          setPose(g, "slide");
          say0(g, def.key === "rainbow_slide" ? SAYS.kid_rainbow : SAYS.kid_slide, 0.7);
          play(lane.path[0], SOUNDS.wheee);
        }
        return false;
      }
      case "slide": {
        const path = s.lanes[u.n].path;
        const p = path[Math.min(u.i, path.length - 1)];
        setPose(g, "slide");
        place(g, p, p.yaw);
        if (u.i === S.lanes[u.n].hit) play(p, SOUNDS.land);
        if (++u.i >= path.length) {
          u.phase = "land";
          u.until = now() + Math.round(K.LAND * 20);
          setPose(g, "sit");
          say0(g, SAYS.kid_land, 0.6);
          stat(th, "slid");
        }
        return false;
      }
      case "land":
        if (now() < u.until) return false;
        u.phase = "out";
        u.legs = S.lanes[u.n].out;
        u.leg = 0;
        return false;
      case "out":
        if (legs(th, g, u)) u.phase = "home";
        return false;
      default:
        if (!home(th, def, g)) return false;
        guestLogs[def.key] = u.log;
        return true;
    }
  },
  stop(th, def, g) {
    for (const lane of slRt(th).lanes) if (lane.top === g) lane.top = null;
  },
  tick(th, def) {
    stepRides(th, def);
    watchPlayers(th, def);
  },
  setup(th, def) {
    // seats nobody rides any more (after a restart...) go away
    const s = slRt(th);
    const busy = new Set([...s.rides.values()].map((m) => m.seat.id));
    for (const e of mobsOf(th, IDS.seat)) if (!busy.has(e.id)) kill(e);
  },
  cleanup(th, def) {
    const s = slRt(th);
    for (const m of [...s.rides.values()]) endRide(th, def, m, false);
  },
});

// =============================================================================== tests
const KIDS_BRAINS = new Set(["trampoline", "whales", "carousel", "kidslide"]);
addDebug("kids", () => {
  const out = {};
  for (const th of things()) {
    const def = defOf(th);
    if (!def || !KIDS_BRAINS.has(def.brain)) continue;
    const r = rt(th);
    const o = { key: def.key, riders: r.riders.size, ...(r.st ?? {}) };
    if (def.brain === "carousel" && r.ca) Object.assign(o, { angle: r3(r.ca.angle), omega: r3(r.ca.omega), on: r.ca.on.filter(Boolean).length });
    if (def.brain === "whales" && r.wh) o.pitches = r.wh.map((w) => r3(w.pitch));
    if (def.brain === "kidslide" && r.sl) o.rides = r.sl.rides.size;
    if (o.degrees) o.degrees = Math.round(o.degrees);
    out[th.id] = o;
  }
  return out;
});
// kids off | kids ride <thing id> <n> | kids where <thing id> | kids log <key> [from] [n] | kids guestlog <key> [from] [n]
addDebugCommand("kids", (player, words) => {
  const [what, a, b, c] = words;
  if (what === "off") {
    const on = ridingOn(player);
    ejectFrom(on, player);
    return reply(on ? on.typeId : null);
  }
  if (what === "ride") {
    const th = thingById(Number(a));
    const def = th && defOf(th);
    const e = def && mobOf(th, `${def.brain === "whales" ? "whale" : "horse"}${Number(b) || 0}`);
    let ok = false;
    try {
      ok = !!e && e.getComponent("minecraft:rideable").addRider(player);
    } catch {}
    return reply(ok);
  }
  if (what === "where") {
    const th = thingById(Number(a));
    const def = th && defOf(th);
    if (!def) return reply(null);
    const out = {};
    const r = rt(th);
    for (const [n, e] of Object.entries(r.mob ?? {})) {
      if (!valid(e)) continue;
      const l = e.location;
      const q = local(th, l);
      out[n] = [r3(l.x), r3(l.y), r3(l.z), r3(q.x), r3(q.y), r3(q.z)];
    }
    if (r.ca) out.angle = r3(r.ca.angle);
    if (r.wh) out.pitch = r.wh.map((w) => r3(w.pitch));
    return reply(out);
  }
  if (what === "log" || what === "guestlog") {
    const L = what === "log" ? lastRides[a] : guestLogs[a];
    if (!L) return reply(null);
    const from = Number(b) || 0;
    return reply({ ...L, n: L.samples.length, samples: L.samples.slice(from, from + (Number(c) || 0)) });
  }
  reply(null);
});
