// Everything the Trampoline Park remembers. The park is shared by everyone who plays in the world:
//   money     the park's dollars
//   things    everything that has been built: [{ id, key, x, y, z, f, built, n, cash }]
//             (x, y, z) = the world square of the thing's own square (0, 0, 0); f = which way it is turned
//             (0: its back is toward +z / south, 1: -x / west, 2: -z / north, 3: +x / east); n = goes guests have
//             had on it; cash = dollars it has earned; adds = a cafeteria's add-ons (addons.js); rev = its plan's number;
//             theme, of = the ride (key, id) whose exit a gift shop is at; stock = a shop's fresh things (brains/supply.js)
//   site      the id of the Check-In Station (null until it is built)
//   ups       the park upgrades: { key: level } (upgrades.js)
//   best      the most stars the park has had;  land: the field made for a new world (land.js)
//   area      where the park is kept loaded while somebody is near it (land.js)
// Each player only remembers whether they have been welcomed.
import { load, save, loadP, saveP } from "./util.js";
import { THING } from "./things_table.js";
import { compose, dress } from "./addons.js";
import { addDebug } from "./commands.js";

const KEY = "bounce:state";
const ME = "bounce:me";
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
// (every guest asks for its thing every tick: a map, made again when things come or go)
let byId = new Map();
let byList;
let byCount = -1;
export const thingById = (id) => {
  const list = state().things;
  if (list !== byList || list.length !== byCount) {
    byId = new Map(list.map((t) => [t.id, t]));
    byList = list;
    byCount = list.length;
  }
  return byId.get(id);
};
const composed = new WeakMap(); // a thing with add-ons -> { key, adds, n, def }
function withAdds(th, base) {
  const had = composed.get(th);
  if (had && had.key === th.key && had.adds === th.adds && had.n === th.adds.length) return had.def;
  const def = compose(base, th.adds);
  composed.set(th, { key: th.key, adds: th.adds, n: th.adds.length, def });
  return def;
}
/** A thing's table entry (tools/park/things/*.py; a cafeteria's with its add-ons built in: addons.js). */
export const defOf = (th) => {
  const def = THING[th.key];
  return !def ? undefined : th.adds?.length ? withAdds(th, def) : th.theme ? dress(def, th.theme) : def; // (theme: a ride's own gift shop)
};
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
