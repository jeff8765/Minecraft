// Luck: what makes rarer fish and sea creatures turn up.
//
//   The rod's own luck      Luck of the Sea on the rod (the Better Rod upgrade); the workers get the same.
//   The place's luck        the Lighthouse at night, the Fish Finder on a boat... anything a building adds:
//                           addLuck((ctx) => how much more luck there is for a catch in that place).
//   The Lucky Charm         a Shack Desk upgrade with CHARM.levels levels (tools/ocean/upgrades.py "luck"; numbers:
//                           tools/ocean/catches.py CHARM). It helps EVERY catch (rod, net, crab trap, workers): with
//                           every level, each tier above Common is (1 + CHARM.step x level) times likelier for
//                           every tier it is above Common - the rarer the tier, the bigger the help. And the rare
//                           creatures swimming in the sea stay more often (scripts/dive.js luckyStay).
//
// rollCatch (catch.js) multiplies by charmBoost(rarity) itself; the tools add placeLuck(ctx) to their own luck.
import { upgradeLevel } from "./state.js";
import { CHARM } from "./catch_table.js";
import { addDebug } from "./commands.js";

export const CHARM_KEY = "luck";
/** The Lucky Charm's level (0 = not bought). */
export const charmLevel = () => Math.min(upgradeLevel(CHARM_KEY), CHARM.levels);
/** How many times likelier the Lucky Charm makes a catch of this rarity (1 = Common: no change). */
export const charmBoost = (rarity) => charmBoosts()[rarity] ?? (1 + CHARM.step * charmLevel()) ** (rarity - 1);
// rollCatch asks for every row of the catch table on every roll: the boosts are worked out once per charm level
let boosts = { level: -1, by: [] };
/** charmBoost for every rarity at once: [rarity] -> how many times likelier. */
export function charmBoosts() {
  const level = charmLevel();
  if (boosts.level !== level) boosts = { level, by: Array.from({ length: 16 }, (_, r) => (1 + CHARM.step * level) ** Math.max(0, r - 1)) };
  return boosts.by;
}
/** Of the rare swimmers the sea would take away again but luck might keep (dive.js): how many it keeps, 0..1. */
export const charmKeeps = () => charmLevel() / CHARM.levels;

const hooks = [];
/** addLuck((ctx) => number): more luck for a catch in a place (ctx: catch.js contextAt - sea, deep, night, boat...). */
export const addLuck = (fn) => hooks.push(fn);

/** The luck of a place: the Lighthouse at night, and whatever the buildings' upgrades add. */
export function placeLuck(ctx) {
  let luck = upgradeLevel("lighthouse") > 0 && ctx.night ? 1 : 0;
  for (const fn of hooks) {
    try {
      luck += Number(fn(ctx)) || 0;
    } catch (e) {
      console.warn(`[ocean] luck: ${e}`);
    }
  }
  return luck;
}

addDebug("luck", () => ({ charm: charmLevel(), tier: charmBoost(2), godly: charmBoost(10), keeps: charmKeeps(), day: placeLuck({ night: false }), night: placeLuck({ night: true }) }));
