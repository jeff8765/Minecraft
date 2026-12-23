// Everything the Water Park remembers. The park is shared by everyone who plays in the world:
//   money     the park's dollars
//   things    everything that has been built: [{ id, key, x, y, z, f, built, n, cash }]
//             (x, y, z) = the world square of the thing's own square (0, 0, 0); f = which way it is turned
//             (0: its back is toward +z / south, 1: -x / west, 2: -z / north, 3: +x / east); n = goes guests have
//             had on it; cash = dollars it has earned; adds = a cafeteria's add-ons (addons.js); rev = its plan's number
//   site      the id of the Check-In Station (null until it is built)
//   best      the most stars the park has had;  land: the field made for a new world (land.js)
//   area      where the park is kept loaded while somebody is near it (land.js)
// Each player only remembers whether they have been welcomed.
import { load, save, loadP, saveP } from "./util.js";
import { THING } from "./things_table.js";
import { compose } from "./addons.js";
import { addDebug } from "./commands.js";

const KEY = "park:state";
const ME = "park:me";
export const $ = (n) => `§a$${n}§r`;

function fresh() {
  return { money: 0, things: [], site: null, next: 1, earned: 0, served: 0, moods: [], founded: false, kits: false, open: true, best: 0 };
}

let cache;
export function state() {
  cache ??= { ...fresh(), ...load(KEY, {}) };
  return cache;
}
export function saveState() {
  save(KEY, state());
}

// ---- money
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

// ---- things
export const things = () => state().things;
export const thingById = (id) => state().things.find((t) => t.id === id);
/** A thing's table entry (tools/park/things/*.py; a cafeteria's with its add-ons built in: addons.js). */
export const defOf = (th) => (th.adds?.length && THING[th.key] ? compose(THING[th.key], th.adds) : THING[th.key]);
/** The Check-In Station's record, if there is one. */
export const siteThing = () => {
  const s = state();
  return s.site == null ? undefined : s.things.find((t) => t.id === s.site);
};
export function addThing(key, x, y, z, f) {
  const s = state();
  const th = { id: s.next++, key, x, y, z, f, built: false, n: 0, cash: 0 };
  s.things.push(th);
  saveState();
  return th;
}
export function dropThing(id) {
  const s = state();
  s.things = s.things.filter((t) => t.id !== id);
  if (s.site === id) s.site = null;
  saveState();
}

// ---- each player's own record
export function me(player) {
  return { welcomed: false, ...loadP(player, ME, {}) };
}
export function saveMe(player, rec) {
  saveP(player, ME, rec);
}

addDebug("state", () => state());
