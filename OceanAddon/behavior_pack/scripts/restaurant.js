// The Fish Restaurant (a Shack Desk upgrade): cook what your customers order, and they pay Sand Dollars.
//
//   The kitchen is made of blocks; they work wherever they stand:
//     Kitchen Rack     tap it: you get the cooking tools you don't have yet
//     Cutting Board    put a fish on it (tap holding one, or tap and choose).
//                        MASH it with the Fish Masher: a meter swings; tap when it is in the green.
//                        PEEL it with the Fish Shredder: tap the fish, then drag your crosshair across it, once
//                        for every strip of skin (left to right, right to left, left to right).
//                      mashed + peeled = a Fish Patty; only peeled = a Peeled Fish
//     Fish Grill       grills a Fish Patty or a Peeled Fish: FLIP it with the Spatula when it says so, then
//                      take it off with the Spatula when the other side is done
//     Sandwich Board   a Grilled Fish Patty gets its bread: the top bun slides; tap to drop it on the middle
//     Soup Pot         a Peeled Fish becomes soup: hold the Soup Ladle and move your crosshair round and round
//     Restaurant Sign  tap it: OPEN / CLOSED
//   Scripts can't see the mouse, but they can see where a player LOOKS: "dragging" is following the crosshair
//   over the top of the block (lookPoint).
//
//   While the sign says OPEN, customers walk in from the land, sit down and order. Tap a customer with their dish
//   in your bag: they eat, pay, and go. Every cooking step gives a score from 0 to 1; the average makes 1 to 3
//   stars, and stars and a quick kitchen make the pay better. Slow food makes them leave - nothing worse.
//
// Numbers, dishes and words: tools/ocean/restaurant_gen.py (-> restaurant_table.js). Looks: restaurant_models.py.
// Nothing about a meal is saved: after a reload the kitchen is empty and the restaurant is closed.
import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { R, DISHES, SAYS, TOOLS, TOOL_NAMES, FOODS, FOOD_NAMES, STATIONS, PLAN, TOP, POT_TOP, TINT, LOOKS, POSES, FOOD_MOB, CUSTOMER, UPGRADE } from "./restaurant_table.js";
import { BY_ITEM, BY_KEY } from "./catch_table.js";
import { named } from "./catch.js";
import { addMoney, upgradeLevel, $ } from "./state.js";
import { shackSite, at, worldDir } from "./shack.js";
import { findPath, standable, openDoorFor } from "./workers.js";
import { OW, tell, actionBar, sound, ding, particle, rand, pick, pickWeighted, blockAt, load, save, giveItem, takeItem, heldItem } from "./util.js";
import { showForm, onTap, catchIcon } from "./ui.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";

const KEY = "ocean:restaurant"; // saved: how many meals were served, what they earned
const DATA = "ocean:food"; // on a food item: {f: the fish's key, s: [the score of every cooking step]}
const FRONT = { north: [0, -1], south: [0, 1], west: [-1, 0], east: [1, 0] };
const YAW = { south: 0, west: 90, north: 180, east: -90 };
const STEP = { "+x": [1, 0], "-x": [-1, 0], "+z": [0, 1], "-z": [0, -1] };
const TAU = Math.PI * 2;

const now = () => system.currentTick;
const posKey = (p) => `${p.x},${p.y},${p.z}`;
const mean = (list) => (list.length ? list.reduce((a, b) => a + b, 0) / list.length : 0);
const playerById = (id) => (id ? world.getAllPlayers().find((p) => p.id === id) : undefined);
const entityById = (id) => {
  try {
    const e = id ? world.getEntity(id) : undefined;
    return e?.isValid ? e : undefined;
  } catch {
    return undefined;
  }
};
const setProp = (e, name, value) => {
  try {
    e?.setProperty(name, value);
  } catch {}
};
const starText = (n) => "§e" + "★".repeat(n) + "§8" + "★".repeat(3 - n) + "§r";

let saved;
const D = () => (saved ??= { served: 0, earned: 0, best: 0, ...load(KEY, {}) });

// ------------------------------------------------------------------------------- food items
const starsOf = (scores) => {
  const avg = scores?.length ? mean(scores) : 0.7; // (a dish with no story, from the creative menu: 2 stars)
  return avg < R.STARS[0] ? 1 : avg < R.STARS[1] ? 2 : 3;
};

/** A food item that remembers the fish it was made from and how well each step went. */
function makeFood(kind, data) {
  const stack = new ItemStack(FOODS[kind], 1);
  const row = BY_KEY[data.f];
  try {
    stack.setDynamicProperty(DATA, JSON.stringify(data));
    stack.nameTag = `§r§f${FOOD_NAMES[kind].replace("{fish}", row?.name ?? "Fish")}`;
    stack.setLore([`§r§7Cooking: ${starText(starsOf(data.s))}`]);
  } catch {}
  return stack;
}

function dataOf(stack) {
  try {
    const raw = stack?.getDynamicProperty(DATA);
    if (raw) return JSON.parse(raw);
  } catch {}
  return { f: undefined, s: [] };
}

/** One of these foods from a player's bag: the one in their hand if it is one, else the first kind in the list that
 * they carry. -> {slot, kind, data} */
function findFood(player, kinds) {
  try {
    const bag = player.getComponent("minecraft:inventory").container;
    const at = (slot) => {
      const it = bag.getItem(slot);
      const kind = it && kinds.find((k) => FOODS[k] === it.typeId);
      return kind ? { slot, kind, data: dataOf(it) } : undefined;
    };
    const held = at(player.selectedSlotIndex);
    if (held) return held;
    for (const kind of kinds) {
      for (let slot = 0; slot < bag.size; slot++) {
        const found = at(slot);
        if (found?.kind === kind) return found;
      }
    }
  } catch {}
  return undefined;
}

function takeSlot(player, slot) {
  try {
    player.getComponent("minecraft:inventory").container.setItem(slot, undefined);
    return true;
  } catch {
    return false;
  }
}

// ------------------------------------------------------------------------------- stations
// A station is a kitchen block with something going on: {key, kind, pos, stage, food (the mob shown on it), ...}
const stations = new Map();
const KIND_OF = Object.fromEntries(Object.entries(STATIONS).map(([kind, id]) => [id, kind]));

function stationAt(block, kind) {
  const key = posKey(block.location);
  let st = stations.get(key);
  if (!st || st.kind !== kind) {
    st = { key, kind, pos: { x: block.x, y: block.y, z: block.z }, stage: "empty" };
    stations.set(key, st);
  }
  return st;
}

/** How a station stands: the middle of its work surface, which way is the cook's right, which way is away from the cook. */
function frameOf(block, top = TOP) {
  let facing = "north";
  try {
    facing = block.permutation.getState("minecraft:cardinal_direction") ?? "north";
  } catch {}
  const [fx, fz] = FRONT[facing] ?? FRONT.north;
  const depth = { x: -fx, z: -fz }; // the cook stands at the front and looks to the back
  return { mid: { x: block.x + 0.5, y: block.y + top, z: block.z + 0.5 }, depth, right: { x: -depth.z, z: depth.x }, yaw: YAW[facing] ?? 0 };
}

/** Where a player's crosshair is on a station's work surface: {u, v} (0..1 left to right, 0..1 near to far; the
 * block is 0..1) and the place in the world - or undefined (looking up, or away).
 * The line of sight goes through whatever block the game says the player is looking at (that IS the crosshair);
 * from there it is followed to the height of the work surface. */
function lookPoint(player, f) {
  let from, dir;
  try {
    dir = player.getViewDirection();
    const hit = player.getBlockFromViewDirection({ maxDistance: 8 });
    from = hit ? { x: hit.block.x + hit.faceLocation.x, y: hit.block.y + hit.faceLocation.y, z: hit.block.z + hit.faceLocation.z } : player.getHeadLocation();
  } catch {
    return undefined;
  }
  if (dir.y > -0.02) return undefined;
  const t = (f.mid.y - from.y) / dir.y; // (a little backward is fine: the sight line went through the surface first)
  if (t < -3 || t > 8) return undefined;
  const x = from.x + dir.x * t;
  const z = from.z + dir.z * t;
  const px = x - f.mid.x;
  const pz = z - f.mid.z;
  return { u: 0.5 + px * f.right.x + pz * f.right.z, v: 0.5 + px * f.depth.x + pz * f.depth.z, x, y: f.mid.y, z };
}
/** The place in the world of a spot on the work surface. */
const pointAt = (f, u, v) => ({
  x: f.mid.x + f.right.x * (u - 0.5) + f.depth.x * (v - 0.5),
  y: f.mid.y,
  z: f.mid.z + f.right.z * (u - 0.5) + f.depth.z * (v - 0.5),
});

/** Show food on a station (the kitchen_food mob), with these looks. */
function showFood(st, block, props, top = TOP) {
  const f = frameOf(block, top);
  let e = entityById(st.food);
  if (!e) {
    try {
      e = block.dimension.spawnEntity(FOOD_MOB, f.mid);
      st.food = e.id;
    } catch (err) {
      console.warn(`[ocean] kitchen food: ${err}`);
      return undefined;
    }
  }
  try {
    e.teleport(f.mid, { rotation: { x: 0, y: f.yaw } });
  } catch {}
  for (const [k, v] of Object.entries(props)) setProp(e, `ocean:${k}`, v);
  return e;
}
const foodProp = (st, name, value) => setProp(entityById(st.food), `ocean:${name}`, value);

function clearStation(st) {
  try {
    entityById(st.food)?.remove();
  } catch {}
  stations.delete(st.key);
}

const near = (player, st) => {
  const p = player.location;
  return (p.x - st.pos.x - 0.5) ** 2 + (p.z - st.pos.z - 0.5) ** 2 <= R.REACH ** 2 && Math.abs(p.y - st.pos.y) < 3;
};
const holds = (player, tool) => heldItem(player)?.typeId === TOOLS[tool];
const tool = (key) => `§e${TOOL_NAMES[key]}§r`;

// one line on the action bar per player and tick (the first station that has something to say wins)
const spoken = new Map();
function say(player, text) {
  if (spoken.get(player.id) === now()) return;
  spoken.set(player.id, now());
  actionBar(player, text);
}

// ---- the Kitchen Rack
function tapRack(player) {
  const got = [];
  for (const [key, id] of Object.entries(TOOLS)) {
    if (findItem(player, id)) continue;
    giveItem(player, new ItemStack(id, 1));
    got.push(TOOL_NAMES[key]);
  }
  if (got.length) {
    tell(player, `§bKitchen Rack§r: you take the ${got.join(", ")}.`);
    ding(player, "random.pop", 1.1);
  } else tell(player, "§bKitchen Rack§r: you already have all four cooking tools.");
  return got;
}
function findItem(player, id) {
  try {
    const bag = player.getComponent("minecraft:inventory").container;
    for (let i = 0; i < bag.size; i++) if (bag.getItem(i)?.typeId === id) return true;
  } catch {}
  return false;
}

// ---- the Cutting Board: a fish, mashed flat (or not), then peeled
function putFish(player, st, block, row) {
  if (st.stage !== "empty") return false;
  if (!takeItem(player, row.item, 1)) return false;
  Object.assign(st, { stage: "fish", fish: row.key, flat: 0, peel: 0, hits: [], scores: [], cook: player.id, peeling: null, t0: now(), quiet: 0 });
  showFood(st, block, { shape: 1, tint: TINT[row.key] ?? 0, flat: 0, peel: 0, cook: 0, bun: 0, slide: 0 });
  sound(block.dimension, "mob.fish.flop", block.center());
  tell(player, `§bCutting Board§r: a ${named(row)}! For a §lsandwich§r, mash it flat with the ${tool("masher")} first. For §lgrilled fish§r or §lsoup§r, peel it right away with the ${tool("shredder")}.`);
  return true;
}

async function pickFish(player, st, block) {
  const have = new Map();
  try {
    const bag = player.getComponent("minecraft:inventory").container;
    for (let i = 0; i < bag.size; i++) {
      const it = bag.getItem(i);
      const row = it && BY_ITEM[it.typeId];
      if (row) have.set(row, (have.get(row) ?? 0) + it.amount);
    }
  } catch {}
  if (!have.size) return tell(player, "§bCutting Board§r: you need a fish (or any sea creature you caught) in your bag.");
  const rows = [...have.keys()].sort((a, b) => a.price - b.price);
  const form = new ActionFormData().title("Cutting Board").body("What shall we cook? A fish that sells for more makes a dish that pays more.");
  for (const row of rows) form.button(`${named(row)} §8x${have.get(row)}\n§8worth ${row.price}`, catchIcon(row));
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  if (block.isValid && player.isValid) putFish(player, st, block, rows[r.selection]);
}

/** Where the mashing meter is now (0..1, swinging) for a station. */
const meterAt = (st, tick = now()) => {
  const period = R.MASH_SWING * 20;
  const t = (((tick - (st.t0 ?? 0)) % period) + period) % period;
  return 1 - Math.abs((2 * t) / period - 1);
};
function meterText(x) {
  const cells = 21;
  const mark = Math.round(x * (cells - 1));
  let out = "";
  for (let i = 0; i < cells; i++) {
    const d = Math.abs(i / (cells - 1) - 0.5);
    const zone = d <= R.MASH_GREEN ? "§a" : d <= R.MASH_OK ? "§e" : "§c";
    out += i === mark ? "§f█" : `${zone}▌`;
  }
  return out;
}

function mash(player, st, block) {
  if (st.peel > 0 || st.peeling) return tell(player, "§bCutting Board§r: it's being peeled already - no more mashing.");
  if (st.flat >= 1) return tell(player, `§bCutting Board§r: flat as a pancake! Now peel it with the ${tool("shredder")}.`);
  const d = Math.abs(meterAt(st) - 0.5);
  const q = d <= R.MASH_GREEN ? 2 : d <= R.MASH_OK ? 1 : 0;
  st.quiet = now() + 14; // (let the words below stay on the screen for a moment)
  st.hits.push(R.MASH_SCORE[q]);
  st.flat = Math.min(1, st.flat + R.MASH_STEP[q]);
  if (st.flat > 0.97) st.flat = 1;
  foodProp(st, "flat", st.flat);
  const c = block.center();
  sound(block.dimension, "mob.slime.big", c, { pitch: 0.9 + q * 0.25, volume: 0.8 });
  particle(block.dimension, "minecraft:water_splash_particle_manual", { x: c.x, y: block.y + TOP + 0.1, z: c.z });
  actionBar(player, ["§cSquish... §7(tap when the white bar is in the green)", "§eSplat!", "§a§lSPLAT! Perfect!"][q]);
  if (st.flat >= 1) {
    st.scores.push(mean(st.hits));
    ding(player, "random.orb", 1.2);
    tell(player, `§bCutting Board§r: flat! Now hold the ${tool("shredder")}, tap the fish, and drag across it.`);
  }
  return q;
}

function startPeel(player, st) {
  if (st.flat > 0 && st.flat < 1) return tell(player, `§bCutting Board§r: mash it all the way flat first (${tool("masher")}).`);
  st.peeling = { pid: player.id, phase: "seek", slips: 0, best: 0, seen: now() };
  actionBar(player, "§ePeel it: put your crosshair on the §agreen§e end, then drag across the fish");
  return true;
}

function peelTick(st, block) {
  const p = st.peeling;
  const player = playerById(p.pid);
  if (!player || !holds(player, "shredder") || !near(player, st)) {
    if (now() - p.seen > 200) st.peeling = null; // (gone for 10 seconds: tap the fish again to carry on)
    return;
  }
  p.seen = now();
  const f = frameOf(block);
  const q = lookPoint(player, f);
  const ltr = st.peel % 2 === 0; // the first strip left to right, the next one back...
  const along = (u) => (ltr ? u : 1 - u);
  const on = !!q && q.u >= -0.05 && q.u <= 1.05 && q.v >= R.PEEL_DEPTH[0] && q.v <= R.PEEL_DEPTH[1];
  const dim = block.dimension;
  const dot = (a) => pointAt(f, ltr ? a : 1 - a, 0.5);
  if (now() % 6 === 0) particle(dim, p.phase === "seek" ? "minecraft:villager_happy" : "minecraft:crop_growth_emitter", { ...dot(p.phase === "seek" ? 0.12 : 0.88), y: f.mid.y + 0.12 });
  if (p.phase === "seek") {
    if (on && along(q.u) <= R.PEEL_ENDS) {
      p.phase = "drag";
      p.best = along(q.u);
      ding(player, "random.click", 1.4, 0.6);
    }
  } else if (!on) {
    p.phase = "seek";
    p.slips++;
    ding(player, "note.bass", 0.8, 0.7);
  } else {
    p.best = Math.max(p.best, along(q.u));
    if (now() % 2 === 0) particle(dim, "minecraft:water_splash_particle_manual", { x: q.x, y: q.y + 0.08, z: q.z });
    if (along(q.u) >= 1 - R.PEEL_ENDS) {
      st.peel++;
      foodProp(st, "peel", st.peel);
      p.phase = "seek";
      p.best = 0;
      sound(dim, "mob.sheep.shear", block.center(), { pitch: 1.3, volume: 0.8 });
      if (st.peel >= R.PEEL_STRIPS) return donePeel(player, st, block);
    }
  }
  if (now() % 2 === 0) {
    const n = 12;
    const k = p.phase === "drag" ? Math.round(p.best * n) : 0;
    const bar = ltr ? "§a" + "■".repeat(k) + "§8" + "■".repeat(n - k) : "§8" + "■".repeat(n - k) + "§a" + "■".repeat(k);
    const arrow = ltr ? "§f→" : "§f←";
    say(player, p.phase === "seek" ? `§ePeel ${st.peel + 1}/${R.PEEL_STRIPS}: crosshair on the §agreen sparkle§e, then drag ${arrow}` : `§ePeel ${st.peel + 1}/${R.PEEL_STRIPS} ${arrow} ${bar}`);
  }
}

function donePeel(player, st, block) {
  st.scores.push(Math.max(0.4, 1 - R.PEEL_SLIP * st.peeling.slips));
  const kind = st.flat >= 1 ? "fish_patty" : "peeled_fish";
  const stack = makeFood(kind, { f: st.fish, s: st.scores });
  clearStation(st);
  giveItem(player, stack);
  ding(player, "random.levelup", 1.4, 0.6);
  tell(player, kind === "fish_patty" ? `§bCutting Board§r: a §lFish Patty§r! Next: the §bFish Grill§r.` : `§bCutting Board§r: a §lPeeled Fish§r! Grill it at the §bFish Grill§r, or make soup in the §bSoup Pot§r.`);
  return kind;
}

function tapBoard(player, block) {
  const st = stationAt(block, "board");
  const row = BY_ITEM[heldItem(player)?.typeId];
  if (st.stage === "empty") return row ? putFish(player, st, block, row) : pickFish(player, st, block);
  st.cook = player.id;
  if (holds(player, "masher")) return mash(player, st, block);
  if (holds(player, "shredder")) return startPeel(player, st);
  const next = st.peel > 0 || st.flat >= 1 ? `Peel it: hold the ${tool("shredder")} and tap the fish.` : st.flat > 0 ? `Keep mashing with the ${tool("masher")}!` : `Hold the ${tool("masher")} (for a sandwich) or the ${tool("shredder")} (grilled fish, soup) and tap the fish.`;
  tell(player, `§bCutting Board§r: ${next}${findItem(player, TOOLS.masher) ? "" : " The tools hang on the §bKitchen Rack§r."}`);
}

// ---- the Fish Grill: two sides, each done after R.COOK seconds, burnt R.WINDOW seconds later
const grillTime = (st) => (now() - st.t0) / 20;
const grillState = (st) => {
  const e = grillTime(st);
  return e < R.COOK * R.EARLY ? "raw" : e < R.COOK ? "early" : e < R.COOK + R.WINDOW ? "right" : "burnt";
};

function tapGrill(player, block) {
  const st = stationAt(block, "grill");
  if (st.stage === "empty") {
    const found = findFood(player, ["fish_patty", "peeled_fish"]);
    if (!found) return tell(player, "§bFish Grill§r: it needs a §lFish Patty§r or a §lPeeled Fish§r. Make one at the §bCutting Board§r.");
    takeSlot(player, found.slot);
    Object.assign(st, { stage: "cook", input: found.kind, data: found.data, side: 0, sides: [], t0: now(), flips: 0, cook: player.id, rang: false });
    showFood(st, block, { shape: 1, tint: TINT[found.data.f] ?? 0, flat: found.kind === "fish_patty" ? 1 : 0, peel: 3, cook: 0, flips: 0, bun: 0, slide: 0 });
    sound(block.dimension, "random.fizz", block.center(), { volume: 0.6 });
    tell(player, `§bFish Grill§r: sizzle! When it says §eFLIP§r, tap it with the ${tool("spatula")}.`);
    return true;
  }
  st.cook = player.id;
  if (!holds(player, "spatula")) return tell(player, `§bFish Grill§r: use the ${tool("spatula")}.`);
  const state = grillState(st);
  if (state === "raw") return actionBar(player, "§7Not yet - let it sizzle...");
  const score = R.GRILL_SCORE[state];
  st.sides.push(score);
  const c = block.center();
  actionBar(player, state === "right" ? "§a§lPerfect!" : state === "early" ? "§eA little early" : "§cOops, burnt!");
  st.quiet = now() + 16;
  if (st.side === 0) {
    st.side = 1;
    st.t0 = now();
    st.rang = false;
    st.flips = (st.flips + 1) % 8;
    st.burnt = state === "burnt";
    foodProp(st, "flips", st.flips);
    foodProp(st, "cook", st.burnt ? 3 : 1);
    sound(block.dimension, "random.pop", c, { pitch: 0.8 });
    sound(block.dimension, "random.fizz", c, { volume: 0.5 });
    return state;
  }
  const kind = st.input === "fish_patty" ? "grilled_patty" : "grilled_fish";
  const stack = makeFood(kind, { f: st.data.f, s: [...(st.data.s ?? []), mean(st.sides)] });
  clearStation(st);
  giveItem(player, stack);
  ding(player, "random.levelup", 1.4, 0.6);
  tell(player, kind === "grilled_patty" ? "§bFish Grill§r: a §lGrilled Fish Patty§r! Last step: the §bSandwich Board§r." : "§bFish Grill§r: §lGrilled Fish§r, ready to serve!");
  return kind;
}

function grillTick(st, block) {
  const state = grillState(st);
  const dim = block.dimension;
  const c = { x: block.x + 0.5, y: block.y + TOP + 0.15, z: block.z + 0.5 };
  if (now() % 30 === 0) sound(dim, "random.fizz", c, { volume: state === "burnt" ? 0.5 : 0.25, pitch: state === "burnt" ? 0.6 : 1.2 });
  if (now() % (state === "burnt" ? 4 : 12) === 0) particle(dim, "minecraft:basic_smoke_particle", c);
  if (state === "right" && !st.rang) {
    st.rang = true;
    sound(dim, "random.orb", c, { pitch: 1.5 });
    if (st.side === 1 && !st.burnt) foodProp(st, "cook", 2);
  }
  if (state === "burnt" && st.shown !== "burnt") foodProp(st, "cook", 3);
  st.shown = state;
  const cook = playerById(st.cook);
  if (!cook || !near(cook, st) || now() % 2 || now() < (st.quiet ?? 0)) return;
  const n = 12;
  const k = Math.min(n, Math.round((grillTime(st) / R.COOK) * n));
  const what = st.side === 0 ? "FLIP IT" : "TAKE IT OFF";
  say(cook, state === "right" ? `§a§l${what} NOW!§r §7(${tool("spatula")}§7)` : state === "burnt" ? `§c§lIt's burning! ${what}!` : `§6Side ${st.side + 1} §7[§6${"█".repeat(k)}§8${"█".repeat(n - k)}§7]`);
}

// ---- the Sandwich Board: the top bun slides over the patty; tap to drop it
const bunAt = (st, tick = now()) => Math.sin(((tick - st.t0) / (R.BUN_SWING * 20)) * TAU);

function tapBread(player, block) {
  const st = stationAt(block, "bread");
  if (st.stage === "empty") {
    const found = findFood(player, ["grilled_patty"]);
    if (!found) return tell(player, "§bSandwich Board§r: it needs a §lGrilled Fish Patty§r (Cutting Board: mash and peel. Fish Grill: flip).");
    takeSlot(player, found.slot);
    Object.assign(st, { stage: "bun", data: found.data, t0: now(), cook: player.id });
    showFood(st, block, { shape: 2, cook: 2, bun: 1, slide: 0, flat: 1, peel: 3 });
    tell(player, "§bSandwich Board§r: tap again to drop the top bun - right when it is over the middle!");
    return true;
  }
  if (st.stage !== "bun") return undefined;
  const off = bunAt(st);
  const score = Math.max(0.3, 1 - Math.abs(off) * 0.9);
  st.stage = "done";
  foodProp(st, "slide", off);
  foodProp(st, "bun", 2);
  sound(block.dimension, "random.pop", block.center(), { pitch: 1.3 });
  actionBar(player, Math.abs(off) < 0.2 ? "§a§lPerfect sandwich!" : Math.abs(off) < 0.55 ? "§eA fine sandwich" : "§6A wonky sandwich!");
  const stack = makeFood("fish_sandwich", { f: st.data.f, s: [...(st.data.s ?? []), score] });
  system.runTimeout(() => {
    clearStation(st);
    if (!player.isValid) return;
    giveItem(player, stack);
    ding(player, "random.levelup", 1.4, 0.6);
    tell(player, `§bSandwich Board§r: a §lFish Sandwich§r ${starText(starsOf(dataOf(stack).s))}! Take it to a hungry customer.`);
  }, 15);
  return score;
}

// ---- the Soup Pot: round and round with the ladle
function tapPot(player, block) {
  const st = stationAt(block, "pot");
  if (st.stage === "empty") {
    if (!holds(player, "ladle")) return tell(player, `§bSoup Pot§r: hold the ${tool("ladle")} and tap the pot.`);
    const found = findFood(player, ["peeled_fish"]);
    if (!found) return tell(player, "§bSoup Pot§r: soup needs a §lPeeled Fish§r (Cutting Board: peel it, don't mash it).");
    takeSlot(player, found.slot);
    Object.assign(st, { stage: "stir", data: found.data, t0: now(), cook: player.id, turned: 0, last: null });
    showFood(st, block, { shape: 3, spin: 0 }, POT_TOP);
    sound(block.dimension, "bucket.empty_water", block.center(), { volume: 0.7 });
    tell(player, `§bSoup Pot§r: in it goes! Now §lstir§r: move your crosshair round and round the pot, ${R.STIR_TURNS} times.`);
    return true;
  }
  st.cook = player.id;
  if (!holds(player, "ladle")) tell(player, `§bSoup Pot§r: stir with the ${tool("ladle")}!`);
  return undefined;
}

function stirTick(st, block) {
  const player = playerById(st.cook);
  if (!player || !holds(player, "ladle") || !near(player, st)) {
    st.last = null;
    return;
  }
  const f = frameOf(block, POT_TOP);
  const q = lookPoint(player, f);
  const r = q ? Math.hypot(q.u - 0.5, q.v - 0.5) : 9;
  if (r < 0.06 || r > 0.75) st.last = null;
  else {
    const a = Math.atan2(q.v - 0.5, q.u - 0.5);
    if (st.last !== null) {
      let d = a - st.last;
      if (d > Math.PI) d -= TAU;
      if (d < -Math.PI) d += TAU;
      if (Math.abs(d) < 1.6) st.turned += d; // (a jump right across the pot is not stirring)
    }
    st.last = a;
    foodProp(st, "spin", ((((st.turned * 180) / Math.PI) % 360) + 360) % 360);
    if (now() % 5 === 0) particle(block.dimension, "minecraft:bubble_column_up_particle", { x: q.x, y: f.mid.y + 0.05, z: q.z });
  }
  const turns = Math.abs(st.turned) / TAU;
  if (now() % 12 === 0) sound(block.dimension, "bubble.pop", block.center(), { volume: 0.4, pitch: 0.8 + Math.random() * 0.4 });
  if (turns >= R.STIR_TURNS) {
    const secs = (now() - st.t0) / 20;
    const score = Math.max(0.4, Math.min(1, 1 - (0.6 * (secs - R.STIR_FAST)) / (R.STIR_SLOW - R.STIR_FAST)));
    const stack = makeFood("fish_soup", { f: st.data.f, s: [...(st.data.s ?? []), score] });
    clearStation(st);
    giveItem(player, stack);
    ding(player, "random.levelup", 1.4, 0.6);
    tell(player, `§bSoup Pot§r: §lFish Soup§r ${starText(starsOf(dataOf(stack).s))}, ready to serve!`);
    return;
  }
  if (now() % 2 === 0) {
    const n = 12;
    const k = Math.min(n, Math.floor((turns / R.STIR_TURNS) * n));
    say(player, `§bStir! §7round and round  [§b${"●".repeat(k)}§8${"●".repeat(n - k)}§7]`);
  }
}

// ---- all stations, every tick
system.runInterval(() => {
  if (!stations.size) return;
  const dim = OW();
  for (const st of [...stations.values()]) {
    if (st.stage === "empty") {
      stations.delete(st.key);
      continue;
    }
    const block = blockAt(dim, st.pos);
    if (!block) continue; // (not in view)
    if (KIND_OF[block.typeId] !== st.kind) {
      clearStation(st); // the block is gone: so is what was on it
      continue;
    }
    try {
      if (st.kind === "board") {
        if (st.peeling) peelTick(st, block);
        else if (st.flat < 1 && st.peel === 0 && now() % 2 === 0 && now() >= st.quiet) {
          const cook = playerById(st.cook);
          if (cook && near(cook, st) && holds(cook, "masher")) say(cook, `§7Mash! ${meterText(meterAt(st))}`);
        }
      } else if (st.kind === "grill") grillTick(st, block);
      else if (st.kind === "bread" && st.stage === "bun") foodProp(st, "slide", bunAt(st));
      else if (st.kind === "pot" && st.stage === "stir") stirTick(st, block);
    } catch (e) {
      console.warn(`[ocean] kitchen ${st.kind}: ${e}`);
    }
  }
}, 1);

// ------------------------------------------------------------------------------- the restaurant and its customers
const hasRestaurant = () => upgradeLevel(UPGRADE) > 0 && !!shackSite()?.built;

// ---- what the restaurant's own upgrades change (scripts/buildings.js: More Tables, Music Corner, Ice Cream Stand):
//   seats()     more chairs: [[x, z, the way the customer looks], ...] in the plan, after the eight of PLAN.seats
//   more()      how many more customers may be in at once (on top of R.MOST)
//   every()     the time between customers is multiplied by this
//   patience()  how long a seated customer waits is multiplied by this
//   leaving(g, why, mob)   a customer gets up to go (why: "happy", "fine", "poor", "gone", "closed"; g.pay = what they paid)
const extras = { seats: () => [], more: () => 0, every: () => 1, patience: () => 1, leaving: () => {} };
/** setRestaurantExtras({seats, more, every, patience, leaving}) - the restaurant's upgrades plug in here. */
export const setRestaurantExtras = (fns) => Object.assign(extras, fns);
const extra = (name, fallback, ...args) => {
  try {
    return extras[name](...args) ?? fallback;
  } catch (e) {
    console.warn(`[ocean] restaurant ${name}: ${e}`);
    return fallback;
  }
};
/** Every chair: the plan's own, then the ones More Tables added. */
const allSeats = () => [...PLAN.seats, ...extra("seats", [])];

let open = false;
let nextGuest = 0;
let emptySince = 0;
let guestNo = 0;
const guests = []; // {eid, seat, dish, state: coming | waiting | eating | cheering | leaving, t0, walk, hearts}

const cellMid = (c) => ({ x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
const yawTo = (dx, dz) => (Math.atan2(-dx, dz) * 180) / Math.PI;

/** A plan square of the restaurant in the world (the square you stand in). */
const cell = (x, z) => at(shackSite(), x, 1, z);

function seatOf(i) {
  const [x, z, look] = allSeats()[i];
  const c = cell(x, z);
  const [dx, dz] = STEP[look];
  // where you step off the chair: beside it first, behind it last
  const sides = look.endsWith("x") ? [[0, -1], [0, 1], [-dx, 0]] : [[-1, 0], [1, 0], [0, -dz]];
  return { at: { x: c.x + 0.5, y: c.y + 0.5, z: c.z + 0.5 }, yaw: YAW[worldDir(shackSite(), look)], sides: sides.map(([a, b]) => cell(x + a, z + b)) };
}

/** Where customers come from and go back to: the land end of the bridge (or, if nobody can stand there, the deck). */
function arrival() {
  const site = shackSite();
  const dim = OW();
  const far = (site.bridge ?? 0) + 2;
  for (const [x, z] of [[0, -far], [1, -far], [-1, -far], [0, -far - 1], [0, -far + 1], [0, -1], [0, 1]]) {
    const c = at(site, x, 1, z);
    if (standable(dim, c)) return c;
  }
  return cell(PLAN.door[0], PLAN.door[2]);
}

function restaurantMid() {
  const [x0, x1, z0, z1] = PLAN.box;
  return cellMid(cell((x0 + x1) >> 1, (z0 + z1) >> 1));
}

function signBlock() {
  return hasRestaurant() ? blockAt(OW(), cell(PLAN.sign[0], PLAN.sign[2])) : undefined;
}
function showSign(block, on) {
  try {
    if (block?.typeId === STATIONS.sign && block.permutation.getState("ocean:open") !== on) block.setPermutation(block.permutation.withState("ocean:open", on));
  } catch {}
}

export function setOpen(on, player) {
  if (on && !hasRestaurant()) {
    if (player) tell(player, "§bRestaurant Sign§r: customers come to the §lFish Restaurant§r at the shack - buy it at the Shack Desk.");
    return false;
  }
  open = !!on;
  showSign(signBlock(), open);
  if (open) {
    nextGuest = now() + R.FIRST * 20;
    emptySince = 0;
  } else for (const g of [...guests]) if (g.state === "coming" || g.state === "waiting") leave(g, "closed");
  if (player) {
    tell(player, open ? "§aThe Fish Restaurant is OPEN!§r Customers are on their way." : "§cThe Fish Restaurant is CLOSED.§r");
    ding(player, open ? "note.bell" : "note.bass", 1.2);
  }
  return true;
}
export const isOpen = () => open;

function tapSign(player, block) {
  const ok = setOpen(!open, player);
  showSign(block, ok && open);
}

const guestMob = (g) => entityById(g.eid);
const line = (key, dish) => pick(SAYS[key]).replace("{dish}", dish?.name ?? "meal");
const hearts = (n) => "§c" + "♥".repeat(n) + "§8" + "♥".repeat(3 - n);

function setPose(g, pose, food) {
  const e = guestMob(g);
  setProp(e, "ocean:pose", POSES[pose]);
  if (food !== undefined) setProp(e, "ocean:food", food);
}
function setTag(g, text) {
  try {
    const e = guestMob(g);
    if (e) e.nameTag = text;
  } catch {}
}

/** A path for a customer between two squares (they walk the shack's own floor, like the workers). */
function walkTo(g, from, to, then) {
  const path = findPath(OW(), from, to);
  if (!path) return false;
  const e = guestMob(g);
  const p = e?.location ?? cellMid(from);
  g.walk = { pts: path.slice(1).map(cellMid), i: 0, pos: { x: p.x, y: path[0].y, z: p.z }, y: path[0].y, then };
  setPose(g, "walk");
  return true;
}

/** A new customer walks up (to a free chair), wanting `dishKey` (or whatever they fancy). -> the guest, or why not */
export function newGuest(dishKey) {
  if (!hasRestaurant()) return "no restaurant";
  const taken = new Set(guests.map((g) => g.seat));
  const free = allSeats().map((_, i) => i).filter((i) => !taken.has(i));
  if (!free.length) return "no free chair";
  const seat = pick(free);
  const dish = DISHES.find((d) => d.key === dishKey) ?? pickWeighted(DISHES.map((d) => [d, d.weight]));
  const from = arrival();
  let e;
  try {
    e = OW().spawnEntity(CUSTOMER, cellMid(from));
  } catch (err) {
    return `can't spawn: ${err}`;
  }
  const g = { eid: e.id, no: ++guestNo, seat, dish, state: "coming", t0: now(), look: Math.floor(Math.random() * LOOKS), from };
  setProp(e, "ocean:look", g.look);
  setProp(e, "ocean:food", 0);
  guests.push(g);
  setTag(g, "§7Hungry customer");
  const s = seatOf(seat);
  const dim = OW();
  const side = s.sides.find((c) => standable(dim, c));
  if (!side || !walkTo(g, from, side, () => sit(g))) {
    // no way on foot (something is in the way): they are just there
    particle(dim, "minecraft:villager_happy", s.at);
    sit(g);
  }
  return g;
}

function sit(g) {
  const s = seatOf(g.seat);
  try {
    guestMob(g)?.teleport(s.at, { rotation: { x: 0, y: s.yaw } });
  } catch {}
  g.state = "waiting";
  g.t0 = now();
  g.hearts = 3;
  setPose(g, "sit", 0);
  g.order = line("order", g.dish); // (what they say stays the same while they wait)
  setTag(g, `§f${g.order}\n${hearts(3)}`);
  sound(OW(), "note.bell", s.at, { pitch: 1.6, volume: 0.6 });
}

/** A customer gets up and goes (why: "happy", "fine", "poor", "gone", "closed"). */
function leave(g, why) {
  if (g.state === "leaving") return;
  g.state = "leaving";
  g.t0 = now();
  g.why = why;
  if (why === "gone" || why === "closed") setTag(g, `§7${line(why, g.dish)}`);
  extra("leaving", undefined, g, why, guestMob(g));
  const s = seatOf(g.seat);
  const dim = OW();
  const side = s.sides.find((c) => standable(dim, c));
  const e = guestMob(g);
  const seated = !g.walk;
  g.walk = null;
  let from = side;
  if (!seated && e) from = { x: Math.floor(e.location.x), y: side?.y ?? Math.floor(e.location.y), z: Math.floor(e.location.z) };
  try {
    if (seated && side && e) e.teleport(cellMid(side));
  } catch {}
  if (!from || !walkTo(g, from, g.from, () => removeGuest(g))) {
    if (e) particle(dim, "minecraft:villager_happy", e.location);
    removeGuest(g);
  }
}

function removeGuest(g) {
  try {
    guestMob(g)?.remove();
  } catch {}
  const i = guests.indexOf(g);
  if (i >= 0) guests.splice(i, 1);
}

/** What a dish pays: {stars, base, tip, total}. */
export function payFor(dish, data, heartsLeft) {
  const row = BY_KEY[data?.f];
  const stars = starsOf(data?.s);
  const base = Math.round((dish.base + dish.times * (row?.price ?? 0)) * R.STAR_PAY[stars - 1]);
  const tip = Math.round(base * R.TIP * heartsLeft);
  return { stars, base, tip, total: base + tip, fish: row?.key ?? null };
}

/** A player taps a customer: if they carry what was ordered, it is served. -> what happened */
function serve(player, g) {
  if (g.state !== "waiting") {
    if (g.state === "coming") actionBar(player, "§7They are still looking for their chair.");
    return { ok: false, why: g.state };
  }
  const kind = Object.keys(FOODS).find((k) => FOODS[k] === g.dish.item);
  const found = findFood(player, [kind]);
  if (!found) {
    const held = heldItem(player)?.typeId;
    const wrong = held && DISHES.some((d) => d.item === held);
    tell(player, wrong ? `§bCustomer§r: "${line("wrong", g.dish)}"` : `§bCustomer§r: "${g.order}" §7(${g.dish.how})`);
    return { ok: false, why: wrong ? "wrong dish" : "no dish" };
  }
  takeSlot(player, found.slot);
  const pay = payFor(g.dish, found.data, g.hearts);
  addMoney(pay.total);
  const d = D();
  d.served++;
  d.earned += pay.total;
  d.best = Math.max(d.best, pay.total);
  save(KEY, d);
  g.state = "eating";
  g.t0 = now();
  g.pay = pay;
  setPose(g, "eat", g.dish.food);
  setTag(g, `§a${line("thanks", g.dish)}`);
  const e = guestMob(g);
  if (e) {
    sound(e.dimension, "random.eat", e.location);
    particle(e.dimension, "minecraft:heart_particle", { x: e.location.x, y: e.location.y + 1.6, z: e.location.z });
  }
  ding(player, "random.orb", 1);
  actionBar(player, `§a+${pay.total} Sand Dollars §r${starText(pay.stars)}`);
  tell(player, `§bCustomer§r: "${line("thanks", g.dish)}" ${starText(pay.stars)} You earn ${$(pay.total)}${pay.tip ? ` §7(with a tip of ${pay.tip} for being quick)§r` : ""}.`);
  return { ok: true, ...pay };
}

// ---- customers, every tick: walking
system.runInterval(() => {
  for (const g of [...guests]) {
    const w = g.walk;
    if (!w) continue;
    const e = guestMob(g);
    if (!e) continue;
    let left = R.WALK / 20;
    let yaw;
    while (left > 0 && w.i < w.pts.length) {
      const t = w.pts[w.i];
      const dx = t.x - w.pos.x;
      const dz = t.z - w.pos.z;
      const d = Math.hypot(dx, dz);
      if (d > 0.001) yaw = yawTo(dx, dz);
      if (d <= left) {
        w.pos = { x: t.x, y: w.y, z: t.z };
        w.i++;
        left -= d;
      } else {
        w.pos = { x: w.pos.x + (dx / d) * left, y: w.y, z: w.pos.z + (dz / d) * left };
        left = 0;
      }
    }
    try {
      e.teleport(w.pos, yaw === undefined ? undefined : { rotation: { x: 0, y: yaw } });
      openDoorFor(e.dimension, w.pos);
    } catch {}
    if (w.i >= w.pts.length) {
      g.walk = null;
      try {
        w.then?.();
      } catch (err) {
        console.warn(`[ocean] customer: ${err}`);
      }
    }
  }
}, 1);

// ---- customers, every second: who comes, who is fed up, who has finished
function checkGuests() {
  if (!hasRestaurant()) {
    if (open) open = false;
    return;
  }
  const t = now();
  // open only while somebody is about
  const mid = restaurantMid();
  const someone = world.getAllPlayers().some((p) => p.dimension.id === "minecraft:overworld" && (p.location.x - mid.x) ** 2 + (p.location.z - mid.z) ** 2 <= R.NEAR ** 2);
  if (someone) emptySince = 0;
  else if (open || guests.length) {
    emptySince ||= t;
    if (t - emptySince >= R.AWAY * 20) {
      open = false;
      for (const g of [...guests]) removeGuest(g);
    }
  }
  showSign(signBlock(), open);
  for (const g of [...guests]) {
    const e = guestMob(g);
    if (!e) {
      // (out of sight: they wait where they are; gone for good after a while)
      g.lost = (g.lost ?? 0) + 1;
      if (g.lost > 20 && someone) removeGuest(g);
      continue;
    }
    g.lost = 0;
    const secs = (t - g.t0) / 20;
    if (g.state === "waiting") {
      const h = Math.max(0, Math.ceil(3 * (1 - secs / (R.PATIENCE * extra("patience", 1)))));
      if (h !== g.hearts) {
        g.hearts = h;
        setTag(g, `§f${g.order}\n${hearts(h)}`);
        if (h > 0) particle(e.dimension, "minecraft:basic_smoke_particle", { x: e.location.x, y: e.location.y + 1.5, z: e.location.z });
      }
      if (h <= 0) {
        setPose(g, "sad");
        leave(g, "gone");
      }
    } else if (g.state === "eating" && secs >= R.EAT) {
      const mood = g.pay.stars >= 3 ? "happy" : g.pay.stars === 2 ? "fine" : "poor";
      g.state = "cheering";
      g.t0 = t;
      g.mood = mood;
      setPose(g, mood === "happy" ? "happy" : mood === "fine" ? "sit" : "sad", 0);
      setTag(g, `${mood === "poor" ? "§7" : "§a"}${line(mood, g.dish)}`);
      if (mood === "happy") particle(e.dimension, "minecraft:heart_particle", { x: e.location.x, y: e.location.y + 1.6, z: e.location.z });
    } else if (g.state === "cheering" && secs >= R.CHEER) leave(g, g.mood);
    else if ((g.state === "coming" || g.state === "leaving") && !g.walk) g.state === "coming" ? sit(g) : removeGuest(g);
  }
  if (open && someone && t >= nextGuest && guests.filter((g) => g.state !== "leaving").length < Math.min(R.MOST + extra("more", 0), allSeats().length)) {
    newGuest();
    nextGuest = t + Math.round(rand(R.EVERY[0], R.EVERY[1]) * 20 * extra("every", 1));
  }
}
system.runInterval(() => {
  try {
    checkGuests();
  } catch (e) {
    console.warn(`[ocean] restaurant: ${e}`);
  }
}, 20);

// ---- things left behind (a reload, a crash): customers nobody knows, food on no station
function sweep() {
  let n = 0;
  try {
    const known = new Set(guests.map((g) => g.eid));
    for (const e of OW().getEntities({ type: CUSTOMER })) {
      if (known.has(e.id)) continue;
      e.remove();
      n++;
    }
    const foods = new Set([...stations.values()].map((st) => st.food));
    for (const e of OW().getEntities({ type: FOOD_MOB })) {
      if (foods.has(e.id)) continue;
      e.remove();
      n++;
    }
  } catch {}
  return n;
}
system.runInterval(sweep, 100);

// ------------------------------------------------------------------------------- taps
const TAPS = { rack: tapRack, board: tapBoard, grill: tapGrill, bread: tapBread, pot: tapPot, sign: tapSign };
for (const [kind, fn] of Object.entries(TAPS)) world.beforeEvents.playerInteractWithBlock.subscribe(onTap(STATIONS[kind], fn));

const tapped = new Map(); // player id -> tick (one tap, not one for every tick the button is held)
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const id = ev.target?.typeId;
  if (id !== CUSTOMER && id !== FOOD_MOB) return;
  ev.cancel = true;
  const { player, target } = ev;
  if (now() - (tapped.get(player.id) ?? -99) < 6) return;
  tapped.set(player.id, now());
  system.run(() => {
    try {
      if (!player.isValid || !target.isValid) return;
      if (id === CUSTOMER) {
        const g = guests.find((q) => q.eid === target.id);
        if (g) serve(player, g);
        return;
      }
      // the food on a station: the same as tapping the station under it
      const st = [...stations.values()].find((q) => q.food === target.id);
      const block = st && blockAt(OW(), st.pos);
      if (block && KIND_OF[block.typeId] === st.kind) TAPS[st.kind](player, block);
    } catch (e) {
      console.warn(`[ocean] restaurant tap: ${e}`);
    }
  });
});

// (the customer's own "interact" also tells us about a tap, in case the event above did not come first)
world.afterEvents.dataDrivenEntityTrigger.subscribe(
  (ev) => {
    const mob = ev.entity;
    if (mob?.typeId !== CUSTOMER) return;
    const g = guests.find((q) => q.eid === mob.id);
    const player = mob.dimension.getPlayers({ location: mob.location, maxDistance: 8, closest: 1 })[0];
    if (!g || !player || now() - (tapped.get(player.id) ?? -99) < 6) return;
    tapped.set(player.id, now());
    system.run(() => serve(player, g));
  },
  { eventTypes: ["ocean:customer_tapped"] }
);

// ------------------------------------------------------------------------------- for tests and grown-ups
function stationView(st) {
  const out = { kind: st.kind, pos: st.pos, stage: st.stage, fish: st.fish ?? st.data?.f ?? null, food: !!entityById(st.food) };
  const e = entityById(st.food);
  if (e) {
    out.at = [e.location.x, e.location.y, e.location.z].map((v) => Math.round(v * 1000) / 1000);
    out.props = {};
    for (const k of ["shape", "tint", "flat", "peel", "cook", "flips", "bun", "slide", "spin"]) {
      try {
        out.props[k] = e.getProperty(`ocean:${k}`);
      } catch {}
    }
  }
  if (st.kind === "board") Object.assign(out, { flat: st.flat, peel: st.peel, hits: st.hits, meter: meterAt(st), peeling: st.peeling });
  if (st.kind === "grill") Object.assign(out, { side: st.side, secs: grillTime(st), state: grillState(st), sides: st.sides });
  if (st.kind === "bread") Object.assign(out, { slide: st.stage === "bun" ? bunAt(st) : null });
  if (st.kind === "pot") Object.assign(out, { turns: (st.turned ?? 0) / TAU });
  return out;
}

addDebug("restaurant", () => ({
  has: hasRestaurant(),
  open,
  stats: D(),
  tick: now(),
  guests: guests.map((g) => {
    const e = guestMob(g);
    return {
      no: g.no, seat: g.seat, dish: g.dish.key, state: g.state, hearts: g.hearts ?? null, walking: !!g.walk, look: g.look, pay: g.pay ?? null,
      at: e ? [e.location.x, e.location.y, e.location.z].map((v) => Math.round(v * 100) / 100) : null,
      yaw: e ? Math.round(e.getRotation().y) : null,
      tag: e?.nameTag ?? null,
      pose: e ? e.getProperty("ocean:pose") : null,
      food: e ? e.getProperty("ocean:food") : null,
    };
  }),
  stations: [...stations.values()].map(stationView),
}));

/** The block of one of the restaurant's own stations ("board", "grill", ... or "sign"). */
function planBlock(kind) {
  if (!shackSite()) return undefined;
  if (kind === "sign") return blockAt(OW(), cell(PLAN.sign[0], PLAN.sign[2]));
  const p = PLAN.stations[STATIONS[kind]?.split(":")[1]];
  return p ? blockAt(OW(), cell(p[0], p[2])) : undefined;
}

addDebugCommand("restaurant", (player, words) => {
  const [what, a, b, c] = words;
  if (what === "open" || what === "close") return reply(setOpen(what === "open", player));
  if (what === "set") {
    if (a in R) R[a] = b.includes(",") ? b.split(",").map(Number) : Number(b);
    return reply(R);
  }
  if (what === "guest") {
    const g = newGuest(a);
    return reply(typeof g === "string" ? { ok: false, why: g } : { ok: true, no: g.no, seat: g.seat, dish: g.dish.key });
  }
  if (what === "arrival") return reply(shackSite() ? { from: arrival(), seats: allSeats().map((_, i) => seatOf(i)) } : null);
  if (what === "sweep") return reply(sweep());
  if (what === "serve") {
    const g = guests.find((q) => q.no === Number(a)) ?? guests[0];
    return reply(g && player ? serve(player, g) : null);
  }
  if (what === "wait") {
    // wait <no> <seconds>: as if that customer had been waiting (or eating...) that many seconds longer
    const g = guests.find((q) => q.no === Number(a));
    if (g) g.t0 -= Math.round(Number(b) * 20);
    return reply(!!g);
  }
  const block = planBlock(a);
  if (!block) return reply(null);
  if (what === "where") {
    // where <station> [u v]: the station's block, and a spot on its work surface in the world
    const f = frameOf(block, a === "pot" ? POT_TOP : TOP);
    return reply({ block: block.location, type: block.typeId, facing: block.permutation.getState("minecraft:cardinal_direction"), front: { x: block.x + 0.5 - f.depth.x * 1.2, y: block.y, z: block.z + 0.5 - f.depth.z * 1.2 }, point: pointAt(f, Number(b ?? 0.5), Number(c ?? 0.5)) });
  }
  if (!player) return reply(null);
  if (what === "tap") {
    // tap <station>: what a tap on it does (the same code as a real tap)
    const r = TAPS[a]?.(player, block);
    return reply(r instanceof Promise ? "form" : r ?? null);
  }
  if (what === "fish") {
    // fish board <key>: put that catch from the player's bag on the Cutting Board (the menu's button)
    const row = BY_KEY[b];
    return reply(row ? putFish(player, stationAt(block, "board"), block, row) : null);
  }
  if (what === "look") {
    // look <station>: where that player's crosshair is on it now
    return reply(lookPoint(player, frameOf(block, a === "pot" ? POT_TOP : TOP)) ?? null);
  }
  reply(null);
});
