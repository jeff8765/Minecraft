// You are a hamster, too! (looks: tools/hamster/me.py)
// A paw sign (hamster:spot) floats over every place to play in the room a player is in. Tap it: the player's double (hamster:me), a hamster like
// the others, does what hamsters do there, and the player sits on it, unseen. Sneak to hop off.
//   a  { player, e, pos, yaw, pose, doing, play, until, goal, room, key, exit, t0 }   (the same names as a hamster's, so hamsters.js can move it)
import { system, world } from "@minecraft/server";
import { OW, tell, actionBar, ding, sound, particle, pick, loadP, saveP } from "./util.js";
import { HAMSTERS, LOOK, SAY, PLAY } from "./table.js";
import { ROOM, TOY, corner, roomById, roomHere, awake, isBusy, showBowl } from "./build.js";
import { everybody, others, startPlay, perform, flush, say, FOOD, allHams, needsHooks } from "./hamsters.js";
import { toySpots, propsOf } from "./play.js";
import { saveMap } from "./state.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";

const now = () => system.currentTick;
const prop = (p, name, value) => {
  try {
    if (value === undefined) return p.getProperty(`hamster:${name}`);
    p.setProperty(`hamster:${name}`, value);
  } catch (e) {
    console.warn(`[hamster] ${name}: ${e}`);
  }
  return undefined;
};
const settings = (p) => loadP(p, "hamster:self", {});
/** Which hamster this player is: 0 = none (a human), 1.. = HAMSTERS[n - 1]. */
export const meOf = (p) => prop(p, "me") ?? 0;
export const anyHamster = () => world.getAllPlayers().some((p) => meOf(p) > 0);
export const playing = (p) => others.get(p.id);

// ------------------------------------------------------------------------------- what you look like, and from where you see it
const VIEWS = ["rides", "always", "never"];
export const viewOf = (p) => settings(p).view ?? "rides";
function look(p) {
  try {
    if (viewOf(p) === "always" || (viewOf(p) === "rides" && playing(p))) p.camera.setCamera("minecraft:third_person");
    else p.camera.clear();
  } catch (e) {
    console.warn(`[hamster] camera: ${e}`);
  }
}
export function nextView(p) {
  saveP(p, "hamster:self", { ...settings(p), view: VIEWS[(VIEWS.indexOf(viewOf(p)) + 1) % VIEWS.length] });
  look(p);
}
/** Be this hamster (0 = a human). */
export function become(p, n) {
  if (playing(p)) stop(p);
  saveP(p, "hamster:self", { ...settings(p), look: n });
  prop(p, "me", n);
  for (let i = 0; i < 8; i++) particle(OW(), "minecraft:villager_happy", { x: p.location.x + Math.random() - 0.5, y: p.location.y + Math.random() * 1.2, z: p.location.z + Math.random() - 0.5 });
  sound(OW(), "mob.rabbit.idle", p.location, { volume: 0.8, pitch: n ? 1.4 : 0.8 });
  return "";
}
function wake(p) {
  if (!p.isValid) return;
  prop(p, "hide", false); // (the game was closed in the middle of a ride)
  const s = settings(p);
  prop(p, "me", s.look ?? 1);
  look(p);
  if (s.look !== undefined) return;
  saveP(p, "hamster:self", { ...s, look: 1 });
  tell(p, "§d§lYou are a hamster now!§r §eTap a pink paw to play like the others. In the Handbook, under §6Me, the hamster§e, you can choose what you look like.");
}
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (ev.initialSpawn) system.runTimeout(() => wake(ev.player), 30);
  else if (ev.player.isValid) stop(ev.player);
});

// ------------------------------------------------------------------------------- the places to play
const spotsIn = (room) => [...ROOM[room.kind].spots.map((s, i) => [`s${i}`, s]), ...toySpots(room)];
/** What a place is called: its toy's name, or what is done there. */
function nameOf(room, key, s) {
  const toy = key.startsWith("t") && room.toys?.find((t) => t.s === Number(key.slice(1).split(".")[0]));
  if (toy) return TOY[toy.key].name;
  if (propsOf(room).some((p) => p.type === "hamster:lane" && p.goal === `${room.id}/${key}`)) return PLAY.bowl;
  return PLAY[s.loop ? `ride_${s.pose}` : s.do] ?? PLAY.happy;
}
const APART = 1.7; // (places for the same thing nearer than this share one sign)
/** The signs of a room: [{ id, name, x, y, z, keys: the places it stands for }] */
export function signsOf(room) {
  const o = corner(room.c);
  const out = [];
  for (const [key, s] of spotsIn(room)) {
    const name = nameOf(room, key, s);
    const at = { x: o.x + s.x, y: o.y + s.y, z: o.z + s.z };
    const toy = key.startsWith("t") && key.split(".")[0];
    const near = out.find((q) => q.name === name && (toy ? q.toy === toy : Math.hypot(q.x - at.x, q.y - at.y, q.z - at.z) < APART));
    if (near) near.keys.push(key);
    else out.push({ id: `${room.id}/${key}`, room: room.id, name, toy, ...at, keys: [key] });
  }
  return out;
}
const FAR = 9; // (in the Grand Playroom only the signs near a player are out)
const heldByPlayer = (goal) => [...others.values()].some((a) => a.goal === goal);
const signs = new Map(); // id -> { e, sign }
function putSigns() {
  const want = new Map();
  if (awake() && !isBusy()) {
    for (const p of world.getAllPlayers()) {
      if (p.dimension.id !== "minecraft:overworld" || !meOf(p) || playing(p)) continue;
      const room = roomHere(p.location);
      if (room) for (const q of signsOf(room)) if (!q.keys.every((k) => heldByPlayer(`${room.id}/${k}`)) && Math.hypot(q.x - p.location.x, q.z - p.location.z) < (ROOM[room.kind].box ? FAR : 99)) want.set(q.id, q);
    }
  }
  for (const [id, s] of signs) {
    if (want.has(id) && s.e.isValid) want.delete(id);
    else {
      if (s.e.isValid) s.e.remove();
      signs.delete(id);
    }
  }
  for (const [id, sign] of want) {
    try {
      const e = OW().spawnEntity("hamster:spot", sign);
      e.nameTag = `§d${sign.name}`;
      signs.set(id, { e, sign });
    } catch {
      return; // (not loaded yet)
    }
  }
}
system.runInterval(putSigns, 10);
/** Signs and doubles nobody knows any more (the game was closed, or they were out of sight when they should have gone). */
system.runInterval(() => {
  if (!awake()) return;
  const known = new Set([...[...signs.values()].map((s) => s.e.id), ...[...others.values()].map((a) => a.e.id)]);
  for (const type of ["hamster:spot", "hamster:me"]) for (const e of OW().getEntities({ type })) if (!known.has(e.id)) e.remove();
}, 60);
function tapSign(player, e) {
  if (player?.typeId !== "minecraft:player" || e?.typeId !== "hamster:spot" || playing(player)) return;
  const s = [...signs.values()].find((q) => q.e.id === e.id)?.sign;
  const why = s && play(player, s);
  if (why) actionBar(player, `§e${why}`);
}
world.afterEvents.playerInteractWithEntity.subscribe((ev) => tapSign(ev.player, ev.target));
world.afterEvents.entityHitEntity.subscribe((ev) => tapSign(ev.damagingEntity, ev.hitEntity)); // (a hit is fine, too)

// ------------------------------------------------------------------------------- playing
/** -> why not ("" = off you go) */
export function play(player, sign) {
  const room = roomById(sign.room);
  if (!room) return "That is gone.";
  if (!meOf(player)) return "Only hamsters can play here. Open the Handbook and be one!";
  if (playing(player)) return "You are playing already. Sneak to hop off.";
  const places = spotsIn(room).filter(([key]) => sign.keys.includes(key));
  const who = (key) => [...everybody()].filter((h) => h.goal === `${room.id}/${key}`);
  const [key, spot] = places.find(([k]) => !who(k).length) ?? places.find(([k]) => who(k).every((h) => !h.player)) ?? [];
  if (!places.length) return "That is gone.";
  if (!spot) return `${who(places[0][0]).find((h) => h.player).player.name} is playing here. Pick another paw!`;
  // (a hamster has this place? It lets you: when its ride is over, it goes and finds something else)
  for (const h of who(key)) if (!h.player) h.until = 0, (h.again = undefined);
  const o = corner(room.c);
  const pos = { x: o.x + spot.x, y: o.y + spot.y, z: o.z + spot.z };
  const last = spot.via?.length ? spot.via[spot.via.length - 1] : { x: 5.5, y: 1, z: 5.5 };
  let e;
  try {
    e = OW().spawnEntity("hamster:me", pos);
    e.setProperty("hamster:look", LOOK[HAMSTERS[meOf(player) - 1].key]);
    e.teleport(pos, { rotation: { x: 0, y: spot.yaw } });
    if (!e.getComponent("minecraft:rideable").addRider(player)) throw new Error("no seat");
  } catch (err) {
    console.warn(`[hamster] no seat: ${err}`);
    e?.remove();
    return `That didn't work. Try again!`;
  }
  const a = { player, id: player.id, e, pos, yaw: spot.yaw, pose: "", moved: true, until: Infinity, goal: `${room.id}/${key}`, room: room.id, key, exit: { x: o.x + last.x, y: o.y + last.y, z: o.z + last.z }, t0: now() };
  others.set(player.id, a);
  startPlay(a, room, spot);
  prop(player, "hide", true);
  look(player);
  ding(player, "random.pop", 1.4);
  actionBar(player, `§d${sign.name}!§r §7Sneak to hop off.`);
  const friends = friendsOf(a);
  if (friends.length) say(pick(friends), pick(SAY.friend));
  return "";
}
/** Hop off. */
export function stop(player) {
  const a = others.get(player.id);
  if (!a) return;
  others.delete(player.id);
  try {
    a.e.getComponent("minecraft:rideable").ejectRider(player);
  } catch {}
  try {
    a.e.remove();
  } catch {}
  if (!player.isValid) return;
  prop(player, "hide", false);
  look(player);
  // (a tick later: a move in the tick of getting off does not stick)
  system.runTimeout(() => {
    try {
      if (!playing(player)) player.teleport(a.exit);
    } catch {}
  }, 1);
}
const sits = (a) => (a.e.getComponent("minecraft:rideable")?.getRiders() ?? []).some((r) => r.id === a.id);
system.runInterval(() => {
  for (const a of [...others.values()]) {
    if (!a.player.isValid || !a.e.isValid || !roomById(a.room) || (now() - a.t0 > 3 && !sits(a))) {
      if (a.player.isValid) stop(a.player);
      else {
        others.delete(a.id);
        if (a.e.isValid) a.e.remove();
      }
      continue;
    }
    try {
      perform(a, now());
      if (a.sayUntil && a.sayUntil <= now()) a.sayUntil = 0, (a.e.nameTag = "");
      flush(a);
    } catch (e) {
      console.warn(`[hamster] playing: ${e} ${e?.stack}`);
      stop(a.player);
    }
  }
}, 1);
world.beforeEvents.playerLeave.subscribe((ev) => {
  const a = others.get(ev.player.id);
  if (!a) return;
  others.delete(ev.player.id);
  system.run(() => a.e.isValid && a.e.remove());
});

/** The hamsters in the room you play in. */
function friendsOf(a) {
  return [...allHams()].filter((h) => h.rec.room === a.room && !h.held);
}
// (they like it: joy for everybody in the room, every pay-day)
needsHooks.push(() => {
  for (const a of others.values()) for (const h of friendsOf(a)) h.rec.joy = Math.min(100, h.rec.joy + PLAY.JOY);
});
/** A hamster eats from a bowl: one bite. -> the food's key, undefined = it is empty */
export function nibble(player, r, i) {
  const key = r.bowls[i].shift();
  if (!key) return undefined;
  showBowl(r, i);
  saveMap();
  player.addEffect("saturation", 1, { amplifier: 1, showParticles: false });
  sound(OW(), "random.eat", player.location, { volume: 0.8, pitch: 1.5 });
  actionBar(player, `§aYum, ${FOOD[key].name}!§r §7(${r.bowls[i].length} left)`);
  return key;
}

// ------------------------------------------------------------------------------- tests
addDebug("me", (player) => {
  if (!player) return null;
  const a = playing(player);
  return { look: meOf(player), hide: prop(player, "hide"), view: viewOf(player), signs: [...signs.values()].map((s) => [s.sign.id, s.sign.name]), playing: !a ? null : { goal: a.goal, doing: a.doing, pose: a.pose, pos: [a.pos.x, a.pos.y, a.pos.z], sits: sits(a) } };
});
addDebugCommand("be", (player, w) => reply(become(player, Number(w[0]))));
addDebugCommand("wakeme", (player) => (wake(player), reply(1)));
addDebugCommand("view", (player) => (nextView(player), reply(viewOf(player))));
addDebugCommand("signs", (player, w) => reply(signsOf(roomById(Number(w[0]))).map((s) => ({ ...s, name: s.name }))));
addDebugCommand("playat", (player, w) => {
  const sign = signsOf(roomById(Number(w[0]))).find((s) => s.keys.includes(w[1]));
  reply(play(player, w[2] ? { ...sign, keys: [w[1]] } : sign));
});
addDebugCommand("nibble", (player, w) => reply(nibble(player, roomById(Number(w[0])), Number(w[1]))));
addDebugCommand("hopoff", (player) => (stop(player), reply(1)));
