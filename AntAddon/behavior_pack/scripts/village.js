// Villagers drop food: now and then a villager with a player close by drops a bit of its lunch
// (an apple, a cookie...) at its feet. It is a real dropped item, so anyone can pick it up, and an
// ant can carry it home to the food pile or the queen.
//
// Nothing here changes the villagers themselves: a slow timer looks at the villagers near each
// player and sometimes drops an item next to one. Nothing runs every tick, nothing is saved on
// the villager. Saved on the world: ants:village_off. Saved on each player: ants:village_told.
import { world, system, ItemStack, GameMode } from "@minecraft/server";
import { tell, actionBar, sound, particle } from "./util.js";
import { addCommand, addDebug } from "./commands.js";
import { foodValue } from "./colony.js";

// ---- things you can tune -------------------------------------------------------------
export const V = {
  EVERY: 10, // seconds between looks at the villagers
  CHANCE: 0.06, // at each look: how likely each villager near a player is to drop something (0 - 1)
  NEAR: 16, // a player must be within this many blocks of the villager
  WAIT: 60, // seconds before the same villager can drop again
  MAX_NEAR: 2, // no drop while this many foods already lie within NEAR_RANGE blocks of the villager...
  NEAR_RANGE: 6,
  MAX_VILLAGE: 6, // ...or this many within VILLAGE_RANGE blocks of it (the whole village)
  VILLAGE_RANGE: 32,
  BABIES: false, // true = baby villagers drop food too
  SAY: true, // show "A villager dropped: Apple" above the hotbar of players who are near
  HINT: true, // the first time a player is near a drop, explain it once in the chat
};
// who counts as a villager (zombie villagers and wandering traders are left out)
const WHO = ["minecraft:villager_v2", "minecraft:villager"];
// what they drop: item -> how often (a bigger number = more often). An item the game does not know
// is skipped quietly, so it is safe to list foods from parts of the add-on that may be missing.
// (No bread, carrots, potatoes or beetroot: villagers pick those straight back up themselves.)
const DROPS = {
  "minecraft:apple": 10,
  "minecraft:cookie": 10,
  "minecraft:melon_slice": 8,
  "minecraft:sweet_berries": 8,
  "minecraft:baked_potato": 6,
  "minecraft:dried_kelp": 4,
  "minecraft:cooked_cod": 3,
  "minecraft:cooked_chicken": 3,
  "minecraft:pumpkin_pie": 2,
};
/** Other files add their own foods: addVillagerDrops({ "ants:strawberry": 8 }). A weight of 0 takes one out. */
export const addVillagerDrops = (table) => Object.assign(DROPS, table);
const extras = [];
/**
 * Other files can make a drop something special now and then: addVillagerExtra((players, villager) => item id or undefined).
 * players = the players near that villager. (drinks.js: a drink, once a colony has its Drink Room.)
 */
export const addVillagerExtra = (fn) => extras.push(fn);
// ---------------------------------------------------------------------------------------

const START_DROPS = { ...DROPS }; // (for the "drop reset" test command)
let enabled = true;
const lastDrop = new Map(); // villager id -> tick of its last drop
const unknown = new Set(); // items in DROPS that this game does not have
const stats = { made: 0, last: null, misses: {} };

const fullId = (id) => (id.includes(":") ? id : `minecraft:${id}`);

/** A food from the table, picked by weight. Items the game does not know are remembered and skipped. */
function pickItem() {
  for (;;) {
    const rows = Object.entries(DROPS).filter(([id, weight]) => weight > 0 && !unknown.has(id));
    if (!rows.length) return undefined;
    let roll = Math.random() * rows.reduce((sum, [, weight]) => sum + weight, 0);
    const id = (rows.find(([, weight]) => (roll -= weight) < 0) ?? rows[rows.length - 1])[0];
    try {
      return new ItemStack(fullId(id), 1);
    } catch {
      unknown.add(id); // no such item (yet): never try it again
    }
  }
}

/** How many foods from the table lie on the ground within `range` blocks of a spot. */
function foodLying(dim, at, range) {
  const ids = new Set(Object.keys(DROPS).map(fullId));
  let count = 0;
  for (const entity of dim.getEntities({ type: "minecraft:item", location: at, maxDistance: range })) {
    try {
      const stack = entity.getComponent("minecraft:item")?.itemStack;
      if (stack && (ids.has(stack.typeId) || entity.hasTag("ants_crumb"))) count += stack.amount;
    } catch {}
  }
  return count;
}

function playersNear(dim, at) {
  return dim.getPlayers({ location: at, maxDistance: V.NEAR }).filter((p) => {
    try {
      return p.getGameMode() !== GameMode.Spectator;
    } catch {
      return true;
    }
  });
}

function itemName(stack) {
  // (the game's own name for the item, in the player's language)
  try {
    if (stack.localizationKey) return { translate: stack.localizationKey };
  } catch {}
  return { text: stack.typeId.split(":").pop().replace(/_/g, " ") };
}

/**
 * One villager drops one food at its feet, if the rules allow it. `force` skips the villager's
 * waiting time (the test command). Returns { ok: true, item, at } or { ok: false, why }.
 */
export function tryDrop(villager, force = false) {
  const miss = (why) => {
    stats.misses[why] = (stats.misses[why] ?? 0) + 1;
    return { ok: false, why };
  };
  if (!villager?.isValid) return miss("gone");
  if (!V.BABIES && villager.getComponent("minecraft:is_baby")) return miss("baby");
  if (villager.isSleeping) return miss("asleep");
  const dim = villager.dimension;
  const at = villager.location;
  const players = playersNear(dim, at);
  if (!players.length) return miss("nobody_near");
  const now = system.currentTick;
  if (!force && now - (lastDrop.get(villager.id) ?? -1e9) < V.WAIT * 20) return miss("just_dropped");
  if (foodLying(dim, at, V.NEAR_RANGE) >= V.MAX_NEAR) return miss("enough_here");
  if (foodLying(dim, at, V.VILLAGE_RANGE) >= V.MAX_VILLAGE) return miss("enough_in_village");
  let stack;
  for (const fn of extras) {
    try {
      const id = fn(players, villager);
      if (id) stack = new ItemStack(fullId(id), 1);
    } catch {}
    if (stack) break;
  }
  stack ??= pickItem();
  if (!stack) return miss("nothing_to_drop");
  // from about hand height, straight down (no pop sideways)
  const item = dim.spawnItem(stack, { x: at.x, y: at.y + 0.9, z: at.z });
  try {
    item.clearVelocity();
    item.addTag("ants_crumb");
  } catch {}
  lastDrop.set(villager.id, now);
  stats.made++;
  stats.last = { item: stack.typeId, name: itemName(stack), at: [Math.round(at.x * 10) / 10, Math.round(at.y * 10) / 10, Math.round(at.z * 10) / 10], villager: villager.id };
  sound(villager, "random.eat", { pitch: 1.2, volume: 0.7 });
  sound(villager, "random.pop", { pitch: 1.5, volume: 0.5 });
  particle(dim, "minecraft:villager_happy", { x: at.x, y: at.y + 1.2, z: at.z });
  for (const player of players) {
    if (V.SAY) actionBar(player, { rawtext: [{ text: "§eA villager dropped: §f" }, itemName(stack)] });
    if (V.HINT && !player.getDynamicProperty("ants:village_told")) {
      player.setDynamicProperty("ants:village_told", true);
      tell(player, "§eA villager dropped some food!§r Villagers drop a bit of their lunch now and then. Pick it up and carry it home to your colony.");
    }
  }
  return { ok: true, item: stack.typeId, at: stats.last.at };
}

/** Every villager that has a player within V.NEAR blocks (each one once). */
function villagersNearPlayers() {
  const seen = new Map();
  for (const player of world.getAllPlayers()) {
    try {
      if (player.getGameMode() === GameMode.Spectator) continue;
      for (const type of WHO) {
        for (const v of player.dimension.getEntities({ type, location: player.location, maxDistance: V.NEAR })) seen.set(v.id, v);
      }
    } catch {}
  }
  return [...seen.values()];
}

/** One look at the villagers: each one near a player gets its chance. Returns the drops that happened. */
function look() {
  const now = system.currentTick;
  for (const [id, tick] of lastDrop) if (now - tick > V.WAIT * 20) lastDrop.delete(id);
  const made = [];
  for (const villager of villagersNearPlayers()) {
    if (Math.random() >= V.CHANCE) continue;
    try {
      const result = tryDrop(villager);
      if (result.ok) made.push(result);
    } catch (e) {
      console.warn(`[ants] villager drop failed: ${e}`);
    }
  }
  return made;
}

let seconds = 0;
system.runInterval(() => {
  if (!enabled || ++seconds < V.EVERY) return;
  seconds = 0;
  look();
}, 20);

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:village_off") !== true;
});

// ---- commands ----------------------------------------------------------------------------
// /scriptevent ants:village on | off      villagers drop food / stop dropping food
// /scriptevent ants:village info          how many villagers and dropped foods are near you
// /scriptevent ants:village now [blocks]  the nearest villager (within that many blocks, default V.NEAR) drops something
//                                         right away. All the rules still count, except its waiting time.
// For tests and tuning:
//   look                 one look at the villagers right now (what the timer does every V.EVERY seconds)
//   set <NAME> <value>   change a number in the V block until the world is closed, e.g.  set CHANCE 0.2
//   drop <item> <n>      put an item in the drop table (0 takes it out);  drop clear  empties the table;  drop reset
// (now, look, set and drop also print one line for the tests: "@@= {...}")
const report = (result) => {
  console.log("@@= " + JSON.stringify(result));
  console.log("@@END");
};

/** The villagers near one player, each once. (Asking for "minecraft:villager" also returns every villager_v2.) */
function villagersAround(player) {
  const seen = new Map();
  for (const type of WHO) for (const v of player.dimension.getEntities({ type, location: player.location, maxDistance: V.NEAR })) seen.set(v.id, v);
  return [...seen.values()];
}

function nearestVillager(player, range) {
  let best, bestD = Infinity;
  for (const type of WHO) {
    for (const v of player.dimension.getEntities({ type, location: player.location, maxDistance: range })) {
      const d = Math.hypot(v.location.x - player.location.x, v.location.y - player.location.y, v.location.z - player.location.z);
      if (d < bestD) [best, bestD] = [v, d];
    }
  }
  return best;
}

const WHY = {
  no_villager: "No villager close by.",
  baby: "That villager is a baby. Babies do not drop food.",
  asleep: "That villager is asleep.",
  nobody_near: "That villager is too far away from every player.",
  enough_here: "There is enough food lying around that villager already.",
  enough_in_village: "There is enough food lying around the village already.",
  nothing_to_drop: "The list of foods is empty.",
};

addCommand("village", (player, words) => {
  const [what, a, b] = words;
  if (what === "on" || what === "off") {
    enabled = what === "on";
    world.setDynamicProperty("ants:village_off", !enabled);
    tell(player, enabled ? "Villagers drop food now and then." : "Villagers keep their food to themselves.");
  } else if (what === "now") {
    const villager = nearestVillager(player, Number(a) || V.NEAR);
    const result = villager ? tryDrop(villager, true) : { ok: false, why: "no_villager" };
    tell(player, result.ok ? { rawtext: [{ text: "A villager dropped: " }, itemName(new ItemStack(result.item, 1))] } : (WHY[result.why] ?? result.why));
    report(result);
  } else if (what === "look") {
    report({ made: look().map((r) => r.item) });
  } else if (what === "set") {
    if (a in V) V[a] = b === "true" ? true : b === "false" ? false : Number(b);
    else tell(player, `§cNo number called "${a}". There are: ${Object.keys(V).join(", ")}`);
    report({ V });
  } else if (what === "drop") {
    if (a === "clear") for (const id of Object.keys(DROPS)) delete DROPS[id];
    else if (a === "reset") {
      for (const id of Object.keys(DROPS)) delete DROPS[id];
      Object.assign(DROPS, START_DROPS);
    } else if (a) {
      const weight = Number(b ?? 1) || 0;
      if (weight > 0) DROPS[a] = weight;
      else delete DROPS[a];
    }
    report({ drops: DROPS });
  } else {
    const villagers = villagersAround(player);
    tell(player, `Villagers drop food: ${enabled ? "on" : "off"}. Villagers near you: ${villagers.length}. Food lying around: ${foodLying(player.dimension, player.location, V.VILLAGE_RANGE)}.`);
  }
});

/** What one of an item is worth to the colony's food store (null = the game has no such item). */
function worth(id) {
  try {
    return foodValue(new ItemStack(fullId(id), 1));
  } catch {
    return null;
  }
}

addDebug("village", (player) => ({
  on: enabled, V, drops: DROPS, worth: Object.fromEntries(Object.keys(DROPS).map((id) => [id, worth(id)])),
  unknown: [...unknown], made: stats.made, last: stats.last, misses: stats.misses,
  told: player.getDynamicProperty("ants:village_told") === true,
  near: villagersAround(player).length,
  lying: foodLying(player.dimension, player.location, V.VILLAGE_RANGE),
}));
