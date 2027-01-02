// Everything the Hamster Habitat remembers. The habitat is shared by everyone who plays in the world.
//   money, earned
//   home    { x, y, z, front }: the world square of the first room's corner (its floor), and the side its door is on
//   rooms   [{ id, kind, c: [cx, cy, cz], bowls: [[food, ...], ...], grown: [seconds left, ...] }]   (c: the cell; the first room is [0, 0, 0])
//   tubes   [{ id, kind, a: [cx, cy, cz], d }]   from cell a in direction d (0 north, 1 east, 2 south, 3 west, 4 up);  s: 1 / -1 = a spiral that also goes a floor up / down
//   hams    [{ id, name, kind, fav, knows, food, joy, clean, room, ate: [food groups] }]
//   lost    [{ ham, price, at: seconds until the rescue has found it }]      hamsters that robbers got away with
//   door    how good the lock is (0 = none);  guards: [keys];  blocks: [{ key, x, y, z }] the safety blocks players placed
//   raids   { n, caught, stolen, off, met: [kinds] };   land, area, kits: see land.js and gear.js
//   odd     { n, caught, off, found: { kind: how often } }: anomalies, see odd.js
import { world } from "@minecraft/server";
import { load, save } from "./util.js";
import { RULES } from "./table.js";
import { addDebug } from "./commands.js";

const KEYS = { main: "hamster:main", map: "hamster:map", hams: "hamster:hams" }; // (one saved text may be 32000 letters at most)
const MAP = ["rooms", "tubes"];
const HAMS = ["hams", "lost"];
/** 25000000 -> 25,000,000 */
// Numbers from a billion on are said in words: 2,500,000,000,000 = "2.5 trillion"; on a button there is only space for "2.5T"
const BIG = [[1e24, "septillion", "Sp"], [1e21, "sextillion", "Sx"], [1e18, "quintillion", "Qi"], [1e15, "quadrillion", "Q"], [1e12, "trillion", "T"], [1e9, "billion", "B"]];
/** digits: how many behind the point (cut off, never rounded up: nobody has more than it says). */
function inWords(n, digits, word) {
  const row = BIG.find(([size]) => n >= size);
  if (!row) return `${n}`.replace(/\B(?=(\d{3})+$)/g, ",");
  const k = 10 ** digits;
  // (a hair more: 1e23 is a tiny bit less than it looks, and must not be "99.999 sextillion")
  return `${Math.floor((n / (row[0] / k)) * (1 + 1e-15)) / k}${word ? ` ${row[1]}` : row[2]}`;
}
export const commas = (n, digits = 3) => inWords(n, digits, true);
export const short = (n) => inWords(n, 1, false);
export const $ = (n) => `§a$${commas(n)}§r`;

const fresh = () => ({ money: 0, earned: 0, home: null, rooms: [], tubes: [], hams: [], lost: [], door: 0, guards: [], blocks: [], raids: { n: 0, caught: 0, stolen: 0, met: [] }, odd: { n: 0, caught: 0, found: {} }, next: 1, kits: false });
// (floors: 1 = the floors of sand of the first version have been replaced; hatches: 1 = the hatches in the floors are there; see build.js)

// The map of a big habitat is longer than one saved text may be: it goes on in KEYS.map + 1, + 2...
const PIECE = 30000;
function loadLong(key) {
  let text = world.getDynamicProperty(key);
  if (text === undefined) return {};
  for (let i = 1; ; i++) {
    const more = world.getDynamicProperty(key + i);
    if (more === undefined) break;
    text += more;
  }
  try {
    return JSON.parse(text);
  } catch (e) {
    console.warn(`[hamster] could not read ${key}: ${e}`);
    return {};
  }
}
function saveLong(key, value) {
  const text = JSON.stringify(value);
  const n = Math.ceil(text.length / PIECE);
  try {
    for (let i = 0; i < n; i++) world.setDynamicProperty(i ? key + i : key, text.slice(i * PIECE, (i + 1) * PIECE));
    for (let i = n; world.getDynamicProperty(key + i) !== undefined; i++) world.setDynamicProperty(key + i, undefined);
  } catch (e) {
    console.warn(`[hamster] could not save ${key}: ${e}`);
  }
}

let cache;
export function state() {
  cache ??= { ...fresh(), ...load(KEYS.main, {}), ...loadLong(KEYS.map), ...load(KEYS.hams, {}) };
  return cache;
}
const only = (s, keys) => Object.fromEntries(keys.map((k) => [k, s[k]]));
export function saveState() {
  const s = state();
  const rest = { ...s };
  for (const k of [...MAP, ...HAMS]) delete rest[k];
  save(KEYS.main, rest);
  save(KEYS.hams, only(s, HAMS));
}
export function saveMap() {
  saveLong(KEYS.map, only(state(), MAP));
  saveState();
}
/** (land.js asks whether anything has been built) */
export const things = () => state().rooms;
export const parts = () => state().rooms.length + state().tubes.length;

export const money = () => state().money;
export function addMoney(n) {
  const s = state();
  s.money = Math.max(0, Math.round(s.money + n));
  if (n > 0) s.earned += Math.round(n);
  saveState();
  return s.money;
}
/** Take money if there is enough. -> true if it was paid */
export function spend(n) {
  const s = state();
  if (s.money < n) return false;
  s.money -= n;
  saveState();
  return true;
}
export const poor = (name, price) => `Not enough money. ${name} costs ${$(price)}§c; you have ${$(money())}§c.`;
export const START = RULES.START_MONEY;

addDebug("state", () => state());
