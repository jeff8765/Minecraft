// Ant Points: every player's wallet, how points are earned (award = again and again,
// first = one-time prizes), the little "+5" pop-ups, the sidebar score and the ants:points command.
//
// Prices and point values are NOT in this file: they come from shop_table.js, which is made
// from tools/ants/shop.py. The shop itself is shop.js; what the tools do is tools.js.
//
// Saved on each player:  ants:points (to spend), ants:points_earned (ever earned),
//                        ants:firsts (one-time prizes already won), ants:tools (see shop.js)
// Saved on the world:    ants:points_sidebar (show the score at the side of the screen?)
import { world, system, DisplaySlotId, ObjectiveSortOrder } from "@minecraft/server";
import { CURRENCY, SHARE_EARNINGS, SPOT_RANGE, EARN, FIRSTS } from "./shop_table.js";
import { BY_ID } from "./species.js";
import { antType, isAnt, tell, actionBar, isFriend, dist } from "./util.js";
import { onBecome } from "./morph.js";
import { onPower } from "./abilities.js";
import { addCommand, addDebug } from "./commands.js";

// ---- things you can tune -------------------------------------------------------------
const TOAST_DELAY = 10; // ticks to wait so several prizes at once make ONE pop-up
const CHAT_FROM = 10; // prizes this big also get a line in the chat
const OBJECTIVE = "ants_points"; // the scoreboard copy of the wallet (only a copy: tests and the sidebar read it)
// ---------------------------------------------------------------------------------------

let colony = {};
/** colony.js hands over { nestOf, colonySize, queenOf } so this file never has to import it. */
export function registerColony(api) {
  colony = { ...colony, ...api };
}
export const colonyApi = () => colony;

// ---- the wallet -------------------------------------------------------------------------
const number = (player, name) => {
  try {
    const v = player.getDynamicProperty(name);
    return typeof v === "number" ? v : 0;
  } catch {
    return 0;
  }
};

/** Points the player can spend right now. */
export const getPoints = (player) => number(player, "ants:points");
/** All the points the player ever earned (never goes down). */
export const getEarned = (player) => number(player, "ants:points_earned");

function setPoints(player, value) {
  player.setDynamicProperty("ants:points", Math.max(0, Math.round(value)));
  mirror(player);
}

/** Give (or with a negative number, take) points: this player only. Shows a pop-up. Returns the new total. */
export function addPoints(player, amount, reason, by) {
  amount = Math.round(Number(amount) || 0);
  if (!amount) return getPoints(player);
  const before = getPoints(player);
  setPoints(player, before + amount);
  if (amount > 0) player.setDynamicProperty("ants:points_earned", getEarned(player) + amount);
  toast(player, getPoints(player) - before, reason, by);
  return getPoints(player);
}

/** Pay for something: true and the points are gone, or false and nothing happens. */
export function spend(player, cost) {
  cost = Math.max(0, Math.round(Number(cost) || 0));
  if (getPoints(player) < cost) return false;
  if (cost) setPoints(player, getPoints(player) - cost);
  return true;
}

// ---- one-time prizes ---------------------------------------------------------------------
function firstsOf(player) {
  const text = player.getDynamicProperty("ants:firsts");
  return typeof text === "string" && text ? text.split(",") : [];
}

export function hasFirst(player, firstId) {
  return firstsOf(player).includes(firstId);
}

/** Pay a first-time prize (a FIRSTS row). Only once per player, never shared. Returns true if it paid just now. */
export function first(player, firstId) {
  const row = FIRSTS[firstId];
  if (!row || !player?.isValid) return false;
  const have = firstsOf(player);
  if (have.includes(firstId)) return false;
  have.push(firstId);
  player.setDynamicProperty("ants:firsts", have.join(","));
  const say = row.say ?? `First time: ${row.tip ?? firstId}!`;
  addPoints(player, row.points, say.replace(/[!.]$/, ""));
  tell(player, `§e★ ${say} §6+${row.points} ${CURRENCY}`);
  if (row.fact) tell(player, `§7${row.fact}`);
  return true;
}

// ---- prizes you can win again and again ---------------------------------------------------
const limits = new Map(); // "<player id>|<row>" -> { last: tick of the last pay, start: tick the minute began, paid: points this minute }

/** How many points this row may pay this player right now (0 when a limit says "not yet"). */
function allowed(who, eventId, row, wanted) {
  if (!row.cooldown && !row.per_minute) return wanted;
  const key = `${who}|${eventId}`;
  const now = system.currentTick;
  let l = limits.get(key);
  if (!l) limits.set(key, (l = { last: -1e9, start: now, paid: 0 }));
  if (row.cooldown && now - l.last < row.cooldown * 20) return 0;
  if (row.per_minute) {
    if (now - l.start >= 1200) {
      l.start = now;
      l.paid = 0;
    }
    wanted = Math.min(wanted, row.per_minute - l.paid);
  }
  if (wanted <= 0) return 0;
  l.last = now;
  l.paid += wanted;
  return wanted;
}

/**
 * Something that earns points happened (an EARN row), `count` times.
 * Respects the row's limits, pays everybody online when SHARE_EARNINGS is on, and pays the row's
 * first-time prize to `player`. `player` may be undefined for a colony event (pays everyone).
 * Returns the points each player got.
 */
export function award(player, eventId, count = 1) {
  const row = EARN[eventId];
  count = Math.floor(Number(count) || 0);
  if (!row || count <= 0) return 0;
  if (player && !player.isValid) return 0;
  const paid = allowed(player?.id ?? "everyone", eventId, row, row.points * count);
  if (paid <= 0) return 0;
  const label = row.text ?? row.toast ?? "";
  const everyone = !player || SHARE_EARNINGS;
  for (const p of everyone ? world.getAllPlayers() : [player]) {
    const by = player && p.id !== player.id ? player.name : undefined;
    addPoints(p, paid, label, by);
    if (paid >= CHAT_FROM) tell(p, `§e+${paid} ${CURRENCY} §7${by ? `(${by}: ${label})` : label}`);
  }
  if (player && row.first) first(player, row.first);
  return paid;
}

// ---- pop-ups ("+5 Ant Points") -------------------------------------------------------------
const pending = new Map(); // player id -> { sum, reason, by }

function toast(player, amount, reason, by) {
  let p = pending.get(player.id);
  if (!p) {
    pending.set(player.id, (p = { sum: 0 }));
    system.runTimeout(() => flush(player), TOAST_DELAY);
  }
  p.sum += amount;
  if (reason) {
    p.reason = reason;
    p.by = by;
  }
}

function flush(player) {
  const p = pending.get(player.id);
  pending.delete(player.id);
  try {
    if (!p || !p.sum || !player.isValid) return;
    const why = p.reason ? (p.by ? ` §7(${p.by}: ${p.reason})` : ` §7${p.reason}`) : "";
    actionBar(player, `§e${p.sum > 0 ? "+" : ""}${p.sum} ${CURRENCY}${why} §8| §f${getPoints(player)}`);
    if (p.sum > 0) player.playSound("random.orb", { volume: 0.5, pitch: 1.2 });
  } catch {}
}

// ---- the sidebar score ---------------------------------------------------------------------
// The scoreboard is made the first time it is needed (scripts start before the world exists).
function objective() {
  try {
    return world.scoreboard.getObjective(OBJECTIVE) ?? world.scoreboard.addObjective(OBJECTIVE, CURRENCY);
  } catch {
    return undefined;
  }
}

function mirror(player) {
  try {
    objective()?.setScore(player, getPoints(player));
  } catch {}
}

export const sidebarOn = () => world.getDynamicProperty("ants:points_sidebar") ?? true;

function applySidebar() {
  try {
    const board = world.scoreboard;
    if (sidebarOn()) {
      const o = objective();
      if (o) board.setObjectiveAtDisplaySlot(DisplaySlotId.Sidebar, { objective: o, sortOrder: ObjectiveSortOrder.Descending });
    } else if (board.getObjectiveAtDisplaySlot(DisplaySlotId.Sidebar)?.objective?.id === OBJECTIVE) {
      board.clearObjectiveAtDisplaySlot(DisplaySlotId.Sidebar);
    }
  } catch {}
}

/** Show or hide everyone's points at the side of the screen (remembered by the world). */
export function showSidebar(on) {
  world.setDynamicProperty("ants:points_sidebar", !!on);
  applySidebar();
}

world.afterEvents.playerSpawn.subscribe((ev) => {
  mirror(ev.player);
  if (ev.initialSpawn) applySidebar();
});

// a player who leaves comes off the sidebar (it would say "Player Offline"); the wallet itself stays saved
world.beforeEvents.playerLeave.subscribe((ev) => {
  let who;
  try {
    who = ev.player.scoreboardIdentity;
  } catch {}
  pending.delete(ev.player.id);
  if (!who) return;
  system.run(() => {
    try {
      world.scoreboard.getObjective(OBJECTIVE)?.removeParticipant(who);
    } catch {}
  });
});

// ---- prizes this file hands out by itself ---------------------------------------------------
onBecome((player, kind) => {
  if (!kind) return;
  first(player, "welcome");
  first(player, `be_${kind.key}`);
});

onPower((player) => first(player, "power"));

world.afterEvents.playerBreakBlock.subscribe((ev) => {
  if (isAnt(ev.player)) first(ev.player, "dig");
});

// (a bee is only in the "monster" family while it is angry: beating one always counts, whatever its mood just then)
const alwaysMonsters = new Set();
/** addMonster("ants:bee"): beating this kind of mob always pays like a monster. */
export const addMonster = (typeId) => alwaysMonsters.add(typeId);
const isMonster = (entity) => {
  try {
    return alwaysMonsters.has(entity.typeId) || entity.matches({ families: ["monster"] });
  } catch {
    return false;
  }
};
const isWildAnt = (entity) => entity.typeId === "ants:ant" && !entity.hasTag("ants_colony");
// small fry: beating a pest (a fly) pays the little "enemy_pest" row, not a monster's
const pests = new Set();
/** addPest("ants:fly"): this kind of monster is only a pest. */
export const addPest = (typeId) => pests.add(typeId);

world.afterEvents.entityDie.subscribe((ev) => {
  try {
    const dead = ev.deadEntity;
    const killer = ev.damageSource?.damagingEntity;
    if (!dead || !killer?.isValid) return;
    if (killer.typeId === "minecraft:player") {
      if (!isAnt(killer)) return;
      if (isWildAnt(dead)) {
        if (!isFriend(killer, dead)) award(killer, "enemy_ant");
      } else if (isMonster(dead)) award(killer, pests.has(dead.typeId) ? "enemy_pest" : "enemy_monster");
    } else if (killer.typeId === "ants:ant" && killer.hasTag("ants_colony")) {
      if (!isWildAnt(dead) && !isMonster(dead)) return;
      const owner = killer.getComponent("minecraft:tameable")?.tamedToPlayer;
      if (owner?.isValid) award(owner, pests.has(dead.typeId) ? "enemy_pest" : "colony_win");
    }
  } catch (e) {
    console.warn(`[ants] points for a fight failed: ${e}`);
  }
});

const FAR = Object.entries(FIRSTS).filter(([, row]) => row.far).map(([id, row]) => [id, row.far]);
let seconds = 0;

system.runInterval(() => {
  seconds++;
  for (const player of world.getAllPlayers()) {
    try {
      if (!isAnt(player)) continue;
      if (player.getProperty("ants:climb")) first(player, "climb");
      // walking far away from your queen
      const nest = colony.nestOf?.(player);
      if (nest && nest.dimension.id === player.dimension.id) {
        const away = dist(nest.location, player.location);
        for (const [id, blocks] of FAR) if (away >= blocks) first(player, id);
      }
      // meeting a wild ant of each kind
      if (seconds % 2 === 0) {
        for (const ant of player.dimension.getEntities({ type: "ants:ant", location: player.location, maxDistance: SPOT_RANGE, excludeTags: ["ants_colony"] })) {
          const kind = BY_ID[antType(ant)];
          if (kind) first(player, `spot_${kind.key}`);
        }
      }
      // your worker ants earn a little for you all the time
      if (seconds % 60 === 0) {
        const size = colony.colonySize?.(player) ?? 0;
        const row = EARN.colony_helps;
        if (size > 0 && row) award(player, "colony_helps", Math.ceil(size / (row.per_ants ?? 4)));
      }
    } catch {}
  }
}, 20);

// ---- /scriptevent ants:points ...  (see the list in design/ant_points.md) -------------------
const subs = {};
/**
 * shop.js and tools.js add their own words: addPointsCommand("buy", (player, words) => result).
 * result: { ok, reason?, paid?, say? } - `say` is told to the player in friendly words.
 */
export const addPointsCommand = (name, fn) => (subs[name] = fn);

function toolsText(player) {
  try {
    const owned = JSON.parse(player.getDynamicProperty("ants:tools") ?? "{}");
    return Object.entries(owned).map(([k, v]) => `${k}:${v}`).join(",") || "-";
  } catch {
    return "-";
  }
}

addPointsCommand("get", (player) => ({
  ok: true, say: `§6${player.name}:§r ${getPoints(player)} ${CURRENCY} to spend (${getEarned(player)} earned so far). Tools: ${toolsText(player)}` }));
addPointsCommand("add", (player, words) => {
  const n = Math.round(Number(words[0]));
  if (!Number.isFinite(n)) return { ok: false, reason: "not_a_number" };
  const before = getPoints(player);
  addPoints(player, n, "A present");
  return { ok: true, paid: getPoints(player) - before };
});
addPointsCommand("set", (player, words) => {
  const n = Math.round(Number(words[0]));
  if (!Number.isFinite(n) || n < 0) return { ok: false, reason: "not_a_number" };
  setPoints(player, n);
  return { ok: true, say: `§eYou now have ${n} ${CURRENCY}.` };
});
addPointsCommand("award", (player, words) => {
  if (!EARN[words[0]]) return { ok: false, reason: "unknown_row", say: `§cNo prize called "${words[0]}".` };
  const paid = award(player, words[0], words[1] === undefined ? 1 : Number(words[1]));
  return { ok: paid > 0, reason: paid > 0 ? undefined : "limit", paid };
});
addPointsCommand("first", (player, words) => {
  if (!FIRSTS[words[0]]) return { ok: false, reason: "unknown_row", say: `§cNo first-time prize called "${words[0]}".` };
  const paid = first(player, words[0]);
  return { ok: paid, reason: paid ? undefined : "already_paid", paid: paid ? FIRSTS[words[0]].points : 0 };
});
addPointsCommand("sidebar", (player, words) => {
  showSidebar(words[0] !== "off");
  return { ok: true, say: words[0] === "off" ? "§7The points list is hidden." : "§7The points list is showing." };
});
const resetters = [];
/** shop.js adds what else "reset" has to forget (tools). */
export const onReset = (fn) => resetters.push(fn);
addPointsCommand("reset", (player) => {
  setPoints(player, 0);
  player.setDynamicProperty("ants:points_earned", undefined);
  player.setDynamicProperty("ants:firsts", undefined);
  for (const key of [...limits.keys()]) if (key.startsWith(`${player.id}|`) || key.startsWith("everyone|")) limits.delete(key);
  for (const fn of resetters) fn(player);
  return { ok: true, say: `§7Your ${CURRENCY}, tools and first-time prizes are back to the start.` };
});

addCommand("points", (player, words) => {
  const fn = subs[words[0] ?? "get"];
  let result = { ok: false, reason: "unknown_command", say: `§cants:points doesn't know "${words[0]}".` };
  if (fn) {
    try {
      result = fn(player, words.slice(1)) ?? { ok: true };
    } catch (e) {
      console.warn(`[ants] points ${words[0]} failed: ${e} ${e?.stack ?? ""}`);
      result = { ok: false, reason: "error" };
    }
  }
  // exactly one line that tests (and grown-ups at the server console) can read
  console.log(
    `[ants] points ${player.name} ok=${!!result.ok} reason=${result.reason ?? "-"} points=${getPoints(player)} ` +
      `earned=${getEarned(player)} tools=${toolsText(player)} paid=${result.paid ?? 0}`,
  );
  if (result.say) tell(player, result.say);
});

addDebug("points", (player) => {
  let tools = {};
  try {
    tools = JSON.parse(player.getDynamicProperty("ants:tools") ?? "{}");
  } catch {}
  return { points: getPoints(player), earned: getEarned(player), tools, firsts: firstsOf(player), sidebar: sidebarOn() };
});
