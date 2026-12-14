// The Shack Desk: the shack's money box and the place to buy upgrades (and hire workers).
// Upgrades and prices: tools/ocean/upgrades.py (-> upgrades_table.js). Bought upgrades are shared by everyone.
import { world } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { UPGRADES, UPGRADE } from "./upgrades_table.js";
import { state, money, spend, addMoney, upgradeLevel, setUpgrade, me, $ } from "./state.js";
import { buildUpgrade } from "./shack.js";
import { sellAll, bagValue } from "./market.js";
import { openBook } from "./book.js";
import { tell, tellAll, title, ding } from "./util.js";
import { showForm, onTap } from "./ui.js";
import { addCommand, addDebugCommand, reply } from "./commands.js";

// More buttons for the desk's front page (hired workers add theirs): {label(player), icon, open(player)}
const extra = [];
export const addDeskButton = (button) => extra.push(button);

const upgradeHooks = [];
/** onUpgrade((key, level) => ...) - after an upgrade is bought. */
export const onUpgrade = (fn) => upgradeHooks.push(fn);

/** Buy the next level of an upgrade with the shack's Sand Dollars. Returns what to say (null = bought). */
export function buyUpgrade(player, key) {
  const up = UPGRADE[key];
  if (!up) return "No such upgrade.";
  const level = upgradeLevel(key);
  if (level >= up.prices.length) return `§7${up.name} is already as good as it gets!`;
  const price = up.prices[level];
  if (!spend(price)) return `§cNot enough Sand Dollars.§r ${up.name} costs ${$(price)}; the shack has ${$(money())}.`;
  setUpgrade(key, level + 1);
  buildUpgrade(key, level + 1);
  for (const fn of upgradeHooks) {
    try {
      fn(key, level + 1);
    } catch (e) {
      console.warn(`[ocean] onUpgrade: ${e}`);
    }
  }
  const name = up.prices.length > 1 ? `${up.name} ${level + 1}` : up.name;
  if (player) {
    title(player, `§a${name}!`, "§fUpgrade bought", 50);
    ding(player, "random.levelup", 1.1);
  }
  tellAll(`§a${player?.name ?? "Someone"} bought §l${name}§r§a for the shack!§r ${up.says[level]}`);
  return null;
}

async function upgradesPage(player) {
  const form = new ActionFormData().title("Shack Upgrades").body(`The shack has ${$(money())}.`);
  for (const up of UPGRADES) {
    const level = upgradeLevel(up.key);
    const max = level >= up.prices.length;
    const levels = up.prices.length > 1 ? ` (${level}/${up.prices.length})` : level ? " (bought)" : "";
    form.button(max ? `§2${up.name}${levels}\n§8all done!` : `${up.name}${levels}\n§8${up.prices[level]} Sand Dollars`, up.icon);
  }
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const up = UPGRADES[r.selection];
  if (!up) return openDesk(player);
  const level = upgradeLevel(up.key);
  if (level >= up.prices.length) {
    tell(player, `§7${up.name} is already as good as it gets!`);
    return upgradesPage(player);
  }
  const ask = new MessageFormData()
    .title(up.name)
    .body(`${up.says[level]}\n\nPrice: ${$(up.prices[level])}\nThe shack has: ${$(money())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return upgradesPage(player);
  const say = buyUpgrade(player, up.key);
  if (say) tell(player, say);
}

export async function openDesk(player) {
  const s = state();
  const mine = me(player).caught;
  const [n, cash] = bagValue(player);
  const form = new ActionFormData()
    .title("Shack Desk")
    .body(
      `Sand Dollars in the money jar: ${$(s.money)}\n` +
        `You have caught §l${mine}§r fish and sea creatures.\n` +
        `Everyone at the shack: §l${s.total ?? 0}§r.`
    );
  const buttons = [];
  form.button("Upgrades", "textures/ui/icon_book_writable");
  buttons.push(() => upgradesPage(player));
  for (const b of extra) {
    form.button(typeof b.label === "function" ? b.label(player) : b.label, b.icon);
    buttons.push(() => b.open(player));
  }
  if (n) {
    form.button(`Sell all my fish (${cash} Sand Dollars)`, "textures/items/emerald");
    buttons.push(() => sellAll(player));
  }
  form.button("Catch Book", "textures/ocean/items/catch_book");
  buttons.push(() => openBook(player));
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  await buttons[r.selection]?.();
}

world.beforeEvents.playerInteractWithBlock.subscribe(onTap("ocean:shack_desk", (player) => openDesk(player)));

// cheats and tests
addCommand("money", (player, words) => {
  const total = addMoney(Number(words[0]) || 0);
  if (player) tell(player, `The shack has ${$(total)}.`);
});
addDebugCommand("buy", (player, words) => reply(buyUpgrade(player, words[0])));
addDebugCommand("uplevel", (player, words) => {
  setUpgrade(words[0], Number(words[1]) || 0);
  reply(upgradeLevel(words[0]));
});
