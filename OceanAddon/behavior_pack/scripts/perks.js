// Three small Shack Desk upgrades (2026-12-14, the family: "add some more upgrades"). Prices and wording:
// tools/ocean/upgrades.py; the numbers: HOOKS, MAGNET, TRAINING there (-> upgrades_table.js).
//
//   Double Hooks      now and then a rod catch is TWO at once (catch.js asks hooksChance, then secondCatch)
//   Treasure Magnet   now and then a catch you make brings treasure up with it: Sand Dollars for the shack's money
//                     jar (catch.js calls findTreasure after every catch it counts)
//   Crew Training     the workers catch faster (workers.js divides their waiting time by trainingPace)
//
// The other upgrades of that day live with their tools: the Fishing Net's and the Harpoon's new levels in gear.js
// and dive.js, the Chum Bucket in chum.js.
import { system } from "@minecraft/server";
import { HOOKS, MAGNET, TRAINING } from "./upgrades_table.js";
import { state, saveState, upgradeLevel, addMoney, $ } from "./state.js";
import { tell, tellAll, ding, particle, pickWeighted, randInt } from "./util.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";

/** Tests: a chance to use instead of the bought level's (null = the level's own). Only once the upgrade is bought. */
export const P = { HOOKS: null, MAGNET: null };
const byLevel = (list, key) => list[Math.min(upgradeLevel(key), list.length - 1)];

/** Double Hooks: the chance that a rod catch is two at once (0 = not bought). */
export const hooksChance = () => (upgradeLevel("hooks") ? P.HOOKS ?? byLevel(HOOKS, "hooks") : 0);
/** Crew Training: how many times as fast the workers catch (1 = not bought). */
export const trainingPace = () => byLevel(TRAINING, "training");
/** Treasure Magnet: the chance that a catch brings treasure up (0 = not bought). */
export const magnetChance = () => (upgradeLevel("magnet") ? P.MAGNET ?? byLevel(MAGNET.chance, "magnet") : 0);

// ------------------------------------------------------------------------------- two at once
const doubles = { rod: 0, net: 0 }; // how many second catches there were (for tests)
/** A second catch came up with the first (catch.js secondCatch counts it here). */
export const noteDouble = (tool) => (doubles[tool] = (doubles[tool] ?? 0) + 1);

// ------------------------------------------------------------------------------- treasure
const MAGNET_TOOLS = new Set(["rod", "net", "trap", "harpoon"]); // (not a cheat's catch, not the workers')
let lastFind = null;

/** Maybe a catch brings treasure up with it. -> { name, pay } or undefined (no treasure this time). */
export function findTreasure(player, tool, roll = Math.random()) {
  if (!MAGNET_TOOLS.has(tool) || roll >= magnetChance()) return undefined;
  const find = pickWeighted(MAGNET.finds.map((f) => [f, f.weight]));
  if (!find) return undefined;
  const pay = randInt(find.pay[0], find.pay[1]);
  addMoney(pay);
  const s = state();
  s.treasure ??= { n: 0, earned: 0 };
  s.treasure.n += 1;
  s.treasure.earned += pay;
  saveState();
  lastFind = { name: find.name, pay, tool, who: player?.name ?? null, tick: system.currentTick };
  // a moment later, so it comes after the catch's own words and sounds
  system.runTimeout(() => {
    try {
      if (!player?.isValid) return;
      tell(player, `§6§lTreasure!§r Your magnet pulled up ${find.name}: +${$(pay)}`);
      ding(player, "random.orb", 0.6);
      ding(player, "random.levelup", 1.5, 0.5);
      particle(player.dimension, "minecraft:totem_particle", { x: player.location.x, y: player.location.y + 1.4, z: player.location.z });
      if (find.big) tellAll(`§6*** ${player.name} found ${find.name}! ***§r +${$(pay)} for the shack!`);
    } catch {}
  }, 16);
  return { name: find.name, pay };
}

// ------------------------------------------------------------------------------- tests
// debug perk HOOKS|MAGNET <chance|off>: use this chance instead of the bought level's
addDebugCommand("perk", (player, words) => {
  if (words[0] in P) P[words[0]] = words[1] === undefined || words[1] === "off" ? null : Number(words[1]);
  reply(P);
});
// debug treasure <tool> [roll]: as if a catch with that tool had just been counted
addDebugCommand("treasure", (player, words) => reply(findTreasure(player, words[0] ?? "rod", words[1] === undefined ? undefined : Number(words[1])) ?? null));
addDebug("perks", () => ({
  hooks: hooksChance(),
  magnet: magnetChance(),
  training: trainingPace(),
  doubles: { ...doubles },
  treasure: state().treasure ?? { n: 0, earned: 0 },
  lastFind,
}));
