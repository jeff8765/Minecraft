// The Check-In Desk: the park's money box and its shop. Tap it to see how the park is doing, buy kits, look at
// everything you have built (My Park), make the Check-In Station better, and read the Park Guide.
// Tapping a ride's sign (or any other block of ours that belongs to a thing) opens that thing's own page.
import { world, system } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { tell, tellAll, title, ding, heldItem } from "./util.js";
import { showForm } from "./ui.js";
import { PARK, STAR_WORDS, GUIDE, IDS, SAFE, UPGRADES } from "./park_table.js";
import { THINGS, THING } from "./things_table.js";
import { ADDONS, addonByKey, compose } from "./addons.js";
import { state, saveState, money, spend, things, thingById, defOf, siteThing, $ } from "./state.js";
import { thingAt, canPlace, makeRoom, originFor, enterOf, clearThing, buildThing, isBusy, isLoaded } from "./build.js";
import { markDirty } from "./grid.js";
import { brainOf, removeMobs, ensureMobs, forget } from "./rides.js";
import { guestCount, mostWinterGuests, lostThings, whyNobody, wants, evictFrom, hooks } from "./guests.js";
import { points, stars, starText, toNextStar, checkin, mostGuests, happiness, happyWord, parkingLot } from "./park.js";
import { upgradeByKey, upLevel, nextUp, upWords, payTimes } from "./upgrades.js";
import { kitKey, giveKit, packUp, mend } from "./kits.js";
import { safetyTip, guardReach, hasTaser, buyTaser } from "./security.js";
import { WINTER, LODGE, FLAKE_WORDS } from "./winter_table.js";
import { own, bucks, addBucks, spendBucks, W, flakes, flakeText, toNextFlake, winterPoints, winterMood, winterOpen, lodge, lodgeLevel } from "./winter.js";
import { addCommand, addDebugCommand, reply } from "./commands.js";

// (a page shows up only when there is something to sell on it; a thing of any other group is not for sale: the
// better levels of a building are reached by upgrading it)
const PAGES = [
  ["rides", "Buy rides", "textures/bounce/items/kit_mini_tramp"],
  ["food", "Food: the Cafeteria and its add-ons", "textures/bounce/items/kit_cafeteria1"],
  ["shops", "Grip socks", "textures/bounce/items/kit_sock_shop"],
  ["hotel", "Hotel", "textures/bounce/items/kit_hotel1"],
  ["decor", "Buy decorations", "textures/bounce/items/kit_flags"],
  ["safety", "Gate, parking, safety", "textures/bounce/items/kit_guard_dog"],
].filter(([group]) => THINGS.some((t) => t.group === group && !t.zone));
const WINTER_PAGES = [
  ["rides", "Winter rides", "textures/bounce/items/kit_tube_hill"],
  ["food", "Warm food and cold treats", "textures/bounce/items/kit_cocoa_cabin"],
  ["shops", "Winter gift shop", "textures/bounce/items/kit_snow_shop"],
  ["decor", "Winter decorations", "textures/bounce/items/kit_singing_pine"],
].filter(([group]) => THINGS.some((t) => t.group === group && t.zone === "winter"));

/** Other files add to a thing's page: pageExtras.push((th, def) => ({ lines: [words], buttons: [{ text, icon, run(player, th) }] })), and
 *  to the desk's tip: tipExtras.push(() => words or ""). pageExtras.list(player, back): the page about shops at the rides' exits. */
export const pageExtras = [];
export const tipExtras = [];

/** The money, the marks (stars or snowflakes) and the words that go with a thing: the trampoline park's or the winter park's. */
const WATER_SIDE = { zone: undefined, pages: PAGES, has: money, spend, $, marks: stars, mark: "star", name: "The park", coins: "dollars", home: (p) => openDesk(p) };
const WINTER_SIDE = { zone: "winter", pages: WINTER_PAGES, has: bucks, spend: spendBucks, $: W, marks: flakes, mark: "snowflake", name: WINTER.NAME, coins: "Winter Bucks", home: (p) => openLodge(p) };
const sideOf = (def) => (def?.zone === "winter" ? WINTER_SIDE : WATER_SIDE);
const many = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
const tooFew = (S, name, need) => `The ${name} needs ${S.zone ? `${S.name} to have` : "a park with"} ${many(need, S.mark)}.`;
const tooPoor = (S, name, price) => `Not enough ${S.coins}. The ${name} costs ${S.$(price)}§c; ${S.zone ? "you have" : "the park has"} ${S.$(S.has())}§c.`;
/** What a guest pays at a thing now (with the park upgrades). */
const ticketOf = (def) => Math.round(def.ticket * payTimes(def));
const feeOf = (fee) => Math.round(fee * payTimes({ brain: "checkin" }));
const iconOf = (def) => `textures/bounce/items/kit_${def.key}`;

/** One helpful line for the desk: the thing most worth doing next. */
export function tip() {
  const lost = lostThings();
  if (lost.length) return `§cGuests can't walk to the ${defOf(lost[0]).name}. Leave them a path to its entrance!`;
  const safety = safetyTip();
  if (safety) return safety;
  const why = whyNobody();
  if (why) return `§e${why}`;
  const rides = things().filter((th) => th.built && !defOf(th)?.zone && ["rides", "food", "hotel"].includes(defOf(th)?.group));
  if (wants("food") >= 2 && !rides.some((th) => defOf(th).food)) return "§eGuests are hungry! Buy a Cafeteria.";
  if (wants("room") >= 3) return "§eThe rides are full. Guests want more of them!";
  if (wants("more") >= 2 || rides.length < 3) return "§eGuests want more to do. Buy another ride!";
  const c = checkin();
  if (guestCount() >= mostGuests() - 1) {
    const lot = parkingLot();
    const first = THINGS.find((t) => t.PARKING && t.group !== "start");
    if (c.next && guestCount() >= c.now.most) return "§eThe park is full. A better Check-In Station lets more guests in.";
    if (!lot && first && stars() >= first.stars) return `§eThe park is full. A ${first.name} makes room for more guests.`;
    if (lot && defOf(lot).up) return "§eThe park is full. Make your parking lot better (My Park) and more guests fit.";
    if (canImprove("room")) return `§eThe park is full. The park upgrade ${upgradeByKey("room").name} makes room for more guests.`;
  }
  if (stars() >= LODGE[0].stars && !lodge() && money() >= LODGE[0].price) return "§bBrrr! You can build a winter park now: look at the page Winter park.";
  for (const fn of tipExtras) {
    const words = fn();
    if (words) return words;
  }
  if (points().beauty < 10) return "§eDecorations make the park prettier, and prettier parks get more stars.";
  const up = UPGRADES.find((u) => canImprove(u.key));
  if (up) return `§eYou can pay for a park upgrade: ${up.name}. Look at the page Park upgrades!`;
  return "§aYour park is doing well!";
}

/** Buy a kit with the park's dollars, or a winter thing's with Winter Bucks. -> what to say if it can't be done, or null */
export function buyKit(player, key) {
  const def = THING[key];
  const S = sideOf(def);
  if (!def || !(S.pages.some(([group]) => group === def.group) || (def.group === "upgrades" && !S.zone))) return "The shop does not sell that.";
  if (S.zone && !lodge()?.built) return "Build the Winter Lodge first.";
  if (S.marks() < def.stars) return tooFew(S, def.name, def.stars);
  if (!S.spend(def.price)) return tooPoor(S, def.name, def.price);
  if (player) {
    giveKit(player, key);
    ding(player, "random.levelup", 1.2);
    tell(player, `§aYou bought a ${def.name} Kit!§r Hold it, look at the ground and tap to build it. Its entrance goes where you tap.`);
  }
  return null;
}

async function shopPage(player, group, name, S = WATER_SIDE) {
  const list = THINGS.filter((t) => t.group === group && t.zone === S.zone).sort((a, b) => a.price - b.price);
  const st = S.marks();
  const form = new ActionFormData().title(name).body(`${S.zone ? "You have" : "The park has"} ${S.$(S.has())}.`);
  for (const def of list) {
    if (st < def.stars) form.button(`§8${def.name}\nneeds ${many(def.stars, S.mark)}`, iconOf(def));
    else form.button(`${def.name}\n${S.zone ? `§1W$${def.price}` : `§2$${def.price}`}`, iconOf(def));
  }
  const extra = group === "food" && !S.zone ? ADDONS : []; // the food page also has the Cafeteria's add-ons
  for (const a of extra) addonButton(form, a, st, cafes().length > 0 && cafes().every((th) => hasAddon(th, a.key)));
  const exits = group === "shops" && !S.zone && pageExtras.list;
  if (exits) form.button("Exit through the gift shop\n§8a shop at the end of a ride", "textures/bounce/items/kit_exit_shop_r");
  const taser = group === "safety" && !S.zone; // the safety page also has the Taser
  if (taser) form.button(hasTaser() ? "Taser\n§8yours: get another one" : st < SAFE.TASER.stars ? `§8Taser\nneeds ${SAFE.TASER.stars} stars` : `Taser\n§2$${SAFE.TASER.price}`, "textures/bounce/items/taser");
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  if (taser && r.selection === list.length) {
    if (!(await taserPage(player))) return shopPage(player, group, name, S);
    return;
  }
  if (exits && r.selection === list.length) return exits(player, () => shopPage(player, group, name, S));
  const add = extra[r.selection - list.length];
  if (add) {
    if (!(await addonPage(player, add))) return shopPage(player, group, name);
    return;
  }
  const def = list[r.selection];
  if (!def) return S.home(player);
  if (st < def.stars) {
    tell(player, `§7${tooFew(S, def.name, def.stars)} ${S.zone ? "It" : "Yours"} has ${st}.`);
    return shopPage(player, group, name, S);
  }
  if (await kitPage(player, def, S)) return;
  return shopPage(player, group, name, S);
}

/** The page of one kit. -> true if it was bought */
async function kitPage(player, def, S = WATER_SIDE) {
  const facts = [`Size: ${def.size[0]} x ${def.size[1]} blocks.`];
  if (def.ticket) facts.push(`Guests pay ${S.$(ticketOf(def))} for ${def.SHOP ? "a present" : "a go"}.`);
  if (def.PARKING) facts.push(`${def.PARKING.room} more guests fit in the park.`);
  if (def.cap) facts.push(`${def.cap} guest${def.cap > 1 ? "s" : ""} at once.`);
  if (def.fun + def.beauty) facts.push(`${S.zone ? "Winter" : "Park"} points: +${def.fun + def.beauty}.`);
  const ask = new MessageFormData()
    .title(def.name)
    .body(`${def.says}\n\n${facts.join("\n")}\n\nPrice: ${S.$(def.price)}\n${S.zone ? "You have" : "The park has"}: ${S.$(S.has())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (a && !a.canceled && a.selection === 0) {
    const say = buyKit(player, def.key);
    if (!say) return true;
    tell(player, `§c${say}§r`);
  }
  return false;
}

// ------------------------------------------------------------------------------- park upgrades (upgrades.js)
/** Can the park buy the next level of this upgrade now? */
const canImprove = (key) => {
  const next = nextUp(key);
  return !!next && stars() >= next.stars && money() >= next.price;
};
/** Buy the next level of a park upgrade. -> what to say if it can't be done, or null */
export function buyUpgrade(player, key, anyStars = false) {
  const u = upgradeByKey(key);
  if (!u) return "The shop does not sell that.";
  const next = nextUp(key);
  if (!next) return `${u.name}: that is as good as it gets!`;
  if (stars() < next.stars && !anyStars) return `That needs a park with ${many(next.stars, "star")}.`;
  if (!spend(next.price)) return `Not enough dollars. ${u.name} level ${next.level} costs ${$(next.price)}§c; the park has ${$(money())}§c.`;
  const s = state();
  s.ups = { ...s.ups, [key]: next.level };
  saveState();
  tellAll(`§aPark upgrade: §l${u.name}, level ${next.level}§r§a!§r ${upWords(key, next.level)}`);
  if (player) {
    title(player, `§a${u.name}!`, `§flevel ${next.level} of ${u.steps.length}`, 50);
    ding(player, "random.levelup", 1.1);
  }
  return null;
}

/** All the park upgrades, and the buildings sold with them (the Party Room). */
async function upgradesPage(player) {
  const st = stars();
  const houses = THINGS.filter((t) => t.group === "upgrades" && !t.zone);
  const form = new ActionFormData().title("Park upgrades").body(`They make your whole park better. The park has ${$(money())}.`);
  for (const def of houses) {
    const got = things().some((th) => th.key === def.key);
    form.button(st < def.stars ? `§8${def.name}\nneeds ${many(def.stars, "star")}` : `${def.name}\n${got ? "§8you have it" : `§2$${def.price}`}`, iconOf(def));
  }
  for (const u of UPGRADES) {
    const next = nextUp(u.key);
    const level = `level ${upLevel(u.key)} of ${u.steps.length}`;
    if (!next) form.button(`${u.name}\n§1the best there is!`, u.icon);
    else if (st < next.stars) form.button(`§8${u.name} (${level})\nneeds ${many(next.stars, "star")}`, u.icon);
    else form.button(`${u.name}\n§2$${next.price}§8  ${level}`, u.icon);
  }
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const house = houses[r.selection];
  const u = UPGRADES[r.selection - houses.length];
  if (house) {
    if (things().some((th) => th.key === house.key)) tell(player, `§7The park has its ${house.name} already.`);
    else if (st < house.stars) tell(player, `§7${tooFew(WATER_SIDE, house.name, house.stars)} Yours has ${st}.`);
    else if (await kitPage(player, house)) return;
    return upgradesPage(player);
  }
  if (!u) return openDesk(player);
  await upgradePageOf(player, u);
  return upgradesPage(player);
}

async function upgradePageOf(player, u) {
  const n = upLevel(u.key);
  const next = nextUp(u.key);
  const facts = [n ? `§lNow§r (level ${n}): ${upWords(u.key, n)}` : "You don't have it yet."];
  if (!next) {
    await showForm(player, new ActionFormData().title(u.name).body(`${u.says}\n\n${facts[0]}\n\nThat is the best there is!`).button("Back"));
    return;
  }
  facts.push(`§lLevel ${next.level}§r: ${upWords(u.key, next.level)}`);
  if (stars() < next.stars) facts.push(`§cIt needs a park with ${many(next.stars, "star")}; yours has ${stars()}.§r`);
  const ask = new MessageFormData()
    .title(u.name)
    .body(`${u.says}\n\n${facts.join("\n")}\n\nPrice: ${$(next.price)}\nThe park has: ${$(money())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return;
  const say = buyUpgrade(player, u.key);
  if (say) tell(player, `§c${say}§r`);
}

/** The Taser: bought once for the whole park; whoever lost theirs gets another for nothing. -> true if the player got one */
async function taserPage(player) {
  if (!hasTaser() && stars() >= SAFE.TASER.stars) {
    const ask = new MessageFormData()
      .title("Taser")
      .body(`Hold it, look at a robber up to ${SAFE.TASER.reach} blocks away and use it. BZZZT! Caught!\n\n§eBe careful:§r a new robber wants to race it. They call him Thunder Legs, and he is twice as fast as Fast Legs...\n\nPrice: ${$(SAFE.TASER.price)}\nThe park has: ${$(money())}`)
      .button1("Buy it!")
      .button2("Not now");
    const a = await showForm(player, ask);
    if (!a || a.canceled || a.selection !== 0) return false;
  }
  const say = buyTaser(player);
  if (say) tell(player, `§c${say}§r`);
  return !say;
}

// ------------------------------------------------------------------------------- the Cafeteria's add-ons (addons.js)
const cafes = () => things().filter((th) => th.built && defOf(th)?.ADDONS);
const hasAddon = (th, key) => (th.adds ?? []).some(([k]) => k === key);
function addonButton(form, a, st, got) {
  form.button(got ? `§8${a.name}\nyou have it` : st < a.stars ? `§8${a.name}\nneeds ${a.stars} stars` : `${a.name}\n§2$${a.price}§8 add-on`, a.icon);
}

// ---- making room: what stands in the way of a bigger building goes back into its kit first
const names = (list) => {
  const n = new Map();
  for (const th of list) n.set(defOf(th).name, (n.get(defOf(th).name) ?? 0) + 1);
  return [...n].map(([name, k]) => (k > 1 ? `${k} x ${name}` : name)).join(", ");
};
/** The words on a "Buy it!" page about what has to go, or [] */
function roomFacts(room) {
  if (!room) return [];
  if (!room.ok) return [`§c${room.why}§r`];
  if (!room.clear.length) return [];
  const ids = room.clear.map((th) => th.id);
  const shops = things().filter((s) => ids.includes(s.of) && !ids.includes(s.id)); // (a ride takes the gift shop at its exit along)
  const paid = [...room.clear, ...shops].some((th) => defOf(th).retired || defOf(th).REFUND || th.adds?.length);
  return ["", `§6§lIn the way:§r ${names([...room.clear, ...shops])}.`, `The builders can pack ${ids.length > 1 ? "them" : "it"} up first. You get the kit${ids.length > 1 ? "s" : ""} back and can build ${ids.length > 1 ? "them" : "it"} somewhere else.${paid ? " (Add-ons, gift shops and old stands give their dollars back.)" : ""}`];
}
const buyWords = (room) => (room?.ok && room.clear.length ? "Pack up and build!" : "Buy it!");
/** Did the player say yes to packing up all of these? (agreed: a list of ids, or "all") */
const mayClear = (clear, agreed) => agreed === "all" || clear.every((th) => agreed?.includes(th.id));
/** Pack things up (their kits go to the player); go() when the last one is gone. go() -> what to say if it can't be done, or null */
function packAll(player, list, go) {
  const ids = list.map((th) => th.id);
  for (const th of list) if (th.built && !isBusy(th)) packUp(player, th); // (a gift shop may have gone with its ride)
  let left = 400;
  const run = system.runInterval(() => {
    if (things().some((th) => ids.includes(th.id)) && --left > 0) return;
    system.clearRun(run);
    const say = left > 0 ? go() : "The builders could not pack everything up. Try again.";
    if (say && player?.isValid) tell(player, `§c${say}§r`);
  }, 3);
}

/** Where an add-on would go: the side with fewer of them, else the other one, else (makeRoom) the side where the least has to be
 *  packed up. -> { ok, adds, def, o, clear } or { ok: false, why } */
function addonPlace(th, key) {
  const wide = (side) => (th.adds ?? []).reduce((n, [k, s]) => n + (s === side ? addonByKey(k)?.width ?? 0 : 0), 0);
  const tries = (wide("l") < wide("r") ? ["l", "r"] : ["r", "l"]).map((side) => {
    const adds = [...(th.adds ?? []), [key, side]];
    const def = compose(THING[th.key], adds);
    const o = originFor(def, enterOf(th), th.f);
    return { adds, def, o, ...makeRoom(def, o, th.id) };
  });
  return tries.filter((t) => t.ok).sort((a, b) => a.clear.length - b.clear.length)[0] ?? { ok: false, why: tries[0].why };
}

/** Build an add-on onto a cafeteria. agreed: the ids of the things that may be packed up to make room for it (or "all").
 *  -> what to say if it can't be done, or null */
export function buyAddon(player, th, key, anyStars = false, agreed = undefined) {
  const a = addonByKey(key);
  const old = th && defOf(th);
  if (!a || !old?.ADDONS) return "That goes onto a Cafeteria.";
  if (hasAddon(th, key)) return `This ${old.name} already has a ${a.name}.`;
  if (stars() < a.stars && !anyStars) return `The ${a.name} needs a park with ${a.stars} stars.`;
  if (!th.built || isBusy(th)) return "The builders are still busy with it.";
  if (!isLoaded(th)) return "It is too far away. Go closer first.";
  const { ok, why, adds, def, o, clear } = addonPlace(th, key);
  if (!ok || !mayClear(clear, agreed)) return `The ${a.name} needs ${a.width} free blocks beside the ${old.name}, all the way back, on either side. ${why ?? `In the way: ${names(clear)}.`}`;
  if (money() < a.price) return `Not enough dollars. The ${a.name} costs $${a.price}; the park has $${money()}.`;
  if (clear.length) {
    packAll(player, clear, () => (thingById(th.id) ? buyAddon(player, th, key, anyStars) : null));
    return null;
  }
  spend(a.price);
  rebuildAs(th, old, def, o, { adds }, () => tellAll(`§aThe ${def.name} has a §l${a.name}§r§a!§r`));
  if (player) {
    title(player, `§a${a.name}!`, "§fThe builders are at work", 50);
    ding(player, "random.levelup", 1.1);
  }
  return null;
}

/** The page of one add-on. -> true if it was bought */
async function addonPage(player, a, th) {
  const list = cafes();
  if (!list.length) {
    tell(player, `§eThe ${a.name} is built onto a Cafeteria.§r Buy and build a Cafeteria first.`);
    return false;
  }
  const to = th ?? list.find((c) => !hasAddon(c, a.key));
  if (!to || hasAddon(to, a.key)) {
    tell(player, `§7Your ${defOf(to ?? list[0]).name} already has a ${a.name}.`);
    return false;
  }
  if (stars() < a.stars) {
    tell(player, `§7The ${a.name} needs a park with ${a.stars} stars. Yours has ${stars()}.`);
    return false;
  }
  const room = to.built && !isBusy(to) && isLoaded(to) ? addonPlace(to, a.key) : undefined;
  const facts = [`An add-on for your ${defOf(to).name}: it needs ${a.width} free blocks beside it.`, `Guests pay $${a.ticket} more there, and 2 more can sit.`, `Park points: +${a.fun}.`, ...roomFacts(room)];
  const ask = new MessageFormData()
    .title(a.name)
    .body(`${a.says}\n\n${facts.join("\n")}\n\nPrice: ${$(a.price)}\nThe park has: ${$(money())}`)
    .button1(buyWords(room))
    .button2("Not now");
  const r = await showForm(player, ask);
  if (!r || r.canceled || r.selection !== 0) return false;
  const say = buyAddon(player, to, a.key, false, room?.clear?.map((x) => x.id));
  if (say) tell(player, `§c${say}§r`);
  return true;
}

/** All the add-ons of one cafeteria. */
async function addonsPage(player, th) {
  const def = defOf(th);
  const form = new ActionFormData().title(`${def.name}: add-ons`).body(`Pick one to build it onto the ${def.name}. The park has ${$(money())}.`);
  for (const a of ADDONS) addonButton(form, a, stars(), hasAddon(th, a.key));
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const a = ADDONS[r.selection];
  if (!a) return thingPage(player, th);
  if (!(await addonPage(player, a, th))) return addonsPage(player, th);
}

/** A thing's own page: how it is doing, pack it up, mend it. */
export async function thingPage(player, th) {
  const def = defOf(th);
  if (!def) return;
  const isSite = def.brain === "checkin";
  const S = sideOf(def);
  const lines = [];
  if (def.brain === "lodge") lines.push(`Guests checked in: §l${th.n ?? 0}§r`, `Winter Bucks taken here: ${W(th.cash ?? 0)}`);
  else if (isSite) lines.push(`Guests checked in: §l${th.n ?? 0}§r`, `Dollars taken here: ${$(th.cash ?? 0)}`);
  else {
    if (def.PARKING) lines.push(`Cars parked so far: §l${th.n ?? 0}§r`, `${def.PARKING.room} more guests fit in the park because of it.`);
    else if (brainOf(def)) lines.push(`Goes so far: §l${th.n ?? 0}§r`);
    if (def.ticket) lines.push(`${S.zone ? "Winter Bucks" : "Dollars"} earned: ${S.$(th.cash ?? 0)} (${S.$(ticketOf(def))} a go)`);
    if (def.fun + def.beauty) lines.push(`${S.zone ? "Winter" : "Park"} points: ${def.fun + def.beauty}`);
    if (lostThings(S.zone).some((l) => l.id === th.id)) lines.push("§cGuests can't walk to its entrance!§r");
    if (th.broken) lines.unshift("§c§lIt is broken!§r§c Mend it to open it again.§r");
    if (def.GUARD) {
      lines.push(`Catches robbers who come within ${def.GUARD.radius} blocks.`);
      const reach = guardReach(th, def);
      if (reach) lines.push(reach.ok ? "§2It guards the Check-In Desk.§r" : `§cToo far from the Check-In Desk to guard it (${reach.far} blocks).§r Pack it up and build it closer.`);
    }
    if (def.GATE) lines.push(`Guests walk in through it. It brings ${Math.round((def.GATE.more - 1) * 100)}% more guests.`);
  }
  if (def.ADDONS) lines.push(`Add-ons: ${th.adds?.length ? th.adds.map(([k]) => addonByKey(k)?.name).join(", ") : "none yet"}`);
  if (def.retired) lines.push(`§6The shop doesn't sell this any more.§r ${def.retired}`);
  const up = nextLevel(th);
  const extras = pageExtras.map((fn) => fn(th, def)).filter(Boolean);
  for (const x of extras) lines.push(...(x.lines ?? []));
  const own = extras.flatMap((x) => x.buttons ?? []);
  const form = new ActionFormData().title(def.name).body(lines.join("\n") || def.says);
  form.button(`Pack it up\n§8get ${def.retired || def.REFUND ? `${S.zone ? "W" : ""}$${def.price}` : "its kit"} back`, "textures/ui/icon_import");
  form.button("Mend it\n§8build its blocks again", "textures/ui/anvil_icon");
  const more = def.ADDONS && ADDONS.length ? 1 : 0;
  if (more) form.button(`Add-ons\n§8${th.adds?.length ?? 0} of ${ADDONS.length}`, ADDONS[0].icon);
  if (up) form.button(`Make it better: ${THING[up.key].name}\n${S.zone ? `§1W$${up.price}` : `§2$${up.price}`}`, iconOf(THING[up.key]));
  for (const b of own) form.button(b.text, b.icon);
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const last = (up ? 2 : 1) + more;
  if (r.selection > last) return own[r.selection - last - 1]?.run(player, th);
  if (more && r.selection === 2) return addonsPage(player, th);
  if (r.selection === 2 + more) return upgradePage(player, th);
  if (r.selection === 0) {
    if (isSite) {
      const ask = new MessageFormData()
        .title("Pack up the Check-In Station?")
        .body("While it is packed up the park is closed and no guests come. Build it again to open the park (the other things stay where they are).")
        .button1("Pack it up")
        .button2("Leave it");
      const a = await showForm(player, ask);
      if (!a || a.canceled || a.selection !== 0) return;
    }
    if (def.brain === "lodge") {
      const ask = new MessageFormData()
        .title("Pack up the winter park?")
        .body("The Lodge goes back into its kit and all the snow melts. You keep your Winter Bucks. (Winter rides must be packed up first.)")
        .button1("Pack it up")
        .button2("Leave it");
      const a = await showForm(player, ask);
      if (!a || a.canceled || a.selection !== 0) return;
    }
    const say = packUp(player, th);
    if (say) tell(player, `§c${say}§r`);
  } else {
    const say = mend(player, th);
    if (say) tell(player, `§c${say}§r`);
  }
}

async function myPark(player, S = WATER_SIDE) {
  const list = things().filter((th) => defOf(th) && defOf(th).zone === S.zone);
  const form = new ActionFormData().title(S.zone ? "My Valley" : "My Park").body(list.length ? "Everything you have built. Pick one to pack it up or mend it." : "Nothing is built yet.");
  for (const th of list) {
    const def = defOf(th);
    form.button(`${def.name}\n§8${def.ticket || def.brain === "checkin" || def.brain === "lodge" ? `${S.zone ? "W" : ""}$${th.cash ?? 0} earned` : `${def.fun + def.beauty} points`}`, iconOf(def));
  }
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const th = list[r.selection];
  if (!th) return S.home(player);
  return thingPage(player, th);
}

// ------------------------------------------------------------------------------- better levels
// A building can have better levels: the Check-In Station (park_table.js CHECKIN), and any thing whose entry has
// up: { key: the next level's thing, price }. The new building goes up round the same entrance square, turned the
// same way; what the thing has earned so far stays with it.
/** The next level of a thing, if it has one: { key, price }. */
export function nextLevel(th) {
  const def = defOf(th);
  if (!def) return undefined;
  if (def.brain === "checkin") {
    const c = checkin();
    return th.id === siteThing()?.id && c.next ? { key: c.next.key, price: c.next.price } : undefined;
  }
  return def.up && THING[def.up.key] ? def.up : undefined;
}

/** Take a thing down and build it again as something else at o: `change` = what changes in its record. */
function rebuildAs(th, old, def, o, change, then) {
  evictFrom(th);
  removeMobs(th, old);
  th.built = false;
  clearThing(th, () => {
    forget(th);
    Object.assign(th, change, { x: o.x, z: o.z });
    saveState();
    markDirty();
    buildThing(th, () => {
      th.built = true;
      if (def.rev) th.rev = def.rev;
      saveState();
      markDirty();
      ensureMobs(th, def);
      then();
    });
  }, old);
}

/** Make a thing one level better. agreed: the ids of the things that may be packed up to make room for it (or "all").
 *  -> what to say if it can't be done, or null */
export function upgradeThing(player, th, agreed) {
  const old = defOf(th);
  const up = nextLevel(th);
  if (!old || !up) return `The ${old?.name ?? "thing"} is as good as it gets!`;
  if (!th.built || isBusy(th)) return "The builders are still busy with it.";
  if (!isLoaded(th)) return "It is too far away. Go closer first.";
  const def = compose(THING[up.key], th.adds);
  const o = originFor(def, enterOf(th, old), th.f);
  const res = agreed ? makeRoom(def, o, th.id) : canPlace(def, o, th.id);
  const more = `The ${def.name} needs more room (${def.size[0]} x ${def.size[1]} blocks).`;
  if (!res.ok) return `${more} ${res.why}`;
  const S = sideOf(old);
  if (res.clear?.length) {
    if (!mayClear(res.clear, agreed)) return `${more} In the way: ${names(res.clear)}.`;
    if (S.has() < up.price) return tooPoor(S, def.name, up.price);
    packAll(player, res.clear, () => (thingById(th.id) ? upgradeThing(player, th) : null));
    return null;
  }
  if (!S.spend(up.price)) return tooPoor(S, def.name, up.price);
  const c = old.brain === "checkin" ? checkin().next : undefined;
  rebuildAs(th, old, def, o, { key: def.key }, () => {
    if (old.brain === "lodge") {
      const l = lodgeLevel();
      tellAll(`§b${WINTER.NAME} has a §l${def.name}§r§b!§r Getting in now costs ${W(l.fee)}, and ${l.most} guests can come at once.`);
    } else if (c) tellAll(`§aThe park has a §l${def.name}§r§a!§r Getting in now costs ${$(feeOf(c.fee))}, and ${c.most} guests can come at once.`);
    else tellAll(`§aThe park has a §l${def.name}§r§a!§r`);
  });
  if (player) {
    title(player, `§a${def.name}!`, "§fThe builders are at work", 50);
    ding(player, "random.levelup", 1.1);
  }
  return null;
}

/** Make the Check-In Station one level better. */
export function upgradeCheckin(player) {
  const site = siteThing();
  return site && nextLevel(site) ? upgradeThing(player, site) : "The Check-In Station is as good as it gets!";
}

async function upgradePage(player, th) {
  const up = nextLevel(th);
  if (!up) return;
  const old = defOf(th);
  const def = compose(THING[up.key], th.adds);
  const facts = [];
  const S = sideOf(old);
  if (old.brain === "lodge") {
    const [a, b] = [old, def].map((d) => LODGE.find((l) => l.key === d.key));
    facts.push(`Getting in: ${W(a.fee)} -> ${W(b.fee)}`, `Guests at once: up to ${a.most} -> up to ${b.most}`);
  } else if (old.brain === "checkin") {
    const c = checkin();
    facts.push(`Getting in: ${$(feeOf(c.now.fee))} -> ${$(feeOf(c.next.fee))}`, `Guests at once: up to ${c.now.most} -> up to ${c.next.most}`);
  } else {
    if (def.ticket !== old.ticket) facts.push(`Guests pay: ${S.$(ticketOf(old))} -> ${S.$(ticketOf(def))}`);
    if (def.PARKING) facts.push(`More guests in the park: ${old.PARKING.room} -> ${def.PARKING.room}`, `Cars: ${old.PARKING.bays.length} -> ${def.PARKING.bays.length}${def.PARKING.bus ? ", and a bus" : ""}`);
    if (def.cap !== old.cap) facts.push(`Guests at once: ${old.cap} -> ${def.cap}`);
    if (def.fun + def.beauty !== old.fun + old.beauty) facts.push(`Park points: ${old.fun + old.beauty} -> ${def.fun + def.beauty}`);
  }
  facts.push(`Size: ${def.size[0]} x ${def.size[1]} blocks, built round the same entrance.`);
  const room = th.built && !isBusy(th) && isLoaded(th) ? makeRoom(def, originFor(def, enterOf(th, old), th.f), th.id) : undefined;
  facts.push(...roomFacts(room));
  const ask = new MessageFormData()
    .title(def.name)
    .body(`${def.says}\n\n${facts.join("\n")}\n\nPrice: ${S.$(up.price)}\n${S.zone ? "You have" : "The park has"}: ${S.$(S.has())}`)
    .button1(buyWords(room))
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return;
  const say = upgradeThing(player, th, room?.clear?.map((x) => x.id));
  if (say) tell(player, `§c${say}§r`);
}

export async function openGuide(player, page) {
  if (page === undefined) {
    const form = new ActionFormData().title("Park Guide").body("How to run a trampoline park.");
    for (const [name] of GUIDE) form.button(name);
    const r = await showForm(player, form);
    if (!r || r.canceled || r.selection === undefined) return;
    return openGuide(player, r.selection);
  }
  const [name, lines] = GUIDE[page];
  const form = new ActionFormData().title(name).body(lines.join("\n\n")).button("Back");
  const r = await showForm(player, form);
  if (r && !r.canceled) return openGuide(player);
}

export async function openDesk(player) {
  const s = state();
  const st = stars();
  const c = checkin();
  const more = toNextStar();
  const body =
    `Dollars: ${$(s.money)}\n` +
    `${starText(st)}\n§l${st} star${st === 1 ? "" : "s"}§r: ${STAR_WORDS[st]}\n` +
    (more ? `§7${more} more point${more > 1 ? "s" : ""} for the next star (the park has ${points().total}).§r\n` : "") +
    `Guests in the park: §l${guestCount()}§r (room for ${mostGuests()})\n` +
    `Guests are: ${happyWord(happiness())}§r\n` +
    `Getting in costs ${$(feeOf(c.now?.fee ?? 0))}.\n\n` +
    tip();
  const form = new ActionFormData().title("Trampoline Park").body(body);
  const buttons = [];
  for (const [group, name, icon] of PAGES) {
    form.button(name, icon);
    buttons.push(() => shopPage(player, group, name));
  }
  form.button("Park upgrades\n§8more guests, more dollars", UPGRADES[0].icon);
  buttons.push(() => upgradesPage(player));
  if (THING.lodge1) {
    const ok = st >= LODGE[0].stars || lodge();
    form.button(lodge() ? `Winter park\n§1${many(flakes(), "snowflake")}, W$${bucks()}` : ok ? `Winter park\n§2$${LODGE[0].price}` : `§8Winter park\nneeds ${LODGE[0].stars} stars`, "textures/bounce/items/kit_lodge1");
    buttons.push(() => winterPage(player));
  }
  form.button(`My Park (${things().filter((th) => !defOf(th)?.zone).length})`, "textures/ui/icon_map");
  buttons.push(() => myPark(player));
  if (c.next) {
    form.button(`Better Check-In Station\n§2$${c.next.price}`, "textures/bounce/items/kit_checkin1");
    buttons.push(() => upgradePage(player, siteThing()));
  }
  form.button(s.open ? "Close the park\n§8no new guests come" : "§2Open the park", s.open ? "textures/ui/lock_color" : "textures/ui/unLock");
  buttons.push(() => {
    s.open = !s.open;
    saveState();
    tellAll(s.open ? "§aThe trampoline park is open!§r" : "§eThe trampoline park is closed.§r Guests who are here finish their day.");
  });
  form.button("Park Guide", "textures/bounce/items/guide");
  buttons.push(() => openGuide(player));
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  await buttons[r.selection]?.();
}

// ------------------------------------------------------------------------------- the winter park
/** Buy the Winter Lodge's kit with the trampoline park's dollars. -> what to say if it can't be done, or null */
export function buyLodge(player) {
  const [l] = LODGE;
  const def = THING[l.key];
  if (!def) return "The shop does not sell that.";
  if (lodge()) return `${WINTER.NAME} is there already.`;
  if (stars() < l.stars) return tooFew(WATER_SIDE, def.name, l.stars);
  if (!spend(l.price)) return tooPoor(WATER_SIDE, def.name, l.price);
  if (player) {
    giveKit(player, l.key);
    ding(player, "random.levelup", 1.4);
    tell(player, `§bYou bought the ${def.name} Kit!§r It needs a big place of its own, away from the trampoline park (${2 * WINTER.HALF + 1} x ${2 * WINTER.HALF + 1} blocks, at most ${WINTER.FAR} blocks from the Check-In Desk). Go there, look at the ground and tap.`);
  }
  return null;
}

/** The trampoline park desk's page about the winter park. */
async function winterPage(player) {
  const [l] = LODGE;
  if (lodge()) {
    const e = enterOf(lodge());
    const form = new ActionFormData().title(WINTER.NAME)
      .body(`${flakeText(flakes())}\n§l${many(flakes(), "snowflake")}§r: ${FLAKE_WORDS[flakes()]}\nWinter Bucks: ${W(bucks())}\nWinter guests: §l${guestCount("winter")}§r\n\nIt is at ${e.x}, ${e.z}. Tap the desk of the Lodge to buy winter things. Every snowflake brings the trampoline park a few more guests too.`)
      .button("Back");
    const r = await showForm(player, form);
    if (r && !r.canceled) return openDesk(player);
    return;
  }
  if (stars() < l.stars) {
    tell(player, `§7The winter park needs a trampoline park with ${l.stars} stars. Yours has ${stars()}.`);
    return openDesk(player);
  }
  const ask = new MessageFormData()
    .title(WINTER.NAME)
    .body(`A whole winter park of your own! The builders cover ${2 * WINTER.HALF + 1} x ${2 * WINTER.HALF + 1} blocks with snow and build the Winter Lodge in the middle.\n\nWinter guests pay with §bWinter Bucks§r, and winter rides cost Winter Bucks. You start with ${W(WINTER.START)} and a free Tumble Tube Hill.\n\nIt needs a place of its own beside the trampoline park. They say somebody very big is asleep under the snow...\n\nPrice: ${$(l.price)}\nThe park has: ${$(money())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return openDesk(player);
  const say = buyLodge(player);
  if (say) tell(player, `§c${say}§r`);
}

/** Nobody gets stuck: with no winter ride and too few Winter Bucks to buy the first one, it is free. */
export const needsFreeHill = (player) =>
  !!THING.tube_hill && bucks() < THING.tube_hill.price && !things().some((th) => defOf(th)?.zone === "winter" && defOf(th).group === "rides") && !(player && hasKit(player));
const hasKit = (player) => {
  const box = player.getComponent("minecraft:inventory")?.container;
  for (let i = 0; box && i < box.size; i++) {
    const def = THING[kitKey(box.getItem(i))];
    if (def?.zone === "winter" && def.group === "rides") return true;
  }
  return false;
};

/** One helpful line for the Lodge's desk. */
export function winterTip() {
  const lost = lostThings("winter");
  if (lost.length) return `§cGuests can't walk to the ${defOf(lost[0]).name}. Leave them a path to its entrance!`;
  const why = whyNobody("winter");
  if (why) return `§e${why}`;
  const mine = things().filter((th) => th.built && defOf(th)?.zone === "winter");
  if (wants("food", "winter") >= 2 && !mine.some((th) => defOf(th).food)) return "§eGuests want something warm to drink. Buy a Cocoa Cabin!";
  if (wants("room", "winter") >= 3) return "§eThe rides are full. Guests want more of them!";
  if (wants("more", "winter") >= 2 || mine.filter((th) => defOf(th).group === "rides").length < 3) return "§eGuests want more to do. Buy another winter ride!";
  const l = lodgeLevel();
  if (l && guestCount("winter") >= l.most) return "§eThe valley is full. A better Lodge lets more guests in.";
  return flakes() < WINTER.FLAKES.length ? "§aEvery new winter ride wakes Mittens up a little more." : "§aMittens is wide awake, and very proud of you!";
}

/** The Lodge's own desk: the winter park's menu. */
export async function openLodge(player) {
  const n = flakes();
  const more = toNextFlake();
  const l = lodgeLevel();
  const body =
    `Winter Bucks: ${W(bucks())}\n${flakeText(n)}\n§l${many(n, "snowflake")}§r: ${FLAKE_WORDS[n]}\n` +
    (more ? `§7${many(more, "more point")} for the next snowflake (the valley has ${winterPoints()}).§r\n` : "") +
    `Winter guests: §l${guestCount("winter")}§r (room for ${mostWinterGuests()})\nGuests are: ${happyWord(winterMood())}§r\nGetting in costs ${W(l?.fee ?? 0)}.\n\n${winterTip()}`;
  const form = new ActionFormData().title(WINTER.NAME).body(body);
  const buttons = [];
  if (needsFreeHill(player)) {
    form.button("A free Tumble Tube Hill\n§8to get you going again", "textures/bounce/items/kit_tube_hill");
    buttons.push(() => {
      if (!needsFreeHill(player)) return;
      giveKit(player, "tube_hill");
      ding(player, "random.levelup", 1.3);
    });
  }
  for (const [group, name, icon] of WINTER_PAGES) {
    form.button(name, icon);
    buttons.push(() => shopPage(player, group, name, WINTER_SIDE));
  }
  form.button(`My Valley (${things().filter((th) => defOf(th)?.zone === "winter").length})`, "textures/ui/icon_map");
  buttons.push(() => myPark(player, WINTER_SIDE));
  const up = lodge() && nextLevel(lodge());
  if (up) {
    form.button(`Better Lodge\n§1W$${up.price}`, `textures/bounce/items/kit_${up.key}`);
    buttons.push(() => upgradePage(player, lodge()));
  }
  form.button(winterOpen() ? "Close the valley\n§8no new guests come" : "§2Open the valley", winterOpen() ? "textures/ui/lock_color" : "textures/ui/unLock");
  buttons.push(() => {
    own().closed = winterOpen();
    saveState();
    tellAll(winterOpen() ? `§b${WINTER.NAME} is open!§r` : `§e${WINTER.NAME} is closed.§r Guests who are here finish their day.`);
  });
  form.button("Park Guide", "textures/bounce/items/guide");
  buttons.push(() => openGuide(player));
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  await buttons[r.selection]?.();
}

// ------------------------------------------------------------------------------- taps
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (!ev.block.typeId.startsWith("bounce:") || kitKey(ev.itemStack)) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (!player.isValid || !block.isValid) return;
      const th = thingAt(block.location);
      const def = th && defOf(th);
      if (!def?.SHOP && hooks.toyTapped?.(player, block)) return; // (a soft toy that stands somewhere squeaks)
      if (!th || !def) return tell(player, "§7This doesn't belong to the park any more. You can break it.");
      if (block.typeId === IDS.desk) return void openDesk(player);
      if (!th.built) return tell(player, "§7The builders are still busy with it.");
      if (block.typeId === WINTER.DESK) return void openLodge(player);
      if (brainOf(def)?.tap?.(th, def, player, block)) return;
      void thingPage(player, th);
    } catch (e) {
      console.warn(`[bounce] tap ${block.typeId}: ${e}`);
    }
  });
});

world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId === IDS.guide) void openGuide(ev.source);
});

// ------------------------------------------------------------------------------- cheats and tests
addCommand("money", (player, words) => {
  const s = state();
  s.money = Math.max(0, s.money + (Number(words[0]) || 0));
  saveState();
  if (player) tell(player, `The park has ${$(s.money)}.`);
});
addCommand("guide", (player) => player && void openGuide(player));
addCommand("desk", (player) => player && void openDesk(player));
addCommand("bucks", (player, words) => {
  addBucks(Number(words[0]) || 0);
  if (player) tell(player, `You have ${W(bucks())}.`);
});
addDebugCommand("buy", (player, words) => reply(words[0] === "lodge1" ? buyLodge(player) : buyKit(player, words[0])));
addDebugCommand("wintertip", (player) => reply([winterTip(), needsFreeHill(player)]));
addDebugCommand("wintershut", (player, words) => {
  own().closed = words[0] !== "off";
  saveState();
  reply(winterOpen());
});
// addon <id> <key> [any] [clear]: build that add-on onto a cafeteria (any = however few stars the park has; clear = pack up what is in the way)
addDebugCommand("addon", (player, words) => reply(buyAddon(player, thingById(Number(words[0])), words[1], words.includes("any"), words.includes("clear") ? "all" : undefined)));
// improve <key> [any]: buy the next level of a park upgrade (any = however few stars the park has)
addDebugCommand("improve", (player, words) => reply(buyUpgrade(player, words[0], words.includes("any"))));
// room <id>: what is in the way of its next level, as its page says it
addDebugCommand("room", (player, words) => {
  const th = thingById(Number(words[0]));
  const up = th && nextLevel(th);
  if (!up) return reply(null);
  const def = compose(THING[up.key], th.adds);
  const room = makeRoom(def, originFor(def, enterOf(th), th.f), th.id);
  reply({ ok: room.ok, why: room.why ?? null, clear: (room.clear ?? []).map((t) => t.id), facts: roomFacts(room), button: buyWords(room) });
});
// upgrade: the Check-In Station;  upgrade <id> [clear]: that thing
addDebugCommand("upgrade", (player, words) => {
  const th = /^\d+$/.test(words[0] ?? "") ? thingById(Number(words[0])) : undefined;
  reply(th ? upgradeThing(player, th, words.includes("clear") ? "all" : undefined) : upgradeCheckin(player));
});
addDebugCommand("packup", (player, words) => {
  const th = thingById(Number(words[0]));
  reply(th ? packUp(player, th) : "no such thing");
});
addDebugCommand("mend", (player, words) => {
  const th = thingById(Number(words[0]));
  reply(th ? mend(player, th) : "no such thing");
});
addDebugCommand("tip", () => reply(tip()));
addDebugCommand("open", (player, words) => {
  state().open = words[0] !== "off";
  saveState();
  reply(state().open);
});
// what a player holds (tests)
addDebugCommand("held", (player) => reply(player ? heldItem(player)?.typeId ?? null : null));
