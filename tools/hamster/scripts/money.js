// Pay-day every five seconds: every room and every tube brings in dollars, and every HAPPY hamster makes all of it worth more.
// Also the numbers on the action bar, food that grows in the rooms, and lost hamsters that are found again.
import { system, world } from "@minecraft/server";
import { recentToast, ding, tellAll } from "./util.js";
import { RULES, ODD } from "./table.js";
import { state, commas, addMoney, saveMap } from "./state.js";
import { ROOM, roomPay, tubePay, awake, homeRoom, showGrow, spotOf } from "./build.js";
import { KIND, isHappy, isHungry, needs, runners, odds } from "./hamsters.js";
import { addDebug, addCommand, addDebugCommand, reply } from "./commands.js";
import { robberWords } from "./robbers.js";
import { phoneWords } from "./phones.js";
import { OW, particle } from "./util.js";

/** What one pay-day brings: { rooms, tubes, times, wheel, odd: how many anomalies take a part of it, all } */
export function pay() {
  const s = state();
  const rooms = s.rooms.reduce((n, r) => n + roomPay(r), 0);
  const tubes = s.tubes.reduce((n, t) => n + tubePay(t), 0);
  const times = 1 + s.hams.filter(isHappy).reduce((n, h) => n + KIND[h.kind].bonus, 0);
  const wheel = runners() * (ROOM.wheel.extra ?? 0);
  const odd = odds.size;
  return { rooms, tubes, times, wheel, odd, all: Math.max(1, Math.round((rooms + tubes) * times * (1 - ODD.COST * odd))) + wheel };
}

let flash = 0; // the action bar shows "+$7" until this tick
let last = 0;
let on = true; // (tests can stop the clock)
function payDay() {
  if (!on || !homeRoom() || !world.getAllPlayers().length) return;
  last = pay().all;
  addMoney(last);
  flash = system.currentTick + 25;
  needs();
  // food grows
  let grew = false;
  const near = awake();
  for (const r of state().rooms) {
    r.grown.forEach((left, i) => {
      if (left <= 0) return;
      r.grown[i] = left - RULES.PAY_EVERY;
      grew = true;
      if (r.grown[i] > 0 || !near) return;
      showGrow(r, i);
      const p = spotOf(r, ROOM[r.kind].grow[i].at);
      particle(OW(), "minecraft:crop_growth_emitter", { x: p.x + 0.5, y: p.y + 0.5, z: p.z + 0.5 });
    });
  }
  if (grew) saveMap();
  for (const l of state().lost) {
    if (l.at <= 0) continue;
    l.at -= RULES.PAY_EVERY;
    if (l.at <= 0) tellAll(`§b\u2709 The Hamster Rescue has found ${l.ham.name}!§r Open your Handbook to bring ${l.ham.name} home for §a$${commas(l.price)}§r.`);
  }
}
system.runInterval(payDay, RULES.PAY_EVERY * 20);

system.runInterval(() => {
  const s = state();
  if (!s.home || !awake()) return;
  const alarm = robberWords();
  const happy = s.hams.filter(isHappy).length;
  const hungry = s.hams.filter(isHungry).length;
  const plus = system.currentTick < flash ? `§2§l+$${commas(last)}§r` : `§7+$${commas(pay().all)} every ${RULES.PAY_EVERY} s§r`;
  const phone = phoneWords();
  const text = (phone ? `${phone}\n` : "") + (alarm || `§a$${commas(s.money)}§r  ${plus}  §d\u2665 ${happy}/${s.hams.length} happy§r${hungry ? `  §c${hungry} hungry§r` : ""}${odds.size ? `  §5${odds.size} odd§r` : ""}`);
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== "minecraft:overworld" || (!alarm && !phone && recentToast(p, 30))) continue;
    if ((p.location.x - s.home.x) ** 2 + (p.location.z - s.home.z) ** 2 > RULES.FAR ** 2) continue;
    try {
      p.onScreenDisplay.setActionBar(text);
    } catch {}
  }
}, 10);

addDebug("pay", pay);
addDebugCommand("payday", () => {
  const was = on;
  on = true;
  payDay();
  on = was;
  reply(last);
});
addDebugCommand("clock", (player, w) => reply((on = w[0] !== "off")));
addCommand("money", (player, words) => {
  addMoney(Number(words[0]) || 0);
  if (player) ding(player, "random.orb", 1);
});
