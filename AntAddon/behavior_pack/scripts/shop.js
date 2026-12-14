// The Ant Shop: which tools a player owns, buying and upgrading them, getting lost ones back,
// and the shop screens. Points come from points.js; what the tools DO is in tools.js.
//
// Every tool has four levels and each level is its own item (ants:mop_1, ants:mop_2, ants:mop_3, ants:mop_4).
// The level a player has PAID for is saved on the player in ants:tools, e.g. {"mop":2,"jaws":1}.
// A tool item always works at the level in its name, whoever holds it.
//
// Level 4 is REINFORCED CRYSTAL, the prize for winning the Ultimate Bug Rumble: until a player has won
// (saved on the player as ants:reinforced = true) the shop shows it as locked and won't sell it.
// The Rumble calls unlockReinforced(player), which also makes every tool the player owns level 4 for free.
//
// The shop can be dressed up by another file (scripts/mansion.js turns it into the GOLDEN ANT SHOP for a
// player whose colony has beaten five Rich Guys): setShopStyle gives it another title and a discount on every
// tool and upgrade, addShopPage adds a page of its own to the first screen.
import { system, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { CURRENCY, TOOLS, TOOL_BY_KEY, EARN, FIRSTS, UPGRADES, UPGRADE_BY_KEY, TOP_LEVEL, LOCKED_LEVEL, LOCKED_TEXT } from "./shop_table.js";
import { getPoints, spend, hasFirst, addPointsCommand, onReset, colonyApi } from "./points.js";
import { onArmor } from "./morph.js";
import { speciesOf, tell } from "./util.js";
import { addGuideButton, openGuide } from "./menu.js";
import { addCommand, addDebug } from "./commands.js";

const TOP = TOP_LEVEL; // the best level (4, Reinforced Crystal)
const TOOL_ID = /^ants:([a-z]+)_([1-9])$/;

// ---- a grander shop (see the top of this file) ---------------------------------------------------
let styleRule;
/** fn(player) -> undefined (the plain shop) or { name, icon, title, line, discount } (discount 0.25 = everything a quarter off). */
export const setShopStyle = (fn) => (styleRule = fn);
function styleOf(player) {
  try {
    return styleRule?.(player) ?? undefined;
  } catch {
    return undefined;
  }
}
/** What a price from the table costs THIS player (less in the Golden Ant Shop; never below 1; free stays free). */
export function priceFor(player, price) {
  const off = styleOf(player)?.discount ?? 0;
  return price > 0 && off > 0 ? Math.max(1, Math.round(price * (1 - off))) : price;
}
/** A screen's title, in gold when the shop is the grander one. */
const titled = (player, text) => (styleOf(player) ? `§6§l${text}§r` : text);

/** "ants:mop_2" -> { key: "mop", level: 2 }, or undefined when the item isn't a shop tool. */
export function toolOf(typeId) {
  const m = TOOL_ID.exec(typeId ?? "");
  return m && TOOL_BY_KEY[m[1]]?.levels[m[2] - 1] ? { key: m[1], level: Number(m[2]) } : undefined;
}

// ---- what you own ---------------------------------------------------------------------------
function owned(player) {
  try {
    const data = JSON.parse(player.getDynamicProperty("ants:tools") ?? "{}");
    return data && typeof data === "object" ? data : {};
  } catch {
    return {};
  }
}

function saveLevel(player, key, level) {
  const data = owned(player);
  if (level > 0) data[key] = level;
  else delete data[key];
  player.setDynamicProperty("ants:tools", Object.keys(data).length ? JSON.stringify(data) : undefined);
}

/** The level the player paid for (or won): 0 (not owned) to 4. */
export function ownedLevel(player, key) {
  const n = owned(player)[key];
  return typeof n === "number" ? Math.max(0, Math.min(TOP, Math.floor(n))) : 0;
}

// ---- Reinforced Crystal: locked until you win the Ultimate Bug Rumble ---------------------------
/** Has this player won the Rumble, so that level 4 (Reinforced Crystal) is open to them? */
export function reinforcedUnlocked(player) {
  try {
    return player.getDynamicProperty("ants:reinforced") === true;
  } catch {
    return false;
  }
}

/** Is this level of a tool still locked for this player? */
const lockedFor = (player, level) => level >= LOCKED_LEVEL && !reinforcedUnlocked(player);

const container = (player) => player.getComponent("minecraft:inventory")?.container;

/** Every copy of a tool in the player's inventory: [{ slot, level }]. */
function copies(player, key) {
  const inv = container(player);
  const out = [];
  if (!inv) return out;
  for (let slot = 0; slot < inv.size; slot++) {
    const tool = toolOf(inv.getItem(slot)?.typeId);
    if (tool?.key === key) out.push({ slot, level: tool.level });
  }
  return out;
}

/** The best level of this tool the player is carrying right now (0 = none). */
export function carriedLevel(player, key) {
  return copies(player, key).reduce((best, c) => Math.max(best, c.level), 0);
}

/** That level's numbers from the table, with the bonus for the player's kind of ant already added. */
export function statsFor(player, key, level) {
  const tool = TOOL_BY_KEY[key];
  const row = tool?.levels[level - 1];
  if (!row) return {};
  const stats = { ...row };
  const fan = tool.fan;
  if (fan && player && speciesOf(player)?.key === fan.species && typeof stats[fan.stat] === "number") {
    stats[fan.stat] = stats[fan.stat] * (fan.times ?? 1) + (fan.add ?? 0);
  }
  return stats;
}

/** The tool in the player's hand: { key, level, stats, item }, or undefined. */
export function heldTool(player) {
  try {
    const item = container(player)?.getItem(player.selectedSlotIndex);
    const tool = toolOf(item?.typeId);
    return tool ? { ...tool, stats: statsFor(player, tool.key, tool.level), item } : undefined;
  } catch {
    return undefined;
  }
}

/** How much more the food you bring is worth: 1 with no Food Basket, else the best carried basket's bonus. */
export function foodBonus(player) {
  const level = carriedLevel(player, "basket");
  return level ? (statsFor(player, "basket", level).bonus ?? 1) : 1;
}

// ---- the items ---------------------------------------------------------------------------------
/** A brand-new tool item. It stays with you when you die and says what it does. */
export function makeTool(key, level) {
  const row = TOOL_BY_KEY[key].levels[level - 1];
  const item = new ItemStack(row.id, 1);
  item.keepOnDeath = true;
  item.setLore([`§r§7Level ${level} of ${TOP}`, `§r§7${row.text}`]);
  return item;
}

/**
 * Make the inventory match: take away copies of this tool at the wrong level and make sure one copy
 * at `level` is there, in the slot the old one was in. onlyLower: leave better copies alone.
 * Returns true if a new item was handed out.
 */
function fixInventory(player, key, level, onlyLower = false) {
  const inv = container(player);
  if (!inv) return false;
  let slot;
  let have = false;
  for (const c of copies(player, key)) {
    if (c.level === level) have = true;
    else if (!onlyLower || c.level < level) {
      if (slot === undefined || c.slot === player.selectedSlotIndex) slot = c.slot;
      inv.setItem(c.slot, undefined);
    }
  }
  if (level <= 0 || have) return false;
  const item = makeTool(key, level);
  if (slot !== undefined) inv.setItem(slot, item);
  else {
    const left = inv.addItem(item);
    if (left) player.dimension.spawnItem(left, player.location); // full pockets: it drops at your feet
  }
  return true;
}

// ---- buying ------------------------------------------------------------------------------------
function tipFor(player, tool, missing) {
  for (const [id, row] of Object.entries(FIRSTS)) {
    if (row.tip && !hasFirst(player, id)) return `${row.tip} for the first time (+${row.points})`;
  }
  const earn = EARN[tool.tip];
  if (earn && tool.tip_text) return tool.tip_text.replace("{n}", Math.ceil(missing / earn.points));
  return "your ants earn points for you while you play";
}

/** Everything the shop screen needs to know about one tool for this player. */
export function quote(player, key) {
  const tool = TOOL_BY_KEY[key];
  if (!tool) return undefined;
  const level = ownedLevel(player, key);
  const maxed = level >= TOP;
  // locked: the next level is Reinforced Crystal and this player hasn't won the Rumble yet (points can't buy it)
  const locked = !maxed && lockedFor(player, level + 1);
  const points = getPoints(player);
  const full = maxed ? 0 : tool.levels[level].price; // the price in the table...
  const cost = priceFor(player, full); // ...and what this player pays
  const missing = Math.max(0, cost - points);
  return {
    key, name: tool.name, level, next: maxed ? undefined : level + 1, cost, full, points, missing, maxed, locked,
    tip: missing > 0 && !locked ? tipFor(player, tool, missing) : undefined,
  };
}

const no = (reason, missing = 0) => ({ ok: false, reason, missing });

function purchase(player, tool, level) {
  if (lockedFor(player, level)) return no("locked");
  const cost = priceFor(player, tool.levels[level - 1].price);
  const points = getPoints(player);
  if (points < cost) return no("need_points", cost - points);
  if (!spend(player, cost)) return no("need_points", cost - points);
  saveLevel(player, tool.key, level);
  fixInventory(player, tool.key, level, true);
  return { ok: true, key: tool.key, level, cost, points: getPoints(player) };
}

/** Buy a tool you don't own yet (level 1). Never throws, never shows a screen. */
export function buy(player, key) {
  const tool = TOOL_BY_KEY[key];
  if (!tool) return no("unknown_tool");
  if (ownedLevel(player, key) > 0) return no("already_owned");
  return purchase(player, tool, 1);
}

/** Make a tool you own one level better. */
export function upgrade(player, key) {
  const tool = TOOL_BY_KEY[key];
  if (!tool) return no("unknown_tool");
  const level = ownedLevel(player, key);
  if (level <= 0) return no("not_owned");
  if (level >= TOP) return no("maxed");
  return purchase(player, tool, level + 1);
}

/** What the Buy button does: buy it, or make it one level better. */
export function buyOrUpgrade(player, key) {
  if (!TOOL_BY_KEY[key]) return no("unknown_tool");
  return ownedLevel(player, key) > 0 ? upgrade(player, key) : buy(player, key);
}

/** Free tools only (the mop): own level 1 if you don't yet, and make sure a copy is in your inventory. */
export function claim(player, key) {
  const tool = TOOL_BY_KEY[key];
  if (!tool) return no("unknown_tool");
  let level = ownedLevel(player, key);
  if (level <= 0) {
    if (tool.levels[0].price > 0) return no("not_free");
    level = 1;
    saveLevel(player, key, level);
  }
  const given = carriedLevel(player, key) < level && fixInventory(player, key, level, true);
  return { ok: true, key, level, cost: 0, points: getPoints(player), given };
}

/** Owned tools that are not in the inventory at the owned level: [{ key, level }]. */
function missingTools(player) {
  const out = [];
  for (const tool of TOOLS) {
    const level = ownedLevel(player, tool.key);
    if (level > 0 && !copies(player, tool.key).some((c) => c.level === level)) out.push({ key: tool.key, level });
  }
  return out;
}

/** "Get my tools back": a free copy of every owned tool that is missing. Returns the item ids given. */
export function getBack(player) {
  const given = [];
  for (const { key, level } of missingTools(player)) {
    if (fixInventory(player, key, level, true)) given.push(TOOL_BY_KEY[key].levels[level - 1].id);
  }
  return given;
}

/**
 * The prize for winning the Ultimate Bug Rumble (the Rumble calls this for every winner). Level 4, Reinforced
 * Crystal, is unlocked for this player for good, and EVERY tool they own (level 1, 2 or 3) becomes level 4 for
 * free: the item they carry is swapped in its slot, just like an upgrade bought in the shop.
 * Quiet unless `say` is true (then the player gets one chat line); the caller shows its own titles.
 * Returns { first, upgraded, keys }: first = true the first time this player unlocks it; upgraded = the names
 * of the tools made better just now, e.g. ["Ant Mop", "Digging Jaws"]; keys = the same tools as keys.
 * (Safe to call again: a later win upgrades the tools bought since.)
 */
export function unlockReinforced(player, say = false) {
  const first = !reinforcedUnlocked(player);
  player.setDynamicProperty("ants:reinforced", true);
  const upgraded = [];
  const keys = [];
  for (const tool of TOOLS) {
    const level = ownedLevel(player, tool.key);
    if (level <= 0 || level >= TOP) continue;
    saveLevel(player, tool.key, TOP);
    fixInventory(player, tool.key, TOP, true);
    upgraded.push(tool.name);
    keys.push(tool.key);
  }
  if (say) {
    const n = upgraded.length;
    tell(player, `§bReinforced Crystal ${first ? "unlocked" : "tools"}!§r ` + (n
      ? `${n === TOOLS.length ? "All your tools are" : n === 1 ? `Your ${upgraded[0]} is` : `${n} of your tools are`} level ${TOP} now.`
      : `The Ant Shop sells level ${TOP} tools now.`));
  }
  return { first, upgraded, keys };
}

/** Cheat / test: lock level 4 again, as if the Rumble was never won. Reinforced tools go back to Crystal. Returns their keys. */
export function lockReinforced(player) {
  player.setDynamicProperty("ants:reinforced", undefined);
  const keys = [];
  for (const tool of TOOLS) {
    if (ownedLevel(player, tool.key) < LOCKED_LEVEL) continue;
    saveLevel(player, tool.key, LOCKED_LEVEL - 1);
    fixInventory(player, tool.key, LOCKED_LEVEL - 1);
    keys.push(tool.key);
  }
  return keys;
}

/** Cheat / test / the free first mop: set the level you own (0 takes the tool away) and fix the inventory. (Level 4 too, locked or not.) */
export function setLevel(player, key, level) {
  if (!TOOL_BY_KEY[key]) return no("unknown_tool");
  level = Math.max(0, Math.min(TOP, Math.floor(Number(level) || 0)));
  saveLevel(player, key, level);
  fixInventory(player, key, level);
  return { ok: true, key, level, cost: 0, points: getPoints(player) };
}

// ---- "For the colony": things you buy for yourself or for the whole nest -------------------------
// The rows are UPGRADES in tools/ants/shop.py. kind "self" is saved on the player (in ants:tools, like
// a tool); kind "colony" is saved on the queen in ants:colony_up, e.g. {"pantry":2}, and helps everyone.
// Rows with "ready": False are not shown yet (the code that would use them isn't built).
function colonyUps(queen) {
  try {
    const data = JSON.parse(queen.getDynamicProperty("ants:colony_up") ?? "{}");
    return data && typeof data === "object" ? data : {};
  } catch {
    return {};
  }
}

/** The level of a colony upgrade ("nest_size", "jelly", "pantry", "statue") of this queen: 0 = not bought. */
export function colonyLevel(queen, key) {
  const n = queen ? colonyUps(queen)[key] : 0;
  return typeof n === "number" ? n : 0;
}

/** The number that level stands for (see "value" in shop.py), 0 when not bought. */
export function colonyValue(queen, key) {
  return UPGRADE_BY_KEY[key]?.levels[colonyLevel(queen, key) - 1]?.value ?? 0;
}

function setColonyLevel(queen, up, level) {
  const data = colonyUps(queen);
  if (level > 0) data[up.key] = level;
  else delete data[up.key];
  queen.setDynamicProperty("ants:colony_up", JSON.stringify(data));
  // the pantry is the queen's food_cap_bonus, which colony.js already adds to the food store's size
  if (up.key === "pantry") queen.setDynamicProperty("ants:food_cap_bonus", up.levels[level - 1]?.value ?? 0);
}

/** Everything the screen needs to know about one upgrade for this player. */
export function quoteUpgrade(player, key) {
  const up = UPGRADE_BY_KEY[key];
  if (!up) return undefined;
  const queen = up.kind === "colony" ? colonyApi().queenOf?.(player) : undefined;
  const level = up.kind === "colony" ? colonyLevel(queen, key) : ownedLevel(player, key);
  const top = up.levels.length;
  const maxed = level >= top;
  const points = getPoints(player);
  const full = maxed ? 0 : up.levels[level].price;
  const cost = priceFor(player, full);
  return {
    key, name: up.name, kind: up.kind, level, top, next: maxed ? undefined : level + 1, cost, full, points,
    missing: Math.max(0, cost - points), maxed, needsQueen: up.kind === "colony" && !queen,
  };
}

/** Buy the next level of an upgrade. Same kind of answer as buy(); extra reason "no_queen" (stand near your queen). */
export function buyUpgrade(player, key) {
  const up = UPGRADE_BY_KEY[key];
  if (!up || up.ready === false) return no("unknown_tool");
  const q = quoteUpgrade(player, key);
  if (q.needsQueen) return no("no_queen");
  if (q.maxed) return no("maxed");
  if (!spend(player, q.cost)) return no("need_points", q.missing);
  setUpgradeLevel(player, key, q.next);
  return { ok: true, key, level: q.next, cost: q.cost, points: getPoints(player) };
}

const upgradeHooks = [];
/** fn(player, key, level) runs whenever an upgrade is bought or set (drinks.js digs its Drink Room). */
export const onUpgrade = (fn) => upgradeHooks.push(fn);

/** Cheat / test: set an upgrade's level for free. */
export function setUpgradeLevel(player, key, level) {
  const up = UPGRADE_BY_KEY[key];
  if (!up) return no("unknown_tool");
  level = Math.max(0, Math.min(up.levels.length, Math.floor(Number(level) || 0)));
  if (up.kind === "colony") {
    const queen = colonyApi().queenOf?.(player);
    if (!queen) return no("no_queen");
    setColonyLevel(queen, up, level);
  } else saveLevel(player, key, level);
  for (const fn of upgradeHooks) {
    try {
      fn(player, key, level);
    } catch (e) {
      console.warn(`[ants] upgrade hook for ${key} failed: ${e}`);
    }
  }
  return { ok: true, key, level, cost: 0, points: getPoints(player) };
}

// the Tough Shell: morph.js asks how much harder this ant's shell is
onArmor((player) => UPGRADE_BY_KEY.shell?.levels[ownedLevel(player, "shell") - 1]?.value ?? 0);

// ---- the screens ---------------------------------------------------------------------------------
// [shop pages hook] Another file can put a page of its own on the shop's first screen:
//   addShopPage({ label: (player) => "Defenses\n§8...", icon: "textures/...", show: (player) => bool, run: (player, back) => {} })
// label may be a string; show may be left out (= always); first: true = above the tools (the Rich Guy's Vault),
// else below "For the colony" (Defenses).
// run opens the page; back() shows the shop's first screen again. The page's rows are UPGRADES rows with a
// "page" in shop.py, so it buys them with quoteUpgrade / buyUpgrade like "For the colony" does.
const shopPages = [];
/** One more button on the shop's first screen: { label(player) | label, icon, show(player)?, first?, run(player, back) } (back() reopens the shop). */
export const addShopPage = (page) => shopPages.push(page);
const pageShown = (player, page) => !page.show || page.show(player);
const pageLabel = (player, page) => (typeof page.label === "function" ? page.label(player) : page.label);

const stars = (level, top = TOP) => "★".repeat(level) + "☆".repeat(top - level);
const sleep = (ticks) => new Promise((done) => system.runTimeout(done, ticks));

/** Show a form. Waits if the player still has the chat open. Returns undefined if it can't be shown. */
async function show(player, form) {
  for (let tries = 0; tries < 10; tries++) {
    let res;
    try {
      res = await form.show(player);
    } catch {
      return undefined; // test players can't see forms
    }
    if (!res.canceled || res.cancelationReason !== "UserBusy") return res;
    await sleep(10);
  }
  return undefined;
}

function buttonText(q, tool) {
  if (q.maxed) return `${tool.name} ${stars(TOP)}\n§6Reinforced! The best!`;
  if (q.locked) return `${tool.levels[q.level - 1].name} ${stars(q.level)}\n§8Locked: win the Rumble`;
  const afford = q.missing <= 0;
  if (q.level === 0) {
    if (q.cost === 0) return `${tool.name}\n§2Free!`;
    return afford ? `${tool.name}\n§2Buy: ${q.cost}` : `${tool.name}\n§8Costs ${q.cost}`;
  }
  return afford ? `${tool.name} ${stars(q.level)}\n§2Make it better: ${q.cost}` : `${tool.name} ${stars(q.level)}\n§8Next: ${q.cost}`;
}

function celebrate(player, result) {
  const tool = TOOL_BY_KEY[result.key];
  const row = tool.levels[result.level - 1];
  try {
    player.onScreenDisplay.setTitle(`§6${tool.name}!`, {
      subtitle: result.level === 1 ? "It's yours!" : `Level ${result.level}!`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
    player.playSound("random.levelup", { volume: 0.7, pitch: 1.2 });
  } catch {}
  tell(player, `§6You got the ${row.name}!§r ${row.text} §7(${result.cost ? `-${result.cost} ${CURRENCY}` : "free"})`);
}

/** The line about level 4 at the top of the shop. */
function reinforcedLine(player) {
  return reinforcedUnlocked(player)
    ? "§bYou won the Rumble: Reinforced Crystal tools are unlocked!§r"
    : `§7${LOCKED_TEXT} Reinforced Crystal tools (level ${LOCKED_LEVEL}).§r`;
}

/** The first screen's title and the words under it (also handy for tests). */
function shopTop(player) {
  const style = styleOf(player);
  return {
    title: style?.title ?? "Ant Shop",
    body: `${style?.line ? style.line + "\n" : ""}You have §l${getPoints(player)} ${CURRENCY}§r.\nTap a tool to look at it.\n${reinforcedLine(player)}`,
  };
}

async function shopScreen(player) {
  const top = shopTop(player);
  const form = new ActionFormData().title(top.title).body(top.body);
  const actions = [];
  for (const page of shopPages.filter((page) => page.first)) {
    if (!pageShown(player, page)) continue;
    form.button(pageLabel(player, page), page.icon);
    actions.push(() => page.run(player, () => shopScreen(player)));
  }
  for (const tool of TOOLS) {
    const q = quote(player, tool.key);
    form.button(buttonText(q, tool), tool.levels[(q.next ?? TOP) - 1].icon);
    actions.push(() => toolScreen(player, tool.key));
  }
  if (missingTools(player).length) {
    form.button("Get my tools back\n§2Free");
    actions.push(() => {
      const given = getBack(player);
      tell(player, given.length ? `§aHere you go: ${given.length} tool${given.length > 1 ? "s" : ""} back in your pockets.` : "§7You have all your tools.");
      return shopScreen(player);
    });
  }
  if (shownUpgrades(player).length) {
    form.button("For the colony\n§8Make your ants stronger", "textures/ants/items/queen_egg");
    actions.push(() => colonyScreen(player));
  }
  // [shop pages hook] pages other files added with addShopPage (the Defenses page, scripts/defenses.js)
  for (const page of shopPages.filter((page) => !page.first)) {
    if (!pageShown(player, page)) continue;
    form.button(pageLabel(player, page), page.icon);
    actions.push(() => page.run(player, () => shopScreen(player)));
  }
  form.button("How do I get points?", "textures/ants/items/point");
  actions.push(() => howScreen(player, () => shopScreen(player)));
  form.button("Back");
  actions.push(() => openGuide(player));
  const res = await show(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  await actions[res.selection]?.();
}

/** The upgrades this player can see: finished ones; colony ones only once they have a colony. */
function shownUpgrades(player) {
  const hasNest = !!colonyApi().nestOf?.(player);
  // [shop pages hook] a row with a "page" (shop.py) is not listed here: it is on a page of its own
  return UPGRADES.filter((up) => up.ready !== false && !up.page && (up.kind !== "colony" || hasNest));
}

function upgradeButton(q) {
  if (q.maxed) return `${q.name} ${stars(q.top, q.top)}\n§6The best!`;
  const name = q.level > 0 ? `${q.name} ${stars(q.level, q.top)}` : q.name;
  if (q.needsQueen) return `${name}\n§8Go to your queen`;
  const word = q.level > 0 ? "Make it better" : "Buy";
  return q.missing <= 0 ? `${name}\n§2${word}: ${q.cost}` : `${name}\n§8${q.level > 0 ? "Next" : "Costs"} ${q.cost}`;
}

async function colonyScreen(player) {
  const form = new ActionFormData()
    .title(titled(player, "For the colony"))
    .body(`You have §l${getPoints(player)} ${CURRENCY}§r.\nThese make you and your colony stronger.`);
  const actions = [];
  for (const up of shownUpgrades(player)) {
    form.button(upgradeButton(quoteUpgrade(player, up.key)), up.icon);
    actions.push(() => upgradeScreen(player, up.key));
  }
  form.button("Back");
  actions.push(() => shopScreen(player));
  const res = await show(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  await actions[res.selection]?.();
}

async function upgradeScreen(player, key) {
  const up = UPGRADE_BY_KEY[key];
  const q = quoteUpgrade(player, key);
  const lines = [up.text, up.kind === "colony" ? "§7For your whole colony." : "§7Just for you.", ""];
  if (q.level > 0) lines.push(`§lNow:§r ${up.levels[q.level - 1].text}`);
  const form = new ActionFormData().title(titled(player, q.level > 0 ? `${up.name} ${stars(q.level, q.top)}` : up.name));
  const actions = [];
  if (q.maxed) {
    lines.push("", "§6This is the best one!");
  } else {
    lines.push(`§l${q.level > 0 ? "Next" : "It does"}:§r ${up.levels[q.next - 1].text}`, "");
    lines.push(`Costs §l${q.cost}§r ${CURRENCY}${wasText(q)}. You have §l${q.points}§r.`);
    if (q.needsQueen) {
      lines.push("§cGo home to your queen to buy this.§r");
    } else if (q.missing > 0) {
      lines.push(`§cYou need ${q.missing} more ${CURRENCY}.§r`);
      form.button("How do I get points?", "textures/ants/items/point");
      actions.push(() => howScreen(player, () => upgradeScreen(player, key)));
    } else {
      form.button(q.level > 0 ? "Make it better!" : "Buy it!", up.icon);
      actions.push(() => {
        const result = buyUpgrade(player, key);
        if (result.ok) celebrateUpgrade(player, up, result);
        return colonyScreen(player);
      });
    }
  }
  form.body(lines.join("\n")).button("Back");
  actions.push(() => colonyScreen(player));
  const res = await show(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  await actions[res.selection]?.();
}

function celebrateUpgrade(player, up, result) {
  try {
    player.onScreenDisplay.setTitle(`§6${up.name}!`, { subtitle: `Level ${result.level}!`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
    player.playSound("random.levelup", { volume: 0.7, pitch: 1.0 });
  } catch {}
  tell(player, `§6${up.name} level ${result.level}!§r ${up.levels[result.level - 1].text}. §7(-${result.cost} ${CURRENCY})`);
}

/** " (was 60)" when the Golden Ant Shop made it cheaper. */
const wasText = (q) => (q.full > q.cost ? ` §6(was ${q.full})§r` : "");

/** The words on a tool's own screen (also handy for tests). */
function toolLines(q, tool) {
  const lines = [tool.text, ""];
  if (q.level > 0) lines.push(`§lNow:§r ${tool.levels[q.level - 1].text}`);
  if (q.maxed) return [...lines, "", "§6This is the best one!"];
  lines.push(`§l${q.level > 0 ? "Next" : "It does"}:§r ${tool.levels[q.next - 1].text}`, "");
  if (q.locked) {
    // Reinforced Crystal: no price and no Buy button until the Rumble is won
    lines.push(`§b${tool.levels[q.next - 1].name}§r is §llocked§r.`, `§e${LOCKED_TEXT}!§r`);
    return lines;
  }
  lines.push(q.cost === 0 ? `It's §lfree§r!` : `Costs §l${q.cost}§r ${CURRENCY}${wasText(q)}. You have §l${q.points}§r.`);
  if (q.missing > 0) lines.push(`§cYou need ${q.missing} more ${CURRENCY}.§r`, `§7Tip: ${q.tip}.`);
  return lines;
}

async function toolScreen(player, key) {
  const tool = TOOL_BY_KEY[key];
  const q = quote(player, key);
  const form = new ActionFormData().title(titled(player, q.level > 0 ? `${tool.name} ${stars(q.level)}` : tool.name));
  const actions = [];
  if (q.maxed || q.locked) {
    // (nothing to buy)
  } else if (q.missing > 0) {
    form.button("How do I get points?", "textures/ants/items/point");
    actions.push(() => howScreen(player, () => toolScreen(player, key)));
  } else {
    form.button(q.level > 0 ? "Make it better!" : q.cost === 0 ? "Get it!" : "Buy it!", tool.levels[q.next - 1].icon);
    actions.push(() => {
      const result = buyOrUpgrade(player, key);
      if (result.ok) celebrate(player, result);
      return shopScreen(player);
    });
  }
  form.body(toolLines(q, tool).join("\n")).button("Back");
  actions.push(() => shopScreen(player));
  const res = await show(player, form);
  if (!res || res.canceled || res.selection === undefined) return;
  await actions[res.selection]?.();
}

/** The lines of the "How do I get points?" screen (also handy for tests). */
export function howLines(player) {
  const lines = [];
  for (const row of Object.values(EARN)) if (row.text) lines.push(`${row.text}  §e+${row.points}§r`);
  const left = Object.entries(FIRSTS).filter(([id, row]) => row.tip && !hasFirst(player, id)).slice(0, 6);
  if (left.length) {
    lines.push("", "§lFirst-time prizes left:§r");
    for (const [, row] of left) lines.push(`${row.tip[0].toUpperCase()}${row.tip.slice(1)}  §e+${row.points}§r`);
  }
  return lines;
}

async function howScreen(player, back) {
  const form = new ActionFormData()
    .title("How do I get points?")
    .body(`You have §l${getPoints(player)} ${CURRENCY}§r.\n\n${howLines(player).join("\n")}`)
    .button("Back");
  const res = await show(player, form);
  if (res && !res.canceled) await back();
}

/** Open the Ant Shop (does nothing for test players: they can't see screens). */
export function openShop(player) {
  shopScreen(player).catch((e) => console.warn(`[ants] shop failed: ${e} ${e?.stack ?? ""}`));
}

const guideButton = {
  label: (player) => `${styleOf(player)?.name ? `§6${styleOf(player).name}§r` : "Ant Shop"}\n§8${getPoints(player)} ${CURRENCY}`,
  icon: (player) => styleOf(player)?.icon ?? "textures/ants/items/shop",
  run: openShop,
};
addGuideButton(guideButton);

// ---- commands (the rest of /scriptevent ants:points is in points.js) -------------------------------
const SAY = {
  need_points: (r) => `§cYou need ${r.missing} more ${CURRENCY}.`,
  maxed: () => "§6That tool is already the best one!",
  locked: () => `§bReinforced Crystal is locked.§r ${LOCKED_TEXT}!`,
  already_owned: () => "§7You already have that tool.",
  not_owned: () => "§7You don't have that tool yet.",
  unknown_tool: () => `§cNo tool with that name. The tools are: ${TOOLS.map((t) => t.key).join(", ")}.`,
  no_queen: () => "§cGo home to your queen first.",
  not_free: () => "§7That tool isn't free. Buy it in the Ant Shop.",
};

addPointsCommand("buy", (player, words) => {
  const up = UPGRADE_BY_KEY[words[0]];
  if (up) {
    // "buy shell", "buy pantry": the next level of an upgrade from the "For the colony" page
    const result = buyUpgrade(player, up.key);
    if (result.ok) celebrateUpgrade(player, up, result);
    return { ...result, say: result.ok ? undefined : SAY[result.reason]?.(result) };
  }
  const result = buyOrUpgrade(player, words[0]);
  if (result.ok) celebrate(player, result);
  return { ...result, say: result.ok ? undefined : SAY[result.reason]?.(result) };
});
addPointsCommand("level", (player, words) => {
  const up = UPGRADE_BY_KEY[words[0]];
  const result = up ? setUpgradeLevel(player, up.key, words[1]) : setLevel(player, words[0], words[1]);
  return { ...result, say: result.ok ? `§7${(up ?? TOOL_BY_KEY[words[0]]).name}: level ${result.level}.` : SAY[result.reason]?.(result) };
});
addPointsCommand("all", (player, words) => {
  for (const tool of TOOLS) setLevel(player, tool.key, words[0] ?? TOP);
  return { ok: true, say: "§7Every tool is set." };
});
// "reinforced" (or "reinforced on"): what winning the Rumble does. "reinforced off": locked again.
addPointsCommand("reinforced", (player, words) => {
  if (words[0] === "off") {
    const keys = lockReinforced(player);
    return { ok: true, reason: "locked", keys, say: "§7Reinforced Crystal is locked again." };
  }
  const result = unlockReinforced(player, true);
  return { ok: true, reason: result.first ? "first_time" : "again", paid: result.upgraded.length, ...result };
});
addPointsCommand("back", (player) => {
  const given = getBack(player);
  return { ok: true, given, say: given.length ? `§aYou got ${given.length} tool${given.length > 1 ? "s" : ""} back.` : "§7You have all your tools." };
});
addPointsCommand("claim", (player, words) => {
  const result = claim(player, words[0]);
  return { ...result, say: result.ok ? undefined : SAY[result.reason]?.(result) };
});
onReset((player) => {
  for (const tool of TOOLS) fixInventory(player, tool.key, 0);
  player.setDynamicProperty("ants:tools", undefined);
  player.setDynamicProperty("ants:reinforced", undefined);
});

addCommand("shop", (player) => openShop(player));

addDebug("shop", (player) => ({
  carried: Object.fromEntries(TOOLS.map((t) => [t.key, carriedLevel(player, t.key)]).filter(([, n]) => n > 0)),
  held: heldTool(player)?.item.typeId,
  missing: missingTools(player).map((m) => `${m.key}:${m.level}`),
  foodBonus: foodBonus(player),
  reinforced: reinforcedUnlocked(player),
  top: reinforcedLine(player),
  title: shopTop(player).title,
  body: shopTop(player).body,
  guide: [guideButton.label(player), guideButton.icon(player)],
  discount: styleOf(player)?.discount ?? 0,
  // (the screens of the tools that are one step from Reinforced Crystal, or have it)
  screens: Object.fromEntries(TOOLS.filter((t) => ownedLevel(player, t.key) >= LOCKED_LEVEL - 1).map((t) => [t.key, toolLines(quote(player, t.key), t)])),
  quotes: Object.fromEntries(TOOLS.map((t) => [t.key, quote(player, t.key)])),
  buttons: TOOLS.map((t) => buttonText(quote(player, t.key), t)),
  upgrades: Object.fromEntries(shownUpgrades(player).map((u) => [u.key, { ...quoteUpgrade(player, u.key), button: upgradeButton(quoteUpgrade(player, u.key)) }])),
  how: howLines(player),
  // [shop pages hook] the extra pages' buttons, top ones first
  pages: [...shopPages.filter((p) => p.first), ...shopPages.filter((p) => !p.first)].filter((p) => pageShown(player, p)).map((p) => pageLabel(player, p)),
}));
