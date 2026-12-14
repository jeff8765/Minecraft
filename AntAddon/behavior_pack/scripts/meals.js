// Picnic food: hamburgers, hot dogs, chicken nuggets, pizza, salad and French fries - and breakfast:
// toast, fried eggs, bacon, sausages, waffles and breakfast croissants - and dinner: spaghetti, roast
// chicken, vegetable soup, mashed potatoes and apple pie.
//
// The meals themselves (what each is worth, how it is crafted or cooked) are the tables in
// tools/ants/meals.py; this file only reads the generated meals_table.js. What happens HERE is the
// picnic: now and then somebody leaves a picnic on the grass near the nest door (the ants:picnic
// block). Bite it or tap it and you get a few meals to carry home to the queen - or to eat yourself.
// Human food is a feast for an ant. A picnic laid out in the morning is a BREAKFAST picnic (only
// breakfast foods in it), one laid out in the evening is a DINNER picnic. Villagers drop breakfast
// foods too (scripts/village.js). mealNow() tells other files which meal it is (scripts/bigpicnic.js).
//
// Saved on the queen:  ants:picnic_t (colony seconds until the next picnic), ants:picnic (JSON: where
//   the waiting picnic is, and breakfast: true for a breakfast picnic, dinner: true for a dinner picnic).
//   Saved on the player:  ants:picnics (how many picnics they have opened).
import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { MEALS, BREAKFAST, DINNER, PICNIC_BLOCK } from "./meals_table.js";
import { tell, actionBar, statusBar, sound, particle, flatLook } from "./util.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { addFoodValues, foodValue, queenOf, nestRecord } from "./colony.js";
import { onColonyTick } from "./jobs.js";
import { raidActive } from "./raids.js";
import { addVillagerDrops } from "./village.js";

// ---- things you can tune -------------------------------------------------------------
// (seconds are colony seconds: the colony only counts time while a player is near the nest)
export const M = {
  FIRST: 300, // seconds until a new colony's very first picnic
  EVERY: 600, // seconds between picnics (lucky food finds come every 180)
  RETRY: 30, // no good spot for a picnic this time: look again after this long
  NEAR: 10, // a picnic is at least this many blocks from the nest door (lucky finds stop at 10)...
  FAR: 18, // ...and at most this many
  UP: 3, // how far above the nest door the ground may be...
  DOWN: 3, // ...and how far below
  TRIES: 12, // spots tried each time
  MEALS_MIN: 3, // a picnic has at least this many meals...
  MEALS_MAX: 5, // ...and at most this many (which ones: the "picnic" column in tools/ants/meals.py)
  POINTER: 32, // an arrow to the waiting picnic shows above your hotbar within this many blocks (0 = never)
  POINTER_FROM: 3, // ...until you are this close
  // a picnic laid out in the morning is a breakfast picnic. Time of day in game ticks: 23000 = 5 in the
  // morning, 0 = 6 o'clock (sunrise), 1000 = 7, 4000 = 10 o'clock, 6000 = noon
  MORNING_FROM: 23000,
  MORNING_TO: 4000,
  // a picnic laid out in the evening is a dinner picnic: from this time (10000 = 4 in the afternoon,
  // 12000 = sunset) right through the night until the morning starts
  DINNER_FROM: 10000,
};
// a picnic is only laid out on open ground like this (never on plants, water, roofs or the nest mound)
const GROUND = new Set(
  ["grass_block", "dirt", "podzol", "mycelium", "moss_block", "dirt_with_roots", "grass_path", "mud", "sand", "red_sand", "gravel", "clay",
    "stone", "granite", "diorite", "andesite", "sandstone", "red_sandstone", "terracotta", "snow_block"].map((n) => "minecraft:" + n),
);
// ---------------------------------------------------------------------------------------

addFoodValues(Object.fromEntries(MEALS.map((m) => [m.id, m.food])));
// (a fried egg can be cooked from the brown and blue eggs too, so they are worth the same as a plain egg)
addFoodValues({ ...Object.fromEntries(BREAKFAST.map((m) => [m.id, m.food])), brown_egg: 4, blue_egg: 4 });
addVillagerDrops(Object.fromEntries(BREAKFAST.filter((m) => m.villager > 0).map((m) => [m.id, m.villager])));
addFoodValues(Object.fromEntries(DINNER.map((m) => [m.id, m.food])));

const BY_ID = Object.fromEntries([...MEALS, ...BREAKFAST, ...DINNER].map((m) => [m.id, m]));
const inHours = (t, from, to) => (from <= to ? t >= from && t < to : t >= from || t < to);
/** Is it morning in the world right now (breakfast time)? */
function isMorning() {
  return inHours(world.getTimeOfDay(), M.MORNING_FROM, M.MORNING_TO);
}
/** Which meal is it in the world right now? "breakfast" (the morning), "dinner" (the evening and the night) or "lunch". */
export function mealNow() {
  const t = world.getTimeOfDay();
  if (inHours(t, M.MORNING_FROM, M.MORNING_TO)) return "breakfast";
  return inHours(t, M.DINNER_FROM, M.MORNING_FROM) ? "dinner" : "lunch";
}
/** The foods of a meal ("breakfast" / "lunch" / "dinner"): the rows of meals_table.js. */
export const mealTable = (meal) => (meal === "breakfast" ? BREAKFAST : meal === "dinner" ? DINNER : MEALS);
const MEAL_WORD = { breakfast: "Breakfast", lunch: "Picnic", dinner: "Dinner" };
const waiting = new Map(); // queen id -> { dim, x, y, z } of her waiting picnic (so nothing here searches every tick)
// (for the debug dump, so tests can see what a player was given, told and shown)
const lastHaul = new Map(); // player id -> what their last picnic had in it
const lastKind = new Map(); // player id -> "lunch", "breakfast" or "dinner": what kind of picnic that was
const lastSaid = new Map(); // player id -> the last chat line from this file
const lastBar = new Map(); // player id -> the last "Picnic time!" line above the hotbar
const lastArrow = new Map(); // player id -> { text, tick } of the last arrow above the hotbar

// ---- small helpers ----------------------------------------------------------------------
function say(player, text) {
  tell(player, text);
  lastSaid.set(player.id, text);
}
const middle = (spot) => ({ x: spot.x + 0.5, y: spot.y, z: spot.z + 0.5 });
function typeAt(dim, p) {
  try {
    return dim.getBlock(p)?.typeId;
  } catch {
    return undefined; // (that part of the world is not loaded right now)
  }
}
function readSpot(queen) {
  try {
    const p = JSON.parse(queen.getDynamicProperty("ants:picnic"));
    return typeof p?.x === "number" ? p : undefined;
  } catch {
    return undefined;
  }
}
function saveSpot(queen, spot) {
  queen.setDynamicProperty("ants:picnic", spot ? JSON.stringify(spot) : undefined);
  if (spot) waiting.set(queen.id, { dim: queen.dimension.id, ...spot });
  else waiting.delete(queen.id);
}
/** Where this queen's picnic is waiting right now, or undefined. Forgets a picnic that somebody opened. */
function picnicOf(queen) {
  const spot = readSpot(queen);
  if (!spot) return undefined;
  const type = typeAt(queen.dimension, spot);
  if (type !== undefined && type !== PICNIC_BLOCK) {
    saveSpot(queen, undefined);
    return undefined;
  }
  if (!waiting.has(queen.id)) waiting.set(queen.id, { dim: queen.dimension.id, ...spot });
  return spot;
}

const SIDES = ["straight ahead", "ahead on your right", "to your right", "behind you on your right", "behind you", "behind you on your left", "to your left", "ahead on your left"];
const ARROWS = ["↑", "↗", "→", "↘", "↓", "↙", "←", "↖"];
/** Which way a spot is from where the player is looking: { far (blocks), side (words), arrow }. */
function wayTo(player, spot) {
  const to = { x: spot.x + 0.5 - player.location.x, z: spot.z + 0.5 - player.location.z };
  const look = flatLook(player);
  const a = Math.atan2(look.x * to.z - look.z * to.x, look.x * to.x + look.z * to.z); // 0 = straight ahead, positive = to your right
  const i = ((Math.round(a / (Math.PI / 4)) % 8) + 8) % 8;
  return { far: Math.round(Math.hypot(to.x, to.z)), side: SIDES[i], arrow: ARROWS[i] };
}
function whereText(player, spot) {
  const way = wayTo(player, spot);
  return way.far <= M.POINTER_FROM ? "right here" : `${way.far} blocks away, ${way.side}`;
}

// ---- laying a picnic out -----------------------------------------------------------------
/** An open spot on the ground M.NEAR to M.FAR blocks from the nest door, or undefined. */
function findSpot(dim, nest) {
  for (let tries = 0; tries < M.TRIES; tries++) {
    const a = Math.random() * Math.PI * 2;
    const r = M.NEAR + Math.random() * (M.FAR - M.NEAR);
    const x = Math.floor(nest.exit.x + 0.5 + Math.cos(a) * r);
    const z = Math.floor(nest.exit.z + 0.5 + Math.sin(a) * r);
    // come down from above through open air: the first thing we land on must be plain ground
    for (let y = nest.exit.y + M.UP; y >= nest.exit.y - M.DOWN; y--) {
      const here = typeAt(dim, { x, y, z });
      const under = typeAt(dim, { x, y: y - 1, z });
      if (here !== "minecraft:air" || under === undefined) break;
      if (under === "minecraft:air") continue;
      if (GROUND.has(under)) return { x, y, z };
      break;
    }
  }
  return undefined;
}

function layOut(dim, spot) {
  try {
    dim.getBlock(spot).setType(PICNIC_BLOCK);
    return true;
  } catch {
    return false;
  }
}

/** A new picnic for this colony (unless one is still waiting). Returns where it is, or undefined. */
function newPicnic(queen, nest) {
  const old = picnicOf(queen);
  if (old) return old;
  const dim = queen.dimension;
  let spot = findSpot(dim, nest);
  if (!spot || !layOut(dim, spot)) return undefined;
  const meal = mealNow();
  const breakfast = meal === "breakfast";
  if (breakfast) spot = { ...spot, breakfast: true };
  else if (meal === "dinner") spot = { ...spot, dinner: true };
  saveSpot(queen, spot);
  for (const player of dim.getPlayers({ location: middle(spot), maxDistance: 64 })) {
    if (breakfast) say(player, `§6A breakfast picnic!§r Somebody left breakfast near your nest: ${whereText(player, spot)}. Bite it open and carry the food home!`);
    else if (meal === "dinner") say(player, `§6A dinner picnic!§r Somebody left dinner near your nest: ${whereText(player, spot)}. Bite it open and carry the food home!`);
    else say(player, `§6A picnic!§r Somebody left a picnic near your nest: ${whereText(player, spot)}. Bite it open and carry the food home!`);
    actionBar(player, breakfast ? "§6A breakfast picnic!§r Look near your nest door." : meal === "dinner" ? "§6A dinner picnic!§r Look near your nest door." : "§6A picnic!§r Look near your nest door.");
    try {
      player.playSound("random.orb", { pitch: 0.8 });
    } catch {}
  }
  return spot;
}

onColonyTick((queen, dt) => {
  const nest = nestRecord(queen);
  if (!nest) return;
  const spot = picnicOf(queen);
  let t = (queen.getDynamicProperty("ants:picnic_t") ?? M.FIRST) - dt;
  if (t <= 0) {
    t = M.EVERY;
    if (spot) {
      // still there from last time: a little reminder, no second picnic
      for (const player of queen.dimension.getPlayers({ location: middle(spot), maxDistance: 64 })) {
        say(player, `§6The picnic is still waiting§r: ${whereText(player, spot)}.`);
      }
    } else if (!newPicnic(queen, nest)) t = M.RETRY;
  }
  queen.setDynamicProperty("ants:picnic_t", t);
});

// a waiting picnic sparkles, and an arrow above the hotbar points to it while you are out on the grass
system.runInterval(() => {
  if (!waiting.size) return;
  for (const [id, spot] of [...waiting]) {
    try {
      const dim = world.getDimension(spot.dim);
      const type = typeAt(dim, spot);
      if (type === undefined) continue;
      if (type !== PICNIC_BLOCK) {
        waiting.delete(id);
        continue;
      }
      for (let i = 0; i < 3; i++) {
        particle(dim, "minecraft:villager_happy", { x: spot.x + 0.2 + Math.random() * 0.6, y: spot.y + 0.7 + i * 0.6, z: spot.z + 0.2 + Math.random() * 0.6 });
      }
      if (M.POINTER <= 0) continue;
      for (const player of dim.getPlayers({ location: middle(spot), maxDistance: M.POINTER })) {
        if (player.location.y < spot.y - 1.5 || raidActive(player)) continue; // (down in the nest, or busy with a raid)
        const way = wayTo(player, spot);
        if (way.far <= M.POINTER_FROM) continue;
        const text = `§6Picnic§r ${way.arrow} ${way.far}`;
        statusBar(player, text);
        lastArrow.set(player.id, { text, tick: system.currentTick });
      }
    } catch (e) {
      console.warn(`[ants] picnic pointer failed: ${e}`);
    }
  }
}, 40);

// ---- opening one ------------------------------------------------------------------------
function pickMeal(table = MEALS) {
  const rows = table.filter((m) => m.picnic > 0);
  let roll = Math.random() * rows.reduce((sum, m) => sum + m.picnic, 0);
  for (const m of rows) {
    roll -= m.picnic;
    if (roll < 0) return m;
  }
  return rows[rows.length - 1];
}

function give(player, typeId, amount) {
  const left = player.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(typeId, amount));
  if (left) player.dimension.spawnItem(left, player.location);
}

const picnicExtras = [];
/**
 * Other files can put one more thing in a picnic: addPicnicExtra((player) => ({ id: item id, name: "Cola" }) or undefined).
 * (drinks.js: a drink, once the colony has its Drink Room.)
 */
export const addPicnicExtra = (fn) => picnicExtras.push(fn);

/** What kind of picnic was laid out at this spot: "breakfast", "lunch" or "dinner"? (One nobody saved, like "picnic here": the meal it is now.) */
function kindAt(dim, spot) {
  for (const w of waiting.values()) {
    if (w.dim === dim.id && w.x === spot.x && w.y === spot.y && w.z === spot.z) return w.breakfast === true ? "breakfast" : w.dinner === true ? "dinner" : "lunch";
  }
  return mealNow();
}

/** The player opened a picnic (the block is already gone): hand over the meals. Returns {item id: how many}. */
function openPicnic(player, spot) {
  const kind = kindAt(player.dimension, spot);
  const count = M.MEALS_MIN + Math.floor(Math.random() * (M.MEALS_MAX - M.MEALS_MIN + 1));
  const haul = {};
  for (let i = 0; i < count; i++) {
    const m = pickMeal(mealTable(kind));
    haul[m.id] = (haul[m.id] ?? 0) + 1;
  }
  for (const [id, n] of Object.entries(haul)) give(player, id, n);
  lastHaul.set(player.id, haul);
  lastKind.set(player.id, kind);
  const list = Object.entries(haul).map(([id, n]) => (n > 1 ? `${n} x ${BY_ID[id].name}` : BY_ID[id].name)).join(", ");
  let also = "";
  for (const fn of picnicExtras) {
    try {
      const extra = fn(player);
      if (extra?.id) {
        give(player, extra.id, 1);
        also += ` And a drink: ${extra.name ?? "a surprise"}!`;
      }
    } catch {}
  }
  const line = `§6${MEAL_WORD[kind]} time!§r You found ${list}.${also}`;
  actionBar(player, line);
  lastBar.set(player.id, line);
  const opened = (player.getDynamicProperty("ants:picnics") ?? 0) + 1;
  player.setDynamicProperty("ants:picnics", opened);
  if (opened === 1) say(player, "§6Picnic time!§r People food is a feast for an ant. Give it to your queen or the food pile - or have a bite yourself.");
  sound(player, "random.pop", { pitch: 1.2 });
  for (let i = 0; i < 4; i++) {
    particle(player.dimension, "minecraft:heart_particle", { x: spot.x + 0.2 + Math.random() * 0.6, y: spot.y + 0.4 + Math.random() * 0.5, z: spot.z + 0.2 + Math.random() * 0.6 });
  }
  return haul;
}

// biting it open...
world.afterEvents.playerBreakBlock.subscribe((ev) => {
  if (ev.brokenBlockPermutation.type.id !== PICNIC_BLOCK) return;
  try {
    openPicnic(ev.player, ev.block.location);
  } catch (e) {
    console.warn(`[ants] picnic failed: ${e}`);
  }
});

// ...or tapping it
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.typeId !== PICNIC_BLOCK) return;
  ev.cancel = true; // (so the food in your hand is not eaten)
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (!player.isValid || block.typeId !== PICNIC_BLOCK) return;
      const spot = block.location;
      block.setType("minecraft:air");
      openPicnic(player, spot);
    } catch (e) {
      console.warn(`[ants] picnic tap failed: ${e}`);
    }
  });
});

// ---- the guide's Picnic food page ---------------------------------------------------------
async function mealPage(player, m, back = foodPage) {
  const morning = BREAKFAST.includes(m);
  const evening = DINNER.includes(m);
  const make = m.cook?.length
    ? `§lCook it:§r put ${m.cook.length > 1 ? `an egg (${m.cook.join(", ")})` : m.cook[0]} in a furnace or a smoker, or on a campfire.`
    : `§lMake it:§r ${m.madeFrom.join(" + ")}` + (m.makes > 1 ? ` (makes ${m.makes})` : "") + ".";
  const more = morning ? "Or look for a picnic in the morning, or near villagers!" : evening ? "Or look for a picnic in the evening, or a Big Picnic at dinner time!" : "Or look for a picnic near your nest!";
  const form = new MessageFormData()
    .title(m.name)
    .body(`Worth §l${m.food} food§r to your colony.\n\nIf you eat it yourself it fills ${m.hunger / 2} drumsticks.\n\n${make}\n\n${more}`)
    .button1("OK")
    .button2("Back");
  const res = await form.show(player);
  if (!res.canceled && res.selection === 1) await back(player);
}

async function breakfastPage(player) {
  const form = new ActionFormData()
    .title("Breakfast")
    .body(
      "Toast, fried eggs, bacon, sausages and waffles! Cook bread or an egg in a furnace, slice up a cooked porkchop, " +
        "mix wheat and an egg into waffles, " +
        "or find breakfast: a picnic in the morning is a §6breakfast picnic§r, and villagers drop breakfast too.\n\nTap one to read about it.",
    );
  for (const m of BREAKFAST) form.button(`${m.name}\n§8${m.food} food`, `textures/ants/items/${m.key}`);
  const res = await form.show(player);
  if (res.canceled || res.selection === undefined) return;
  await mealPage(player, BREAKFAST[res.selection], breakfastPage);
}

async function dinnerPage(player) {
  const form = new ActionFormData()
    .title("Dinner")
    .body(
      "Spaghetti, roast chicken, vegetable soup, mashed potatoes and apple pie! Make them at a crafting table, " +
        "or find dinner: a picnic in the evening is a §6dinner picnic§r, and the plates of a Big Picnic hold dinner from the afternoon on.\n\nTap one to read about it.",
    );
  for (const m of DINNER) form.button(`${m.name}\n§8${m.food} food`, `textures/ants/items/${m.key}`);
  const res = await form.show(player);
  if (res.canceled || res.selection === undefined) return;
  await mealPage(player, DINNER[res.selection], dinnerPage);
}

async function foodPage(player) {
  const queen = queenOf(player);
  const spot = queen && picnicOf(queen);
  const form = new ActionFormData()
    .title("Picnic food")
    .body(
      (spot ? `§6A picnic is waiting§r: ${whereText(player, spot)}!` : "Now and then somebody leaves a picnic near your nest door. Bite it open!") +
        "\n\nPeople food is a feast for an ant. Tap a meal to read about it.",
    );
  for (const m of MEALS) form.button(`${m.name}\n§8${m.food} food`, `textures/ants/items/${m.key}`);
  const res = await form.show(player);
  if (res.canceled || res.selection === undefined) return;
  await mealPage(player, MEALS[res.selection]);
}

addGuideButton({
  label: "Picnic food",
  icon: "textures/ants/items/hamburger",
  run: (player) => foodPage(player).catch((e) => console.warn(`[ants] picnic food page failed: ${e}`)),
});
addGuideButton({
  label: "Breakfast",
  icon: "textures/ants/items/toast",
  run: (player) => breakfastPage(player).catch((e) => console.warn(`[ants] breakfast page failed: ${e}`)),
});
addGuideButton({
  label: "Dinner",
  icon: "textures/ants/items/roast_chicken",
  run: (player) => dinnerPage(player).catch((e) => console.warn(`[ants] dinner page failed: ${e}`)),
});

// ---- commands -------------------------------------------------------------------------------
// /scriptevent ants:picnic            lay a picnic out near your nest right now (or say where the waiting one is)
// /scriptevent ants:picnic here       put a picnic at your feet (no colony needed)
// /scriptevent ants:picnic meals      one of every meal
// /scriptevent ants:picnic breakfast  one of every breakfast food
// /scriptevent ants:picnic dinner     one of every dinner food
// /scriptevent ants:picnic info       where the picnic is and when the next one comes
// /scriptevent ants:picnic menu       open the guide's Picnic food page (menu breakfast / menu dinner: those pages)
addCommand("picnic", (player, words) => {
  if (words[0] === "meals") {
    for (const m of MEALS) give(player, m.id, 1);
    return;
  }
  if (words[0] === "breakfast") {
    for (const m of BREAKFAST) give(player, m.id, 1);
    return;
  }
  if (words[0] === "dinner") {
    for (const m of DINNER) give(player, m.id, 1);
    return;
  }
  if (words[0] === "menu") {
    (words[1] === "breakfast" ? breakfastPage(player) : words[1] === "dinner" ? dinnerPage(player) : foodPage(player)).catch((e) => console.warn(`[ants] picnic food page failed: ${e}`));
    return;
  }
  if (words[0] === "here") {
    const spot = { x: Math.floor(player.location.x), y: Math.floor(player.location.y + 0.01), z: Math.floor(player.location.z) };
    tell(player, typeAt(player.dimension, spot) === "minecraft:air" && layOut(player.dimension, spot) ? "A picnic, right at your feet." : "§eNo room for a picnic right here.");
    return;
  }
  const queen = queenOf(player);
  const nest = queen && nestRecord(queen);
  if (!nest) {
    tell(player, "Your queen is not near. (Try: /scriptevent ants:picnic here)");
    return;
  }
  if (words[0] === "info") {
    const spot = picnicOf(queen);
    const t = Math.round(queen.getDynamicProperty("ants:picnic_t") ?? M.FIRST);
    tell(player, (spot ? `A picnic is waiting: ${whereText(player, spot)}.` : "No picnic right now.") + ` Next one in ${t} colony seconds.`);
    return;
  }
  const had = picnicOf(queen);
  const spot = had ?? newPicnic(queen, nest);
  if (had) tell(player, `A picnic is already waiting: ${whereText(player, had)}.`);
  else if (!spot) tell(player, "§eNo open ground for a picnic near the nest door. Try again.");
});

// /scriptevent ants:debug picnic <NAME> <number>    change one of the M numbers above until the world is closed
addDebugCommand("picnic", (player, words) => {
  if (words[0] in M && Number.isFinite(Number(words[1]))) M[words[0]] = Number(words[1]);
});

addDebug("meals", (player) => {
  const queen = queenOf(player);
  const spot = queen ? picnicOf(queen) : undefined;
  return {
    values: Object.fromEntries(MEALS.map((m) => [m.key, foodValue(new ItemStack(m.id, 1))])), M,
    breakfast: Object.fromEntries(BREAKFAST.map((m) => [m.key, foodValue(new ItemStack(m.id, 1))])), morning: isMorning(), kind: lastKind.get(player.id) ?? null,
    dinner: Object.fromEntries(DINNER.map((m) => [m.key, foodValue(new ItemStack(m.id, 1))])), meal: mealNow(),
    picnic: spot ?? null, picnic_t: queen ? (queen.getDynamicProperty("ants:picnic_t") ?? M.FIRST) : null,
    where: spot ? whereText(player, spot) : null, pointing: spot ? waiting.has(queen.id) : false,
    opened: player.getDynamicProperty("ants:picnics") ?? 0, last: lastHaul.get(player.id) ?? null, said: lastSaid.get(player.id) ?? null, bar: lastBar.get(player.id) ?? null,
    arrow: system.currentTick - (lastArrow.get(player.id)?.tick ?? -999) <= 60 ? lastArrow.get(player.id).text : null,
  };
});
