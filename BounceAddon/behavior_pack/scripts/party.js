// Birthday parties (numbers and words: tools/park/party.py).
//
// Every few minutes a birthday child (gold crown) comes to the park with friends and grown-ups (paper hats). They are
// guests like any others (guests.js): they walk in together and each pays at the Check-In Station. Then this script leads
// them (state "act"): they gather round a table with a cake and balloons, sing, the candles go out, confetti, cake; the
// family gives the park a present in dollars, and they all go off to play like ordinary guests.
//
//   party = { name, age, phase, table (mob), c (the middle of the table), members: [guest], star (the birthday child),
//             t (when the phase ends), had (players who got a slice) }
//   phase:  "come" -> "sing" -> "blow" -> "eat" -> "after" (the guests are free again, the table stays a while)
import { system, world } from "@minecraft/server";
import { ItemStack } from "@minecraft/server";
import { OW, pick, rand, randInt, tell, tellAll, title, sound, particle, giveItem } from "./util.js";
import { PARK, KIDS, GROWN_UPS } from "./park_table.js";
import { PARTY, NAMES, SONG, SONG_LOW, PARTY_SAYS, PARTY_IDS, HATS } from "./party_table.js";
import { state, things, defOf, siteThing, addMoney } from "./state.js";
import { enterOf, thingAt } from "./build.js";
import { gridReady, fieldTo, standAt, cellIndex, onMap, FAR } from "./grid.js";
import { setPose, say, place, face, yawTo } from "./people.js";
import { stars } from "./park.js";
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
  const c = findSpot();
  if (!c) return "there is no room for the table";
  let table;
  try {
    table = OW().spawnEntity(PARTY_IDS.table, c);
    table.setProperty("bounce:candles", 1);
  } catch (e) {
    return `no table: ${e}`;
  }
  party = { name: pick(NAMES), age: randInt(...PARTY.AGES), phase: "come", table, c, members: [], todo: [], had: new Set(), t: 0, song: [] };
  const kids = randInt(...PARTY.KIDS);
  const grown = randInt(...PARTY.GROWN_UPS);
  // (the birthday child first, a grown-up next, then everybody else)
  const rest = [...Array(kids).fill(true), ...Array(grown - 1).fill(false)].sort(() => Math.random() - 0.5);
  party.todo = [true, false, ...rest];
  party.size = party.todo.length;
  count++;
  log.push([now(), "come"]);
  confetti(c);
  const friends = `${kids} friends and ${grown} grown-ups`;
  for (const p of world.getAllPlayers()) {
    title(p, "§d§lBirthday party!", `§f${party.name} is ${party.age} today`, 70);
    sound(p, "random.levelup", undefined, { volume: 0.7, pitch: 1.4 });
  }
  tellAll(`§d§lA birthday party!§r ${party.name} is ${party.age} today and is coming with ${friends}. Look for the cake and the balloons near the Check-In Station!`);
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
  g.ring = (i / party.size) * Math.PI * 2;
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

const ringAt = (a) => ({ x: party.c.x + Math.cos(a) * PARTY.RING, y: party.c.y, z: party.c.z + Math.sin(a) * PARTY.RING });

/** Walk to the table, then round it to one's own place, and look at the cake. */
function toTable(g) {
  if (!party) return void (g.state = "pick");
  if (g.there) return;
  const { c } = party;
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
  const step = PARK.WALK / 20 / PARTY.RING;
  g.off += Math.max(-0.1, Math.min(0.1, PARTY.RING - g.off));
  g.at += Math.max(-step, Math.min(step, d));
  const p = { x: c.x + Math.cos(g.at) * g.off, y: c.y, z: c.z + Math.sin(g.at) * g.off };
  if (Math.abs(d) <= step && Math.abs(g.off - PARTY.RING) < 0.02) {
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

/** The present, and off they go to play. */
function thanks() {
  party.phase = "after";
  party.t = now() + PARTY.STAY * 20;
  log.push([now(), "after"]);
  const all = here();
  if (all.length) {
    const gift = PARTY.GIFT + PARTY.GIFT_STAR * stars();
    party.gift = gift;
    addMoney(gift);
    const site = siteThing();
    if (site) site.cash = (site.cash ?? 0) + gift;
    sound(OW(), "random.orb", party.c, { volume: 0.8, pitch: 1.2 });
    tellAll(`§d${party.name}'s family loved the party!§r They gave your park a present: §a+$${gift}§r. §7(Tap the cake to have a slice yourself.)`);
  }
  for (const g of all) {
    g.state = "pick";
    g.next = -1;
    if (Math.random() < 0.5) say(g, pick(PARTY_SAYS.go));
    const k = cellIndex(Math.floor(g.pos.x), Math.floor(g.pos.z));
    if (onMap(k)) g.cell = k;
  }
}

function endParty() {
  try {
    confetti(party.c, 1);
    party.table.remove();
  } catch {}
  for (const g of here()) if (g.state === "act") g.state = "pick";
  log.push([now(), "end"]);
  party = undefined;
  nextIn = randInt(...PARTY.EVERY);
}

system.runInterval(() => {
  if (!party) return;
  let table = false;
  try {
    table = party.table.isValid;
  } catch {}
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
          else if (!party.todo.length) party.t = now() + PARTY.WAIT * 20;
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
  if (party.phase !== "eat" && party.phase !== "after") {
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
});

// ------------------------------------------------------------------------------- cheats and tests
addCommand("party", (player) => {
  const why = startParty();
  if (why && player) tell(player, `§cNo party just now: ${why}.`);
});
addDebug("party", () => ({
  on: !!party, count, nextIn, phase: party?.phase, name: party?.name, age: party?.age, size: party?.size, gift: party?.gift, c: party?.c,
  who: party?.members.map((g) => [hasGuest(g) ? g.state : "gone", g.kid ? 1 : 0, g.there ? 1 : 0, g.pose]), log: log.slice(-8),
}));
addDebugCommand("party", () => reply(startParty() || "ok"));
addDebugCommand("partyin", (player, words) => reply((nextIn = Number(words[0]) || 0)));
addDebugCommand("partycake", (player) => reply(slice(player)));
