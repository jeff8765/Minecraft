// Drinks and the Drink Room.
//
// The Drink Room is a colony upgrade in the Ant Shop ("For the colony"; the price is in
// tools/ants/shop.py). When it is bought the ants dig one more room next to the food store and put a
// Drink Cooler in it. The cooler is where you KEEP your drinks: tap it while holding a drink and the
// whole stack goes in; tap it with anything else and pick which drink to take out. Nothing turns up in
// it by itself: drinks come from crafting (the fruit juices), villagers, picnics and the Burger Bar.
//
// The table of drinks (names, boosts, what each is worth) is tools/ants/drinks.py.
//
// Other files ask two things (villager food drops, picnics...):
//   drinkRoomUnlocked(playerOrQueen)   has that colony bought the Drink Room?
//   randomDrink()                      the item id of a drink, e.g. "ants:cola"
//
// Saved on the queen:  ants:drink_room (JSON: where the room is), ants:drinks (JSON {key: how many} of
//   the drinks kept in the cooler; an older save has a list of keys there, read the same way),
//   ants:drink_stuck
// Saved on the player: ants:drink_room (the id of the queen whose Drink Room they unlocked, so the
//   answer is known far away from the nest)
import { world, system, BlockPermutation, BlockVolume, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { DRINKS, COOLER, COOLER_SHOWS, UPGRADE_KEY } from "./drinks_table.js";
import { CURRENCY, UPGRADE_BY_KEY } from "./shop_table.js";
import { actionBar, tell, sound, particle, effect } from "./util.js";
import { addFoodValues, nestRecord, queenOf, hasColony, nestWall, isNestWall, addNestShells } from "./colony.js";
import { onColonyTick } from "./jobs.js";
import { colonyLevel, setUpgradeLevel, onUpgrade, openShop, priceFor } from "./shop.js";
import { addGuideButton } from "./menu.js";
import { addVillagerExtra } from "./village.js";
import { addPicnicExtra } from "./meals.js";
import { offerSoda } from "./restaurants.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";

// ---- things you can tune ----------------------------------------------------------------
export const D = {
  HOLDS: 64, // how many drinks the cooler keeps, all kinds together (4 full stacks)
  // "drink drops": what else changes once the Drink Room is unlocked
  VILLAGER_DRINK: 0.25, // part of a villager's food drops that are a drink instead (0 = never)
  PICNIC_DRINK: 1, // chance that a picnic has a drink in it as well (1 = always)
  SODA: "ants:cola", // what the Burger Bar's soda machine pours
};
// (the walls are whatever the rest of the nest is walled with right now: nestWall in colony.js)
const LAMP = "minecraft:ochre_froglight";
const FLOOR = "minecraft:light_blue_terracotta"; // so you can see at once that this room is special
// Where the room may go, best first. Each is a direction out of the food store, in the nest's own
// words (colony.js buildNest): f = towards the stairs, r = to the right. The first spot that has
// nothing of yours in it (no chests, none of the colony's own blocks) is used.
const SPOTS = [
  { f: 0, r: 1 }, // behind the food store, away from the queen
  { f: 1, r: 0 }, // on the food store's stairs side
  { f: -1, r: 0 }, // on the food store's rubbish-room side
];
// ---------------------------------------------------------------------------------------

const BY_ITEM = Object.fromEntries(DRINKS.map((d) => [d.item, d]));
const BY_KEY = Object.fromEntries(DRINKS.map((d) => [d.key, d]));
const TOTAL_WEIGHT = DRINKS.reduce((sum, d) => sum + d.weight, 0);

addFoodValues(Object.fromEntries(DRINKS.map((d) => [d.item, d.food])));

// ---- small helpers ----------------------------------------------------------------------
const json = (text, fallback) => {
  try {
    return typeof text === "string" ? JSON.parse(text) : fallback;
  } catch {
    return fallback;
  }
};
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
}
const same = (a, b) => a.x === b.x && a.y === b.y && a.z === b.z;
const inventory = (player) => player.getComponent("minecraft:inventory")?.container;
function give(player, typeId, amount = 1) {
  const left = inventory(player)?.addItem(new ItemStack(typeId, amount));
  if (left) player.dimension.spawnItem(left, player.location);
}
function pickDrink() {
  let roll = Math.random() * TOTAL_WEIGHT;
  for (const d of DRINKS) {
    roll -= d.weight;
    if (roll < 0) return d;
  }
  return DRINKS[0];
}
const price = () => UPGRADE_BY_KEY[UPGRADE_KEY]?.levels[0]?.price ?? 0;
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

// ---- what other files ask -----------------------------------------------------------------
/** The item id of a drink, picked by the "weight" numbers in drinks.py (cola and juice turn up most). */
export const randomDrink = () => pickDrink().item;

/**
 * Has this colony bought the Drink Room? Pass a player (their own colony), a queen, or a colony ant.
 * For a player it also works far away from the nest. Never throws; false when there is no colony.
 */
export function drinkRoomUnlocked(who) {
  try {
    if (!who?.isValid) return false;
    if (who.typeId === "ants:queen") return colonyLevel(who, UPGRADE_KEY) > 0;
    if (who.typeId === "ants:ant") {
      const id = who.getDynamicProperty("ants:queen");
      const queen = typeof id === "string" ? world.getEntity(id) : undefined;
      return !!queen?.isValid && colonyLevel(queen, UPGRADE_KEY) > 0;
    }
    const queen = queenOf(who);
    if (queen) return colonyLevel(queen, UPGRADE_KEY) > 0;
    // the queen is too far away to ask: what the player remembers (see remember)
    const id = who.getDynamicProperty("ants:queen_id");
    return typeof id === "string" && who.getDynamicProperty("ants:drink_room") === id;
  } catch {
    return false;
  }
}

/** The owner remembers whether THIS queen's Drink Room is unlocked. */
function remember(player, queen, unlocked) {
  try {
    const now = player.getDynamicProperty("ants:drink_room");
    if (unlocked && now !== queen.id) player.setDynamicProperty("ants:drink_room", queen.id);
    else if (!unlocked && now !== undefined) player.setDynamicProperty("ants:drink_room", undefined);
  } catch {}
}

// ---- digging the room -----------------------------------------------------------------------
// Words used here: the room hangs on the food store. T counts cells from the food pile outwards
// (the pile is 0, the food store's wall is 2, the room's floor is 3 to 5, its far wall is 6) and
// SIDE counts left and right of that line (-1 to 1 is floor, -2 and 2 are walls).
function cells(nest, spot) {
  const dx = spot.f * nest.f.x + spot.r * nest.r.x;
  const dz = spot.f * nest.f.z + spot.r * nest.r.z;
  return (t, side, up = 0) => ({ x: nest.pile.x + t * dx - side * dz, y: nest.pile.y + up, z: nest.pile.z + t * dz + side * dx });
}

/** "ok", "blocked" (something of yours is in the way) or "wait" (that part of the world is not loaded). */
function look(dim, nest, spot) {
  const at = cells(nest, spot);
  for (const up of [0, 1]) if (!blockAt(dim, at(2, 0, up))) return "wait";
  let found = "ok";
  for (let t = 3; t <= 6; t++) {
    for (let side = -2; side <= 2; side++) {
      for (let up = -1; up <= 3; up++) {
        const block = blockAt(dim, at(t, side, up));
        if (!block) return "wait";
        let mine = block.typeId.startsWith("ants:") && !isNestWall(block.typeId); // (a prize wall of the nest is no reason to stop)
        try {
          if (block.getComponent("minecraft:inventory")) mine = true; // a chest, a barrel, a furnace...
        } catch {}
        if (mine) found = "blocked";
      }
    }
  }
  return found;
}

function fill(dim, a, b, type) {
  dim.fillBlocks(new BlockVolume(a, b), type);
}

/** Dig the room at this spot. The only blocks of the old nest it changes are the two of the doorway. */
function dig(dim, nest, spot, number, wall) {
  const at = cells(nest, spot);
  fill(dim, at(3, -2, -1), at(6, 2, 3), wall); // a solid shell first, so sand, water and caves can't spill in
  fill(dim, at(3, -1, -1), at(5, 1, -1), FLOOR);
  fill(dim, at(3, -1, 0), at(5, 1, 2), "minecraft:air"); // the room
  fill(dim, at(2, 0, 0), at(2, 0, 1), "minecraft:air"); // the doorway, through the food store's wall
  fill(dim, at(4, 0, 3), at(4, 0, 3), LAMP);
  return { spot: number, door: at(2, 0), mid: at(4, 0), cooler: at(5, 0), lamp: at(4, 0, 3) };
}

const roomOf = (queen) => json(queen.getDynamicProperty("ants:drink_room"));
// (the room's walls are part of the nest: when the nest's walls turn to gold, these do too)
addNestShells((queen) => {
  const mid = roomOf(queen)?.mid;
  return mid ? [[{ x: mid.x - 2, y: mid.y - 1, z: mid.z - 2 }, { x: mid.x + 2, y: mid.y + 3, z: mid.z + 2 }]] : [];
});

/** What is kept in the cooler: {key: how many}, only real drinks, only counts above 0. */
function storedIn(queen) {
  const raw = json(queen.getDynamicProperty("ants:drinks"), {});
  const out = {};
  if (Array.isArray(raw)) {
    for (const key of raw) if (key in BY_KEY) out[key] = (out[key] ?? 0) + 1; // (an older save: the drinks that were waiting)
  } else if (raw && typeof raw === "object") {
    for (const [key, n] of Object.entries(raw)) if (key in BY_KEY && Number.isInteger(n) && n > 0) out[key] = n;
  }
  return out;
}
const total = (stored) => Object.values(stored).reduce((sum, n) => sum + n, 0);

function setStored(queen, room, stored) {
  const clean = {};
  for (const d of DRINKS) if (stored[d.key] > 0) clean[d.key] = stored[d.key]; // (kept in the order of drinks.py)
  queen.setDynamicProperty("ants:drinks", JSON.stringify(clean));
  showCooler(queen, room, total(clean));
}

/** Make the cooler block match the number of drinks kept (also puts it back if it went missing). */
function showCooler(queen, room, count) {
  const block = blockAt(queen.dimension, room.cooler);
  if (!block) return; // not loaded
  const shows = Math.min(COOLER_SHOWS, count);
  try {
    if (block.typeId !== COOLER || block.permutation.getState("ants:drinks") !== shows) {
      block.setPermutation(BlockPermutation.resolve(COOLER, { "ants:drinks": shows }));
    }
  } catch (e) {
    console.warn(`[ants] drink cooler: ${e}`);
  }
}

/**
 * The colony's Drink Room: where it is ({door, mid, cooler, lamp}), digging it first if the colony
 * has none yet. undefined when it can't be dug right now (it is tried again on the next colony tick).
 */
function ensureRoom(queen, owner) {
  let room = roomOf(queen);
  if (!room) {
    const nest = nestRecord(queen);
    if (!nest) return undefined;
    const dim = queen.dimension;
    let state = "blocked";
    for (let i = 0; i < SPOTS.length && !room; i++) {
      state = look(dim, nest, SPOTS[i]);
      if (state === "wait") return undefined;
      if (state !== "ok") continue;
      try {
        room = dig(dim, nest, SPOTS[i], i, nestWall(queen));
      } catch (e) {
        console.warn(`[ants] digging the drink room failed: ${e}`);
        return undefined;
      }
    }
    if (!room) {
      if (owner && !queen.getDynamicProperty("ants:drink_stuck")) {
        queen.setDynamicProperty("ants:drink_stuck", true);
        tell(owner, "§eYour ants can't find a place for the Drink Room.§r Move your chests away from the walls of the food store and they will try again.");
      }
      return undefined;
    }
    queen.setDynamicProperty("ants:drink_stuck", undefined);
    queen.setDynamicProperty("ants:drink_room", JSON.stringify(room));
    const mid = { x: room.mid.x + 0.5, y: room.mid.y + 0.5, z: room.mid.z + 0.5 };
    sound({ dimension: dim, location: mid }, "dig.gravel", { pitch: 0.8 });
    for (let i = 0; i < 6; i++) particle(dim, "minecraft:villager_happy", { x: mid.x + Math.random() * 2 - 1, y: mid.y + Math.random(), z: mid.z + Math.random() * 2 - 1 });
    if (owner) tell(owner, `§bYour ants dug a Drink Room!§r Walk through the food store to find it. Tap the §lDrink Cooler§r while holding a drink to keep it there (it holds ${D.HOLDS}).`);
  }
  showCooler(queen, room, total(storedIn(queen)));
  return room;
}

// the moment the upgrade is bought (or set by a command)
onUpgrade((player, key, level) => {
  if (key !== UPGRADE_KEY) return;
  const queen = queenOf(player);
  if (!queen) return;
  remember(player, queen, level > 0);
  if (level > 0) ensureRoom(queen, player);
});

onColonyTick((queen, dt, ants, owner) => {
  const unlocked = colonyLevel(queen, UPGRADE_KEY) > 0;
  if (owner) remember(owner, queen, unlocked);
  if (!unlocked) return;
  ensureRoom(queen, owner); // (also digs the room if buying it could not: the queen was in an unloaded place)
  if (queen.getDynamicProperty("ants:drink_t") !== undefined) queen.setDynamicProperty("ants:drink_t", undefined); // (the old drink clock)
});

// ---- putting drinks in, taking them out ---------------------------------------------------------
/** Put up to `amount` of one drink into the cooler. Returns how many went in (0 when it is full). */
function putIn(queen, room, key, amount) {
  const stored = storedIn(queen);
  const n = Math.max(0, Math.min(amount, D.HOLDS - total(stored)));
  if (n > 0) {
    stored[key] = (stored[key] ?? 0) + n;
    setStored(queen, room, stored);
    sound({ dimension: queen.dimension, location: room.cooler }, "random.pop", { pitch: 1.2, volume: 0.6 });
  }
  return n;
}

/** The player puts the drinks in one slot of their pockets into the cooler. Returns how many went in. */
function putSlot(player, queen, room, slot) {
  const pockets = inventory(player);
  const item = pockets?.getItem(slot);
  const drink = item && BY_ITEM[item.typeId];
  if (!drink) return 0;
  const n = putIn(queen, room, drink.key, item.amount);
  if (n >= item.amount) pockets.setItem(slot, undefined);
  else if (n > 0) {
    item.amount -= n;
    pockets.setItem(slot, item);
  }
  return n;
}

/** Every drink the player carries goes in, as far as there is room. Returns how many went in. */
function putAll(player, queen, room) {
  const pockets = inventory(player);
  let n = 0;
  for (let slot = 0; slot < (pockets?.size ?? 0); slot++) n += putSlot(player, queen, room, slot);
  return n;
}

const fullNote = (queen) => (total(storedIn(queen)) >= D.HOLDS ? ` §7(the cooler is full: ${D.HOLDS})` : "");

function saidPut(player, queen, n, what) {
  if (n > 0) actionBar(player, `§bYou put ${what} in the Drink Cooler.§r ${total(storedIn(queen))} kept.${fullNote(queen)}`);
  else actionBar(player, `§eThe Drink Cooler is full!§r It keeps ${D.HOLDS} drinks. Take some out first.`);
}

/** The player takes one drink of this kind out of the cooler. Returns its row, or undefined if there is none. */
function takeOut(player, queen, room, key) {
  const stored = storedIn(queen);
  if (!(stored[key] > 0)) return undefined;
  stored[key] -= 1;
  setStored(queen, room, stored);
  give(player, BY_KEY[key].item);
  sound(player, "random.pop", { pitch: 0.9 });
  return BY_KEY[key];
}

/** The colony whose Drink Cooler this block is. */
function queenOfCooler(block) {
  try {
    for (const queen of block.dimension.getEntities({ type: "ants:queen", location: block.location, maxDistance: 32 })) {
      const room = roomOf(queen);
      if (room && same(room.cooler, block.location)) return queen;
    }
  } catch {}
  return undefined;
}

function carriesDrinks(player) {
  const pockets = inventory(player);
  for (let slot = 0; slot < (pockets?.size ?? 0); slot++) if (BY_ITEM[pockets.getItem(slot)?.typeId]) return true;
  return false;
}

/** The cooler's menu: one button per kind kept (take one), and "put in all my drinks". */
async function coolerMenu(player, queen, room) {
  const stored = storedIn(queen);
  const kinds = DRINKS.filter((d) => stored[d.key] > 0);
  const canPut = carriesDrinks(player);
  if (!kinds.length && !canPut) {
    actionBar(player, "§7The Drink Cooler is empty. Tap it while holding a drink to keep it here.");
    return;
  }
  const form = new ActionFormData()
    .title("Drink Cooler")
    .body(kinds.length ? `${total(stored)} of ${D.HOLDS} drinks kept here. Pick one to take it out.` : "The cooler is empty.");
  const buttons = [];
  for (const d of kinds) {
    form.button(`${d.name} x${stored[d.key]}\n§7${d.about}`, d.icon);
    buttons.push(() => {
      const took = takeOut(player, queen, room, d.key);
      if (took) actionBar(player, `§bYou took ${took.name}!§r Drink it, or carry it to the food pile.`);
      return true; // (show the menu again, so you can take more)
    });
  }
  if (canPut) {
    form.button("Put in all my drinks", "textures/ants/items/drink_cola");
    buttons.push(() => {
      saidPut(player, queen, putAll(player, queen, room), "your drinks");
      return false;
    });
  }
  form.button("Done");
  let res;
  try {
    res = await form.show(player);
  } catch {
    return; // (the player left, or can't be shown a menu)
  }
  if (res.canceled || !player.isValid || !queen.isValid) return;
  const again = buttons[res.selection]?.();
  if (again && total(storedIn(queen)) > 0) system.run(() => coolerMenu(player, queen, room).catch((e) => console.warn(`[ants] drink cooler menu failed: ${e}`)));
}

function tapCooler(player, block) {
  const queen = queenOfCooler(block);
  const room = queen && roomOf(queen);
  if (!room) {
    actionBar(player, "§7This cooler is empty. Drinks are kept in a colony's Drink Room.");
    return;
  }
  const slot = player.selectedSlotIndex;
  const held = inventory(player)?.getItem(slot);
  const drink = held && BY_ITEM[held.typeId];
  if (drink) {
    const n = putSlot(player, queen, room, slot);
    saidPut(player, queen, n, n === 1 ? drink.name : `${n} ${drink.name}`);
    return;
  }
  coolerMenu(player, queen, room).catch((e) => console.warn(`[ants] drink cooler menu failed: ${e}`));
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.typeId !== COOLER) return;
  ev.cancel = true; // (so what you hold is not used on it)
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (player.isValid && block.isValid && block.typeId === COOLER) tapCooler(player, block);
    } catch (e) {
      console.warn(`[ants] the drink cooler failed: ${e}`);
    }
  });
});

// ---- drinking -----------------------------------------------------------------------------------
world.afterEvents.itemCompleteUse.subscribe((ev) => {
  const drink = BY_ITEM[ev.itemStack?.typeId];
  if (!drink) return;
  effect(ev.source, drink.effect, drink.seconds * 20, drink.level - 1);
  actionBar(ev.source, `§b${drink.say}`);
  if (drink.key === "cola") sound(ev.source, "random.burp", { pitch: 1.4, volume: 0.7 });
});

// ---- the Ant Guide page ---------------------------------------------------------------------------
async function drinksPage(player) {
  const unlocked = drinkRoomUnlocked(player);
  const top = unlocked
    ? [
        "Your nest has a §lDrink Room§r! Walk through the food store to find it.",
        "",
        `The §lDrink Cooler§r keeps your drinks cool: up to ${D.HOLDS} of them.`,
        "§lTap it while holding a drink§r to put the drinks in. §lTap it with anything else§r to pick a drink to take out.",
      ]
    : [
        `Buy the §lDrink Room§r in the Ant Shop (For the colony). It costs ${priceFor(player, price())} ${CURRENCY}.`,
        "",
        `Your ants dig a new room next to the food store with a Drink Cooler that keeps ${D.HOLDS} drinks. Villagers, picnics and the Burger Bar start to share drinks with you too!`,
      ];
  const madeFrom = (d) => (d.madeFrom?.length ? ` §7Or craft it: ${d.madeFrom.join(" + ")}.§r` : "");
  const lines = DRINKS.map((d) => `§l${d.name}§r: ${d.about} (${d.seconds} seconds). ${d.food} food.${madeFrom(d)}`);
  const form = new ActionFormData()
    .title("Drinks")
    .body([...top, "", "§lDrink§r one any time for a little boost, or carry it home: hold it and tap the food pile or the queen.", "", ...lines].join("\n"));
  const canShop = !unlocked && hasColony(player);
  if (canShop) form.button("Open the Ant Shop", "textures/ants/items/shop");
  form.button("OK");
  const res = await form.show(player);
  if (canShop && !res.canceled && res.selection === 0) openShop(player);
}

addGuideButton({
  label: "Drinks",
  icon: "textures/ants/items/drink_cola",
  run: (player) => drinksPage(player).catch((e) => console.warn(`[ants] drinks page failed: ${e}`)),
});

// ---- commands ---------------------------------------------------------------------------------------
// /scriptevent ants:drinks unlock          the Drink Room for free (stand near your queen)
// /scriptevent ants:drinks lock            take the unlock away again (the room and its drinks stay)
// /scriptevent ants:drinks add [kind] [n]  put n drinks (default 1; no kind = a lucky dip) in the cooler
// /scriptevent ants:drinks take <kind>     take one out, the same as its button in the cooler's menu
// /scriptevent ants:drinks putall          put every drink you carry in, like the menu's button
// /scriptevent ants:drinks give            one of each drink in your pockets
// /scriptevent ants:drinks info            what is going on
addCommand("drinks", (player, words) => {
  const [what, arg, more] = words;
  const queen = queenOf(player);
  if (what === "unlock" || what === "lock") {
    const result = setUpgradeLevel(player, UPGRADE_KEY, what === "unlock" ? 1 : 0);
    if (!result.ok) tell(player, "§cGo home to your queen first.");
    else tell(player, what === "unlock" ? "§7The Drink Room is unlocked." : "§7The Drink Room is locked again.");
  } else if (what === "add" || what === "take" || what === "putall") {
    const room = queen && roomOf(queen);
    if (!room) tell(player, queen ? "§eYour colony has no Drink Room yet." : "Your queen is not near.");
    else if (what === "putall") tell(player, `§7${plural(putAll(player, queen, room), "drink")} went in.`);
    else if (what === "take") {
      const took = takeOut(player, queen, room, arg);
      tell(player, took ? `§7You took ${took.name}.` : `§eThere is no ${arg ?? "(name a drink)"} in the cooler.`);
    } else {
      const drink = BY_KEY[arg] ?? pickDrink();
      const n = putIn(queen, room, drink.key, Math.max(1, Math.floor(Number(more ?? 1)) || 1));
      tell(player, `§7${n} ${drink.name} went in the cooler.${fullNote(queen)}`);
    }
  } else if (what === "give") {
    for (const d of DRINKS) give(player, d.item);
  } else if (what === "info") {
    if (!queen) tell(player, drinkRoomUnlocked(player) ? "Drink Room: unlocked. Your queen is not near." : "Drink Room: not unlocked.");
    else if (!drinkRoomUnlocked(queen)) tell(player, `Drink Room: not unlocked (${priceFor(player, price())} ${CURRENCY} in the Ant Shop).`);
    else {
      const stored = storedIn(queen);
      const names = DRINKS.filter((d) => stored[d.key]).map((d) => `${stored[d.key]} ${d.name}`);
      tell(player, `Drink Room: ${names.length ? names.join(", ") : "no drinks"} in the cooler (${total(stored)} of ${D.HOLDS}).`);
    }
  } else {
    tell(player, "drinks: unlock | lock | add [kind] [n] | take <kind> | putall | give | info");
  }
});

// for tests: /scriptevent ants:debug dset HOLDS 8
addDebugCommand("dset", (player, words) => {
  const [name, raw] = words;
  if (name in D && Number.isFinite(Number(raw))) D[name] = Number(raw);
});
// for tests: /scriptevent ants:debug droom forget    the colony forgets where its Drink Room is (the hole stays)
//            /scriptevent ants:debug droom old cola cola lemonade   an old save: those drinks "waiting" as a list
addDebugCommand("droom", (player, words) => {
  const queen = queenOf(player);
  if (!queen) return;
  if (words[0] === "forget") for (const name of ["drink_room", "drinks", "drink_t", "drink_stuck"]) queen.setDynamicProperty(`ants:${name}`, undefined);
  if (words[0] === "old") {
    queen.setDynamicProperty("ants:drinks", JSON.stringify(words.slice(1)));
    queen.setDynamicProperty("ants:drink_t", 42);
  }
});
addDebug("drinks", (player) => {
  const queen = queenOf(player);
  const picks = {};
  for (let i = 0; i < 200; i++) {
    const id = randomDrink();
    picks[id] = (picks[id] ?? 0) + 1;
  }
  const out = {
    unlocked: drinkRoomUnlocked(player),
    remembered: typeof player.getDynamicProperty("ants:drink_room") === "string" && player.getDynamicProperty("ants:drink_room") === player.getDynamicProperty("ants:queen_id"),
    random: picks, price: price(), D,
  };
  if (!queen) return { ...out, loaded: false };
  const stored = storedIn(queen);
  return {
    ...out, loaded: true, unlocked_queen: drinkRoomUnlocked(queen), room: roomOf(queen) ?? null, stored, total: total(stored),
    old_clock: queen.getDynamicProperty("ants:drink_t") ?? null, stuck: queen.getDynamicProperty("ants:drink_stuck") === true,
  };
});

// ---- drink drops everywhere else, once the Drink Room is unlocked ---------------------------------
// a villager's dropped lunch is sometimes a drink (if a player near it has a Drink Room)...
addVillagerExtra((players) => (Math.random() < D.VILLAGER_DRINK && players.some((p) => drinkRoomUnlocked(p)) ? randomDrink() : undefined));
// ...a picnic has a drink in it...
addPicnicExtra((player) => {
  if (Math.random() >= D.PICNIC_DRINK || !drinkRoomUnlocked(player)) return undefined;
  const item = randomDrink();
  return { id: item, name: BY_ITEM[item]?.name };
});
// ...and the soda machine in a Burger Bar pours.
offerSoda((player) => (drinkRoomUnlocked(player) ? D.SODA : undefined));
