// Phones for hamsters. Two hamsters who have one text each other now and then; everybody near the habitat reads it on the screen, over the
// numbers on the action bar (money.js puts it there). What they write depends on what is going on: rules.py, TEXTS.
import { system, world } from "@minecraft/server";
import { OW, pick, rand, sound } from "./util.js";
import { PHONE, TEXTS, ROBBERS } from "./table.js";
import { state, saveState } from "./state.js";
import { ROOM, roomById, awake } from "./build.js";
import { FOOD, hamById, isHungry, isDirty, isHappy, setPose, odds } from "./hamsters.js";
import { aToy } from "./play.js";
import { robberHere } from "./robbers.js";
import { addDebugCommand, reply } from "./commands.js";

export const log = []; // the last texts, the newest first: { from, to, text }
let queue = []; // texts that are still to come: { from, to, text }
let next = 0; // when something happens again (tick)
let alarmed = false; // they know about the robber who is in the habitat
let shown; // what is on the screen: { text, until }

export const owners = () => state().hams.filter((h) => h.phone);
/** A phone for this hamster (paying is the menu's business). */
export function givePhone(rec) {
  rec.phone = true;
  rec.joy = Math.min(100, rec.joy + PHONE.JOY);
}
const fillIn = (text, me, you) => {
  const room = roomById(me.room);
  return text.replace("{me}", me.name).replace("{you}", you.name).replace("{room}", ROOM[room?.kind]?.name ?? "tubes").replace("{food}", FOOD[me.fav].name).replace("{toy}", aToy() ?? "wheel").replace("{robber}", ROBBERS.find((r) => r.key === robberHere())?.name ?? "robber");
};
/** Which kind of thing this hamster writes about just now. */
function topic(me) {
  if (robberHere()) return "robber";
  const now = ["any", "any"];
  if (isHungry(me)) now.push("hungry", "hungry", "hungry");
  if (isDirty(me)) now.push("dirty", "dirty", "dirty");
  if (isHappy(me)) now.push("happy");
  if (aToy()) now.push("toy", "toy");
  if (odds.size) now.push("odd", "odd", "odd");
  const time = world.getTimeOfDay();
  if (time > 13500 && time < 22500) now.push("night");
  return pick(now);
}
/** Two hamsters start to text. kind: about what (tests) -> false if there are not two phones */
export function chat(kind) {
  const list = owners().filter((r) => hamById(r.id));
  if (list.length < 2) return false;
  const me = pick(list);
  const you = pick(list.filter((r) => r !== me));
  const [ask, answers] = pick(TEXTS[kind ?? topic(me)]);
  // (in the answer "me" is still the one who asked: "Go take a bath, {me}!"; the room and the food are the one's who answers)
  const answer = pick(answers).replace("{me}", me.name);
  queue = [{ from: me, to: you, text: fillIn(ask, me, you) }, { from: you, to: me, text: fillIn(answer, you, me) }];
  return true;
}
function send() {
  const m = queue.shift();
  const h = hamById(m.from.id);
  log.unshift({ from: m.from.name, to: m.to.name, text: m.text });
  log.length = Math.min(log.length, 20);
  shown = { text: `§b\u2709 §e${m.from.name}§7 to §e${m.to.name}§7:\n§f${m.text}`, until: system.currentTick + PHONE.READ * 20 };
  m.to.joy = Math.min(100, m.to.joy + 1);
  if (state().texts === "chat") for (const p of world.getAllPlayers()) p.sendMessage(shown.text);
  if (!h) return;
  sound(OW(), "note.bell", h.pos, { volume: 0.5, pitch: 1.6 });
  // (it types, if it is not busy with something else)
  if (!h.held && ["stand", "sit", "happy"].includes(h.doing)) {
    setPose(h, "text");
    h.until = Math.max(h.until, system.currentTick + 70);
  }
}
system.runInterval(() => {
  const now = system.currentTick;
  if (!awake() || state().texts === "off") return void (queue = []);
  // (a robber: that can't wait until the next chat)
  const danger = !!robberHere();
  if (danger && !alarmed && chat("robber")) next = now;
  alarmed = danger;
  if (now < next) return;
  if (!queue.length && !chat()) return void (next = now + 100);
  send();
  next = now + (queue.length ? PHONE.READ : rand(...PHONE.REST)) * 20;
}, 10);
/** The text that is on the screen now ("" = none). */
export const phoneWords = () => (shown && shown.until > system.currentTick && state().texts !== "off" ? shown.text : "");
/** on: on the screen; chat: on the screen and in the chat; off */
export function nextMode() {
  const s = state();
  s.texts = { on: "chat", chat: "off", off: "on" }[s.texts ?? "on"];
  saveState();
}

addDebugCommand("chat", (player, w) => {
  const ok = chat(w[0]);
  if (ok) next = 0;
  reply(ok);
});
addDebugCommand("texts", () => reply({ now: phoneWords(), log: log.slice(0, 6), owners: owners().length, mode: state().texts ?? "on" }));
// (every text there is, filled in: is anything left over?)
addDebugCommand("alltexts", () => {
  const [a, b] = state().hams;
  const all = Object.values(TEXTS).flat().flatMap(([q, list]) => [q, ...list]).map((t) => fillIn(t.replace("{me}", a.name), a, b));
  reply({ n: all.length, bad: all.filter((t) => /[{}]|undefined/.test(t)), longest: Math.max(...all.map((t) => t.length)) });
});
