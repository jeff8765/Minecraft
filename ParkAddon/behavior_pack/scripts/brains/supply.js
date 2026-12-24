// The Supply Store (tools/park/things/shops.py): something to do besides waiting for dollars. A player walks in, taps crates
// (they carry at most SUPPLY.CARRY) and runs them to the Cafeteria and the gift shops: walking in with a crate is enough.
//   * every crate a shop has room for pays at once (more with more stars) and fills its stock: th.stock = { flour: 8, ... }
//   * a sale takes one from the stock of one of the kinds the shop needs (def.NEEDS); if there is some, the guest pays
//     SUPPLY.FRESH times the price. A shop without any stock sells as it always did: nobody has to do this
//   * now and then a RUSH ORDER: a shop wants certain crates before the time is up, for a big bonus; more for each in a row
// Not saved: the rush order. Saved with the thing: its stock.
import { system, world, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { OW, randInt, rand, pick, giveItem, takeItem, countItem, ding, tell, tellAll, title, sound, actionBar, particle } from "../util.js";
import { showForm } from "../ui.js";
import { state, saveState, things, thingById, defOf, addMoney, $ } from "../state.js";
import { rectOf, enterOf, isBusy } from "../build.js";
import { addBrain } from "../rides.js";
import { hooks, charge, parkActive } from "../guests.js";
import { say } from "../people.js";
import { stars } from "../park.js";
import { flakes, addBucks, W } from "../winter.js";
import { pageExtras, tipExtras } from "../desk.js";
import { hudWords } from "../hud.js";
import { addDebugCommand, reply } from "../commands.js";
import { SUPPLY, KINDS, SAYS, IDS } from "../shops_table.js";

const now = () => system.currentTick;
const KIND = Object.keys(KINDS);
const nameOf = (kind) => KINDS[kind].name;
const list = (want) => Object.entries(want).filter(([, n]) => n > 0).map(([k, n]) => `${n} ${nameOf(k)}`).join(", ");

const storeOf = () => things().find((th) => th.built && defOf(th)?.CRATES);
const shops = () => things().filter((th) => th.built && !isBusy(th) && defOf(th)?.NEEDS);
const inside = (p, th, grow = 0) => {
  const def = defOf(th);
  const r = rectOf(th, def, grow);
  const q = p.location;
  return p.dimension.id === "minecraft:overworld" && q.x >= r.x0 && q.x < r.x1 + 1 && q.z >= r.z0 && q.z < r.z1 + 1 && q.y >= th.y - 1 && q.y <= th.y + def.high;
};
const carried = (p) => Object.fromEntries(KIND.map((k) => [k, countItem(p, KINDS[k].item)]).filter(([, n]) => n > 0));
const total = (o) => Object.values(o).reduce((a, b) => a + b, 0);
const stockOf = (th, kind) => th.stock?.[kind] ?? 0;
const roomFor = (th, kind) => stockOf(th, kind) + SUPPLY.UNITS <= SUPPLY.MOST;
/** What one crate pays at a shop, in its own park's money. */
const cratePay = (def) => (def.zone ? SUPPLY.COLD_PAY + SUPPLY.COLD_STAR * flakes() : SUPPLY.PAY + SUPPLY.PAY_STAR * stars());
const cash = (def, n) => (def.zone ? W(n) : $(n));
const earn = (th, def, n) => {
  th.cash = (th.cash ?? 0) + n;
  (def.zone ? addBucks : addMoney)(n);
};

// ------------------------------------------------------------------------------- fresh things sell better
/** A guest buys something at a shop: takes one from its stock. -> how many times the price they pay */
hooks.fresh = (g, th, def) => {
  if (!def.NEEDS) return 1;
  const kind = pick(def.NEEDS);
  if (stockOf(th, kind) <= 0) return 1;
  th.stock[kind]--;
  return SUPPLY.FRESH;
};
/** The Cafeteria (its ticket is paid at the door): the rest of the price of something fresh. */
hooks.paid = (g, th, def) => {
  if (!def.NEEDS || def.LATER) return;
  const times = hooks.fresh(g, th, def);
  if (times <= 1) return;
  charge(g, th, def.ticket * (times - 1));
  if (Math.random() < 0.5) say(g, pick(SAYS.fresh_food));
};

// ------------------------------------------------------------------------------- the rush order
let rush; // { id, want: { kind: n }, n, until, pay }
let nextRush = 0;
let streak = 0;
let ignored = 0;
let hadStore;
const near = (p, th, far) => {
  const e = enterOf(th);
  return p.dimension.id === "minecraft:overworld" && (p.location.x - e.x) ** 2 + (p.location.z - e.z) ** 2 <= far * far;
};
function startRush(only) {
  const store = storeOf();
  const to = only ?? pick(shops().filter((th) => (defOf(th).zone ? world.getAllPlayers().some((p) => near(p, th, 60)) : true)));
  if (!store || !to) return undefined;
  const def = defOf(to);
  const n = randInt(...SUPPLY.RUSH_CRATES);
  const want = {};
  for (let i = 0; i < n; i++) {
    const k = pick(def.NEEDS);
    want[k] = (want[k] ?? 0) + 1;
  }
  const [a, b] = [enterOf(store), enterOf(to)];
  const way = Math.abs(a.x - b.x) + Math.abs(a.z - b.z);
  // (somebody may have to come from the far end of the park first)
  const from = Math.max(0, ...world.getAllPlayers().filter((p) => near(p, store, 120)).map((p) => Math.abs(p.location.x - a.x) + Math.abs(p.location.z - a.z)));
  const seconds = Math.round(SUPPLY.RUSH_TIME + (way + from) * SUPPLY.RUSH_BLOCK);
  rush = { id: to.id, want, n, until: now() + seconds * 20, pay: Math.round(n * cratePay(def) * SUPPLY.RUSH_PAY * (1 + SUPPLY.STREAK * Math.min(streak, SUPPLY.STREAK_MOST))) };
  tellAll(`§6§lRUSH ORDER!§r The §e${def.name}§r needs §b${list(want)}§r in ${seconds} seconds! Fetch it at the Supply Store: ${cash(def, rush.pay)} extra.`);
  for (const p of world.getAllPlayers()) ding(p, "note.bell", 1.2);
  return rush;
}
function endRush(won, player) {
  const def = defOf(thingById(rush.id) ?? {}) ?? {};
  if (won) {
    streak++;
    ignored = 0;
    earn(thingById(rush.id), def, rush.pay);
    const row = streak > 1 ? ` ${streak} in a row!` : "";
    tellAll(`§a§lRush order done!§r${row} The ${def.name} pays ${cash(def, rush.pay)} extra.`);
    if (player?.isValid) {
      title(player, "§a§lJust in time!", `§f${cash(def, rush.pay)}§f extra${row}`, 45);
      sound(player, "random.levelup", undefined, { volume: 0.8, pitch: 1.4 });
      for (let i = 0; i < 8; i++) particle(player.dimension, "minecraft:villager_happy", { x: player.location.x + rand(-1, 1), y: player.location.y + rand(0.5, 2.2), z: player.location.z + rand(-1, 1) });
    }
  } else {
    if (streak || rush.touched) tellAll("§7Too late for that rush order. The next one will come!");
    ignored = rush.touched ? 0 : ignored + 1;
    streak = 0;
  }
  rush = undefined;
  nextRush = now() + randInt(...SUPPLY.RUSH_EVERY) * 20;
}
hudWords.push(() => {
  if (!rush) return "";
  const s = Math.max(0, Math.ceil((rush.until - now()) / 20));
  return `§6§l${defOf(thingById(rush.id) ?? {})?.name ?? "Rush"}:§r §e${list(rush.want)}§r ${s <= 15 ? "§c" : "§f"}§l${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}§r  `;
});
system.runInterval(() => {
  const store = storeOf();
  if (rush && (!thingById(rush.id)?.built || !store)) rush = undefined;
  if (rush && now() >= rush.until) endRush(false);
  if (!store) {
    hadStore = undefined;
    return;
  }
  if (hadStore !== store.id) {
    hadStore = store.id;
    nextRush = now() + SUPPLY.RUSH_FIRST * 20;
  }
  if (!rush && parkActive() && state().open && ignored < SUPPLY.RUSH_IGNORED && now() >= nextRush) {
    if (!startRush()) nextRush = now() + 400;
  }
}, 20);

// ------------------------------------------------------------------------------- crates in, crates out
const told = new Map(); // player id -> when they were last told that a shop is full
function deliver(p, th) {
  const def = defOf(th);
  const have = carried(p);
  const pays = cratePay(def);
  const given = {};
  let full = false;
  for (const kind of def.NEEDS) {
    for (let n = have[kind] ?? 0; n > 0; n--) {
      const wanted = rush?.id === th.id && (rush.want[kind] ?? 0) > 0;
      if (!wanted && !roomFor(th, kind)) {
        full = true;
        break;
      }
      if (!takeItem(p, KINDS[kind].item, 1)) break;
      if (wanted) {
        rush.want[kind]--;
        rush.touched = true;
      }
      th.stock = { ...th.stock, [kind]: Math.min(SUPPLY.MOST, stockOf(th, kind) + SUPPLY.UNITS) };
      given[kind] = (given[kind] ?? 0) + 1;
    }
  }
  const n = total(given);
  if (n) {
    earn(th, def, n * pays);
    const s = state();
    s.crates = (s.crates ?? 0) + n;
    saveState();
    ding(p, "random.orb", 1.1);
    sound(OW(), "dig.wood", p.location, { volume: 0.8 });
    tell(p, `§a+${cash(def, n * pays)}§r for ${list(given)}. The ${def.name} sells it fresh now: guests pay double!`);
    if (rush?.id === th.id && total(rush.want) <= 0) endRush(true, p);
  } else if (full && now() - (told.get(p.id) ?? -400) > 200) {
    told.set(p.id, now());
    tell(p, `§7The ${def.name} has all the ${def.NEEDS.filter((k) => have[k]).map(nameOf).join(" and ")} it can store. Try again when guests have bought some.`);
  }
}
system.runInterval(() => {
  const store = storeOf();
  for (const p of world.getAllPlayers()) {
    try {
      const have = carried(p);
      if (!total(have)) continue;
      const th = shops().find((s) => inside(p, s, defOf(s).size[0] < 5 ? 1 : 0)); // (a cart: stand beside it)
      if (th) deliver(p, th);
      else if (now() % 40 < 10 && !(store && inside(p, store)) && !rush) {
        const to = shops().filter((s) => defOf(s).NEEDS.some((k) => have[k] && roomFor(s, k)));
        actionBar(p, `§bYou carry ${list(have)}.§f ${to.length ? `Take it to the ${defOf(to[0]).name}!` : "Every shop is full just now."}`);
      }
    } catch (e) {
      console.warn(`[park] supply: ${e}`);
    }
  }
}, 10);

/** What the shops could use now: { kind: crates }. */
function needs() {
  const out = {};
  for (const th of shops()) for (const k of defOf(th).NEEDS) if (roomFor(th, k)) out[k] = (out[k] ?? 0) + Math.floor((SUPPLY.MOST - stockOf(th, k)) / SUPPLY.UNITS);
  return out;
}
function takeCrate(p, th, kind) {
  if (!inside(p, th)) return tell(p, "§7Come inside the Supply Store to take a crate.");
  if (p.isSneaking) {
    if (takeItem(p, KINDS[kind].item, 1)) ding(p, "random.pop", 0.7);
    return;
  }
  const have = carried(p);
  if (total(have) >= SUPPLY.CARRY) {
    ding(p, "note.bass", 0.8);
    return tell(p, `§eYour arms are full!§r You can carry ${SUPPLY.CARRY} crates. Run them to a shop first. §7(Sneak and tap to put one back.)`);
  }
  giveItem(p, new ItemStack(KINDS[kind].item, 1));
  ignored = 0;
  ding(p, "random.pop", 1.1);
  const n = total(have) + 1;
  if (!shops().some((s) => defOf(s).NEEDS.includes(kind))) tell(p, `§eNobody needs ${nameOf(kind)} yet.§r Build a ${["toys", "hats"].includes(kind) ? "gift shop" : "Cafeteria"} first!`);
  actionBar(p, `§b${nameOf(kind)}!§f You carry ${n} of ${SUPPLY.CARRY} crates.`);
}
const lastTap = new Map();
addBrain("supply", {
  tap(th, def, player, block) {
    const kind = def.CRATES[block.typeId];
    if (kind) {
      if (now() - (lastTap.get(player.id) ?? -10) >= 5) {
        lastTap.set(player.id, now());
        takeCrate(player, th, kind);
      }
      return true;
    }
    if (block.typeId !== IDS.board) return false;
    void boardPage(player);
    return true;
  },
});
const bar = (n) => `${"§a" + "\u25A0".repeat(Math.ceil(n / 4))}§8${"\u25A0".repeat(SUPPLY.MOST / 4 - Math.ceil(n / 4))}§r`;
const stockLines = (th, def) => def.NEEDS.map((k) => `${bar(stockOf(th, k))} ${nameOf(k)}`);
async function boardPage(player) {
  const lines = [];
  if (rush) lines.push(`§6§lRUSH ORDER§r: ${defOf(thingById(rush.id))?.name} wants ${list(rush.want)}! ${Math.max(0, Math.ceil((rush.until - now()) / 20))} seconds left.`);
  for (const th of shops()) lines.push(`§l${defOf(th).name}§r (${cash(defOf(th), cratePay(defOf(th)))} a crate)\n${stockLines(th, defOf(th)).join("\n")}`);
  if (!lines.length) lines.push("Nobody needs anything yet. Build a Cafeteria or a gift shop!");
  lines.push(`§7Crates delivered so far: ${state().crates ?? 0}`);
  await showForm(player, new ActionFormData().title("Orders").body(`Tap a crate to take it (up to ${SUPPLY.CARRY}), then run into the shop that needs it.\n\n${lines.join("\n\n")}`).button("OK"));
}
pageExtras.push((th, def) => {
  if (!def.NEEDS || !storeOf()) return undefined;
  return { lines: ["§lIn stock§r (guests pay double for fresh things):", ...stockLines(th, def)] };
});
tipExtras.push(() => {
  if (!shops().length) return "";
  if (!storeOf()) return stars() >= 1 && !state().crates ? "§eWant to earn more? Buy a Supply Store and run crates to your shops!" : "";
  const n = needs();
  const empty = shops().find((th) => defOf(th).NEEDS.every((k) => stockOf(th, k) <= 0));
  return empty && total(n) ? `§eThe ${defOf(empty).name} has nothing fresh left. Fetch some crates at the Supply Store!` : "";
});

// ------------------------------------------------------------------------------- for the tests
// supply: what is going on;  rush <shop id>: a rush order now;  rush off / on;  rushtime <seconds>: that is all that is left of it
addDebugCommand("supply", (player) => reply({ rush: rush ? { ...rush, left: rush.until - now() } : null, streak, ignored, carried: player ? carried(player) : {}, needs: needs(), stock: Object.fromEntries(shops().map((th) => [th.id, th.stock ?? {}])), pay: Object.fromEntries(shops().map((th) => [th.id, cratePay(defOf(th))])) }));
addDebugCommand("rush", (player, words) => {
  if (words[0] === "off") {
    rush = undefined;
    ignored = 99;
    return reply("off");
  }
  if (words[0] === "on") {
    ignored = 0;
    nextRush = now() + 40;
    return reply("on");
  }
  reply(startRush(thingById(Number(words[0]))) ?? null);
});
addDebugCommand("rushtime", (player, words) => {
  if (rush) rush.until = now() + Number(words[0]) * 20;
  reply(!!rush);
});
addDebugCommand("stock", (player, words) => {
  const th = thingById(Number(words[0]));
  if (th) th.stock = Object.fromEntries(defOf(th).NEEDS.map((k) => [k, Number(words[1])]));
  saveState();
  reply(th?.stock ?? null);
});
