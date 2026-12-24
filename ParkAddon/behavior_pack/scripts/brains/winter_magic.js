// What happens in Shiverpop Valley (design/winter_town.md), only on the snowy square and only while somebody is there:
//   snow falls and breath puffs; guests giggle when a snowball hits them, wear a snowy hat and throw one back;
//   the Snowman Who Isn't shuffles to the Lodge while nobody looks; Mittens sneezes and a runaway snowball scoops up guests.
// No block is ever changed and nobody is hurt.
import { system, world } from "@minecraft/server";
import { OW, tellAll, actionBar, ding, sound, particle, title, rand, randInt, pick, flat2 } from "../util.js";
import { IDS } from "../park_table.js";
import { HATS } from "../party_table.js";
import { defOf, saveState } from "../state.js";
import { enterOf, isBusy } from "../build.js";
import { setPose, say, place, face, yawTo } from "../people.js";
import { allGuests, winterGuests, winterGrid, isWinterGuest, hasGuest } from "../guests.js";
import { FAR } from "../grid.js";
import { addDebug, addDebugCommand, reply } from "../commands.js";
import { lodge, winterSquare, winterPlayers, inWinter, bucks, addBucks, flakes, own, W } from "../winter.js";
import { blow, borrow, sneeze, sparkling, snowMittens } from "./winter_town.js";
import { TOWN } from "../winter_town_table.js";

const P = TOWN.P;
const K = {
  HIT: 1, HITS: 20, HAT: 700,                      // W$ a hit, hits a day that pay, ticks a snowy hat stays on
  CATCH: 15, STEAL: 0.1, MOST: 50,                 // the snowman: W$ for catching him, what he takes (part, at most)
  SHUFFLE: 1.6, RUN: 5, GETAWAY: 3.3, WAIT: [200, 340], GIVE_UP: 170, // blocks a second; seconds between two; seconds he tries
  LOOK: 0.5, SEES: 44,                             // you see him within 60 degrees of where you look, this far
  EACH: 5, ROLL: 5.2, R: 1.9, FULL: 8, LONGEST: 34, EVERY: [260, 420], // the snowball: W$ a guest, blocks a second, how big, how many...
};
const now = () => system.currentTick;
const valid = (e) => {
  try {
    return !!e?.isValid;
  } catch {
    return false;
  }
};
const drop = (e) => {
  try {
    e.remove();
  } catch {}
};
const setProp = (e, k, v) => {
  try {
    if (e.getProperty(k) !== v) e.setProperty(k, v);
  } catch {}
};
const move = (e, pos, yaw) => {
  try {
    e.teleport(pos, { rotation: { x: 0, y: yaw } });
  } catch {}
};

// ---- the walk map things find their way with: the winter guests' own. useMap(m) points at another one (anything with
// gridReady, cellIndex, onMap, standAt, fieldTo, nextStep, nearestCell, cellAtSteps: see grid.js)
let map = winterGrid;
export const useMap = (m) => (map = m);
const valley = () => {
  const th = lodge();
  return th?.built && !isBusy(th) ? th : undefined;
};

// =============================================================================== snow and breath
const roofs = new Map(); // player id -> is there a roof over them
function weather(T, here) {
  for (const p of here) {
    const l = p.location;
    if (T % 20 === 0 || !roofs.has(p.id)) {
      let top;
      try {
        top = OW().getTopmostBlock({ x: l.x, z: l.z })?.location.y;
      } catch {}
      roofs.set(p.id, top !== undefined && top > l.y + 1);
    }
    if (T % 8 === 0 && !roofs.get(p.id)) {
      try {
        const v = p.getVelocity();
        p.spawnParticle(P.snow, { x: l.x + v.x * 20, y: l.y + 8, z: l.z + v.z * 20 });
        fallen++;
      } catch {}
    }
    if ((T + p.id.length * 11) % 54 === 0) breathe(p);
  }
  if (T % 24 === 0 && here.length) {
    const near = winterGuests().filter((g) => here.some((p) => flat2(p.location, g.pos) < 200));
    for (let i = 0; i < 3 && near.length; i++) {
      const g = pick(near);
      const a = (g.yaw * Math.PI) / 180;
      particle(OW(), P.breath, { x: g.pos.x - Math.sin(a) * 0.4, y: g.pos.y + (g.kid ? 1.15 : 1.6), z: g.pos.z + Math.cos(a) * 0.4 });
    }
  }
}
let fallen = 0;
let breaths = 0;
function breathe(p, id = P.breath) {
  try {
    const h = p.getHeadLocation();
    const v = p.getViewDirection();
    p.dimension.spawnParticle(id, { x: h.x + v.x * 0.7, y: h.y - 0.25 + v.y * 0.7, z: h.z + v.z * 0.7 });
    breaths++;
  } catch {}
}
function shine(T) {
  if (T % 12) return;
  for (const [id, until] of sparkling) {
    const p = world.getAllPlayers().find((q) => q.id === id);
    if (T > until || !p) sparkling.delete(id);
    else breathe(p, P.shine);
  }
}

// =============================================================================== snowball fights
// (the snow on their head is a part of the guest's own model: park:hat, tools/park/people.py)
const hats = new Map(); // guest id -> { g, until }
const wear = (g, hat) => setProp(g.e, "park:hat", hat);
function putHat(g) {
  if (g.party) return;
  hats.set(g.id, { g, until: now() + K.HAT });
  wear(g, HATS.snow);
}
function stepHats(T) {
  if (T % 10) return;
  for (const [id, h] of hats) {
    const here = hasGuest(h.g);
    if (here && T <= h.until) continue;
    hats.delete(id);
    if (!here) continue;
    wear(h.g, h.g.hatOn ?? HATS.none); // (hatOn: a hat from a gift shop, shops.js)
    blow(P.breath, { x: h.g.pos.x, y: h.g.pos.y + (h.g.kid ? 1.5 : 2), z: h.g.pos.z });
  }
}
/** What is left of today's snowball money: { day, n: hits paid }. */
function today() {
  const w = own();
  const day = world.getDay();
  if (w.balls?.day !== day) w.balls = { day, n: 0 };
  return w.balls;
}
const GIGGLE = ["Tee hee! Right on the nose!", "Hee hee! Got me!", "Brrr-hee-hee!", "Oh, it is ON!", "My ear is full of snow!", "You'll be sorry! Hee hee!"];
let hits = 0;
let thrown = 0;
function hitGuest(g, player) {
  hits++;
  const head = { x: g.pos.x, y: g.pos.y + (g.kid ? 1.3 : 1.8), z: g.pos.z };
  blow(P.puff, head);
  sound(OW(), "hit.snow", head, { volume: 1, pitch: 1.2 });
  sound(OW(), "mob.villager.haggle", head, { volume: 0.6, pitch: g.kid ? 1.9 : 1.6 });
  say(g, pick(GIGGLE), 2.5);
  g.mood = Math.min(100, g.mood + 2);
  putHat(g);
  const d = today();
  if (d.n < K.HITS) {
    d.n++;
    addBucks(K.HIT);
    actionBar(player, `§fGiggle! §b+${W(K.HIT)} §7(${d.n} of ${K.HITS} today)`);
  } else actionBar(player, "§fGiggle! §7(No more snowball money today, just fun.)");
  const back = () => valid(player) && flat2(player.location, g.pos) < 400 && toss(g, player);
  if (!borrow(g, 46, (g, t) => {
    if (t === 0) setPose(g, "happy");
    if (valid(player)) face(g, yawTo(g.pos, player.location));
    if (t === 22) setPose(g, "point");
    if (t === 28) back();
    if (t === 34) setPose(g, "happy");
  })) system.runTimeout(() => hasGuest(g) && back(), 28);
}
function toss(g, player) {
  const from = { x: g.pos.x, y: g.pos.y + (g.kid ? 1.2 : 1.6), z: g.pos.z };
  const to = player.getHeadLocation();
  const d = Math.max(1, Math.sqrt(flat2(from, to)));
  const dir = { x: (to.x - from.x) / d, z: (to.z - from.z) / d };
  const speed = 1.05; // blocks a tick
  const t = d / speed;
  try {
    const e = OW().spawnEntity("minecraft:snowball", { x: from.x + dir.x * 0.8, y: from.y, z: from.z + dir.z * 0.8 });
    const fly = e.getComponent("minecraft:projectile");
    fly.owner = g.e;
    const off = () => rand(-0.05, 0.05);
    fly.shoot({ x: dir.x * speed + off(), y: (to.y - 0.3 - from.y) / t + 0.015 * t + off(), z: dir.z * speed + off() });
    sound(OW(), "random.bow", from, { volume: 0.4, pitch: 0.6 });
    thrown++;
  } catch (err) {
    console.warn(`[park] a guest's snowball: ${err}`);
  }
}
world.afterEvents.projectileHitEntity.subscribe((ev) => {
  if (ev.projectile?.typeId !== "minecraft:snowball" && !/snowball/.test(ev.projectile?.typeId ?? "snowball")) return;
  let hit;
  try {
    hit = ev.getEntityHit()?.entity;
  } catch {}
  if (!hit) return;
  const by = ev.source;
  if (by?.typeId !== "minecraft:player") {
    if (hit.typeId === "minecraft:player" && by?.typeId === IDS.guest) {
      ding(hit, "hit.snow", 1);
      actionBar(hit, pick(["§fSplat! §bThey got you!", "§fPfff! §bSnow down your back!", "§fSplat! §7Throw one back!"]));
    }
    return;
  }
  if (hit.typeId === TOWN.SNOWMAN) return unmask(by);
  if (hit.typeId === TOWN.BALL) return poof();
  if (hit.typeId === TOWN.MITTENS) return snowMittens();
  if (hit.typeId !== IDS.guest || !valley()) return;
  for (const g of allGuests()) if (g.id === hit.id) return isWinterGuest(g) && !g.scooped && inWinter(g.pos) ? hitGuest(g, by) : undefined;
});

// =============================================================================== the Snowman Who Isn't
// sm: { e, pos, yaw, cell, next, mode: "sneak" | "pop" | "run" | "getaway", F: the field he follows, t0, took }
let sm;
let smNext;
const log = {}; // (for tests) how the last ones went
const seen = (pos, eyes) => eyes.some((p) => {
  try {
    const h = p.getHeadLocation();
    const d = { x: pos.x - h.x, y: pos.y + 1.2 - h.y, z: pos.z - h.z };
    const l = Math.hypot(d.x, d.y, d.z);
    if (l > K.SEES) return false;
    const v = p.getViewDirection();
    return (v.x * d.x + v.y * d.y + v.z * d.z) / (l || 1) > K.LOOK;
  } catch {
    return false;
  }
});
function sendSnowman(steps) {
  const th = valley();
  const here = winterPlayers();
  if (sm || roll || !th || !here.length || !map.gridReady()) return "not now";
  const e = enterOf(th);
  const F = map.fieldTo(e.x, e.z);
  if (!F) return "no way";
  let cell = -1;
  for (let i = 0; i < 14; i++) {
    const c = steps ? map.cellAtSteps(F, steps, steps + 2) : map.cellAtSteps(F, 16, 32);
    if (c < 0 || F[c] === FAR || F[c] < 3) continue;
    cell = c;
    if (!seen(map.standAt(c), here)) break;
  }
  if (cell < 0) return "no place";
  const pos = map.standAt(cell);
  let mob;
  try {
    mob = OW().spawnEntity(TOWN.SNOWMAN, pos);
    mob.addTag("park_magic");
  } catch (err) {
    return `${err}`;
  }
  sm = { e: mob, pos, yaw: yawTo(pos, { x: e.x, z: e.z }), cell, next: -1, mode: "sneak", F, t0: now(), took: 0, steps: 0, stuck: 0 };
  move(mob, pos, sm.yaw);
  Object.assign(log, { snowman: "came", from: F[cell], took: 0 });
  const w = own();
  if (!w.metSnowman) {
    w.metSnowman = 1;
    saveState();
    system.runTimeout(() => sm && tellAll("§b\u2744 §fWas that snowman there before? §7Hmm. Do snowmen wear boots?"), 100);
  }
  return F[cell];
}
/** One tick along a field, `speed` blocks a second. -> "there" | "stuck" | "going" */
function follow(o, speed) {
  if (o.F[o.cell] === 0) return "there";
  if (o.next < 0) o.next = map.nextStep(o.F, o.cell);
  if (o.next < 0 || !map.onMap(o.next)) {
    o.next = -1;
    return "stuck";
  }
  const to = map.standAt(o.next);
  const d = Math.sqrt(flat2(o.pos, to));
  const k = Math.min(1, speed / 20 / (d || 1));
  if (d > 0.02) o.yaw = yawTo(o.pos, to);
  o.pos = { x: o.pos.x + (to.x - o.pos.x) * k, y: o.pos.y + (to.y - o.pos.y) * k, z: o.pos.z + (to.z - o.pos.z) * k };
  if (k === 1) {
    o.cell = o.next;
    o.next = -1;
  }
  return "going";
}
/** Let him run to a square far away from here (he follows the way to the Lodge backwards: see away()). */
function snowmanGone(how) {
  if (!sm) return;
  if (how !== "quiet") blow(P.puff, { x: sm.pos.x, y: sm.pos.y + 1, z: sm.pos.z });
  drop(sm.e);
  log.snowman = how;
  sm = undefined;
  smNext = randInt(...K.WAIT);
}
function away() {
  // the far end of the map, seen from where he is
  const here = map.standAt(sm.cell);
  const F = map.fieldTo(Math.floor(here.x), Math.floor(here.z));
  const far = F ? map.cellAtSteps(F, 30, 44) : -1;
  const p = far >= 0 ? map.standAt(far) : undefined;
  sm.F = p && map.fieldTo(Math.floor(p.x), Math.floor(p.z));
  sm.next = -1;
  return !!sm.F;
}
function giveBack() {
  const w = own();
  if (!w.held) return 0;
  const n = w.held;
  w.held = 0;
  w.bucks += n; // (it was yours: this is not earned again)
  saveState();
  return n;
}
/** A snowball or a tap: his head flies off, and there is a robber under it, blushing. */
function unmask(player) {
  if (!sm || sm.mode === "pop" || sm.mode === "run") return;
  const back = giveBack();
  addBucks(K.CATCH);
  log.caught = (log.caught ?? 0) + 1;
  log.back = back;
  sm.mode = "pop";
  sm.t0 = now();
  setProp(sm.e, "park:suit", 1);
  setProp(sm.e, "park:do", 3);
  const at = { x: sm.pos.x, y: sm.pos.y + 1.6, z: sm.pos.z };
  blow(P.puff, at);
  sound(OW(), "random.pop2", at, { volume: 1.5, pitch: 0.6 });
  try {
    sm.e.nameTag = pick(["§fOops. Erm... brrr?", "§fI am NOT blushing!", "§fThat was my best head!"]);
  } catch {}
  if (valid(player)) {
    title(player, "§fPOINK!", `§bThe snowman was a robber! +${W(K.CATCH)}`, 40);
    ding(player, "random.levelup", 1.4, 0.6);
  }
  tellAll(`§b\u2744 §fThe Snowman Who Isn't has lost his head! §b+${W(K.CATCH)}${back ? ` §fand your ${W(back)} back` : ""}`);
}
function snowmanTick(T, here) {
  if (!sm) return;
  if (!valid(sm.e)) {
    giveBack();
    return snowmanGone("quiet");
  }
  const age = (T - sm.t0) / 20;
  switch (sm.mode) {
    case "sneak": {
      const looked = seen(sm.pos, here);
      if (looked) {
        setProp(sm.e, "park:do", 0);
        if (!sm.frozen) sm.steps++; // (how often somebody made him freeze)
        sm.frozen = true;
      } else if (age > K.GIVE_UP) return snowmanGone("gave up");
      else {
        sm.frozen = false;
        setProp(sm.e, "park:do", 1);
        const r = follow(sm, K.SHUFFLE);
        if (T % 9 === 0) sound(OW(), "step.snow", sm.pos, { volume: 0.8, pitch: 1.2 });
        if (r === "stuck" && ++sm.stuck > 100) return snowmanGone("stuck");
        if (r === "there") {
          const n = Math.min(K.MOST, Math.floor(bucks() * K.STEAL));
          sm.took = n;
          log.took = n;
          sm.mode = "getaway";
          sm.t0 = T;
          setProp(sm.e, "park:do", 2);
          if (n) {
            const w = own();
            w.held = (w.held ?? 0) + n; // (if the game is closed now it comes back: see below)
            w.bucks -= n;
            saveState();
            tellAll(`§c\u2744 The snowman has BOOTS! §fHe took ${W(n)} from the Lodge. Quick, a snowball!`);
            sound(OW(), "note.bass", sm.pos, { volume: 2, pitch: 0.7 });
          }
          try {
            sm.e.nameTag = n ? "§fTiptoe, tiptoe..." : "§fEmpty?! Oh, snowballs!";
          } catch {}
          if (!away()) return snowmanGone("away");
        }
      }
      break;
    }
    case "pop":
      if (age < 1.6) return;
      sm.mode = "run";
      sm.t0 = T;
      setProp(sm.e, "park:suit", 2);
      setProp(sm.e, "park:do", 2);
      try {
        sm.e.nameTag = "§fSorry! Sorry! Cold feet!";
      } catch {}
      if (!away()) return snowmanGone("ran away");
      break;
    case "run":
    case "getaway": {
      const r = follow(sm, sm.mode === "run" ? K.RUN : K.GETAWAY);
      if (T % 5 === 0) sound(OW(), "step.snow", sm.pos, { volume: 0.8, pitch: 1.4 });
      if (r !== "going" || age > (sm.mode === "run" ? 5 : 20)) {
        if (sm.mode === "getaway" && sm.took) {
          own().held = 0; // (he got away with it)
          saveState();
          tellAll(`§7\u2744 The snowman got away with ${W(sm.took)}. §fNext time, keep an eye on snowmen with boots!`);
          return snowmanGone("got away");
        }
        return snowmanGone("ran away");
      }
      break;
    }
  }
  move(sm.e, sm.pos, sm.yaw);
}
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target?.typeId !== TOWN.SNOWMAN) return;
  ev.cancel = true;
  const player = ev.player;
  system.run(() => unmask(player));
});
world.afterEvents.entityHitEntity.subscribe((ev) => {
  if (ev.damagingEntity?.typeId !== "minecraft:player") return;
  if (ev.hitEntity?.typeId === TOWN.SNOWMAN) unmask(ev.damagingEntity);
  if (ev.hitEntity?.typeId === TOWN.BALL) poof();
});

// =============================================================================== the Runaway Snowball
// It only rolls where there is a free square all round it. Its own little map (made when Mittens sneezes, a bit at a time):
// room.H = the height of every square of the snowy square it may roll on (NaN: it may not).
// roll: { e, pos, yaw, way: squares to come, inside: guests, t0, mode }
let roll;
let ballNext;
let coming = false; // (Mittens is sneezing and the map is being made)
function* makeRoom(q) {
  const w = q.x1 - q.x0 + 1;
  const d = q.z1 - q.z0 + 1;
  const A = new Float32Array(w * d).fill(NaN);
  for (let i = 0; i < w * d; i++) {
    const c = map.cellIndex(q.x0 + (i % w), q.z0 + Math.floor(i / w));
    if (map.onMap(c)) A[i] = map.standAt(c).y;
    if (i % 300 === 0) yield;
  }
  const H = new Float32Array(w * d).fill(NaN);
  for (let z = 1; z < d - 1; z++) {
    for (let x = 1; x < w - 1; x++) {
      const i = z * w + x;
      let ok = !Number.isNaN(A[i]);
      for (let k = 0; ok && k < 9; k++) ok = Math.abs(A[i + (k % 3) - 1 + (Math.floor(k / 3) - 1) * w] - A[i]) <= 1.01; // (NaN: false)
      if (ok) H[i] = A[i];
    }
    if (z % 3 === 0) yield;
  }
  return { w, d, x0: q.x0, z0: q.z0, H };
}
const roomAt = (r, p) => (Math.floor(p.z) - r.z0) * r.w + Math.floor(p.x) - r.x0;
const spotOf = (r, i) => ({ x: r.x0 + (i % r.w) + 0.5, y: r.H[i], z: r.z0 + Math.floor(i / r.w) + 0.5 });
function nearRoom(r, p, most) {
  let best = -1;
  let bd = most * most;
  const cx = Math.floor(p.x) - r.x0;
  const cz = Math.floor(p.z) - r.z0;
  for (let z = Math.max(0, cz - most); z <= Math.min(r.d - 1, cz + most); z++)
    for (let x = Math.max(0, cx - most); x <= Math.min(r.w - 1, cx + most); x++) {
      const e = (x - cx) ** 2 + (z - cz) ** 2;
      if (e < bd && !Number.isNaN(r.H[z * r.w + x])) {
        bd = e;
        best = z * r.w + x;
      }
    }
  return best;
}
/** The way from square a to b (or, without b, to a square far away): a list of squares, [] if there is none. */
function wayTo(r, a, b) {
  const from = new Int32Array(r.w * r.d).fill(-1);
  const q = [a];
  from[a] = a;
  let end = -1;
  for (let i = 0; i < q.length && end < 0; i++) {
    const c = q[i];
    if (c === b) end = c;
    for (const s of [1, -1, r.w, -r.w, r.w + 1, r.w - 1, -r.w + 1, -r.w - 1]) {
      const n = c + s;
      if (n < 0 || n >= from.length || from[n] >= 0 || !(Math.abs(r.H[n] - r.H[c]) <= 1.01)) continue;
      from[n] = c;
      q.push(n);
    }
  }
  if (b === undefined) end = q[Math.floor(q.length * rand(0.55, 0.98))];
  if (end < 0) return [];
  const out = [];
  for (let c = end; c !== a; c = from[c]) out.unshift(c);
  return out;
}
const canScoop = (g) => ["go", "pick", "wait", "leave"].includes(g.state) && !g.party && !g.sneak && hasGuest(g);
function startSnowball() {
  const th = valley();
  const q = winterSquare();
  if (roll || coming || sm || !th || !q || !winterPlayers().length || !map.gridReady()) return "not now";
  if (!winterGuests().some(canScoop)) return "nobody to scoop";
  let room;
  let ready = false;
  const go = () => {
    if (!ready || !room) return;
    coming = false;
    const at = nearRoom(room, enterOf(th), 9);
    if (at < 0) return void (log.ball = "no room");
    const pos = spotOf(room, at);
    let e;
    try {
      e = OW().spawnEntity(TOWN.BALL, pos);
      e.addTag("park_magic");
    } catch {
      return;
    }
    roll = { e, room, pos, at, yaw: 0, way: [], inside: [], t0: now(), plan: 0, far: 0 };
    log.ball = "rolling";
    log.scooped = 0;
    blow(P.puff, pos);
    sound(OW(), "raid.horn", pos, { volume: 6, pitch: 1.5 });
    tellAll("§b\u2744 TCHOO! §fA giant snowball is rolling through the valley!");
  };
  coming = true;
  system.runJob(
    (function* () {
      try {
        room = yield* makeRoom(q);
      } catch (err) {
        coming = false;
        console.warn(`[park] snowball: ${err}`);
      }
      go();
    })()
  );
  const sneezed = () => {
    ready = true;
    go();
  };
  if (!sneeze(sneezed)) sneezed();
  return "coming";
}
function scoop(g) {
  g.scooped = true;
  g.wasState = g.state === "wait" ? "go" : g.state;
  g.state = "act";
  g.act = () => {}; // (the ball carries them: ballTick)
  setPose(g, "happy");
  roll.inside.push(g);
  log.scooped = roll.inside.length;
  setProp(roll.e, "park:legs", Math.min(K.FULL, roll.inside.length));
  sound(OW(), "random.pop", roll.pos, { volume: 1.2, pitch: 0.8 + 0.08 * roll.inside.length });
  sound(OW(), "mob.villager.haggle", roll.pos, { volume: 0.7, pitch: 1.8 });
}
function ballTick(T, here) {
  if (!roll) return;
  const b = roll;
  if (!valid(b.e)) return poof(true);
  const age = (T - b.t0) / 20;
  // where to? the nearest guest it can reach; when it is full, or it is time: POOF
  if (!b.way.length || T >= b.plan) {
    b.plan = T + 30;
    const left = b.inside.length < K.FULL && age < K.LONGEST ? winterGuests().filter((g) => canScoop(g) && inWinter(g.pos)) : [];
    left.sort((p, q) => flat2(p.pos, b.pos) - flat2(q.pos, b.pos));
    let way = [];
    for (const g of left.slice(0, 4)) {
      const c = nearRoom(b.room, g.pos, 3);
      way = c < 0 ? [] : wayTo(b.room, b.at, c);
      if (way.length) break;
    }
    if (way.length) b.way = way;
    else if (!b.way.length) {
      // nobody left to fetch: one last roll, then it bursts
      if (b.last || age > K.LONGEST) return poof();
      b.last = true;
      b.way = wayTo(b.room, b.at).slice(0, 22);
      if (!b.way.length) return poof();
    }
  }
  let step = K.ROLL / 20;
  while (step > 0 && b.way.length) {
    const to = spotOf(b.room, b.way[0]);
    const d = Math.sqrt(flat2(b.pos, to));
    if (d > 0.05) b.want = yawTo(b.pos, to);
    const k = Math.min(1, step / (d || 1));
    b.pos = { x: b.pos.x + (to.x - b.pos.x) * k, y: b.pos.y + (to.y - b.pos.y) * k, z: b.pos.z + (to.z - b.pos.z) * k };
    b.far += Math.min(step, d);
    step -= d;
    if (k === 1) b.at = b.way.shift();
  }
  const turn = (((b.want ?? b.yaw) - b.yaw + 540) % 360) - 180;
  b.yaw += Math.max(-14, Math.min(14, turn));
  move(b.e, b.pos, b.yaw);
  if (T % 7 === 0) sound(OW(), "step.snow", b.pos, { volume: 1.6, pitch: 0.5 });
  if (T % 5 === 0) blow(P.breath, { x: b.pos.x, y: b.pos.y + 0.3, z: b.pos.z });
  b.inside = b.inside.filter(hasGuest);
  for (const g of b.inside) place(g, { x: b.pos.x, y: b.pos.y + 0.9, z: b.pos.z }, b.yaw);
  for (const g of winterGuests()) if (b.inside.length < K.FULL && canScoop(g) && flat2(g.pos, b.pos) < (K.R + 0.5) ** 2 && Math.abs(g.pos.y - b.pos.y) < 2.5) scoop(g);
  for (const p of here) if (flat2(p.location, b.pos) < 6 && T % 20 === 0) actionBar(p, "§bWhoooosh!");
}
const HOORAY = ["AGAIN! AGAIN!", "I was a snowball!", "Whee! Which way is up?", "My tummy is still rolling!", "Best. Snowball. Ever!"];
/** POOF: everybody jumps out. quiet: the ball is gone, just put them back. */
function poof(quiet) {
  const b = roll;
  if (!b) return;
  roll = undefined;
  ballNext = randInt(...K.EVERY);
  drop(b.e);
  const guests = b.inside.filter(hasGuest);
  const n = guests.length;
  log.ball = quiet ? "lost" : "poof";
  log.jumped = n;
  log.rolled = Math.round(b.far);
  if (!quiet) {
    for (const [dx, dy, dz] of [[0, 1.8, 0], [1.2, 1, 0], [-1.2, 1, 0], [0, 1, 1.2], [0, 1, -1.2]]) blow(P.puff, { x: b.pos.x + dx, y: b.pos.y + dy, z: b.pos.z + dz });
    sound(OW(), "firework.blast", b.pos, { volume: 2, pitch: 0.8 });
    sound(OW(), "dig.snow", b.pos, { volume: 2, pitch: 0.6 });
  }
  const at = map.nearestCell(Math.floor(b.pos.x), Math.floor(b.pos.z), 4);
  guests.forEach((g, i) => {
    // everybody flies out to a square of their own
    const a = (i / n) * Math.PI * 2;
    let c = map.cellIndex(Math.floor(b.pos.x + Math.cos(a) * 3), Math.floor(b.pos.z + Math.sin(a) * 3));
    if (!map.onMap(c) || Math.abs(map.standAt(c).y - b.pos.y) > 2) c = at >= 0 && map.onMap(at) ? at : g.cell;
    const to = map.onMap(c) ? map.standAt(c) : b.pos;
    const from = { x: b.pos.x, y: b.pos.y + 1.5, z: b.pos.z };
    const t0 = now();
    const free = () => {
      place(g, to);
      if (map.onMap(c)) g.cell = c;
      g.next = -1;
      g.stuck = 0;
      g.scooped = false;
      g.state = g.wasState ?? "pick";
      setPose(g, "stand");
    };
    if (quiet) return free();
    g.mood = Math.min(100, g.mood + 10);
    setPose(g, "happy");
    g.act = () => {
      const t = now() - t0;
      if (t > 70) return free();
      const u = Math.min(1, t / 14);
      if (t <= 14) place(g, { x: from.x + (to.x - from.x) * u, y: from.y + (to.y - from.y) * u + 6 * u * (1 - u), z: from.z + (to.z - from.z) * u }, yawTo(from, to));
      if (t === 14) putHat(g);
      if (t === 16 + i * 2) say(g, pick(HOORAY));
    };
  });
  if (quiet || !n) return;
  addBucks(n * K.EACH);
  tellAll(`§b\u2744 POOF! §f${n === 1 ? "A guest jumps" : `${n} guests jump`} out cheering! §b+${W(n * K.EACH)}`);
  for (const p of winterPlayers()) ding(p, "random.levelup", 1.5, 0.5);
}

// =============================================================================== the clock
let quiet = 0; // seconds since somebody was here
function clean() {
  if (sm) {
    giveBack();
    snowmanGone("quiet");
  }
  poof(true);
  coming = false;
  for (const h of hats.values()) wear(h.g, h.g.hatOn ?? HATS.none); // (hatOn: a hat from a gift shop, shops.js)
  hats.clear();
}
system.runInterval(() => {
  const T = now();
  if (sparkling.size) shine(T);
  if (!valley()) {
    if (sm || roll || hats.size) clean();
    return;
  }
  const here = winterPlayers();
  if (!here.length) {
    if ((sm || roll || hats.size) && ++quiet > 200) clean();
    if (!sm && !roll) return;
  } else quiet = 0;
  try {
    weather(T, here);
    stepHats(T);
    snowmanTick(T, here);
    ballTick(T, here);
  } catch (e) {
    console.warn(`[park] winter magic: ${e}`);
    clean();
  }
  if (T % 20 || !here.length) return;
  if (!sm && !roll && !coming && flakes() >= 1) {
    // (one thing at a time, and never the moment you come in)
    smNext = (smNext ?? randInt(120, 200)) - 1;
    ballNext = (ballNext ?? randInt(90, 180)) - 1;
    if (ballNext <= 0) {
      const r = startSnowball();
      if (r !== "coming") ballNext = 20;
    } else if (smNext <= 0 && bucks() >= 10) {
      if (typeof sendSnowman() !== "number") smNext = 20;
    }
  }
  if (T % 100 === 0) {
    // whatever was left from before the game was closed
    try {
      const mine = new Set([sm?.e?.id, roll?.e?.id]);
      for (const e of OW().getEntities({ tags: ["park_magic"] })) if (!mine.has(e.id)) e.remove();
    } catch {}
    if (!sm && own().held) {
      const n = giveBack();
      tellAll(`§b\u2744 §fThe snowman dropped your ${W(n)} on the way out. It is back in the Lodge.`);
    }
  }
}, 1);

// ------------------------------------------------------------------------------- tests
addDebug("magic", () => ({
  fallen, breaths, hits, thrown, hats: hats.size, today: own().balls ?? null, log, held: own().held ?? 0, coming, roofs: [...roofs.values()],
  snowman: sm ? { mode: sm.mode, pos: sm.pos, left: sm.F?.[sm.cell] ?? -1, frozen: !!sm.frozen, froze: sm.steps, took: sm.took } : null,
  ball: roll ? { pos: roll.pos, inside: roll.inside.length, far: Math.round(roll.far) } : null,
}));
addDebugCommand("snowman", (player, words) => reply(sendSnowman(Number(words[0]) || 0)));
addDebugCommand("snowball", () => reply(startSnowball()));
addDebugCommand("magicpause", (player, words) => {
  smNext = ballNext = words[0] === "off" ? 1 : 1e9;
  reply(1);
});
