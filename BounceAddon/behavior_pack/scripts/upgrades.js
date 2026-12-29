// Park upgrades: bought on the desk's page "Park upgrades" (desk.js), they make the whole park better and need no ground.
// What there is and what it costs: tools/park/core_gen.py UPGRADES. The park remembers its levels: state().ups = { key: level }.
// They work for the trampoline park only (the winter park has a purse of its own).
import { UPGRADES } from "./park_table.js";
import { state } from "./state.js";
import { addDebug } from "./commands.js";

const byKey = Object.fromEntries(UPGRADES.map((u) => [u.key, u]));
export const upgradeByKey = (key) => byKey[key];
/** The level the park has of an upgrade (0 = none). */
export const upLevel = (key) => Math.min(state().ups?.[key] ?? 0, byKey[key]?.steps.length ?? 0);
/** What an upgrade gives at the park's level (or at another one): 0 = nothing yet. */
export const upAmount = (key, level = upLevel(key)) => (level ? byKey[key].steps[level - 1] : 0);
/** The next level of an upgrade: { level, price, stars }, or undefined if the park has the best one. */
export function nextUp(key) {
  const u = byKey[key];
  const n = upLevel(key);
  return u && n < u.steps.length ? { level: n + 1, price: u.price[n], stars: u.stars[n] } : undefined;
}
/** What it does at a level, in words. */
export function upWords(key, level) {
  const n = upAmount(key, level);
  return byKey[key].does.replaceAll("{n}", String(Number.isInteger(byKey[key].steps[0]) ? n : Math.round(n * 100)));
}
/** How many times its price a guest of the trampoline park pays at a thing.  tip: it is a tip */
export function payTimes(def, tip = false) {
  if (!def || def.zone === "winter") return 1;
  return 1 + upAmount(tip ? "mood" : def.brain === "checkin" ? "entry" : def.food ? "food" : "rides");
}
/** Part dollars: $3.30 is $3, and now and then $4, so that in the end it adds up. */
export const wholeDollars = (n) => (Math.abs(n - Math.round(n)) < 1e-6 ? Math.round(n) : Math.floor(n + Math.random()));

addDebug("ups", () => Object.fromEntries(UPGRADES.map((u) => [u.key, [upLevel(u.key), upAmount(u.key)]])));
