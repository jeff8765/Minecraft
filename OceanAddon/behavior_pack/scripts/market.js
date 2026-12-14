// The Fish Crate: sell your catch for Sand Dollars (shared by everyone at the shack).
//   Tap it holding a fish: that whole stack is sold.  Tap it with anything else: sell everything, or see prices.
// Selling never changes how many fish you have CAUGHT - that is counted when you catch them.
import { world } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { BY_ITEM, RARITY } from "./catch_table.js";
import { CROP_BY_ITEM } from "./farm_table.js";
import { addMoney, marketBonus, me, knownKinds, learnKinds, $ } from "./state.js";
import { tell, actionBar, ding, heldItem } from "./util.js";
import { showForm, onTap, catchIcon } from "./ui.js";
import { addDebugCommand, reply } from "./commands.js";

export const priceOf = (row, amount = 1) => Math.round(row.price * amount * marketBonus());

// Sea plants from the Sea Garden (farm.js, table farm_table.js) sell here too, the Market Stall bonus included. Some
// sell in bunches of `per` (the game's kelp: 4 for 1 Sand Dollar); what is left over of a bunch stays in the bag.
const cropHooks = [];
/** onCropSale((player, row, n) => ...) - after sea plants are sold (farm.js counts the game's kelp with it). */
export const onCropSale = (fn) => cropHooks.push(fn);
/** How many of a stack of sea plants the crate takes (whole bunches) and what they pay: [n, Sand Dollars]. */
export function cropPrice(row, amount) {
  const per = row.per ?? 1;
  const n = Math.floor(amount / per) * per;
  return [n, Math.round((row.price * n * marketBonus()) / per)];
}

/** Sell one bag slot if it holds a catch (or sea plants: they are added to `plants` as [row, n]).
 * Returns [catches, Sand Dollars, sea plants]. */
function sellSlot(bag, i, plants) {
  const it = bag.getItem(i);
  const row = it && BY_ITEM[it.typeId];
  if (!row) return sellPlants(bag, i, it, plants);
  bag.setItem(i, undefined);
  learnKinds([row.key]); // sold: its price is on everyone's price list now (a fish a friend gave you, the crew's...)
  return [it.amount, priceOf(row, it.amount), 0];
}

function sellPlants(bag, i, it, plants) {
  const row = it && CROP_BY_ITEM[it.typeId];
  if (!row) return [0, 0, 0];
  const [n, cash] = cropPrice(row, it.amount);
  if (!n) return [0, 0, 0];
  if (n >= it.amount) bag.setItem(i, undefined);
  else {
    it.amount -= n;
    bag.setItem(i, it);
  }
  plants.push([row, n]);
  return [0, cash, n];
}

/** Sell what the player holds. Returns [how many, Sand Dollars]. */
export function sellHeld(player) {
  const bag = player.getComponent("minecraft:inventory").container;
  const plants = [];
  const held = bag.getItem(player.selectedSlotIndex);
  const [n, cash, p] = sellSlot(bag, player.selectedSlotIndex, plants);
  if (n || p) paid(player, n, cash, plants);
  else if (held && CROP_BY_ITEM[held.typeId]?.per > 1) {
    const row = CROP_BY_ITEM[held.typeId];
    actionBar(player, `§7The crate buys ${row.name} ${row.per} at a time (${$(row.price)}§7 for ${row.per}). Bring a few more!`);
  }
  return [n + p, cash];
}

/** Sell every catch (and sea plant) in the player's bag. Returns [how many, Sand Dollars]. */
export function sellAll(player) {
  const bag = player.getComponent("minecraft:inventory").container;
  const plants = [];
  let n = 0,
    p = 0,
    cash = 0;
  for (let i = 0; i < bag.size; i++) {
    const [a, b, c] = sellSlot(bag, i, plants);
    n += a;
    cash += b;
    p += c;
  }
  if (n || p) paid(player, n, cash, plants);
  return [n + p, cash];
}

/** What all the fish in a bag are worth. */
export function bagValue(player) {
  const bag = player.getComponent("minecraft:inventory").container;
  let n = 0,
    cash = 0;
  for (let i = 0; i < bag.size; i++) {
    const it = bag.getItem(i);
    const row = it && BY_ITEM[it.typeId];
    if (row) {
      n += it.amount;
      cash += priceOf(row, it.amount);
    } else if (it && CROP_BY_ITEM[it.typeId]) {
      const [k, c] = cropPrice(CROP_BY_ITEM[it.typeId], it.amount);
      n += k;
      cash += c;
    }
  }
  return [n, cash];
}

function paid(player, n, cash, plants = []) {
  const total = addMoney(cash);
  const p = plants.reduce((sum, [, k]) => sum + k, 0);
  const what = [n ? `${n} catch${n > 1 ? "es" : ""}` : "", p ? `${p} sea plant${p > 1 ? "s" : ""}` : ""].filter(Boolean).join(" and ");
  actionBar(player, `§aSold ${what} for ${$(cash)}§a!  §7(the shack has ${total})`);
  ding(player, "random.orb", 0.7);
  ding(player, "mob.villager.yes", 1.2, 0.6);
  for (const [row, k] of plants) {
    for (const fn of cropHooks) {
      try {
        fn(player, row, k);
      } catch (e) {
        console.warn(`[ocean] onCropSale: ${e}`);
      }
    }
  }
}

async function openCrate(player) {
  const [n, cash] = bagValue(player);
  const bonus = marketBonus();
  const form = new ActionFormData()
    .title("Fish Crate")
    .body(
      n
        ? `You have §l${n}§r catch${n > 1 ? "es" : ""} worth ${$(cash)}.${bonus > 1 ? ` §a(Market Stall: prices x${bonus})§r` : ""}\n\nTip: tap the crate while holding a fish to sell just that stack.`
        : "Bring fish and sea creatures here to sell them for Sand Dollars!\n\nTip: tap the crate while holding a fish to sell that stack."
    );
  const buttons = [];
  if (n) {
    form.button(`Sell everything (${cash} Sand Dollars)`, "textures/items/emerald");
    buttons.push("all");
  }
  form.button("Price list", "textures/items/paper");
  buttons.push("prices");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  if (buttons[r.selection] === "all") sellAll(player);
  else showPrices(player);
}

/** The price list is the same for everybody: every kind that anyone at the shack has caught or sold, cheapest
 * first. (It used to be each player's own kinds, so a fish Dad caught had no price on his son's list.) */
export function pricedKinds() {
  // players who caught things before the list was shared bring their kinds along
  for (const p of world.getAllPlayers()) learnKinds(Object.keys(me(p).kinds));
  const known = knownKinds();
  return Object.values(BY_ITEM)
    .filter((row) => known[row.key])
    .sort((a, b) => a.price - b.price);
}

async function showPrices(player) {
  const mine = me(player).kinds;
  const rows = pricedKinds();
  const friends = rows.some((row) => !mine[row.key]);
  const lines = rows.length
    ? rows.map((row) => `${RARITY[row.rarity].colour}${row.name}§r: ${priceOf(row)}${mine[row.key] ? "" : " §8*§r"}`)
    : ["Catch something first - then everybody will see what it is worth here."];
  if (rows.length) lines.unshift("§7Everything anyone at the shack has caught or sold.§r", "");
  if (friends) lines.push("", "§8* a friend found this one - it isn't in your Catch Book yet§r");
  const form = new ActionFormData().title("Prices (Sand Dollars each)").body(lines.join("\n")).button("OK");
  await showForm(player, form);
}

world.beforeEvents.playerInteractWithBlock.subscribe(
  onTap("ocean:fish_crate", (player) => {
    const it = heldItem(player);
    if (it && (BY_ITEM[it.typeId] || CROP_BY_ITEM[it.typeId])) sellHeld(player);
    else openCrate(player);
  })
);

addDebugCommand("prices", () => reply(pricedKinds().map((row) => row.key)));
addDebugCommand("sell", (player, words) => reply(words[0] === "held" ? sellHeld(player) : sellAll(player)));
