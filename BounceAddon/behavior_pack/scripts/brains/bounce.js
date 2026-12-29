// Bouncing. Two halves, both driven by the tables of the things (tools/bounce/things.py):
//   GUESTS   the brain "bounce": a guest takes a free lane (def.LANES) and goes through its steps one by one: walk there,
//            jump there (an arc worked out in Python), stay a while, a puff of particles, a dunk. runLegs() does it for the
//            other brains too (games.js: the Big Blob).
//   PLAYERS  def.PLAY of every thing: pads that throw you up (each bounce higher), foam, the Sticky Wall, hoops, bells,
//            the Moon's slow falling, a trampoline on the ceiling, a wall to climb, pinball bumpers, a beam that lifts you, and
//            places that shoot you through the air (the cannon, the frog's mouth). And flips: press jump in the air; land them on a trampoline and guests who watch throw dollars.
// Near a trampoline (and in Bouncy Socks) falling never hurts.
import { system, world, ItemStack, InputButton, ButtonState, EntityDamageCause, EquipmentSlot } from "@minecraft/server";
import { OW, playersNow, pick, actionBar, ding, sound, particle, tellAll, turn } from "../util.js";
import { SAYS, PARK } from "../park_table.js";
import { things, defOf, state, saveState, addMoney } from "../state.js";
import { pt, yawOf, rectOf, isBusy } from "../build.js";
import { addBrain, rt, backToEntrance } from "../rides.js";
import { setPose, say, glide, place, face, yawTo } from "../people.js";
import { allGuests } from "../guests.js";
import { addDebug, addDebugCommand, reply } from "../commands.js";
import { B_IDS, PUFFS, SNDS, FLIP, TRICKS } from "../bounce_table.js";

const now = () => system.currentTick;
export const W = (th, p) => pt(th, p[0], p[1], p[2]);
const isNote = (name) => /^n\d+$/.test(name ?? ""); // ("n7": a note, 7 half steps over the lowest key of the Rainbow Piano)
const note = (name, where, volume = 1) => sound(OW(), "note.harp", where, { pitch: 2 ** ((Number(name.slice(1)) - 6) / 12), volume });
export const snd = (name, where, volume = 1) => isNote(name) ? note(name, where, volume) : SNDS[name] && sound(OW(), SNDS[name][0], where, { pitch: SNDS[name][1] + (Math.random() - 0.5) * 0.15, volume: SNDS[name][2] * volume });
export const puff = (kind, where) => particle(OW(), PUFFS[kind], where);
export const stat = (th, name, n = 1) => {
  const r = rt(th);
  r.st ??= {};
  r.st[name] = (r.st[name] ?? 0) + n;
};
/** A world place -> the thing's own point (the opposite of pt). */
export function local(th, pos) {
  const [x, z] = turn(pos.x - th.x - 0.5, pos.z - th.z - 0.5, (4 - th.f) & 3);
  return { x: x + 0.5, y: pos.y - th.y, z: z + 0.5 };
}
const inBox = (q, b) => q.x >= b[0] && q.y >= b[1] && q.z >= b[2] && q.x <= b[3] && q.y <= b[4] && q.z <= b[5];
const valid = (e) => {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
};

// =============================================================================== guests
const shout = (g, key, chance = PARK.SAY_CHANCE) => {
  if (SAYS[key] && Math.random() < chance) say(g, pick(SAYS[key]));
};
/** One tick of a guest going through steps. u = { i: which step, t: ticks in it }. -> true when all are done */
export function runLegs(th, def, g, u, legs) {
  const q = legs[u.i];
  if (!q) return true;
  const next = () => {
    u.i++;
    u.t = 0;
    u.from = undefined;
    return u.i >= legs.length;
  };
  switch (q[0]) {
    case "w":
      setPose(g, q[5]);
      return glide(g, W(th, q.slice(1, 4)), q[4]) ? next() : false;
    case "j": {
      const [, x, y, z, peak, up, down, pose, noise] = q;
      const to = W(th, [x, y, z]);
      const all = up + down;
      if (!u.from) {
        u.from = { ...g.pos };
        u.pose = pose === "trick" ? pick(all >= FLIP + 2 ? ["flip", "backflip", "star", "seat", "jump"] : ["jump", "star", "seat"]) : pose;
        // (whole turns only: the last bit of a long jump is flown standing up)
        u.turns = u.pose === "flip" || u.pose === "backflip" ? Math.max(1, Math.min(3, Math.floor(all / FLIP))) * FLIP : 0;
        if (u.pose === "stand") u.pose = "jump";
        if ((to.x - g.pos.x) ** 2 + (to.z - g.pos.z) ** 2 > 0.1) u.yaw = u.pose === "backflip" ? yawTo(to, g.pos) : yawTo(g.pos, to);
        else u.yaw = g.yaw + (Math.random() - 0.5) * 60;
        setPose(g, u.pose);
        if (isNote(noise)) {
          // (one tune at a time: whoever else is on the piano only goes boing)
          const r = rt(th);
          if (!r.tune || r.tune === g || !r.riders.has(r.tune) || r.tune.use?.home) r.tune = g;
          snd(r.tune === g ? noise : "boing", g.pos, r.tune === g ? 0.9 : 0.15);
          stat(th, "notes");
        } else if (noise) snd(noise, g.pos, 0.6);
        stat(th, "jumps");
        if (u.turns) {
          stat(th, "flips");
          shout(g, "flip", 0.12);
        } else if (u.i === 2) shout(g, def.says_key);
      }
      const t = ++u.t;
      const top = W(th, [x, peak, z]).y;
      const y1 = t < up ? top - (top - u.from.y) * ((up - t) / up) ** 2 : top - (top - to.y) * Math.min(1, (t - up) / down) ** 2;
      const f = Math.min(1, t / all);
      if (u.turns && t >= u.turns) setPose(g, "jump");
      place(g, { x: u.from.x + (to.x - u.from.x) * f, y: y1, z: u.from.z + (to.z - u.from.z) * f }, u.yaw);
      const r = rt(th);
      r.st ??= {};
      r.st.high = Math.max(r.st.high ?? 0, Math.round((g.pos.y - th.y - 1) * 10) / 10);
      if (t < all) return false;
      place(g, to, u.yaw);
      return next();
    }
    case "s":
      if (!u.t) {
        setPose(g, q[2]);
        if (q[4] !== null && q[4] !== undefined) face(g, yawOf(th, q[4]));
        if (q[3]) shout(g, q[3], 0.85);
      }
      return ++u.t >= q[1] * 20 ? next() : false;
    case "p": {
      const p = W(th, q.slice(2, 5));
      puff(q[1], p);
      if (q[5]) snd(q[5], p);
      return next();
    }
    case "d":
      dunk(th, def, q[1]);
      shout(g, "dunk", 0.7);
      return next();
    default:
      return next();
  }
}
const freeLane = (th, def) => {
  const held = (rt(th).lanes ??= new Map());
  const open = def.LANES.map((_, i) => i).filter((i) => {
    const h = held.get(i);
    return !h || (h.until <= now() && (!def.LANES[i].one || !h.who.size));
  });
  // (the spots that were used least go first, so guests spread out over all of them)
  const least = Math.min(...open.map((i) => held.get(i)?.n ?? 0));
  return open.length ? pick(open.filter((i) => (held.get(i)?.n ?? 0) === least)) : -1;
};
addBrain("bounce", {
  room: (th, def) => rt(th).riders.size < def.cap && freeLane(th, def) >= 0,
  start(th, def, g) {
    const i = Math.max(0, freeLane(th, def));
    const h = rt(th).lanes.get(i) ?? { who: new Set(), n: 0 };
    h.who.add(g);
    h.n++;
    h.until = now() + def.LANES[i].gap;
    rt(th).lanes.set(i, h);
    g.use = { lane: i, i: 0, t: 0 };
    stat(th, "began");
  },
  step(th, def, g) {
    const u = g.use;
    if (!u.home) {
      if (!runLegs(th, def, g, u, def.LANES[u.lane].legs)) return false;
      u.home = true;
      (rt(th).went ??= new Set()).add(u.lane);
      rt(th).lanes.get(u.lane)?.who.delete(g);
    }
    if (!backToEntrance(th, def, g)) return false;
    stat(th, "done");
    return true;
  },
  stop(th, def, g) {
    for (const h of rt(th).lanes?.values() ?? []) h.who.delete(g);
  },
  tick(th, def, T) {
    if (def.BEAT && T % 5 === 0) beat(th, def, T / 5);
    // now and then a puff of something (the volcano, the popcorn): `busy` = only while somebody is on it
    for (const [i, s] of (def.SPURTS ?? []).entries()) {
      if ((T + th.id * 7 + i * 13) % s.every || (s.busy && !rt(th).riders.size)) continue;
      const b = s.box;
      const p = W(th, [0, 1, 2].map((k) => b[k] + Math.random() * (b[k + 3] - b[k])));
      puff(s.puff, p);
      if (s.snd) snd(s.snd, p, s.volume ?? 0.5);
    }
    for (const [i, p] of (def.PUFFS ?? []).entries()) if ((T + th.id * 7 + i * 6) % 90 < 12 && T % 4 === 0) particle(OW(), "minecraft:basic_smoke_particle", W(th, p));
  },
});

// Glow Bounce's music: a drum, a hat and a little tune, for the players inside
const TUNE = [0, null, 7, null, 12, null, 7, 10, null, 5, null, 5, 9, null, 12, null, 3, null, 10, null, 15, null, 10, 12, null, 7, null, 5, 3, null, 2, null];
function beat(th, def, n) {
  for (const p of near(th, def, -1)) {
    if (n % 4 === 0) ding(p, "note.bd", 0.9, 0.7);
    if (n % 4 === 2) ding(p, "note.hat", 1.4, 0.4);
    const tone = TUNE[n % TUNE.length];
    if (tone !== null) ding(p, "note.bit", 2 ** ((tone - 9) / 12), 0.35);
  }
}

// =============================================================================== balls in the air
const flying = new Set();
/** A ball flies from one world place to another in `ticks` ticks, `high` blocks over the higher end; then done(ball, place). */
export function throwBall(from, to, ticks, high, colour = 0, done) {
  let e;
  try {
    e = OW().spawnEntity(B_IDS.BALL, from);
    e.setProperty("bounce:colour", colour);
  } catch {
    return done?.(undefined, to);
  }
  const top = Math.max(from.y, to.y) + high;
  const u = Math.sqrt(top - from.y), d = Math.sqrt(top - to.y);
  flying.add({ e, t: 0, step(b) {
    const f = Math.min(1, ++b.t / ticks);
    const s = f * (u + d);
    b.at = { x: from.x + (to.x - from.x) * f, y: top - (u - s) ** 2, z: from.z + (to.z - from.z) * f };
    if (f < 1) return true;
    done?.(e, to);
    return false;
  } });
}
/** A ball thrown by a player: it falls like a real one. hit(place) -> true if it hit something. */
export function hurlBall(from, way, speed, colour, hit) {
  let e;
  try {
    e = OW().spawnEntity(B_IDS.BALL, from);
    e.setProperty("bounce:colour", colour);
  } catch {
    return;
  }
  const v = { x: way.x * speed, y: way.y * speed + 0.08, z: way.z * speed };
  flying.add({ e, t: 0, at: { ...from }, left: 2, step(b) {
    b.t++;
    v.y -= 0.045;
    const to = { x: b.at.x + v.x, y: b.at.y + v.y, z: b.at.z + v.z };
    let block;
    try {
      block = OW().getBlock({ x: Math.floor(to.x), y: Math.floor(to.y), z: Math.floor(to.z) });
    } catch {}
    if (block && !block.isAir && !block.isLiquid && !block.typeId.includes("foam")) {
      if (b.left-- <= 0 || b.t > 100) return false;
      v.y = Math.abs(v.y) * 0.6; // (it bounces a little, then it is gone)
      v.x *= 0.5;
      v.z *= 0.5;
      snd("bonk", b.at, 0.4);
      return true;
    }
    b.at = to;
    return !hit(to) && b.t < 120;
  } });
}
/** Dunk: a ball drops through the hoop. */
function dunk(th, def, i) {
  const h = def.PLAY.hoops[i];
  if (!h) return;
  const p = W(th, h);
  throwBall({ x: p.x, y: p.y + 0.5, z: p.z }, { x: p.x, y: th.y + 1.1, z: p.z }, 14, 0.1, 1);
  snd("dunk", p, 0.6);
  puff("sparkle", p);
  stat(th, "dunks");
}
system.runInterval(() => {
  for (const b of flying) {
    let more = false;
    try {
      more = b.step(b);
      if (b.at) b.e.teleport({ x: b.at.x, y: b.at.y - 0.2, z: b.at.z });
    } catch {
      more = false;
    }
    if (more) continue;
    flying.delete(b);
    try {
      b.e.remove();
    } catch {}
  }
}, 1);

// =============================================================================== players
const who = new Map(); // player id -> { safe: no fall damage until this tick, pad, n: bounces in a row, last, flips, flipAt, held, rung, seat, wait }
const rec = (p) => {
  let r = who.get(p.id);
  if (!r) who.set(p.id, (r = { safe: 0, n: 0, last: -99, flips: 0, flipAt: -99, held: false, rung: new Set(), dunks: new Set(), wait: 0 }));
  return r;
};
export const keepSafe = (p, ticks) => (rec(p).safe = Math.max(rec(p).safe, now() + ticks));
function near(th, def, grow) {
  const r = rectOf(th, def, grow);
  return playersNow().filter(({ l }) => l.x >= r.x0 && l.x < r.x1 + 1 && l.z >= r.z0 && l.z < r.z1 + 1 && l.y >= th.y - 4 && l.y <= th.y + def.high + 14).map(({ p }) => p);
}
/** How hard to throw a player so that they go `high` blocks up (the game: each tick up by v, then v = (v - 0.08) x 0.98). */
const forces = new Map();
export function force(high) {
  const key = Math.round(high * 10);
  if (forces.has(key)) return forces.get(key);
  let lo = 0.1, hi = 6;
  for (let i = 0; i < 24; i++) {
    const mid = (lo + hi) / 2;
    let y = 0;
    for (let v = mid; v > 0; v = (v - 0.08) * 0.98) y += v;
    if (y < high) lo = mid;
    else hi = mid;
  }
  forces.set(key, hi);
  return hi;
}
/** Throw a player: `high` blocks up, and push = [x, z] in the thing's own directions. */
export function launch(th, p, high, push) {
  const [x, z] = push ? turn(push[0], push[1], th.f) : [0, 0];
  try {
    p.applyKnockback({ x, z }, force(high));
  } catch (e) {
    console.warn(`[bounce] bounce: ${e}`);
  }
  keepSafe(p, 50 + Math.round(high * 6)); // (as long as the flight takes, and a little more)
}
/** Fly a player along an arc on an unseen seat: they land exactly there (a sideways push is different for every player). */
export function flyPlayer(p, to, high, done, start) {
  const from = { ...(start ?? p.location) };
  let seat;
  try {
    seat = OW().spawnEntity(B_IDS.SEAT, from);
    if (!seat.getComponent("minecraft:rideable").addRider(p)) throw new Error("no seat");
  } catch {
    try {
      seat?.remove();
    } catch {}
    return false;
  }
  const top = Math.max(from.y, to.y) + high;
  const u = Math.sqrt(top - from.y), d = Math.sqrt(top - to.y);
  const ticks = Math.round(((u + d) * 20) / Math.sqrt(9)); // (as fast as the guests fly: G / 2 = 9)
  const yaw = yawTo(from, to);
  keepSafe(p, ticks + 80);
  // (one of the things in the air: the loop below moves it and takes it away)
  flying.add({ e: seat, t: 0, step(b) {
    const on = p.isValid && (seat.getComponent("minecraft:rideable").getRiders() ?? []).some((x) => x.id === p.id);
    if (!on && b.t > 3) return false; // (they sneaked off)
    const f = Math.min(1, ++b.t / ticks);
    const s = f * (u + d);
    seat.teleport({ x: from.x + (to.x - from.x) * f, y: top - (u - s) ** 2, z: from.z + (to.z - from.z) * f }, { rotation: { x: 0, y: yaw } });
    if (f < 1) return true;
    seat.getComponent("minecraft:rideable").ejectRider(p);
    system.run(() => {
      if (!p.isValid) return;
      p.teleport(to);
      done?.();
    });
    return false;
  } });
  return true;
}
const jumping = (p) => {
  try {
    if (p.inputInfo.getButtonState(InputButton.Jump) === ButtonState.Pressed) return true;
  } catch {}
  return false;
};
const socksOn = (p) => {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Feet)?.typeId === B_IDS.SOCKS;
  } catch {
    return false;
  }
};
const NAMES = ["", "FLIP!", "DOUBLE FLIP!", "TRIPLE FLIP!!", "QUADRUPLE FLIP!!!", "FIVE FLIPS!!!", "SIX FLIPS?!"];
/** One flip in the air. Forward, back, or (standing still) a surprise. */
export function flip(p, r = rec(p)) {
  let way = 0;
  try {
    way = p.inputInfo.getMovementVector().y;
  } catch {}
  const kind = way > 0.3 ? "front" : way < -0.3 ? "back" : pick(["front", "back", "twist"]);
  r.flips++;
  r.flipAt = now();
  try {
    p.playAnimation(`animation.bounce.player.${kind}`, { blendOutTime: 0.05 });
  } catch {}
  sound(p, SNDS.flip[0], undefined, { pitch: SNDS.flip[1] + r.flips * 0.12, volume: SNDS.flip[2] });
  actionBar(p, `§e${{ front: "Front flip", back: "Backflip", twist: "Twist" }[kind]}${r.flips > 1 ? ` x${r.flips}` : ""}§r`);
}
/** Landed: how many flips was that? Guests who watch throw dollars. */
function landed(th, p, r) {
  const n = r.flips - (r.flips && now() - r.flipAt < FLIP * 0.6 ? 1 : 0); // (still upside down: that one does not count)
  r.flips = 0;
  if (n < 1) return;
  actionBar(p, `§e§l${NAMES[Math.min(n, NAMES.length - 1)]}§r`);
  puff("sparkle", p.location);
  stat(th, "tricks", n);
  const l = p.location;
  const fans = [...allGuests()].filter((g) => g.pos && (g.pos.x - l.x) ** 2 + (g.pos.z - l.z) ** 2 < 400);
  if (fans.length && now() - (r.paid ?? -99) >= TRICKS.REST) {
    r.paid = now();
    addMoney(TRICKS.DOLLAR * Math.min(n, TRICKS.MOST));
    stat(th, "tips", TRICKS.DOLLAR * Math.min(n, TRICKS.MOST));
    ding(p, "random.orb", 1.4, 0.5);
    if (n > 1) say(pick(fans), pick(["WOW!", "Did you see that?", `${n} flips!`, "Do it again!"]));
  }
  const s = state();
  if (n >= TRICKS.RECORD && n > (s.flips?.n ?? 0)) {
    s.flips = { n, by: p.name };
    saveState();
    tellAll(`§e${p.name} did ${n} flips in one jump: a new park record!§r`);
  }
}

function bounce(th, def, p, q, r, vy, sneak) {
  const pads = def.PLAY.pads ?? [];
  let pad = pads.find(({ box: b, top }) => q.x >= b[0] - 0.2 && q.x <= b[2] + 0.2 && q.z >= b[1] - 0.2 && q.z <= b[3] + 0.2 && q.y >= top - 0.06 && q.y <= top + 0.13);
  if (pad && vy <= 0.05) r.touch = { pad, th: th.id, at: now() };
  else {
    // whoever holds the jump button hops off the mat before the throw comes: that hop is a bounce as well
    const t = r.touch;
    if (t && t.th === th.id && vy > 0.05 && now() - t.at <= 3 && now() - r.last >= 5 && !t.pad.wait) pad = t.pad;
    else {
      if (!pad) r.wait = r.settle = 0;
      return;
    }
  }
  if (sneak) {
    r.n = 0;
    r.flips = 0;
    r.wait = 0;
    r.top = undefined;
    return;
  }
  if (now() - r.last < 5) return;
  // still falling: a push now would lose part of its strength to the fall. Let the landing settle (three ticks at most)
  if (vy < -0.12 && (r.settle = (r.settle ?? 0) + 1) <= 3) return;
  r.settle = 0;
  if (pad.wait) {
    // a launch pad: stand on it and it counts down
    if (now() - r.last < 40) return;
    const left = pad.wait - r.wait;
    if (r.wait % 17 === 0 && left > 0) {
      actionBar(p, `§6§l${Math.ceil(left / 17)}...§r`);
      ding(p, SNDS.tick[0], 1 + r.wait / 60, SNDS.tick[2]);
    }
    if (++r.wait <= pad.wait) return;
    r.wait = 0;
    actionBar(p, "§c§lBLAST OFF!§r");
    puff("blast", p.location);
    snd("blast", p.location);
  }
  landed(th, p, r);
  if (now() - r.last > 100 || r.pad !== `${th.id}`) r.n = 0; // (somebody new, or after a rest: start low again)
  const [first, step, most] = pad.high;
  let high = Math.min(most, first + step * r.n);
  // (Boing Rock's big one: whoever falls onto it from high up is thrown nearly as high again)
  if (pad.spring) high = Math.max(high, Math.min(pad.spring, ((r.top ?? 0) - p.location.y) * 0.85));
  r.top = undefined;
  r.n++;
  r.pad = `${th.id}`;
  r.last = now();
  r.rung.clear();
  r.dunks.clear();
  launch(th, p, high, pad.push);
  snd(pad.note ?? "boing", p.location);
  if (pad.puff) puff(pad.puff, { ...p.location, y: p.location.y + 0.4 });
  stat(th, "bounces");
  if (pad.note) stat(th, "mynotes");
  if (r.n === 3 && !r.told) {
    r.told = true;
    actionBar(p, "§bPress jump in the air to do a flip! §7(sneak to stop)");
  }
}

const strike = (p, x, z, up) => {
  try {
    p.applyKnockback({ x, z }, up);
  } catch (e) {
    console.warn(`[bounce] knock: ${e}`);
  }
};
/** A trampoline on the ceiling: your head hits it, and down you go. */
function ceiling(th, roof, q, p, r, vy) {
  if (now() - (r.roofAt ?? -99) < 6 || now() - r.last > 60 || q.y + 1.8 < roof.y - 0.3 || vy < -0.1) return;
  const b = roof.box;
  if (q.x < b[0] || q.z < b[1] || q.x > b[2] || q.z > b[3]) return;
  r.rally = now() - (r.roofAt ?? -99) < 80 ? (r.rally ?? 0) + 1 : 1;
  r.roofAt = now();
  strike(p, 0, 0, -roof.down);
  snd("bonk", p.location);
  snd("boing", p.location, 0.8);
  puff("sparkle", { ...p.location, y: p.location.y + 1.8 });
  actionBar(p, `§b§lBOING!§r §f${r.rally} in a row`);
  stat(th, "roofs");
}
/** A wall to climb: walk against it (or hold jump) and up you go; stand still and you slide down slowly; sneak lets go. */
function climb(th, wall, p, q, r, vy) {
  let on = false;
  try {
    on = p.inputInfo.getMovementVector().y > 0.2 || jumping(p);
  } catch {}
  on ||= (r.push ?? 0) > now(); // (a test player has no keys to press)
  if (vy > 0.4) return; // (still flying up from the trampoline)
  try {
    if (on) p.addEffect("levitation", 4, { amplifier: wall.speed, showParticles: false });
    else p.addEffect("slow_falling", 5, { amplifier: 0, showParticles: false });
  } catch {}
  keepSafe(p, 100);
  if (on && now() - (r.gripAt ?? -99) >= 9) {
    r.gripAt = now();
    snd("grip", p.location, 0.6);
    stat(th, "grips");
  }
  if (now() - (r.wallAt ?? -999) > 100) actionBar(p, "§aWalk against the wall to climb! §7(sneak to let go)");
  r.wallAt = now();
}
/** Pinball: a round bumper throws you away from its middle, and you score. */
function bumpers(th, def, p, q, r) {
  if (now() - (r.bumpAt ?? -99) < 7) return;
  const b = def.PLAY.bump.find((m) => (q.x - m.at[0]) ** 2 + (q.z - m.at[1]) ** 2 < (m.r + 0.55) ** 2 && q.y < m.top + 0.4);
  if (!b) return;
  r.bumpAt = now();
  const dx = q.x - b.at[0], dz = q.z - b.at[1];
  const d = Math.hypot(dx, dz) || 1;
  const [x, z] = turn((dx / d) * 0.9, (dz / d) * 0.9, th.f);
  strike(p, x, z, 0.5);
  keepSafe(p, 60);
  r.score = (r.score ?? 0) + b.points;
  r.table = { th, at: now() };
  ding(p, "random.orb", 0.8 + Math.min(1.2, r.score / 3000), 0.8);
  snd("bump", p.location);
  puff("sparkle", { ...p.location, y: p.location.y + 1 });
  actionBar(p, `§e§l+${b.points}!§r §f${r.score} points`);
  stat(th, "bumps");
}
/** Off the pinball table (or no bumper for a long while): the score counts. */
function gameOver(p, r) {
  const { th } = r.table;
  const n = r.score;
  r.table = undefined;
  r.score = 0;
  if (n < 300) return;
  const s = state();
  if (n > (s.pinball?.n ?? 0)) {
    s.pinball = { n, by: p.name };
    saveState();
    tellAll(`§e${p.name} scored ${n} at Human Pinball: a new high score!§r`);
  } else actionBar(p, `§eGame over! ${n} points§r §7(the high score is ${s.pinball.n})`);
  stat(th, "games");
}
/** A place that shoots you through the air: stand in it, wait, and off you go (the Circus Cannon, the Hungry Frog). */
function shooter(th, s, p, r) {
  if (r.shot?.s === s && now() - r.shot.seen <= 5) {
    r.shot.seen = now();
    r.shot.t++;
  } else if (now() - (r.shotAt ?? -99) < 60) return;
  else {
    r.shot = { s, t: 0, seen: now() };
    if (s.in) {
      actionBar(p, s.in);
      if (s.in_snd) snd(s.in_snd, p.location);
    }
    if (s.grab) {
      try {
        p.teleport(W(th, s.grab));
      } catch {}
    }
    if (s.dark) {
      try {
        p.addEffect("blindness", s.wait + 10, { amplifier: 0, showParticles: false });
      } catch {}
    }
  }
  const left = s.wait - r.shot.t;
  if (s.count && left > 0 && r.shot.t % 17 === 0) {
    actionBar(p, `§6§l${Math.ceil(left / 17)}...§r`);
    ding(p, SNDS.tick[0], 1 + r.shot.t / 60, SNDS.tick[2]);
  }
  if (left > 0) return;
  r.shot = undefined;
  r.shotAt = now();
  const from = W(th, s.from);
  puff(s.puff, from);
  snd(s.snd, from);
  actionBar(p, s.out);
  const to = W(th, s.to);
  flyPlayer(p, to, s.high, () => {
    puff("sparkle", to);
    stat(th, "landed");
  }, from);
  stat(th, "shots");
}

function stick(th, spec, p, q, r) {
  if (r.seat || now() < (r.unstuck ?? 0) || !inBox(q, spec.box)) return;
  let seat;
  try {
    seat = OW().spawnEntity(B_IDS.SEAT, { ...p.location, y: p.location.y - 0.1 });
    seat.teleport(seat.location, { rotation: { x: 0, y: yawOf(th, spec.yaw) } });
    seat.addTag("bounce_sticky");
    if (!seat.getComponent("minecraft:rideable").addRider(p)) throw new Error("no seat");
  } catch (e) {
    try {
      seat?.remove();
    } catch {}
    return;
  }
  r.seat = seat;
  r.stuckAt = now();
  try {
    p.playAnimation("animation.bounce.player.star", { stopExpression: "!q.is_riding" });
  } catch {}
  snd("stick", p.location);
  puff("sparkle", p.location);
  actionBar(p, "§dSPLAT! You're stuck to the wall!§r §7(sneak to come off)");
  stat(th, "stuck");
}
function stuckTick(p, r) {
  if (!r.seat) return;
  const on = valid(r.seat) && (r.seat.getComponent("minecraft:rideable")?.getRiders() ?? []).some((x) => x.id === p.id);
  if (on && now() - r.stuckAt < 200) return;
  try {
    if (on) r.seat.getComponent("minecraft:rideable").ejectRider(p);
  } catch {}
  const seat = r.seat;
  r.seat = undefined;
  r.unstuck = now() + 25;
  keepSafe(p, 100);
  snd("peel", p.location);
  system.runTimeout(() => {
    try {
      seat.remove();
    } catch {}
  }, 2);
}

system.runInterval(() => {
  const all = playersNow();
  if (!all.length) return;
  const T = now();
  const places = things().filter((th) => th.built && !isBusy(th) && defOf(th)?.PLAY);
  for (const { p, l } of all) {
    const r = rec(p);
    let vy = 0, sneak = false, ground = true;
    try {
      vy = p.getVelocity().y;
      sneak = p.isSneaking;
      ground = p.isOnGround;
    } catch {
      continue;
    }
    stuckTick(p, r);
    if (T % 20 === 0) {
      r.socks = socksOn(p);
      if (r.socks) {
        try {
          p.addEffect("jump_boost", 45, { amplifier: 1, showParticles: false });
        } catch {}
      }
    }
    if (r.socks) keepSafe(p, 30);
    // flips: jump pressed (not held) while in the air
    const press = jumping(p);
    if (press && !r.held && !ground && r.safe > T && !r.seat && T - r.flipAt >= FLIP * 0.7 && T - r.last > 3) flip(p, r);
    r.held = press;
    r.top = Math.max(r.top ?? l.y, l.y);
    if (r.table && T - r.table.at > 160) gameOver(p, r);
    let here = false;
    for (const th of places) {
      const def = defOf(th);
      const box = rectOf(th, def, 3);
      if (l.x < box.x0 || l.x >= box.x1 + 1 || l.z < box.z0 || l.z >= box.z1 + 1 || l.y < th.y - 4 || l.y > th.y + def.high + 30) continue;
      here = true;
      keepSafe(p, 40);
      const q = local(th, l);
      const P = def.PLAY;
      bounce(th, def, p, q, r, vy, sneak);
      if (P.roof) ceiling(th, P.roof, q, p, r, vy);
      if (P.bump) bumpers(th, def, p, q, r);
      if (!sneak) for (const c of P.climb ?? []) if (inBox(q, c.box)) climb(th, c, p, q, r, vy);
      if (!sneak) for (const b of P.lift ?? []) if (inBox(q, b.box)) {
        try {
          p.addEffect("levitation", 4, { amplifier: b.speed, showParticles: false });
        } catch {}
        keepSafe(p, 120);
        if (T % 6 === 0) puff("beam", l);
        if (T - (r.liftAt ?? -99) > 60) {
          snd("beam", l);
          actionBar(p, "§aWooooOOOOooooo... §7(sneak to drop out of the beam)");
          stat(th, "lifts");
        }
        r.liftAt = T;
      }
      if (!r.seat) for (const s of P.shoot ?? []) if (inBox(q, s.box)) shooter(th, s, p, r);
      for (const b of P.slow ?? []) if (vy < -0.05 && inBox(q, b)) {
        try {
          p.addEffect("slow_falling", 8, { amplifier: 0, showParticles: false });
        } catch {}
      }
      const foam = (P.foam ?? []).some((b) => inBox(q, b));
      if (foam && !r.foam) {
        if (r.fell < -0.35) {
          landed(th, p, r);
          puff(P.foam_puff ?? "poof", { x: l.x, y: l.y + 0.8, z: l.z });
          snd("foam", l);
          if (!r.flips) actionBar(p, `§b${pick(P.foam_words ?? ["POOF!", "Squish!", "So soft!"])}§r`);
          stat(th, "poofs");
        }
      }
      r.foam = foam;
      if (!ground && !sneak) for (const s of P.stick ?? []) stick(th, s, p, q, r);
      (P.hoops ?? []).forEach((h, i) => {
        if (r.dunks.has(i) || ground || q.y + 1.8 < h[1] || (q.x - h[0]) ** 2 + (q.z - h[2]) ** 2 > 2.2) return;
        r.dunks.add(i);
        dunk(th, def, i);
        actionBar(p, "§6§lSLAM DUNK!§r");
        stat(th, "mydunks");
      });
      (P.bells ?? []).forEach((b, i) => {
        if (r.rung.has(i) || (q.x - b[0]) ** 2 + (q.z - b[2]) ** 2 > 4 || q.y + 1.9 < b[1] || q.y > b[1] + 2) return;
        r.rung.add(i);
        const at = W(th, b);
        const B = P.bell ?? {}; // (the Birthday Cake has a candle instead)
        snd(B.snd ?? "bell", at);
        puff(B.puff ?? "sparkle", at);
        actionBar(p, B.words ?? "§e§lDING DING DING!§r §fYou made it to the top!");
        stat(th, "bells");
      });
    }
    if (!here) r.foam = false;
    if (r.table && !things().some((th) => th === r.table.th)) r.table = undefined;
    if (ground && T - r.last > 3 && T - (r.touch?.at ?? -99) > 4) r.top = l.y; // (standing somewhere that is no trampoline)
    if (ground && T - r.last > 6 && r.flips && !r.settle) r.flips = 0; // (landed beside the trampoline)
    r.fell = vy;
  }
}, 1);

/** The Sock Shop: guests buy a pair; a player gets their own. */
addBrain("socks", {
  start(th, def, g) {
    g.use = { until: now() + Math.round((def.time[0] + Math.random() * (def.time[1] - def.time[0])) * 20) };
    setPose(g, "point");
    face(g, yawOf(th, 0));
  },
  step(th, def, g) {
    const u = g.use;
    if (now() < u.until) return false;
    if (!u.happy) {
      u.happy = true;
      u.until = now() + 25;
      setPose(g, "happy");
      shout(g, "socks", 0.8);
      stat(th, "done");
      return false;
    }
    g.bought = (g.bought ?? 0) + 1;
    return true;
  },
  tap(th, def, player) {
    if (player.isSneaking) return false;
    if (now() - (rec(player).socksAt ?? -100) < 20) return true;
    rec(player).socksAt = now();
    const bag = player.getComponent("minecraft:inventory").container;
    let have = socksOn(player);
    for (let i = 0; i < bag.size && !have; i++) have = bag.getItem(i)?.typeId === B_IDS.SOCKS;
    if (have) actionBar(player, "§dYou have your socks already. Put them on!");
    else {
      bag.addItem(new ItemStack(B_IDS.SOCKS, 1));
      ding(player, "random.pop", 1.3);
      actionBar(player, "§dBouncy Socks!§r Put them on your feet and jump.");
    }
    return true;
  },
});

// Falling never hurts near a trampoline (or in Bouncy Socks).
world.beforeEvents.entityHurt.subscribe((ev) => {
  if (ev.damageSource?.cause !== EntityDamageCause.fall || ev.hurtEntity?.typeId !== "minecraft:player") return;
  if ((who.get(ev.hurtEntity.id)?.safe ?? 0) > system.currentTick) ev.cancel = true;
});
world.afterEvents.playerLeave.subscribe((ev) => {
  const r = who.get(ev.playerId);
  try {
    r?.seat?.remove();
  } catch {}
  who.delete(ev.playerId);
});

// ------------------------------------------------------------------------------- tests
addDebug("bounce", (player) => {
  const r = player && who.get(player.id);
  return { flips: state().flips ?? null, pinball: state().pinball ?? null, balls: flying.size, me: r ? { n: r.n, flips: r.flips, score: r.score ?? 0, rally: r.rally ?? 0, stuck: !!r.seat, safe: r.safe > now(), socks: !!r.socks } : null };
});
// stats <id>: what has happened at a thing      flip: the player does a flip (a test player has no jump button)
addDebugCommand("stats", (player, words) => {
  const th = things().find((t) => t.id === Number(words[0]));
  reply(th ? { ...(rt(th).st ?? {}), riders: rt(th).riders.size, n: th.n ?? 0 } : null);
});
// lanes: { thing: [its lanes no guest has gone through yet] }
addDebugCommand("lanes", () => reply(Object.fromEntries(things().filter((t) => defOf(t)?.brain === "bounce").map((t) => {
  const left = defOf(t).LANES.map((_, i) => i).filter((i) => !rt(t).went?.has(i));
  return [t.key, left.length ? left : 0];
}))));
// climb <seconds>: as if the player walked against a climbing wall
addDebugCommand("climb", (player, words) => {
  rec(player).push = now() + Number(words[0]) * 20;
  reply(true);
});
addDebugCommand("flip", (player) => {
  flip(player);
  reply(rec(player).flips);
});
