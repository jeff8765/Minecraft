// The Cafeteria's add-ons (tools/park/things/cafeteria.py ADDONS): stalls built onto its sides. A cafeteria remembers
// them in the order they were bought, each with its side: th.adds = [["hot_dogs", "r"], ["popcorn", "l"], ...].
// compose() puts the table entry of such a cafeteria together from its level and the add-ons' pieces (the same sums as
// compose() in cafeteria.py); state.js defOf() hands it out, so the rest of the scripts see one ordinary thing.
// The pieces come from cafeteria_table.js, through brains/cafeteria.js (a copy without that module has no add-ons).
import { SPECS } from "./things_table.js";

export const ADDONS = [];
let topHigh = 0;
let signSpec = 0;
const made = new Map();

export function registerAddons(wings, specs, top, sign) {
  const n = SPECS.length;
  SPECS.push(...specs);
  topHigh = top;
  signSpec = n + sign;
  for (const a of wings) {
    for (const p of Object.values(a.levels)) for (const b of p.blocks) b[0] += n;
    ADDONS.push(a);
  }
}
export const addonByKey = (key) => ADDONS.find((a) => a.key === key);

/** The table entry of a cafeteria level (`base`) with these add-ons. */
export function compose(base, adds) {
  const list = (adds ?? []).map(([key, side]) => [addonByKey(key), side]).filter(([a]) => a?.levels[base.key]);
  if (!list.length) return base;
  const id = `${base.key}+${list.map(([a, side]) => a.key + side).join("+")}`;
  let t = made.get(id);
  if (!t) made.set(id, (t = put(base, list, id)));
  return t;
}

function put(base, list, id) {
  const [w, d] = base.size;
  const wide = (side) => list.reduce((n, [a, s]) => n + (s === side ? a.width : 0), 0);
  const left = wide("l");
  const right = wide("r");
  // (what stands in the cafeteria's front corners would be in the way along the front row)
  const corner = ([, x0, y0, z0, x1, , z1]) => y0 >= 1 && z0 === 0 && z1 === 0 && x0 === x1 && ((x0 === 0 && left > 0) || (x0 === w - 1 && right > 0));
  const blocks = base.blocks.filter((b) => !corner(b)).map(([s, x0, y0, z0, x1, y1, z1]) => [s, x0 + left, y0, z0, x1 + left, y1, z1]);
  const every = base.counters.map((_, i) => i);
  const seats = base.seats.map((s) => ({ ...s, at: [s.at[0] + left, s.at[1], s.at[2]], aisle: s.aisle + left, counters: every }));
  const counters = base.counters.map(([x, z]) => [x + left, z]);
  const mobs = base.mobs.map((m) => ({ ...m, at: [m.at[0] + left, m.at[1], m.at[2]] }));
  const treats = { ...base.treats };
  const out = { l: 0, r: 0 };
  let ticket = base.ticket;
  let fun = base.fun;
  for (const [a, side] of list) {
    const p = a.levels[base.key];
    const far = out[side];
    out[side] += a.width;
    const square = (x) => (side === "r" ? left + w + far + x : left - 1 - far - x);
    const point = (x) => (side === "r" ? left + w + far + x : left - far - x);
    const mine = p.counters.map((_, i) => counters.length + i);
    for (const [s, x0, y0, z0, x1, y1, z1] of p.blocks) blocks.push([s, Math.min(square(x0), square(x1)), y0, z0, Math.max(square(x0), square(x1)), y1, z1]);
    for (const s of p.seats) seats.push({ ...s, at: [point(s.at[0]), s.at[1], s.at[2]], aisle: point(s.aisle), counters: mine });
    for (const [x, z] of p.counters) counters.push([square(x), z]);
    for (const m of p.mobs) mobs.push({ ...m, at: [point(m.at[0]), m.at[1], m.at[2]] });
    Object.assign(treats, a.treats);
    ticket += a.ticket;
    fun += a.fun;
  }
  const cz = base.counters[0][1];
  if (left) blocks.push([signSpec, 0, 2, cz, 0, 2, cz]); // (on the outermost add-on's counter: the front row must stay free)
  return {
    ...base, id, size: [left + w + right, d], high: base.high + topHigh, enter: [base.enter[0] + left, base.enter[1]], blocks, seats, counters, mobs, treats, ticket, fun,
    pull: base.fun + 2 * list.length, // (how much guests want to go there: not as much as all its points together)
    cap: seats.length,
  };
}

// A gift shop at a ride's exit (th.theme = the ride's key) wears the ride's colours: brains/shops.js brings the function
// that dresses its table entry.
let dresser;
export const registerDresser = (fn) => (dresser = fn);
export const dress = (base, theme) => dresser?.(base, theme) ?? base;
