// The Parking Lot (plans, models, numbers: tools/park/things/parking.py).
//
// Families come by car: a car drives out of the tunnel, along the lane and into a free bay; the family gets out on the
// pavement and walks to the Check-In Station like any other guests (guests.js). When they go home they walk back to
// their car, and when everybody is in it backs out and drives off through the other tunnel. The best lot also has a bus.
// How many more guests fit because of a lot is counted in park.js (mostGuests); this file only brings them.
//
//   lot = rt(th).lot = { cars: [car], bus, nextBus, honks }
//   car = { bay, e (mob), phase, s (blocks driven along its way in), x, z, yaw (own), v, plan: [people still inside],
//           who: [guests who came in it], t, held }     phase: "in" -> "parked" -> "back" -> "out" (then it is gone)
// The lane is one way. A car only comes in while nobody is backing out or wants to, and one only backs out when no car
// is on its way past, so they never get stuck.
import { system, world } from "@minecraft/server";
import { OW, pick, rand, randInt, sound } from "../util.js";
import { KIDS, GROWN_UPS } from "../park_table.js";
import { IDS, GO, COLOURS, LOADS, SAYS } from "../parking_table.js";
import { things, thingById, defOf, siteThing } from "../state.js";
import { at, pt, yawOf, enterOf, isBusy } from "../build.js";
import { fieldTo, cellIndex, standAt, onMap, FAR } from "../grid.js";
import { setPose, say, glide } from "../people.js";
import { addBrain, rt, spawnMob, mobsOf } from "../rides.js";
import { hooks, addGuest, hasGuest, walk, drop } from "../guests.js";
import { addDebugCommand, reply } from "../commands.js";

const now = () => system.currentTick;
const valid = (e) => !!e?.isValid;
const lotOf = (th) => (rt(th).lot ??= { cars: [], bus: undefined, nextBus: now() + randInt(...GO.BUS_EVERY) * 20, honks: 0, came: 0, buses: 0 });
const theLot = () => things().find((th) => th.built && !isBusy(th) && defOf(th)?.PARKING);

// ------------------------------------------------------------------------------- the way in
const straight = (P, bay) => P.bays[bay][0] - P.R - P.from; // along the lane before the turn
const wayLength = (P, bay) => straight(P, bay) + (P.R * Math.PI) / 2 + P.stop - P.R;
/** Where a car is after driving s blocks toward its bay: { x, z, yaw } in the lot's own squares. */
function poseAt(P, bay, s) {
  const [bx, row] = P.bays[bay];
  const a = straight(P, bay);
  if (s <= a) return { x: P.from + s, z: P.lane, yaw: -90 };
  const t = (s - a) / P.R;
  if (t < Math.PI / 2)
    return { x: bx - P.R + P.R * Math.sin(t), z: P.lane + row * P.R * (1 - Math.cos(t)), yaw: (Math.atan2(-Math.cos(t), row * Math.sin(t)) * 180) / Math.PI };
  return { x: bx, z: P.lane + row * (P.R + (t - Math.PI / 2) * P.R), yaw: row > 0 ? 0 : -180 };
}

function put(th, c) {
  try {
    c.e.teleport(pt(th, c.x, 1, c.z), { rotation: { x: 0, y: yawOf(th, c.yaw) } });
  } catch {}
}
function honk(th, c) {
  if (now() < (c.quiet ?? 0)) return;
  c.quiet = now() + 40;
  lotOf(th).honks++;
  const p = c.e.location;
  sound(OW(), "note.bit", p, { volume: 1, pitch: 0.75 });
  system.runTimeout(() => sound(OW(), "note.bit", p, { volume: 1, pitch: 0.75 }), 5);
  try {
    c.e.nameTag = pick(SAYS.beep);
    const e = c.e;
    system.runTimeout(() => valid(e) && (e.nameTag = ""), 30);
  } catch {}
}
/** Is a player standing just where a car is going? (dir 1 = forward, -1 = backing out) */
function playerInWay(th, c, dir, reach) {
  const a = (yawOf(th, c.yaw) * Math.PI) / 180;
  const p = pt(th, c.x, 1, c.z);
  const q = { x: p.x - Math.sin(a) * dir * reach, z: p.z + Math.cos(a) * dir * reach };
  return world.getAllPlayers().some((pl) => pl.dimension.id === "minecraft:overworld" && Math.abs(pl.location.y - p.y) < 2.5 &&
    (pl.location.x - q.x) ** 2 + (pl.location.z - q.z) ** 2 < 1.5 ** 2);
}
/** It waits for a player in its way, and beeps; but not for ever. -> true while it waits */
function waits(th, c, dir, reach = 2.4) {
  if (!playerInWay(th, c, dir, reach)) {
    c.held = 0;
    return false;
  }
  c.held = (c.held ?? 0) + 1;
  if (c.held > GO.WAIT) return false;
  honk(th, c);
  return true;
}

// ------------------------------------------------------------------------------- people
/** Somebody gets out onto the pavement. -> the guest, or undefined (no way to the Check-In Station from there) */
function getOut(th, P, x, doorZ, kid, car) {
  const sq = at(th, Math.floor(x), 0, Math.floor(doorZ));
  const cell = cellIndex(sq.x, sq.z);
  if (!onMap(cell)) return undefined;
  const g = addGuest({ look: pick(kid ? KIDS : GROWN_UPS), kid, cell, car });
  if (g && Math.random() < 0.4) say(g, pick(SAYS.out));
  return g;
}
/** Can guests walk to the Check-In Station from this row's pavement? */
function reaches(th, P, x, row) {
  const site = siteThing();
  const e = site && enterOf(site);
  const F = e && fieldTo(e.x, e.z);
  const sq = at(th, Math.floor(x), 0, Math.floor(P.doors[row]));
  const c = cellIndex(sq.x, sq.z);
  return !!F && onMap(c) && F[c] !== FAR;
}
const family = (n) => [...Array(n).keys()].map((i) => (i === 0 ? false : i === 1 ? Math.random() < 0.7 : true));

/** People in cars and on the bus who are on their way (the park keeps room for them). */
hooks.coming = () => {
  const th = theLot();
  if (!th) return 0;
  const lot = lotOf(th);
  return lot.cars.reduce((n, c) => n + c.plan.length, 0) + (lot.bus?.plan.length ?? 0);
};

/** Guests are due and there is room for `free` of them: do they come by car? -> true if a car brings them (or a bus is
 *  waiting for enough room) */
hooks.byCar = (free) => {
  const th = theLot();
  if (!th) return false;
  const P = defOf(th).PARKING;
  const lot = lotOf(th);
  if (P.bus && !lot.bus && now() >= lot.nextBus && reaches(th, P, P.bus.stop, 1)) {
    if (free >= GO.BUS[0] || now() >= lot.nextBus + 300) return busComes(th, P, lot, Math.min(free, randInt(...GO.BUS)));
    return true;
  }
  if (Math.random() >= GO.BY_CAR) return false;
  return carComes(th, P, lot, Math.min(free, randInt(...GO.FAMILY)));
};

function carComes(th, P, lot, n) {
  if (lot.cars.some((c) => c.phase === "back" || c.home || ((c.phase === "in" || c.phase === "out") && c.x < P.from + GO.GAP + 1 && Math.abs(c.z - P.lane) < 1.6))) return false;
  const bays = P.bays.map((_, i) => i).filter((i) => !lot.cars.some((c) => c.bay === i && c.phase !== "out") && reaches(th, P, P.bays[i][0], P.bays[i][1]));
  if (!bays.length) return false;
  const bay = pick(bays);
  const p = poseAt(P, bay, 0);
  let e;
  try {
    e = spawnMob(th, IDS.car, "car", [p.x, 1, p.z], p.yaw, { "bounce:colour": randInt(0, COLOURS - 1), "bounce:load": randInt(0, LOADS - 1) });
  } catch {
    return false;
  }
  lot.cars.push({ bay, e, phase: "in", s: 0, ...p, v: GO.FAST, plan: family(n), who: [], t: 0 });
  return true;
}

function busComes(th, P, lot, n) {
  const B = P.bus;
  let e;
  try {
    e = spawnMob(th, IDS.bus, "bus", [B.from, 1, B.z], -90);
  } catch {
    return false;
  }
  lot.bus = { e, phase: "in", x: B.from, z: B.z, yaw: -90, v: GO.FAST, plan: family(n), t: 0, out: 0 };
  return true;
}

// ------------------------------------------------------------------------------- driving
/** How fast to go with this far still to go (it slows down gently at the end). */
const ease = (v, left, most) => Math.min(most, v + 0.25, 0.5 + left * 2.4);

function stepCar(th, P, lot, c) {
  const T = now();
  if (c.phase === "in") {
    const all = wayLength(P, c.bay);
    const ahead = lot.cars.some((o) => o !== c && (o.phase === "in" || o.phase === "out") && o.x > c.x && o.x - c.x < GO.GAP && Math.abs(o.z - P.lane) < 1.6 && Math.abs(c.z - P.lane) < 1);
    c.v = ahead || waits(th, c, 1) ? 0 : ease(c.v, all - c.s, GO.FAST);
    if (!c.v) return;
    c.s = all - c.s - c.v / 20 < 0.02 ? all : c.s + c.v / 20;
    Object.assign(c, poseAt(P, c.bay, c.s));
    put(th, c);
    if (c.s === all) {
      c.phase = "parked";
      c.t = T + 12;
      th.n = (th.n ?? 0) + 1;
      lot.came++;
    }
    return;
  }
  if (c.phase === "parked") {
    if (c.plan.length) {
      if (T < c.t) return;
      c.t = T + 10;
      if (c.plan.length && !c.who.length) sound(OW(), "random.door_open", c.e.location, { volume: 0.5, pitch: 1.3 });
      const g = getOut(th, P, c.x, P.doors[P.bays[c.bay][1]], c.plan.shift(), c);
      if (g) c.who.push(g);
      return;
    }
    if (!c.home) {
      if (T % 10 || c.who.some(hasGuest)) return;
      c.home = true; // (everybody is in: from now on no new car comes in until this one is out of the way)
      c.t = T + 20;
      sound(OW(), "random.door_close", c.e.location, { volume: 0.5, pitch: 1.3 });
      return;
    }
    const bx = P.bays[c.bay][0];
    if (T < c.t || lot.cars.some((o) => o !== c && (o.phase === "back" || ((o.phase === "in" || o.phase === "out") && o.x < bx + 2.5 && Math.abs(o.z - P.lane) < 2.6)))) return;
    c.phase = "back";
    c.v = 0;
    return;
  }
  if (c.phase === "back") {
    const a = straight(P, c.bay);
    c.v = waits(th, c, -1) ? 0 : ease(c.v, c.s - a, GO.BACK);
    if (!c.v) return;
    c.s = c.s - a - c.v / 20 < 0.02 ? a : c.s - c.v / 20;
    Object.assign(c, poseAt(P, c.bay, c.s));
    put(th, c);
    if (c.s === a) {
      c.phase = "out";
      c.home = false;
      c.v = 0;
    }
    return;
  }
  // "out": along the lane and into the tunnel
  const ahead = lot.cars.some((o) => o !== c && (o.phase === "in" || o.phase === "out") && o.x > c.x && o.x - c.x < GO.GAP && Math.abs(o.z - P.lane) < 1.6);
  c.v = ahead || waits(th, c, 1) ? 0 : Math.min(GO.FAST, c.v + 0.25);
  if (!c.v) return;
  c.x += c.v / 20;
  if (c.x >= P.to) return gone(lot, c);
  put(th, c);
}
function gone(lot, c) {
  lot.cars = lot.cars.filter((o) => o !== c);
  c.gone = true;
  try {
    c.e.remove();
  } catch {}
}

function stepBus(th, P, lot) {
  const b = lot.bus;
  const B = P.bus;
  const T = now();
  if (!B || !valid(b.e)) {
    lot.bus = undefined;
    lot.nextBus = T + randInt(...GO.BUS_EVERY) * 20;
    try {
      b.e.remove();
    } catch {}
    return;
  }
  if (b.phase === "stop") {
    if (T < b.t) return;
    if (b.plan.length) {
      b.t = T + 9;
      // (out of the door, along the pavement a little so they don't stand in each other)
      if (getOut(th, P, B.stop + ((b.out % 3) - 1), B.door, b.plan.shift())) b.out++;
      if (!b.plan.length) b.t = T + GO.BUS_STAY;
      return;
    }
    honk(th, b);
    b.phase = "out";
    b.v = 0;
    return;
  }
  const out = b.phase === "out";
  const to = out ? B.to : B.stop;
  b.v = waits(th, b, 1, 3.6) ? 0 : out ? Math.min(GO.FAST, b.v + 0.2) : ease(b.v, to - b.x, GO.FAST);
  if (!b.v) return;
  b.x = Math.min(to, b.x + b.v / 20);
  put(th, b);
  if (to - b.x > 0.02) return;
  if (out) {
    lot.bus = undefined;
    lot.nextBus = T + randInt(...GO.BUS_EVERY) * 20;
    lot.buses++;
    try {
      b.e.remove();
    } catch {}
  } else {
    b.phase = "stop";
    b.t = T + 15;
    sound(OW(), "random.door_open", b.e.location, { volume: 0.7, pitch: 0.8 });
  }
}

// ------------------------------------------------------------------------------- going home
/** A guest who came by car is on the way home: one tick's walk back to the car. -> false if there is no car any more
 *  (then they walk home like everybody else) */
hooks.toCar = (g) => {
  const c = g.car;
  const th = thingById(c.lot);
  const P = th && defOf(th)?.PARKING;
  if (c.gone || !valid(c.e) || !P || !th.built || isBusy(th)) {
    g.car = undefined;
    g.next = -1;
    return false;
  }
  const [bx, row] = P.bays[c.bay];
  if (!g.walkCar) {
    const q = at(th, P.goals[row][0], 0, P.goals[row][1]);
    const F = fieldTo(q.x, q.z);
    const r = F ? walk(g, F, g.hurry) : "stuck";
    if (r === "stuck" && ++g.stuck > 60) {
      g.car = undefined;
      g.next = -1;
      g.stuck = 0;
      return false;
    }
    if (r !== "there") return true;
    // along the pavement, then up to the car
    const z = row < 0 ? P.doors[row] - 0.6 : P.doors[row] + 0.5;
    const y = g.pos.y - th.y;
    g.walkCar = [[P.goals[row][0] + 0.5, y, z], [bx, y, z], [bx, y, P.doors[row] - row * 0.3]].map((p) => pt(th, ...p));
    if (Math.random() < 0.4) say(g, pick(SAYS.home));
  }
  setPose(g, "walk");
  if (glide(g, g.walkCar[0], g.hurry)) {
    g.walkCar.shift();
    if (!g.walkCar.length) drop(g);
  }
  return true;
};

addBrain("parking", {
  tick(th, def) {
    const lot = lotOf(th);
    const P = def.PARKING;
    for (const c of [...lot.cars]) {
      c.lot = th.id;
      if (valid(c.e)) stepCar(th, P, lot, c);
      else gone(lot, c);
    }
    if (lot.bus) stepBus(th, P, lot);
  },
  setup(th) {
    // cars left over from before the game was closed
    const lot = lotOf(th);
    const ours = new Set([...lot.cars.map((c) => c.e.id), lot.bus?.e.id]);
    for (const type of [IDS.car, IDS.bus]) for (const e of mobsOf(th, type)) if (!ours.has(e.id)) e.remove();
  },
  cleanup(th) {
    const lot = lotOf(th);
    for (const c of [...lot.cars]) gone(lot, c);
    try {
      lot.bus?.e.remove();
    } catch {}
    rt(th).lot = undefined;
  },
});

// Tap a car: beep beep!
world.afterEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target?.typeId !== IDS.car && ev.target?.typeId !== IDS.bus) return;
  const th = theLot();
  if (!th) return;
  const lot = lotOf(th);
  const c = [...lot.cars, lot.bus].find((o) => o?.e.id === ev.target.id);
  if (c) honk(th, c);
});

// ------------------------------------------------------------------------------- tests
const r2 = (v) => Math.round(v * 100) / 100;
addDebugCommand("parking", () => {
  const th = theLot();
  if (!th) return reply(null);
  const lot = lotOf(th);
  const b = lot.bus;
  reply({
    came: lot.came, buses: lot.buses, honks: lot.honks, coming: hooks.coming(),
    cars: lot.cars.map((c) => [c.bay, c.phase, r2(c.x), r2(c.z), Math.round(c.yaw), c.plan.length, c.who.filter(hasGuest).length, c.home ? 1 : 0]),
    bus: b ? [b.phase, r2(b.x), b.plan.length] : null,
  });
});
// (parkcar <n> / parkbus <n>: one comes now)
addDebugCommand("parkcar", (player, words) => {
  const th = theLot();
  reply(!!th && carComes(th, defOf(th).PARKING, lotOf(th), Number(words[0]) || 3));
});
addDebugCommand("parkbus", (player, words) => {
  const th = theLot();
  reply(!!th && !lotOf(th).bus && !!defOf(th).PARKING.bus && busComes(th, defOf(th).PARKING, lotOf(th), Number(words[0]) || 4));
});
