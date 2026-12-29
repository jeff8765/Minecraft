// Birthday parties (numbers and words: tools/park/party.py).
//
// Every few minutes a birthday child (gold crown) comes to the park with friends and grown-ups (paper hats). They are
// guests like any others (guests.js): they walk in together and each pays at the Check-In Station. Then this script leads
// them (state "act"): they gather round a table with a cake and balloons, sing, the candles go out, confetti, cake; the
// family gives the park a present in dollars, and they all go off to play like ordinary guests.
//
//   party = { name, age, phase, table (mob), c (the middle of the table), members: [guest], star (the birthday child),
//             t (when the phase ends), had (players who got a slice) }
// With a Party Room (tools/park/things/partyroom.py) the party is held in there and is much bigger (PARTY.ROOM): they come in through the door,
// the cake is a giant one, and after it the birthday child hits a pinata until it bursts and rains sweets. Players may help.
//   party.hall = { id (of the room's thing), way: the point outside its door, angle: where in the ring the door is, pin, hit }
//   phase:  "come" -> "sing" -> "blow" -> "eat" (-> "pinata" -> "sweets") -> "after" (the guests are free again, the table stays a while)
import { system, world } from "@minecraft/server";
import { ItemStack } from "@minecraft/server";
import { OW, pick, rand, randInt, tell, tellAll, title, sound, particle, giveItem } from "./util.js";
import { PARK, KIDS, GROWN_UPS } from "./park_table.js";
import { PARTY, NAMES, SONG, SONG_LOW, PARTY_SAYS, PARTY_IDS, HATS } from "./party_table.js";
import { state, saveState, things, defOf, siteThing, addMoney } from "./state.js";
import { enterOf, thingAt, isBusy, isLoaded, pt } from "./build.js";
import { gridReady, fieldTo, standAt, cellIndex, onMap, FAR } from "./grid.js";
import { setPose, say, place, face, glide, yawTo } from "./people.js";
import { stars } from "./park.js";
import { upAmount } from "./upgrades.js";
import { onBuilt } from "./kits.js";
import { pageExtras } from "./desk.js";
import { hooks, addGuest, hasGuest, walk, parkActive } from "./guests.js";
import { alarm } from "./security.js";
import { landBusy } from "./land.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

let party;
let nextIn = PARTY.FIRST; // seconds of play until the next party
let count = 0; // parties since the game started
let toldNoRoom = false;
const log = []; // (tests) what happened: [tick, phase]
const now = () => system.currentTick;

const fill = (words) => words.replace("{name}", party.name).replace("{age}", party.age);
const here = () => party.members.filter((g) => hasGuest(g) && g.state !== "leave");
const confetti = (p, up = 1.8) => particle(OW(), PARTY_IDS.confetti, { x: p.x, y: p.y + up, z: p.z });

// ------------------------------------------------------------------------------- a place for the table
/** The middle square of 5 x 5 free, level squares, not far from the Check-In Station; or undefined. */
function findSpot() {
  const e = enterOf(siteThing());
  const F = fieldTo(e.x, e.z);
  if (!F) return undefined;
  const doors = things().map((th) => enterOf(th));
  const [lo, hi] = PARTY.FROM;
  const cells = [];
  for (let i = 0; i < F.length; i++) if (F[i] >= lo && F[i] <= hi) cells.push([F[i] + rand(0, 6), i]);
  cells.sort((a, b) => a[0] - b[0]);
  for (const [, i] of cells) {
    const m = standAt(i);
    const x = Math.floor(m.x);
    const z = Math.floor(m.z);
    if (doors.some((d) => Math.abs(d.x - x) <= 3 && Math.abs(d.z - z) <= 3)) continue;
    let ok = true;
    for (let dx = -2; dx <= 2 && ok; dx++)
      for (let dz = -2; dz <= 2 && ok; dz++) {
        const c = cellIndex(x + dx, z + dz);
        ok = onMap(c) && F[c] !== FAR && standAt(c).y === m.y;
      }
    if (!ok) continue;
    for (let dx = -2; dx <= 2 && ok; dx += 2) for (let dz = -2; dz <= 2 && ok; dz += 2) ok = !thingAt({ x: x + dx, y: Math.floor(m.y), z: z + dz });
    if (ok) return m;
  }
  return undefined;
}

// ------------------------------------------------------------------------------- the Party Room
const ROOM = PARTY.ROOM;
const roomThing = () => things().find((th) => th.built && defOf(th)?.HALL && !isBusy(th));
/** Can guests walk to its door? */
function canReach(th) {
  const e = enterOf(siteThing());
  const F = fieldTo(e.x, e.z);
  const d = enterOf(th);
  const c = cellIndex(d.x, d.z);
  return !!F && onMap(c) && F[c] !== FAR;
}
/** The room as a place for a party: { c: the middle of the table, hall }, or undefined. */
function findHall() {
  const th = roomThing();
  if (!th || !isLoaded(th) || !canReach(th)) return undefined;
  const { table, pinata, hit } = defOf(th).HALL;
  const c = pt(th, ...table);
  const door = pt(th, table[0], table[1], 0);
  const d = enterOf(th);
  return { c, hall: { id: th.id, way: { x: d.x + 0.5, y: d.y + 1, z: d.z + 0.5 }, angle: Math.atan2(door.z - c.z, door.x - c.x), pin: pt(th, ...pinata), hit: pt(th, ...hit) } };
}
/** Out of the room again: round the table to the door, out, and then they are guests like any others. (h, c, ring: the party may be over by then) */
function outOf(h, c, ring) {
  let at;
  let off;
  let out = false;
  return (g) => {
    if (!things().some((th) => th.id === h.id && th.built)) return backInPark(g, h);
    setPose(g, "walk");
    if (out) {
      if (glide(g, h.way)) backInPark(g, h);
      return;
    }
    at ??= Math.atan2(g.pos.z - c.z, g.pos.x - c.x);
    off ??= Math.hypot(g.pos.x - c.x, g.pos.z - c.z);
    let d = h.angle - at;
    d = Math.atan2(Math.sin(d), Math.cos(d));
    const step = PARK.WALK / 20 / ring;
    off += Math.max(-0.12, Math.min(0.12, ring - off));
    at += Math.max(-step, Math.min(step, d));
    const p = { x: c.x + Math.cos(at) * off, y: c.y, z: c.z + Math.sin(at) * off };
    place(g, p, yawTo(g.pos, p));
    out = Math.abs(d) <= step && Math.abs(off - ring) < 0.02;
  };
}
function backInPark(g, h) {
  const k = cellIndex(Math.floor(h.way.x), Math.floor(h.way.z));
  if (onMap(k)) {
    place(g, standAt(k), g.yaw);
    g.cell = k;
  }
  g.inside = false;
  g.state = "pick";
  g.next = -1;
}
onBuilt((th, def) => {
  if (def.HALL) nextIn = Math.min(nextIn, ROOM.FIRST);
});
pageExtras.push((th, def) => {
  if (!def.HALL) return undefined;
  const lines = [`Birthday parties held here: §l${th.n ?? 0}§r`];
  if (th.cash) lines.push(`Presents from the families: §a$${th.cash}§r`);
  if (parkActive() && gridReady() && siteThing() && !canReach(th)) lines.push("§cGuests can't walk to its door!§r Leave them a path.");
  else if (party) lines.push(party.hall ? `§d${party.name}'s party is on now!§r` : "");
  else {
    const no = notNow();
    lines.push(no ? `§7No party just now: ${no}.§r` : `The next party comes in about ${nextIn > 90 ? `${Math.round(nextIn / 60)} minutes` : nextIn > 45 ? "a minute" : "half a minute"}.`);
  }
  return { lines: lines.filter(Boolean) };
});

// ------------------------------------------------------------------------------- coming
/** Why no party can come just now ("" = it can). */
function notNow() {
  const site = siteThing();
  if (party) return "there is a party already";
  if (!parkActive() || !gridReady() || !site?.built || landBusy()) return "the park is not running";
  if (!state().open) return "the park is closed";
  if (stars() < PARTY.STARS || things().filter((th) => th.built && defOf(th)?.brain !== "checkin" && defOf(th)?.zone !== "winter").length < PARTY.THINGS) return "there is not enough to do yet";
  if (alarm()) return "there are robbers about";
  return hooks.mayCome?.() ?? "";
}

function startParty() {
  const no = notNow();
  if (no) return no;
  const inside = findHall();
  const c = inside?.c ?? findSpot();
  if (!c) return "there is no room for the table";
  let table;
  try {
    table = OW().spawnEntity(PARTY_IDS.table, c);
    table.setProperty("bounce:candles", 1);
    if (inside) table.triggerEvent("bounce:big");
  } catch (e) {
    return `no table: ${e}`;
  }
  party = { name: pick(NAMES), age: randInt(...PARTY.AGES), phase: "come", table, c, members: [], todo: [], had: new Set(), t: 0, song: [], hall: inside?.hall, ring: inside ? ROOM.RING : PARTY.RING };
  const kids = randInt(...(inside ? ROOM : PARTY).KIDS);
  const grown = randInt(...(inside ? ROOM : PARTY).GROWN_UPS);
  // (the birthday child first, a grown-up next, then everybody else)
  const rest = [...Array(kids).fill(true), ...Array(grown - 1).fill(false)].sort(() => Math.random() - 0.5);
  party.todo = [true, false, ...rest];
  party.size = party.todo.length;
  count++;
  log.push([now(), "come"]);
  confetti(c);
  const friends = `${kids} friends and ${grown} grown-ups`;
  for (const p of world.getAllPlayers()) {
    title(p, inside ? "§d§lBIG birthday party!" : "§d§lBirthday party!", `§f${party.name} is ${party.age} today`, 70);
    sound(p, "random.levelup", undefined, { volume: 0.7, pitch: 1.4 });
  }
  if (inside) tellAll(`§d§lA big birthday party!§r ${party.name} is ${party.age} today and is coming to your §lParty Room§r with ${friends}. Come and help with the pi\u00f1ata!`);
  else tellAll(`§d§lA birthday party!§r ${party.name} is ${party.age} today and is coming with ${friends}. Look for the cake and the balloons near the Check-In Station!`);
  return "";
}

/** The next one of the party walks up, behind the others. */
function nextMember() {
  const kid = party.todo.shift();
  const first = party.members.length === 0;
  const used = party.members.map((g) => g.look);
  const looks = (kid ? KIDS : GROWN_UPS).filter((l) => !used.includes(l));
  const who = { look: pick(looks.length ? looks : kid ? KIDS : GROWN_UPS), kid, party: true, with: party.members.find((g) => hasGuest(g)) };
  const g = addGuest(who);
  if (!g) return;
  const i = party.members.length;
  // (in the Party Room the birthday child stands across from the door, by the pinata)
  g.ring = (i / party.size) * Math.PI * 2 + (party.hall ? party.hall.angle + Math.PI : 0);
  g.mood = PARTY.MOOD;
  try {
    g.e.setProperty("bounce:hat", first ? HATS.crown : HATS.paper);
  } catch {}
  party.members.push(g);
  if (first) party.star = g;
  if (first) say(g, `§6${fill(pick(PARTY_SAYS.me))}`);
  else if (Math.random() < 0.5) say(g, pick(PARTY_SAYS.come));
}

/** One of the party has paid at the Check-In Station: off to the table. */
hooks.partyIn = (g) => {
  if (!party || party.phase === "after" || !party.members.includes(g)) return false;
  g.state = "act";
  g.act = toTable;
  g.next = -1;
  g.stuck = 0;
  g.there = false;
  return true;
};

const ringAt = (a) => ({ x: party.c.x + Math.cos(a) * party.ring, y: party.c.y, z: party.c.z + Math.sin(a) * party.ring });

/** Walk to the table, then round it to one's own place, and look at the cake. */
function toTable(g) {
  if (!party) return void (g.state = "pick");
  if (g.there) return;
  const { c, hall } = party;
  if (hall && !g.inside) {
    // to its door, and in
    if (!g.atDoor) {
      const F = fieldTo(Math.floor(hall.way.x), Math.floor(hall.way.z));
      const r = F ? walk(g, F) : "stuck";
      if (r === "there") g.atDoor = true;
      else if (r === "stuck" && ++g.stuck > 100) g.state = "pick";
      return;
    }
    setPose(g, "walk");
    if (!glide(g, ringAt(hall.angle))) return;
    g.inside = true;
    g.at = hall.angle;
    g.off = party.ring;
  }
  if (g.at === undefined) {
    const far = Math.hypot(g.pos.x - c.x, g.pos.z - c.z);
    if (far > 2.6) {
      const F = fieldTo(Math.floor(c.x), Math.floor(c.z));
      const r = F ? walk(g, F) : "stuck";
      if (r === "stuck" && ++g.stuck > 100) g.state = "pick";
      return;
    }
    g.at = Math.atan2(g.pos.z - c.z, g.pos.x - c.x);
    g.off = far;
  }
  let d = g.ring - g.at;
  d = Math.atan2(Math.sin(d), Math.cos(d));
  const step = PARK.WALK / 20 / party.ring;
  g.off += Math.max(-0.1, Math.min(0.1, party.ring - g.off));
  g.at += Math.max(-step, Math.min(step, d));
  const p = { x: c.x + Math.cos(g.at) * g.off, y: c.y, z: c.z + Math.sin(g.at) * g.off };
  if (Math.abs(d) <= step && Math.abs(g.off - party.ring) < 0.02) {
    g.at = undefined;
    g.there = true;
    place(g, ringAt(g.ring), yawTo(ringAt(g.ring), c));
    setPose(g, "happy");
    return;
  }
  setPose(g, "walk");
  place(g, p, yawTo(g.pos, p));
}

// ------------------------------------------------------------------------------- the party
function startSong() {
  party.phase = "sing";
  log.push([now(), "sing"]);
  let t = now() + 10;
  for (const [words, notes] of SONG) {
    party.song.push([t, words]);
    for (const [n, beats] of notes) {
      party.song.push([t, n]);
      t += Math.round(beats * PARTY.BEAT);
    }
  }
  party.t = t + 10;
}

function sing() {
  while (party.song.length && party.song[0][0] <= now()) {
    const [, x] = party.song.shift();
    if (typeof x === "string") {
      const words = `§e\u266a ${fill(x)} \u266a`;
      // (every other one has the words over their head: easier to read)
      here().forEach((g, i) => g !== party.star && i % 2 && say(g, words, 2.6));
      continue;
    }
    const pitch = 2 ** ((SONG_LOW + x) / 12);
    sound(OW(), "note.harp", party.c, { pitch, volume: 1.6 });
    sound(OW(), "note.bell", party.c, { pitch, volume: 0.7 });
  }
}

function blow() {
  party.phase = "blow";
  party.t = now() + 50;
  log.push([now(), "blow"]);
  const g = here().find((x) => x !== party.star);
  if (g) say(g, pick(PARTY_SAYS.blow), 2);
  if (here().includes(party.star)) setPose(party.star, "point");
}

function cut() {
  party.phase = "eat";
  party.t = now() + PARTY.EAT * 20;
  log.push([now(), "eat"]);
  try {
    party.table.setProperty("bounce:candles", 0);
  } catch {}
  sound(OW(), "random.fizz", party.c, { volume: 0.4, pitch: 1.6 });
  sound(OW(), "firework.blast", party.c, { volume: 0.8 });
  for (let i = 0; i < 6; i++) confetti(ringAt((i * Math.PI) / 3), 1.6);
  for (const g of here()) {
    setPose(g, "happy");
    say(g, `§d${pick(PARTY_SAYS.cheer)}`, 2);
  }
}

// ---- the pinata (in the Party Room, after the cake)
function hangPinata() {
  const { pin } = party.hall;
  try {
    party.pinata = OW().spawnEntity(PARTY_IDS.pinata, pin);
    party.pinata.teleport(pin, { rotation: { x: 0, y: yawTo(pin, party.c) + 90 } });
  } catch {
    return thanks();
  }
  party.phase = "pinata";
  party.hits = 0;
  party.helped = new Set();
  party.t = now() + 40 * 20; // (it bursts by itself if nobody can hit it)
  party.nextHit = now() + 50;
  log.push([now(), "pinata"]);
  sound(OW(), "random.levelup", pin, { volume: 0.7, pitch: 1.5 });
  tellAll("§dTime for the pi\u00f1ata!§r Go to the Party Room and help to hit it!");
  for (const g of here()) {
    if (!g.inside) continue;
    if (g === party.star) g.act = toPinata;
    else {
      setPose(g, "happy");
      face(g, yawTo(g.pos, pin));
    }
  }
}
function toPinata(g) {
  if (!party?.hall || party.phase !== "pinata" || g.byIt) return;
  setPose(g, "walk");
  if (!glide(g, party.hall.hit)) return;
  g.byIt = true;
  face(g, yawTo(g.pos, party.hall.pin));
  setPose(g, "point");
}
const swing = (on) => {
  try {
    party.pinata.setProperty("bounce:swing", on);
  } catch {}
};
/** player: who hit it (left out: the birthday child) */
function hitPinata(player) {
  if (party?.phase !== "pinata") return false;
  if (player) {
    if (now() - (party.lastHit ?? 0) < 5) return false;
    party.lastHit = now();
    party.helped.add(player.id);
  }
  const { pin } = party.hall;
  party.hits++;
  swing(1);
  party.calm = now() + 9;
  sound(OW(), "dig.wool", pin, { volume: 1, pitch: 0.8 + party.hits * 0.06 });
  sound(OW(), "note.bassattack", pin, { volume: 0.6, pitch: 0.8 + party.hits * 0.1 });
  confetti(pin, 1);
  if (Math.random() < 0.4) {
    const g = pick(here().filter((x) => x !== party.star));
    if (g) say(g, pick(PARTY_SAYS.pinata), 1.6);
  }
  if (party.hits >= ROOM.HITS) burst();
  return true;
}
function burst() {
  const { pin } = party.hall;
  party.phase = "sweets";
  party.t = now() + 70;
  log.push([now(), "sweets"]);
  try {
    party.pinata.remove();
  } catch {}
  sound(OW(), "firework.blast", pin, { volume: 1 });
  sound(OW(), "random.levelup", pin, { volume: 0.8, pitch: 1.3 });
  for (let i = 0; i < 5; i++) confetti({ x: pin.x + rand(-1, 1), y: pin.y + rand(-0.5, 0.8), z: pin.z + rand(-1, 1) }, 1);
  for (let i = 0; i < ROOM.SWEETS; i++) {
    try {
      const e = OW().spawnItem(new ItemStack(PARTY_IDS.candy, 1), { x: pin.x, y: pin.y + 0.6, z: pin.z });
      e.applyImpulse({ x: rand(-0.12, 0.12), y: rand(0.05, 0.2), z: rand(-0.12, 0.12) });
    } catch {}
  }
  for (const g of here()) {
    setPose(g, "happy");
    if (Math.random() < 0.6) say(g, `§d${pick(PARTY_SAYS.sweets)}`, 2);
  }
}
world.afterEvents.entityHitEntity.subscribe((ev) => {
  if (ev.damagingEntity?.typeId !== "minecraft:player") return;
  try {
    if (ev.hitEntity?.typeId === PARTY_IDS.pinata) hitPinata(ev.damagingEntity);
  } catch {}
});

/** The present, and off they go to play. */
function thanks() {
  party.phase = "after";
  party.t = now() + PARTY.STAY * 20;
  log.push([now(), "after"]);
  const all = here();
  if (all.length) {
    const gift = Math.round((PARTY.GIFT + PARTY.GIFT_STAR * stars()) * (party.hall ? ROOM.TIMES : 1) * (1 + upAmount("party")));
    party.gift = gift;
    addMoney(gift);
    const site = (party.hall && things().find((th) => th.id === party.hall.id)) || siteThing();
    if (site) site.cash = (site.cash ?? 0) + gift;
    if (party.hall && site) site.n = (site.n ?? 0) + 1;
    saveState();
    sound(OW(), "random.orb", party.c, { volume: 0.8, pitch: 1.2 });
    tellAll(`§d${party.name}'s family loved the party!§r They gave your park a present: §a+$${gift}§r. §7(Tap the cake to have a slice yourself.)`);
  }
  for (const g of all) {
    if (Math.random() < (party.hall ? 0.25 : 0.5)) say(g, pick(PARTY_SAYS.go));
    if (g.inside) {
      g.act = outOf(party.hall, party.c, party.ring);
      continue;
    }
    g.state = "pick";
    g.next = -1;
    const k = cellIndex(Math.floor(g.pos.x), Math.floor(g.pos.z));
    if (onMap(k)) g.cell = k;
  }
}

function endParty() {
  try {
    confetti(party.c, 1);
    party.table.remove();
  } catch {}
  try {
    party.pinata?.remove();
  } catch {}
  for (const g of here()) {
    if (g.state !== "act") continue;
    if (!g.inside) g.state = "pick";
    else if (party.phase !== "after") g.act = outOf(party.hall, party.c, party.ring);
  }
  log.push([now(), "end"]);
  party = undefined;
  nextIn = Math.round(randInt(...(roomThing() ? ROOM : PARTY).EVERY) * (1 - upAmount("party")));
}

system.runInterval(() => {
  if (!party) return;
  let table = false;
  try {
    table = party.table.isValid;
  } catch {}
  // (the Party Room is being packed up: that is the end of it)
  if (party.hall && !things().some((th) => th.id === party.hall.id && th.built)) return endParty();
  // (everybody went away from the park, the table is gone, or the birthday child had to go home)
  if (!parkActive() || !table || (party.phase !== "after" && party.star && !here().includes(party.star))) return endParty();
  switch (party.phase) {
    case "come": {
      if (party.todo.length) {
        if (now() >= party.t) {
          nextMember();
          party.t = now() + 14;
          if (!party.star) party.tries = (party.tries ?? 0) + 1;
          if ((party.tries ?? 0) > 3) endParty();
          else if (!party.todo.length) party.t = now() + (party.hall ? ROOM : PARTY).WAIT * 20;
        }
        return;
      }
      const all = here();
      const ready = all.filter((g) => g.there);
      for (const g of ready) if (now() % 80 === 0 && Math.random() < 0.3) say(g, pick(PARTY_SAYS.come));
      if (ready.length === all.length || (now() >= party.t && party.star.there)) startSong();
      else if (now() >= party.t + 600) endParty();
      return;
    }
    case "sing":
      sing();
      if (now() >= party.t) blow();
      return;
    case "blow":
      if (now() >= party.t) cut();
      return;
    case "eat":
      if (party.t - now() === (PARTY.EAT - 2) * 20) for (const g of here()) g.there && setPose(g, "eat");
      if (now() % 30 === 0) {
        const g = pick(here());
        if (g) say(g, pick(PARTY_SAYS.cake), 1.8);
      }
      if (now() >= party.t) party.hall ? hangPinata() : thanks();
      return;
    case "pinata":
      if (now() === party.calm) swing(0);
      if (now() >= party.t) return burst();
      if (party.star.byIt && now() >= party.nextHit) {
        party.nextHit = now() + ROOM.HIT;
        hitPinata();
      }
      return;
    case "sweets":
      if (now() >= party.t) thanks();
      return;
    case "after":
      if (now() >= party.t) endParty();
  }
}, 1);

// when the next one comes; tables left over from before the game was closed go away
let second = 0;
system.runInterval(() => {
  if (++second % 5 === 1) {
    try {
      for (const e of OW().getEntities({ type: PARTY_IDS.table })) if (e.id !== party?.table?.id) e.remove();
      for (const e of OW().getEntities({ type: PARTY_IDS.pinata })) if (e.id !== party?.pinata?.id) e.remove();
    } catch {}
  }
  if (party || !parkActive()) return;
  if (nextIn > 0) return void nextIn--;
  if (notNow()) return void (nextIn = 5);
  const why = startParty();
  if (!why) return;
  nextIn = 30;
  if (why.includes("room") && !toldNoRoom) {
    toldNoRoom = true;
    tellAll("§dA birthday party would like to come!§r They need a free, level place of 5 by 5 blocks near the Check-In Station for their cake table.");
  }
}, 20);

// ------------------------------------------------------------------------------- taps
/** A player taps one of the party. -> true if it was dealt with */
hooks.partyTapped = (g, player) => {
  if (!g.party) return false;
  if (party?.star === g) {
    tell(player, `§d${party.name}:§r It's my birthday! I'm ${party.age}! ${pick(["Thank you for having me!", "I love your trampoline park!", "This is the best day ever!"])}`);
    confetti(g.pos, 1.6);
    sound(player, "random.orb", undefined, { volume: 0.5, pitch: 1.6 });
    return true;
  }
  if (!party || g.state !== "act") return false;
  tell(player, `§bParty guest:§r We're at ${party.name}'s birthday party! ${party.name} is ${party.age} today.`);
  return true;
};

function slice(player) {
  if (!party) return "over";
  if (["come", "sing", "blow"].includes(party.phase)) {
    tell(player, `§dWait for the candles! §r${party.name} has to blow them out first.`);
    return "wait";
  }
  if (party.had.has(player.id)) {
    tell(player, "§dYou had a slice already. Leave some for the others!");
    return "had";
  }
  party.had.add(player.id);
  giveItem(player, new ItemStack(PARTY_IDS.cake, 1));
  tell(player, `§dA slice of ${party.name}'s birthday cake for you!`);
  sound(player, "random.pop", undefined, { volume: 0.7 });
  return "cake";
}
world.afterEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target?.typeId === PARTY_IDS.table) slice(ev.player);
  else if (ev.target?.typeId === PARTY_IDS.pinata) hitPinata(ev.player);
});

// ------------------------------------------------------------------------------- cheats and tests
addCommand("party", (player) => {
  const why = startParty();
  if (why && player) tell(player, `§cNo party just now: ${why}.`);
});
addDebug("party", () => ({
  on: !!party, count, nextIn, phase: party?.phase, name: party?.name, age: party?.age, size: party?.size, gift: party?.gift, c: party?.c, hall: party?.hall, hits: party?.hits, helped: party?.helped?.size,
  who: party?.members.map((g) => [hasGuest(g) ? g.state : "gone", g.kid ? 1 : 0, g.there ? 1 : 0, g.pose]), log: log.slice(-8),
}));
addDebugCommand("party", () => reply(startParty() || "ok"));
addDebugCommand("partyin", (player, words) => reply((nextIn = Number(words[0]) || 0)));
addDebugCommand("partycake", (player) => reply(slice(player)));
