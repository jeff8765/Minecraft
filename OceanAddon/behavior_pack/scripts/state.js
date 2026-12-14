// Everything the Fishing Shack remembers.
//   The world (shared by everyone who plays in it): Sand Dollars, upgrades, where the shack is, the crew's catches.
//   Each player: how many fish they caught, which kinds, their biggest of each.
//   (Which kinds have a price on the Fish Crate's price list is shared too: see knownKinds.)
// The "Fish Caught" scoreboard on the side of the screen shows each player's catches (and the crew's).
import { world, DisplaySlotId, ObjectiveSortOrder } from "@minecraft/server";
import { load, save, loadP, saveP } from "./util.js";
import { UPGRADE, MARKET } from "./upgrades_table.js";
import { addDebug } from "./commands.js";

const KEY = "ocean:state";
const ME = "ocean:me";
export const MONEY = "Sand Dollars";
export const $ = (n) => `§e${n} ${n === 1 ? "Sand Dollar" : MONEY}§r`;

function fresh() {
  return { money: 0, upgrades: {}, shack: null, total: 0, crew: 0, board: true, earned: 0 };
}

let cache;
export function state() {
  cache ??= { ...fresh(), ...load(KEY, {}) };
  return cache;
}
export function saveState() {
  save(KEY, state());
}

// ---- money (shared by everyone at the shack)
export const money = () => state().money;
export function addMoney(n) {
  const s = state();
  s.money = Math.max(0, Math.round(s.money + n));
  if (n > 0) s.earned = (s.earned ?? 0) + Math.round(n);
  saveState();
  return s.money;
}
/** Take money if there is enough. Returns true if it was paid. */
export function spend(n) {
  const s = state();
  if (s.money < n) return false;
  s.money -= n;
  saveState();
  return true;
}

// ---- upgrades
export const upgradeLevel = (key) => state().upgrades[key] ?? 0;
export function setUpgrade(key, level) {
  state().upgrades[key] = Math.max(0, Math.min(level, UPGRADE[key]?.prices.length ?? level));
  saveState();
}
/** How much more fish sell for (the Market Stall). */
export const marketBonus = () => MARKET[Math.min(upgradeLevel("market"), MARKET.length - 1)];

// ---- each player's own record
export function me(player) {
  return { caught: 0, kinds: {}, best: {}, welcomed: false, milestone: 0, ...loadP(player, ME, {}) };
}
export function saveMe(player, rec) {
  saveP(player, ME, rec);
}

// ---- the kinds the shack knows (shared by everyone): the Fish Crate's price list shows every kind that anyone
// has caught or sold, so one player's catch teaches the whole family its price. (The Catch Book stays your own.)
const KNOWN = "ocean:known";
let known;
/** { catch key: 1 } for every kind anyone at the shack has caught or sold. */
export function knownKinds() {
  known ??= load(KNOWN, {});
  return known;
}
/** Remember kinds for everyone's price list. Returns how many were new. */
export function learnKinds(keys) {
  const k = knownKinds();
  let n = 0;
  for (const key of keys) {
    if (k[key]) continue;
    k[key] = 1;
    n++;
  }
  if (n) save(KNOWN, k);
  return n;
}

// ---- the scoreboard
const OBJ = "ocean_caught";
function objective() {
  const sb = world.scoreboard;
  return sb.getObjective(OBJ) ?? sb.addObjective(OBJ, "§bFish Caught");
}
export function showBoard(on = state().board) {
  try {
    const sb = world.scoreboard;
    if (on) sb.setObjectiveAtDisplaySlot(DisplaySlotId.Sidebar, { objective: objective(), sortOrder: ObjectiveSortOrder.Descending });
    else sb.clearObjectiveAtDisplaySlot(DisplaySlotId.Sidebar);
    state().board = on;
    saveState();
  } catch (e) {
    console.warn(`[ocean] scoreboard: ${e}`);
  }
}
export function setScore(player, n) {
  try {
    objective().setScore(player, n);
  } catch {}
}
export function setCrewScore(n) {
  try {
    if (n > 0) objective().setScore("§7Workers", n);
  } catch {}
}

addDebug("state", () => state());
addDebug("me", (player) => (player ? me(player) : null));
addDebug("known", () => Object.keys(knownKinds()).sort());
