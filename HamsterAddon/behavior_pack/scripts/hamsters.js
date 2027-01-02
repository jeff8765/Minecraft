// The hamsters. Each has its record (state().hams) and, while somebody is near, a mob (hamster:pet) that this script moves:
//   h  { rec, e, pos, yaw, pose, path: [points], then: spot, until: tick, doing, held: "carried" | "hide" }
// They walk through the tubes from room to room, do what there is to do there, eat from the bowls when they are hungry and take a bath when
// they are dirty. A hungry hamster never dies: it is only sad, and makes no extra money.
import { system, world } from "@minecraft/server";
import { OW, tellAll, sound, ding, particle, rand, pick, actionBar, title } from "./util.js";
import { RULES, HAMSTERS, GUARDS, LOOK, POSES, NAMES, SAY, FOODS, FOOD_GROUPS } from "./table.js";
import { state, saveState, addMoney } from "./state.js";
import { ROOM, TUBE, roomById, homeRoom, corner, ways, roomsAround, hallRoom, awake, showBowl, onBuilt, doorPoint, frontYaw, isBusy } from "./build.js";
import { toySpots, propsOf } from "./play.js";
import { passing } from "./tubes.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";

export const KIND = Object.fromEntries(HAMSTERS.map((h) => [h.key, h]));
export const MEAL = FOOD_GROUPS.filter((g) => g.meal); // (a healthy meal: something from each of these)
export const FOOD = Object.fromEntries(FOODS.map((f) => [f.key, f]));
const live = new Map(); // hamster id -> h
export const hamById = (id) => live.get(id);
export const allHams = () => live.values();
export const others = new Map(); // player id -> the double of a player who plays like a hamster (me.js); it has the same fields as an h here
export const odds = new Map(); // id -> an anomaly, something that only looks like a hamster (odd.js); it is moved like an h here
export const going = new Set(); // mobs of anomalies that were caught just now: they still say something before they are gone
export const everybody = () => [...live.values(), ...odds.values(), ...others.values()];
export const needsHooks = []; // other files: fn(), at every pay-day
const clamp = (n) => Math.round(Math.max(0, Math.min(100, n)) * 100) / 100; // (short numbers: they are saved)

// ------------------------------------------------------------------------------- how they feel
export const isHungry = (r) => r.food < RULES.HUNGRY;
export const isDirty = (r) => r.clean < RULES.DIRTY;
export const isHappy = (r) => !isHungry(r) && !isDirty(r) && r.joy >= RULES.HAPPY;
export const moodWord = (r) => (isHungry(r) ? "§chungry" : isDirty(r) ? "§6dirty" : isHappy(r) ? "§ahappy" : "§ebored");
export const beds = () => Math.min(RULES.MOST_HAMSTERS, state().rooms.reduce((n, r) => n + ROOM[r.kind].beds, 0));

export function newHamster(kind, name) {
  const s = state();
  const used = new Set([...s.hams, ...s.lost.map((l) => l.ham)].map((h) => h.name));
  const free = NAMES.filter((n) => !used.has(n));
  const rec = { id: s.next++, name: name ?? (free.length ? pick(free) : `${pick(NAMES)} ${s.next}`), kind, fav: pick(FOODS).key, knows: false, food: 70, joy: 60, clean: 100, room: homeRoom().id, ate: [] };
  s.hams.push(rec);
  saveState();
  return rec;
}
export function dropHamster(id) {
  const s = state();
  const h = live.get(id);
  try {
    h?.e?.remove();
  } catch {}
  live.delete(id);
  s.hams = s.hams.filter((r) => r.id !== id);
  saveState();
}

// ------------------------------------------------------------------------------- the mob
export function setPose(h, name) {
  if (h.pose === name) return;
  h.pose = name;
  try {
    h.e.setProperty("hamster:pose", POSES[name]);
  } catch {}
}
export function say(h, text, seconds = 2.5) {
  h.sayUntil = system.currentTick + seconds * 20;
  try {
    h.e.nameTag = `§f${text}`;
  } catch {}
}
function tag(h) {
  if ((h.sayUntil ?? 0) > system.currentTick) return;
  const mark = isHungry(h.rec) ? " §c(hungry!)" : isDirty(h.rec) ? " §6(dirty)" : "";
  const text = `§e${h.rec.name}${mark}`;
  try {
    if (h.e.nameTag !== text) h.e.nameTag = text;
  } catch {}
}
function dress(h) {
  try {
    h.e.setProperty("hamster:look", LOOK[h.look ?? h.rec.kind]);
    h.e.setProperty("hamster:dirty", isDirty(h.rec) ? 1 : 0);
  } catch {}
}
export const yawTo = (a, b) => (Math.atan2(-(b.x - a.x), b.z - a.z) * 180) / Math.PI;
/** Move toward a point. -> true when it is there */
export function glide(h, to, speed) {
  const d = { x: to.x - h.pos.x, y: to.y - h.pos.y, z: to.z - h.pos.z };
  const far = Math.hypot(d.x, d.y, d.z);
  if (Math.hypot(d.x, d.z) > 0.02) h.yaw = yawTo(h.pos, to);
  const k = speed / 20 / (far || 1);
  h.moved = true;
  h.pos = k >= 1 || far < 0.001 ? { x: to.x, y: to.y, z: to.z } : { x: h.pos.x + d.x * k, y: h.pos.y + d.y * k, z: h.pos.z + d.z * k };
  return k >= 1 || far < 0.001;
}
export function flush(h) {
  if (!h.moved) return;
  h.moved = false;
  try {
    h.e.teleport(h.pos, { rotation: { x: 0, y: h.yaw } });
  } catch {}
}
const midOf = (room) => {
  const o = corner(room.c);
  return { x: o.x + 5.5 + rand(-1, 1), y: o.y + 1, z: o.z + 5.5 + rand(-1, 1) };
};

/** Every hamster has exactly one mob (mobs of a closed game are found again by the number saved on them). */
export function gather() {
  if (!awake() || !homeRoom() || isBusy()) return;
  const mobs = new Map();
  for (const e of OW().getEntities({ type: "hamster:pet" })) {
    if (going.has(e.id)) continue;
    const id = e.getDynamicProperty("id");
    const owner = live.get(id) ?? guardLive.get(id) ?? odds.get(id);
    const wanted = typeof id === "number" ? state().hams.some((r) => r.id === id) : state().guards.includes(id) || odds.has(id);
    if (!wanted || mobs.has(id) || (owner?.e?.isValid && owner.e.id !== e.id)) e.remove();
    else mobs.set(id, e);
  }
  for (const rec of state().hams) {
    let h = live.get(rec.id);
    if (h?.e?.isValid) {
      dress(h);
      tag(h);
      continue;
    }
    const room = roomById(rec.room) ?? homeRoom();
    const e = mobs.get(rec.id);
    const pos = midOf(room);
    let mob = e;
    try {
      if (!mob) {
        mob = OW().spawnEntity("hamster:pet", pos);
        mob.setDynamicProperty("id", rec.id);
      }
    } catch {
      continue; // (not loaded yet)
    }
    h = { rec, id: rec.id, e: mob, pos, yaw: rand(-180, 180), pose: "", path: [], until: 0, doing: "", off: rand(-0.8, 0.8), moved: true };
    rec.room = room.id;
    live.set(rec.id, h);
    dress(h);
    tag(h);
    setPose(h, "stand");
    flush(h);
  }
  for (const id of [...live.keys()]) if (!state().hams.some((r) => r.id === id)) live.delete(id);
  gatherGuards(mobs);
}

// ------------------------------------------------------------------------------- guards: Sir Nibbles and Ninja Nutmeg
export const guardLive = new Map();
export const GUARD = Object.fromEntries(GUARDS.map((g) => [g.key, g]));
export const guardPost = (key) => doorPoint(1, key === "ninja" ? 3 : -3);
function gatherGuards(mobs) {
  for (const key of state().guards) {
    const g = guardLive.get(key);
    if (g?.e?.isValid) continue;
    const pos = guardPost(key);
    let e = mobs.get(key);
    try {
      if (!e) {
        e = OW().spawnEntity("hamster:pet", pos);
        e.setDynamicProperty("id", key);
      }
      e.nameTag = `§b${GUARD[key].name}`;
      e.setProperty("hamster:look", LOOK[key]);
    } catch {
      continue;
    }
    const n = { key, id: key, e, pos, yaw: frontYaw(), pose: "", moved: true, guard: true, next: 0 };
    guardLive.set(key, n);
    setPose(n, "stand");
    flush(n);
  }
}

// ------------------------------------------------------------------------------- what to do next
const taken = (roomId, k) => everybody().some((h) => h.goal === `${roomId}/${k}`);
/** Free places of a room: [[key, spot]]. test(spot) */
function spotsOf(room, test = () => true) {
  return [...ROOM[room.kind].spots.map((s, i) => [`s${i}`, s]), ...toySpots(room)].filter(([k, s]) => test(s) && !taken(room.id, k));
}
function goTo(h, room, key, spot, then) {
  const from = roomById(h.rec.room) ?? homeRoom();
  const path = ways(from, room, h.off);
  if (!path) return false;
  const o = corner(room.c);
  // (getting down from wherever it sat: to the middle of the room first)
  // (in the Grand Playroom along the aisles: h.exit is the way back from a toy to the middle)
  const via = (spot.via ?? []).map((p) => ({ x: o.x + p.x, y: o.y + p.y, z: o.z + p.z, room: room.id }));
  h.path = [...(h.exit ?? []), ...path, ...via, { x: o.x + spot.x, y: o.y + (spot.y ?? 1), z: o.z + spot.z, room: room.id }];
  h.exit = undefined;
  h.play = undefined;
  h.nextExit = via.length ? [...via].reverse() : undefined;
  h.goal = `${room.id}/${key}`;
  h.then = then;
  h.doing = "walk";
  setPose(h, "walk");
  return true;
}
/** Begin to do what is done at a place: a hamster, or a player's double. */
export function startPlay(h, room, spot) {
  h.yaw = spot.yaw;
  h.moved = true;
  h.doing = spot.do;
  setPose(h, spot.pose ?? (spot.do === "bounce" ? "happy" : spot.do));
  if (spot.do !== "bounce" && !spot.loop) return;
  const o = corner(room.c);
  h.play = { do: spot.do, base: { ...h.pos }, t: 0, i: 0, speed: spot.speed, loop: spot.loop?.map((p) => ({ x: o.x + p.x, y: o.y + p.y, z: o.z + p.z })) };
}
const doSpot = (h, room, spot, seconds) => () => {
  startPlay(h, room, spot);
  h.until = system.currentTick + (spot.time ?? seconds) * 20;
  const def = ROOM[room.kind];
  h.rec.joy = clamp(h.rec.joy + (spot.joy ?? def.joy));
  if ((def.wash || spot.wash) && ["bath", "swim", "dig"].includes(spot.do)) wash(h);
  if (Math.random() < 0.3 && spot.do !== "sleep") say(h, pick(isDirty(h.rec) ? SAY.dirty : SAY.happy));
};
/** Somebody has run through a tube that feeds hamsters or makes them happy. */
function treat(h, kind) {
  if (!kind.snack && !kind.joy) return;
  const was = isHungry(h.rec);
  h.rec.food = clamp(h.rec.food + (kind.snack ?? 0));
  h.rec.joy = clamp(h.rec.joy + (kind.joy ?? 0));
  if (was !== isHungry(h.rec)) tag(h);
}
export function wash(h, player) {
  const was = isDirty(h.rec);
  h.rec.clean = 100;
  h.bubbles = system.currentTick + 80;
  say(h, pick(SAY.bath));
  dress(h);
  sound(OW(), "random.splash", h.pos, { volume: 0.4, pitch: 1.5 });
  if (was && player) {
    addMoney(RULES.WASH_TIP);
    h.rec.joy = clamp(h.rec.joy + 15);
  }
  return was;
}
/** The nearest room (fewest tubes away) that will do. */
function near(h, test) {
  for (const r of roomsAround(roomById(h.rec.room) ?? homeRoom())) if (test(r)) return r;
  return undefined;
}
function think(h) {
  const rec = h.rec;
  h.goal = undefined;
  if (isHungry(rec)) {
    const room = near(h, (r) => r.bowls.some((b, i) => b.length && !taken(r.id, `b${i}`)));
    const i = room?.bowls.findIndex((b, k) => b.length && !taken(room.id, `b${k}`));
    if (room) {
      const b = ROOM[room.kind].bowls[i];
      if (goTo(h, room, `b${i}`, b, () => munch(h, room, i, b.yaw))) return;
    } else if (Math.random() < 0.5) say(h, pick(SAY.hungry));
  }
  if (isDirty(rec)) {
    const washing = (s) => ["bath", "swim", "dig"].includes(s.do);
    const room = near(h, (r) => ROOM[r.kind].wash && spotsOf(r, washing).length);
    if (room) {
      const [key, spot] = pick(spotsOf(room, washing));
      if (goTo(h, room, key, spot, doSpot(h, room, spot, rand(6, 9)))) return;
    } else if (Math.random() < 0.3) say(h, pick(SAY.dirty));
  }
  const night = world.getTimeOfDay() > 13000 && world.getTimeOfDay() < 23000;
  // (somewhere near mostly: in a huge habitat they would spend all their time in the tubes)
  const here = roomById(rec.room) ?? homeRoom();
  const hall = hallRoom();
  const around = hall?.toys.length && Math.random() < 0.25 ? [hall] : Math.random() < 0.1 ? state().rooms : [...roomsAround(here, 4)];
  for (let i = 0; i < 6; i++) {
    const room = Math.random() < 0.35 ? here : pick(around);
    let free = spotsOf(room);
    if (night && Math.random() < 0.6) free = free.filter(([, s]) => s.do === "sleep");
    if (!free.length) continue;
    const [key, spot] = pick(free);
    if (goTo(h, room, key, spot, doSpot(h, room, spot, spot.do === "sleep" ? rand(12, 25) : rand(6, 14)))) return;
  }
  h.doing = "stand";
  setPose(h, "stand");
  h.until = system.currentTick + 60;
}

// ------------------------------------------------------------------------------- eating
/** One piece of food goes into a hamster. player: who gave it (a bowl: nobody). -> { fav, balanced } */
export function eat(h, key, player) {
  const f = FOOD[key];
  const rec = h.rec;
  const fav = rec.fav === key;
  rec.food = clamp(rec.food + f.food);
  rec.joy = clamp(rec.joy + f.joy + (fav ? RULES.FAV_JOY : 0));
  const out = { fav, balanced: false };
  sound(OW(), "random.eat", h.pos, { volume: 0.6, pitch: 1.6 });
  if (MEAL.some((g) => g.key === f.group) && !rec.ate.includes(f.group)) rec.ate.push(f.group);
  if (fav) {
    if (!rec.knows) {
      rec.knows = true;
      tellAll(`§d\u2665 ${rec.name}'s favorite food is ${f.name}!§r §7(It is on ${rec.name}'s page now.)`);
    }
    say(h, "§dMy FAVORITE!", 3);
    for (let i = 0; i < 4; i++) particle(OW(), "minecraft:heart_particle", { x: h.pos.x + rand(-0.6, 0.6), y: h.pos.y + 1.1 + rand(0, 0.5), z: h.pos.z + rand(-0.6, 0.6) });
    if (player) addMoney(RULES.FAV_TIP);
  } else say(h, pick(SAY.yum), 1.5);
  if (rec.ate.length >= MEAL.length) {
    rec.ate = [];
    rec.joy = clamp(rec.joy + RULES.BALANCED_JOY);
    out.balanced = true;
    if (player) {
      addMoney(RULES.BALANCED_TIP);
      tellAll(`§a${rec.name} has eaten vegetables, fruit, nuts AND cheese. What a healthy meal! §2+$${RULES.BALANCED_TIP}`);
      ding(player, "random.levelup", 1.6, 0.6);
    }
  }
  saveState();
  return out;
}
function munch(h, room, i, yaw) {
  const bowl = room.bowls[i];
  h.yaw = yaw;
  h.moved = true;
  if (!bowl?.length) return think(h);
  setPose(h, "eat");
  h.doing = "eat";
  h.until = system.currentTick + 50;
  eat(h, bowl.shift());
  showBowl(room, i);
  // (seconds, please)
  h.again = () => (h.rec.food < 75 && bowl.length ? munch(h, room, i, yaw) : think(h));
}

// ------------------------------------------------------------------------------- players and hamsters
export function pet(h, player) {
  const now = system.currentTick;
  particle(OW(), "minecraft:heart_particle", { x: h.pos.x, y: h.pos.y + 1.2, z: h.pos.z });
  sound(OW(), "mob.rabbit.idle", h.pos, { volume: 0.8, pitch: 1.5 });
  if (now < (h.petAt ?? 0)) return;
  h.petAt = now + RULES.PET_REST * 20;
  h.rec.joy = clamp(h.rec.joy + RULES.PET_JOY);
  say(h, pick(SAY.pet));
  const r = h.rec;
  actionBar(player, `§e${r.name}§r  Tummy ${Math.round(r.food)}%  Joy ${Math.round(r.joy)}%  Clean ${Math.round(r.clean)}%  (${moodWord(r)}§r)`);
}
/** A player gives a hamster food by hand. -> false if it is full */
export function feed(h, key, player) {
  if (h.held) return false;
  if (h.rec.food > 92 && h.rec.fav !== key) {
    actionBar(player, `§e${h.rec.name}§r is full! Put it in a bowl for later.`);
    return false;
  }
  if (h.doing !== "walk") {
    setPose(h, "eat");
    h.doing = "eat";
    h.until = system.currentTick + 40;
    h.again = undefined;
    h.yaw = yawTo(h.pos, player.location);
    h.moved = true;
  }
  const got = eat(h, key, player);
  actionBar(player, got.fav ? `§d\u2665 ${h.rec.name}'s favorite! +$${RULES.FAV_TIP}` : `§e${h.rec.name}§r  Tummy ${Math.round(h.rec.food)}%  Joy ${Math.round(h.rec.joy)}%`);
  return true;
}
/** "Take a bath, please": send a hamster to the bath (its page's button). -> why not ("" = off it goes) */
export function sendToBath(h) {
  const washing = (s) => ["bath", "swim", "dig"].includes(s.do);
  const room = near(h, (r) => ROOM[r.kind].wash && spotsOf(r, washing).length);
  if (h.held) return "Not now!";
  if (!room) return state().rooms.some((r) => ROOM[r.kind].wash) ? "The bath is full just now." : "Build a Bath Room first, or buy a Bubble Sponge.";
  const [key, spot] = pick(spotsOf(room, washing));
  h.again = undefined;
  goTo(h, room, key, spot, doSpot(h, room, spot, 8));
  return "";
}

// ------------------------------------------------------------------------------- the clock
/** One tick of what somebody does: rides go on, bouncers bounce, floaters turn. (when h.until is over, a ride ends where it began) */
export function perform(h, now) {
  if (h.play?.loop) {
    // (time to stop? it still rides to where it got on: nobody gets off in the air)
    if (glide(h, h.play.loop[h.play.i], h.play.speed)) {
      if (h.play.i === 0 && now >= h.until) h.play = undefined;
      else h.play.i = (h.play.i + 1) % h.play.loop.length;
    }
  } else if (h.play) {
    // boing: up and down, a little higher every time
    h.play.t++;
    const n = Math.floor(h.play.t / 18);
    const k = (h.play.t % 18) / 18;
    h.pos = { ...h.play.base, y: h.play.base.y + 4 * Math.min(2, 1 + n * 0.25) * k * (1 - k) };
    h.yaw += n % 3 === 2 ? 20 : 2;
    h.moved = true;
    if (k === 0 && now >= h.until) h.play = undefined;
    else if (k === 0 && Math.random() < 0.4) sound(OW(), "mob.slime.small", h.pos, { volume: 0.25, pitch: 1.5 });
  } else if (h.doing === "float") {
    h.yaw += 1;
    h.moved = true;
  }
  if (now % 14 === 0) {
    if (h.pose === "sleep" && now % 42 === 0) particle(OW(), "hamster:zzz", { x: h.pos.x, y: h.pos.y + 0.9, z: h.pos.z });
    if (h.pose === "bath" || (h.bubbles ?? 0) > now) particle(OW(), "hamster:bubble", { x: h.pos.x, y: h.pos.y + 0.8, z: h.pos.z });
  }
}
function tick(h) {
  const now = system.currentTick;
  if (h.held === "carried") return void (h.play = undefined); // (robbers.js moves it)
  if (h.play && (h.held || h.doing !== h.play.do)) {
    // (called away from a ride: back to where it got on)
    h.pos = { ...h.play.base };
    h.play = undefined;
    h.moved = true;
  }
  if (h.doing === "walk") {
    const p = h.path[0];
    if (!p) {
      const then = h.then;
      h.then = undefined;
      h.exit = h.nextExit;
      h.nextExit = undefined;
      if (then) then();
      else think(h);
    } else {
      const there = glide(h, p, RULES.WALK * ((p.tube && TUBE[p.tube].zoom) || 1));
      if (p.tube) {
        passing(h, h.pos, p.tube);
        if (TUBE[p.tube].wash && h.rec.clean < RULES.TUBE_WASH) wash(h);
      }
      if (there) {
        if (p.tube && !h.path[1]?.tube) treat(h, TUBE[p.tube]); // (out at the other end)
        h.rec.room = p.room;
        h.path.shift();
      }
    }
  } else if (h.held === "hide") setPose(h, "scared");
  else if (now >= h.until && !h.play) {
    const again = h.again;
    h.again = undefined;
    if (again) again();
    else think(h);
  } else perform(h, now);
  if (h.sayUntil && h.sayUntil <= now) {
    h.sayUntil = 0;
    tag(h);
  }
  flush(h);
}
system.runInterval(() => {
  if (!awake()) return;
  for (const h of [...live.values(), ...odds.values()]) {
    if (!h.e.isValid) continue;
    try {
      tick(h);
    } catch (e) {
      console.warn(`[hamster] ${h.rec.name}: ${e}`);
      h.doing = "stand";
      h.until = system.currentTick + 40;
    }
  }
}, 1);
system.runInterval(gather, 40);

/** They get hungry, dirty and bored (once every pay-day, while somebody is near). */
export function needs() {
  if (!awake()) return;
  for (const r of state().hams) {
    const was = [isHungry(r), isDirty(r)];
    r.food = clamp(r.food - RULES.HUNGER);
    r.clean = clamp(r.clean - RULES.DIRT);
    r.joy = clamp(r.joy - RULES.BORED * (isHungry(r) || isDirty(r) ? 2 : 1));
    const h = live.get(r.id);
    if (h && isDirty(r) !== was[1]) dress(h);
    if (h && (isHungry(r) !== was[0] || isDirty(r) !== was[1])) tag(h);
  }
  needsHooks.forEach((fn) => fn());
  saveState();
}

// ------------------------------------------------------------------------------- the wheels, and a room's own music
const bowling = new Map(); // a bowling lane's id -> how many half seconds somebody has been playing on it
/** What is heard and said at a bowling lane. (its pictures: lane_anims in mobs.py, two throws of 4 seconds) */
function bowl(p, h) {
  if (!h) return void bowling.delete(p.id);
  const n = (bowling.get(p.id) ?? -1) + 1;
  bowling.set(p.id, n);
  const at = { x: p.x, y: p.y, z: p.z - 2 };
  if (n % 8 === 1) sound(OW(), "dig.wood", { x: p.x, y: p.y, z: p.z + 1 }, { volume: 0.4, pitch: 0.5 });
  if (n % 8 === 3) for (const pitch of [1.3, 1.6, 1.9]) sound(OW(), "hit.wood", at, { volume: 0.7, pitch });
  if (n % 16 === 4) {
    say(h, "§6§lSTRIKE!", 2.5);
    sound(OW(), "random.levelup", at, { volume: 0.4, pitch: 1.7 });
  } else if (n % 16 === 12) say(h, pick(["§eEight pins!", "§eSo close!", "§eAlmost all of them!"]), 2);
}
function wheelTick() {
  if (!awake() || isBusy()) return;
  const want = new Map(state().rooms.flatMap(propsOf).map((p) => [p.id, p]));
  for (const e of ["hamster:wheel", "hamster:lane"].flatMap((type) => OW().getEntities({ type }))) {
    const p = want.get(e.getDynamicProperty("id"));
    if (!p) {
      e.remove(); // (a second one, or its toy was sold)
      continue;
    }
    want.delete(p.id);
    const lane = p.type === "hamster:lane";
    const who = everybody().find((h) => h.goal === p.goal && !h.held && h.doing === (lane ? "happy" : "run"));
    const busy = who ? 1 : 0;
    if (lane) bowl(p, who);
    if (e.getProperty("hamster:spin") !== busy) e.setProperty("hamster:spin", busy);
  }
  for (const p of want.values()) {
    try {
      const e = OW().spawnEntity(p.type, { x: p.x, y: p.y, z: p.z });
      e.setDynamicProperty("id", p.id);
      e.teleport({ x: p.x, y: p.y, z: p.z }, { rotation: { x: 0, y: p.yaw } });
    } catch {
      return; // (not loaded yet)
    }
  }
}
system.runInterval(wheelTick, 10);
export const runners = () => everybody().filter((h) => h.doing === "run").length;

const TUNE = [0, 0, 7, 7, 9, 9, 7, -1, 5, 5, 4, 4, 2, 2, 0, -1];
let beat = 0;
system.runInterval(() => {
  beat++;
  if (!awake()) return;
  for (const r of state().rooms) {
    if (!ROOM[r.kind].music) continue;
    const o = corner(r.c);
    const at = { x: o.x + 5.5, y: o.y + 4, z: o.z + 5.5 };
    const n = TUNE[beat % TUNE.length];
    if (n >= 0) sound(OW(), "note.pling", at, { volume: 0.35, pitch: 2 ** ((n - 6) / 12) });
    if (beat % 2 === 0) sound(OW(), "note.bd", at, { volume: 0.35, pitch: 1 });
    particle(OW(), "minecraft:endrod", { x: at.x + rand(-3, 3), y: at.y + rand(-1, 1), z: at.z + rand(-3, 3) });
  }
}, 6);

// the first room is ready: here comes the first hamster
onBuilt.push((r) => {
  if (r.kind !== "home" || state().hams.length) return;
  const rec = newHamster("golden");
  system.runTimeout(() => {
    gather();
    tellAll(`§a§lYour habitat is ready!§r §aThis is §e${rec.name}§a, your first hamster. Hold food and tap ${rec.name} to feed them.`);
    for (const p of world.getAllPlayers()) title(p, `§eHello, ${rec.name}!`, "§fYour first hamster", 50);
  }, 5);
});

addDebug("live", () => [...live.values()].map((h) => ({ id: h.id, name: h.rec.name, pos: [h.pos.x, h.pos.y, h.pos.z].map((n) => Math.round(n * 100) / 100), doing: h.doing, pose: h.pose, held: h.held ?? "", room: h.rec.room, goal: h.goal ?? "", valid: h.e.isValid })));
addDebugCommand("newham", (player, w) => {
  const rec = newHamster(w[0], w[1]);
  gather();
  reply(rec.id);
});
addDebugCommand("feel", (player, w) => {
  const r = state().hams.find((x) => x.id === Number(w[0]));
  Object.assign(r, { food: Number(w[1]), joy: Number(w[2]), clean: Number(w[3]) });
  const h = live.get(r.id);
  if (h && !h.held) Object.assign(h, { until: 0, again: undefined });
  reply(r);
});
// go <hamster> <room> <spot>: to this place and do what is done there;  says <hamster>: the words over its head
addDebugCommand("go", (player, w) => {
  const [h, room] = [hamById(Number(w[0])), roomById(Number(w[1]))];
  const spot = spotsOf(room, () => true).find(([key]) => key === w[2]);
  h.again = undefined;
  reply(spot ? goTo(h, room, spot[0], spot[1], doSpot(h, room, spot[1], 8)) : "taken");
});
addDebugCommand("says", (player, w) => reply(hamById(Number(w[0]))?.e.nameTag));
addDebugCommand("fav", (player, w) => {
  state().hams.find((x) => x.id === Number(w[0])).fav = w[1];
  reply(1);
});
