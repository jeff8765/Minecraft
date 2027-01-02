// Anomalies: now and then something moves in that looks and behaves like one of the hamsters, and isn't. ONE thing gives it away: a wrong color, a
// glitched name, or a thing no hamster should have (rules.py, ANOMALIES). While it hides here the habitat earns a little less (money.js).
// Players find it with the Magnifying Glass: holding it says where something is odd, tapping a hamster with it says "this one!". (the button on a hamster's
// page does the same.) It is moved by hamsters.js like all the others; it is never saved: when the game is closed, it is gone.
//   odds  id ("odd1") -> h  (a hamster's h, with odd: its row in ANOMALIES, leave: the tick when it slips away)
//   state().odd  { n: how many came, caught, off, found: { key: how often } }
import { system, world, ItemStack } from "@minecraft/server";
import { OW, tell, tellAll, title, ding, sound, particle, rand, pick, heldItem, giveItem, actionBar } from "./util.js";
import { ODD, ANOMALIES, NAMES, FOODS, LOOK, SAY, RULES } from "./table.js";
import { state, saveState, addMoney, commas, parts } from "./state.js";
import { ROOM, roomById, roomHere, hallRoom, homeRoom, corner, awake, isBusy } from "./build.js";
import { odds, going, hamById, say, setPose, flush } from "./hamsters.js";
import { pay } from "./money.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

const KINDS = Object.fromEntries(ANOMALIES.map((a) => [a.key, a]));
/** A hamster or an anomaly, by its number. */
export const anyById = (id) => hamById(id) ?? odds.get(id);
let count = 0;
let next = 0; // when the next one comes (tick)

// ------------------------------------------------------------------------------- their names
const DIGITS = { a: "4", e: "3", i: "1", o: "0", s: "5", t: "7" };
const GLITCH = {
  scramble: (n) => `${n[0]}§k${n.slice(1, -1)}§r§e${n.at(-1)}`,
  numbers: (n) => n.replace(/[aeiost]/g, (c) => DIGITS[c]),
  backward: (n) => [...n].reverse().join(""),
  error: () => "ERROR_404",
  serial: () => `hamster_${String(Math.floor(rand(1, 9999))).padStart(4, "0")}`,
  shout: (n) => n.slice(0, 3).repeat(4),
};

// ------------------------------------------------------------------------------- they come
/** Its mob: when it comes, and again when it was out of sight for a while. -> false: that place is not loaded */
function appear(h) {
  const room = roomById(h.rec.room) ?? homeRoom();
  const o = corner(room.c);
  const pos = { x: o.x + 5.5 + rand(-1, 1), y: o.y + 1, z: o.z + 5.5 + rand(-1, 1) };
  let e;
  try {
    e = OW().spawnEntity("hamster:pet", pos);
    e.setDynamicProperty("id", h.id);
    e.setProperty("hamster:look", LOOK[h.look]);
    e.setProperty("hamster:item", h.odd.item);
    e.nameTag = `§e${h.rec.name}`;
  } catch {
    e?.remove();
    return false;
  }
  Object.assign(h, { e, pos, pose: "", path: [], until: 0, doing: "stand", goal: undefined, play: undefined, then: undefined, again: undefined, exit: undefined, nextExit: undefined, moved: true });
  h.rec.room = room.id;
  setPose(h, "stand");
  flush(h);
  return true;
}
/** One that is not here yet; those nobody has found before come more often. */
function choose() {
  const here = new Set([...odds.values()].map((h) => h.odd.key));
  const { found } = state().odd;
  return pick(ANOMALIES.filter((a) => !here.has(a.key)).flatMap((a) => (found[a.key] ? [a] : [a, a, a])));
}
/** An anomaly moves in, in a room where nobody is looking. -> its id, or undefined */
export function arrive(key) {
  if (!homeRoom() || !awake() || isBusy()) return undefined;
  const s = state();
  const odd = KINDS[key] ?? choose();
  const used = new Set([...s.hams, ...[...odds.values()].map((h) => h.rec)].map((r) => r.name));
  const free = NAMES.filter((n) => !used.has(n));
  const base = pick(free.length ? free : NAMES);
  const kind = odd.like ?? (s.hams.length ? pick(s.hams).kind : "golden"); // (one of a kind that lives here: then it does not stand out)
  const id = `odd${++count}`;
  const rec = { id, name: GLITCH[odd.key]?.(base) ?? base, kind, fav: pick(FOODS).key, knows: false, food: 80, joy: 75, clean: 100, room: 0, ate: [] };
  const h = { rec, id, odd, look: odd.tell === "color" ? odd.key : kind, yaw: rand(-180, 180), off: rand(-0.8, 0.8), leave: system.currentTick + ODD.STAY * 20 };
  const seen = new Set(world.getAllPlayers().map((p) => roomHere(p.location)?.id));
  const rooms = s.rooms.filter((r) => r !== hallRoom() && !seen.has(r.id));
  for (let i = 0; i < 8 && !h.e; i++) {
    rec.room = (i < 7 && rooms.length ? pick(rooms) : homeRoom()).id;
    appear(h);
  }
  if (!h.e) return undefined;
  odds.set(id, h);
  const first = !s.odd.n;
  s.odd.n++;
  saveState();
  tellAll("§5§lSomething is not right...§r §dAn anomaly is hiding among your hamsters!");
  if (first) tellAll("§7It looks like a hamster, but one thing is wrong: a strange color, a glitched name, or a thing no hamster should have. Hold the §eMagnifying Glass§7 to find it, and tap it!");
  for (const p of world.getAllPlayers()) {
    ding(p, "mob.endermen.portal", 0.6, 0.4);
    if (!first) continue;
    title(p, "§5An anomaly!", "§dOne of them is not a hamster", 60);
    giveItem(p, new ItemStack("hamster:glass", 1));
  }
  return id;
}
function vanish(h) {
  odds.delete(h.id);
  try {
    for (let i = 0; i < 10; i++) particle(OW(), "minecraft:endrod", { x: h.pos.x + rand(-0.6, 0.6), y: h.pos.y + rand(0, 1.2), z: h.pos.z + rand(-0.6, 0.6) });
    h.e.remove();
  } catch {}
}
const clear = () => [...odds.values()].forEach(vanish);

// ------------------------------------------------------------------------------- "this one!"
const wait = new Map(); // player id -> tick: one guess at a time
/** A player says that this one is an anomaly. -> why not ("" = right!) */
export function accuse(player, h) {
  if (!h?.e?.isValid) return "Just a moment...";
  const now = system.currentTick;
  if ((wait.get(player.id) ?? 0) > now) return "Not so fast! Look closely first.";
  const name = h.rec.name;
  if (!odds.has(h.id)) {
    wait.set(player.id, now + ODD.WAIT * 20);
    h.rec.joy = Math.max(0, h.rec.joy - ODD.WRONG);
    say(h, pick(SAY.real));
    saveState();
    return `No, ${name} is a real hamster! Now ${name} is a little sad.`;
  }
  const s = state().odd;
  const fresh = !s.found[h.odd.key];
  s.found[h.odd.key] = (s.found[h.odd.key] ?? 0) + 1;
  s.caught++;
  odds.delete(h.id); // (from now on the habitat earns everything again)
  const reward = Math.max(ODD.LEAST, pay().all * ODD.DAYS) * (fresh ? ODD.NEW : 1);
  addMoney(reward);
  // it is found out: it says something strange, shivers, and is gone
  h.caught = true;
  say(h, pick(SAY.odd), 3);
  setPose(h, "scared");
  sound(OW(), "mob.endermen.portal", h.pos, { volume: 0.8, pitch: 1.5 });
  const mob = h.e.id;
  going.add(mob);
  system.runTimeout(() => {
    vanish(h);
    going.delete(mob);
  }, 40);
  tellAll(`§a§lAnomaly caught!§r§a ${player.name} found it: §d${h.odd.name}§a. §2+$${commas(reward)}`);
  tellAll(`§7${h.odd.what}`);
  if (fresh) tellAll(`§5New in your Anomaly Book! §7${Object.keys(s.found).length} of ${ANOMALIES.length}`);
  ding(player, "random.levelup", 1.3);
  return "";
}

// ------------------------------------------------------------------------------- the Magnifying Glass
/** Where the nearest anomaly is, as somebody here sees it. */
export function hint(player) {
  const at = player.location;
  const far = (h) => Math.hypot(h.pos.x - at.x, h.pos.y - at.y, h.pos.z - at.z);
  const h = [...odds.values()].sort((a, b) => far(a) - far(b))[0];
  if (!h) return "§aEverything looks normal. Good!";
  const room = roomHere(h.pos);
  if (room && room === roomHere(at)) return "§d§lIt is in THIS room!§r §fA strange color, name or thing?";
  const turn = (((Math.atan2(-(h.pos.x - at.x), h.pos.z - at.z) * 180) / Math.PI - player.getRotation().y + 540) % 360) - 180;
  const way = Math.abs(turn) < 45 ? "ahead" : Math.abs(turn) > 135 ? "behind you" : turn > 0 ? "to your right" : "to your left";
  const floors = Math.round((h.pos.y - at.y) / RULES.UP);
  return `§dOdd!§r §f${room ? ROOM[room.kind].name : "In a tube"}§7, ${Math.round(Math.hypot(h.pos.x - at.x, h.pos.z - at.z))} blocks ${way}${floors ? `, ${Math.abs(floors)} floor${Math.abs(floors) > 1 ? "s" : ""} ${floors > 0 ? "up" : "down"}` : ""}`;
}
system.runInterval(() => {
  if (!awake()) return;
  for (const p of world.getAllPlayers()) if (p.dimension.id === "minecraft:overworld" && heldItem(p)?.typeId === "hamster:glass" && (wait.get(p.id) ?? 0) <= system.currentTick) actionBar(p, hint(p));
}, 10);

// ------------------------------------------------------------------------------- the clock
const most = () => Math.min(ODD.MOST, 1 + Math.floor(parts() / ODD.EACH));
system.runInterval(() => {
  const now = system.currentTick;
  if (!awake()) {
    clear();
    next = 0;
    return;
  }
  if (isBusy()) return;
  for (const h of [...odds.values()]) {
    if (now >= h.leave) {
      vanish(h);
      tellAll("§7The anomaly has slipped away. Maybe you find the next one!");
    } else if (!h.e.isValid) appear(h); // (its room was not loaded for a while)
  }
  const s = state();
  if (s.odd.off || s.hams.length < ODD.HAMS || parts() < ODD.PARTS) return void (next = 0);
  if (!next) next = now + (s.odd.n ? rand(...ODD.REST) : ODD.FIRST) * 20;
  if (now < next) return;
  next = now + rand(...ODD.REST) * 20;
  if (odds.size < most()) arrive();
}, 20);
export function setOdd(on) {
  state().odd.off = !on;
  if (!on) clear();
  saveState();
}

// ------------------------------------------------------------------------------- commands for grown-ups and tests
addCommand("anomaly", (player, words) => arrive(words[0]));
addDebug("odds", () => [...odds.values()].map((h) => ({ id: h.id, key: h.odd.key, name: h.rec.name, kind: h.rec.kind, pos: [h.pos.x, h.pos.y, h.pos.z].map((n) => Math.round(n * 100) / 100), room: h.rec.room, doing: h.doing, goal: h.goal ?? "", valid: h.e.isValid, tag: h.e.isValid ? h.e.nameTag : "", look: h.e.isValid ? h.e.getProperty("hamster:look") : -1, item: h.e.isValid ? h.e.getProperty("hamster:item") : -1 })));
// odd on | off | soon | when | leave | clear | <key>: one of this kind comes now
addDebugCommand("odd", (player, w) => {
  if (w[0] === "on" || w[0] === "off") return setOdd(w[0] === "on"), reply(w[0]);
  if (w[0] === "soon") return (next = system.currentTick + 20), reply("soon");
  if (w[0] === "when") return reply(next ? Math.round((next - system.currentTick) / 20) : null);
  if (w[0] === "leave") return odds.forEach((h) => (h.leave = 0)), reply(odds.size);
  if (w[0] === "clear") return clear(), reply(1);
  reply(arrive(w[0]) ?? null);
});
addDebugCommand("accuse", (player, w) => {
  wait.delete(player.id);
  reply(accuse(player, anyById(w[0]) ?? anyById(Number(w[0]))));
});
addDebugCommand("hint", (player) => reply(hint(player)));
