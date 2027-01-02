// The Habitat Computer and the Hamster Handbook (the same menu), and the pages of hatches and hamsters.
// Everything that can be bought is a function here that answers "" (done) or says why not; the forms only call them.
import { system, ItemStack } from "@minecraft/server";
import { ActionFormData, ModalFormData, MessageFormData } from "@minecraft/server-ui";
import { tell, tellAll, ding, giveItem, countItem, pick, title } from "./util.js";
import { showForm } from "./ui.js";
import { RULES, ROOMS, TUBES, HAMSTERS, GUARDS, FOODS, FOOD_GROUPS, SAFETY, DOORS, ROBBERS, CALL, SPIRAL, HALL, TOYS, PHONE, ODD, ANOMALIES } from "./table.js";
import { state, commas, short, saveState, saveMap, addMoney, spend, money, poor, parts } from "./state.js";
import { ROOM, TUBE, roomPrice, tubePrice, roomAt, buildRoom, buildTube, whyNoRoom, whyNoTube, refreshRoom, mendAll, showBowl, homeRoom, isBusy, hallRoom, buildHall, TOY } from "./build.js";
import { MEAL, KIND, FOOD, beds, newHamster, gather, hamById, isHappy, isDirty, moodWord, sendToBath } from "./hamsters.js";
import { pay } from "./money.js";
import { setRobbers, callRobbers, callReward } from "./robbers.js";
import { toysOf, toyPrice, toyBack, addToy, removeToy } from "./play.js";
import { log, owners, givePhone, nextMode } from "./phones.js";
import { meOf, become, viewOf, nextView } from "./me.js";
import { accuse, anyById, setOdd } from "./odd.js";
import { addCommand, addDebugCommand, reply } from "./commands.js";

const ICON = "textures/hamster/items/";
const need = (n) => (parts() < n ? `Your habitat needs ${n} rooms and tubes for that. You have ${parts()}.` : "");
const many = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
/** Pay for something and do it. why: a reason it can't be done */
function buy(price, name, why, act) {
  if (why) return why;
  if (money() < price) return poor(name, price);
  const no = act?.();
  if (no) return no;
  spend(price);
  return "";
}

// ------------------------------------------------------------------------------- buying
export const buyTube = (h, key, s = 0) => buy(tubePrice(key, s), `The ${TUBE[key].name}`, need(TUBE[key].need) || whyNoTube(h.c, h.d, s), () => buildTube(h.c, h.d, key, s));
export const buyRoom = (h, key) => buy(roomPrice(key), `The ${ROOM[key].name}`, need(ROOM[key].need) || whyNoRoom(h.to), () => buildRoom(h.to, key));
export function buyHamster(key) {
  const s = state();
  const why = !homeRoom() ? "Build your habitat first." : s.hams.length + s.lost.length >= RULES.MOST_HAMSTERS ? `Wow, ${RULES.MOST_HAMSTERS} hamsters! That is the most a habitat can have.` : s.hams.length + s.lost.length >= beds() ? `There is no bed left! Your rooms have space for ${many(beds(), "hamster")}. Build another room.` : "";
  return buy(KIND[key].price, `A ${KIND[key].name}`, why, () => {
    const rec = newHamster(key);
    system.run(gather);
    tellAll(`§aA new friend! §e${rec.name}§a the ${KIND[key].name} has moved in.`);
  });
}
export function buyFood(player, key, bags = 1) {
  return buy(FOOD[key].price * bags, FOOD[key].name, "", () => giveItem(player, new ItemStack(`hamster:${key}`, RULES.PACK * bags)));
}
const MIX = 25;
export function buyMix(player) {
  return buy(MIX, "The Healthy Mix", "", () => MEAL.forEach((g) => giveItem(player, new ItemStack(`hamster:${pick(FOODS.filter((f) => f.group === g.key)).key}`, 3))));
}
const roomInBowls = () => state().rooms.reduce((n, r) => n + r.bowls.reduce((m, b) => m + RULES.BOWL - b.length, 0), 0);
export function fillAll() {
  const n = roomInBowls();
  return buy(n * RULES.FILL_PRICE, "Filling every bowl", n ? "" : "Every bowl is full already!", () => {
    for (const r of state().rooms) {
      r.bowls.forEach((b, i) => {
        while (b.length < RULES.BOWL) b.push(pick(FOODS).key);
        showBowl(r, i);
      });
    }
    saveMap();
  });
}
export function buySafety(player, key) {
  const def = SAFETY.find((x) => x.key === key);
  return buy(def.price, `The ${def.name}`, need(def.need), () => giveItem(player, new ItemStack(`hamster:${key}`, 1)));
}
export function buyDoor() {
  const next = DOORS[state().door];
  if (!next) return "You already have the best lock there is.";
  return buy(next.price, `The ${next.name}`, need(next.need), () => {
    state().door++;
    refreshRoom(homeRoom());
  });
}
export function buyGuard(key) {
  const def = GUARDS.find((g) => g.key === key);
  return buy(def.price, def.name, state().guards.includes(key) ? `${def.name} already guards your door.` : need(def.need), () => {
    state().guards.push(key);
    system.run(gather);
    tellAll(`§b${def.name}§a guards your front door now!`);
  });
}
const SPONGE = 30;
export const buySponge = (player) => buy(SPONGE, "The Bubble Sponge", "", () => giveItem(player, new ItemStack("hamster:sponge", 1)));
export function rescue(i) {
  const l = state().lost[i];
  if (!l) return "That hamster is home already.";
  return buy(l.price, `Bringing ${l.ham.name} home`, l.at > 0 ? "They are still looking. Try again in a moment." : "", () => {
    const s = state();
    s.lost.splice(i, 1);
    s.hams.push({ ...l.ham, room: homeRoom().id, food: Math.max(l.ham.food, 50), joy: 60, clean: 60 });
    saveState();
    system.run(gather);
    tellAll(`§a${l.ham.name} is home again! Squeak!`);
  });
}

export const buyHall = (anyway) => buy(HALL.price, "The Grand Playroom", need(HALL.need) || (isBusy() ? "The builders are still busy. Just a moment!" : ""), () => buildHall(anyway));
export const buyToy = (key) => buy(toyPrice(key), `The ${TOY[key].name}`, "", () => addToy(key));
export function sellToy(s) {
  const t = toysOf().find((x) => x.s === s);
  const back = t ? toyBack(t.key) : 0;
  const why = removeToy(s);
  if (!why) addMoney(back);
  return why;
}
/** Phones for these hamsters. */
export function buyPhones(list) {
  return buy(PHONE.PRICE * list.length, list.length === 1 ? `A phone for ${list[0].name}` : "Phones for everybody", list.length ? "" : "They all have a phone already!", () => {
    list.forEach(givePhone);
    saveState();
  });
}

// ------------------------------------------------------------------------------- pages
/** Show a page of buttons. rows: [text, icon, fn]; fn may answer with a reason (then it is told and the page opens again). */
let seen; // (tests: the page that was made last)
// A button shows two lines, and each may be LINE wide (in the font's little squares: measured on a photo of the game). A line that is longer
// wraps, and then the second one (the price!) is not shown at all. So: the name on top, the price below, and nothing longer than that.
const LINE = 138;
const THIN = { i: 2, "!": 2, ",": 2, ".": 2, ":": 2, ";": 2, "'": 2, "|": 2, l: 3, I: 4, t: 4, " ": 4, "[": 4, "]": 4, k: 5, f: 5, "(": 5, ")": 5, '"': 5, "*": 5 };
const wide = (line) => [...line.replace(/§./g, "")].reduce((n, c) => n + (THIN[c] ?? 6), 0);
/** Cut a line that is too long (a hamster can have any name). */
function fit(line) {
  if (wide(line) <= LINE) return line;
  let s = line;
  while (wide(s) > LINE - 4) s = s.slice(0, -1);
  return `${s.replace(/§$/, "").trimEnd()}..`;
}
async function page(player, name, body, rows, again) {
  const cut = rows.filter(([text]) => text.includes("\n") && text.split("\n").some((x) => wide(x) > LINE)).map(([text]) => text);
  rows = rows.map(([text, ...more]) => [text.includes("\n") ? text.split("\n").map(fit).join("\n") : text, ...more]);
  seen = { name, body, cut, rows: rows.map(([text, icon]) => [text, icon ?? null]) };
  const form = new ActionFormData().title(name).body(body);
  for (const [text, icon] of rows) icon ? form.button(text, icon) : form.button(text);
  ding(player, "random.click", 1.2, 0.5);
  const r = await showForm(player, form);
  if (!r || r.canceled || !player.isValid) return;
  const why = await rows[r.selection][2]();
  if (typeof why !== "string") return; // (another page is open)
  if (why) {
    tell(player, `§c${why}`);
    ding(player, "note.bass", 0.8);
  } else ding(player, "random.orb", 1.2);
  if (again) again();
}
/** The second line of a button: the price (green: you have enough, red: not yet), then what it earns. Gray: your habitat is too small. */
const price = (n, needs, earns = "", have = parts()) => (have < needs ? `§8$${commas(n, 2)} needs ${needs}` : `${money() < n ? "§4" : "§2"}$${commas(n, 2)}${earns && `  §1+${earns}`}`);
const NEEDS = "\n§7(\"needs 20\" = you must have 20 rooms and tubes first)§r";
const EARNS = `\n§2$ = price§r, §9+$ = what it earns every ${RULES.PAY_EVERY} seconds§r\n§7B = billion, T = trillion, Q = quadrillion,\nQi = quintillion, Sx = sextillion§r`;
/** For sort(): by what cost(thing) says. */
const cheapest = (cost) => (a, b) => cost(a) - cost(b);
const dearest = (cost) => (a, b) => cost(b) - cost(a);
/** A name with NEW! in front, if there is space for it; if not, it is only purple. */
const newName = (name, fresh) => (!fresh ? name : wide(`NEW! ${name}`) > LINE ? `§5${name}` : `§5NEW! §r${name}`);

export function openMain(player) {
  const s = state();
  if (!s.home) {
    return page(player, "Hamster Handbook", "§eYou have no habitat yet!§r\n\nHold the Hamster Habitat Kit and tap the ground where the front door should be.", [
      ["I need a kit", `${ICON}home_kit`, () => (countItem(player, "hamster:home_kit") ? "You have one already. Look in your bag!" : (giveItem(player, new ItemStack("hamster:home_kit", 1)), ""))],
      ["How to play", `${ICON}handbook`, () => openHelp(player)],
    ]);
  }
  const p = pay();
  const happy = s.hams.filter(isHappy).length;
  const body = `§fYou have §a$${commas(s.money)}§f.\n${many(s.rooms.length, "room")} §7(+$${commas(p.rooms)})§f and ${many(s.tubes.length, "tube")} §7(+$${commas(p.tubes)})§f\n§d${happy} of ${s.hams.length} hamsters are happy §7(x${p.times.toFixed(2)})§f\n= §a$${commas(p.all)}§f every ${RULES.PAY_EVERY} seconds${p.odd ? `\n§5${many(p.odd, "anomaly").replace("anomalys", "anomalies")} hiding here: ${Math.round(ODD.COST * p.odd * 100)}% less!` : ""}\n\n${tip()}`;
  const back = () => openMain(player);
  const rows = [
    ["My hamsters", `${ICON}look_golden`, () => openHamsters(player)],
    [meOf(player) ? "Me, the hamster\n§8Choose what you look like" : "Be a hamster!\n§8Play like the others", `${ICON}look_${(HAMSTERS[meOf(player) - 1] ?? HAMSTERS[0]).key}`, () => openMe(player)],
    ["Buy a hamster", `${ICON}look_panda`, () => openShop(player)],
    ["Food", `${ICON}cheddar`, () => openFood(player)],
    [`Fill every bowl\n${roomInBowls() ? price(roomInBowls() * RULES.FILL_PRICE, 0) : "§2All full"}`, `${ICON}shop_bowl_full`, fillAll],
    ["Rooms and tubes", `${ICON}room_wheel`, () => openRooms(player)],
    [hallRoom() ? "Grand Playroom\n§8Toys for the hamsters" : `Grand Playroom\n${price(HALL.price, HALL.need)}`, `${ICON}shop_arcade`, () => openHall(player)],
    ["Hamster phones", `${ICON}phone`, () => openPhones(player)],
    ["Safety", `${ICON}shop_alarm`, () => openSafety(player)],
    [`Anomalies\n§8Found ${Object.keys(s.odd.found).length} of ${ANOMALIES.length}`, `${ICON}glass`, () => openOdd(player)],
    ["Call a robber", `${ICON}robber_robber`, () => openCall(player)],
  ];
  if (s.lost.length) rows.unshift([`§cLost hamsters (${s.lost.length})`, `${ICON}look_cream`, () => openLost(player)]);
  rows.push(["How to play", `${ICON}handbook`, () => openHelp(player)], ["Mend and settings", `${ICON}hammer`, () => openSettings(player)]);
  return page(player, "Hamster Habitat", body, rows, back);
}
export function tip() {
  const s = state();
  const dirty = s.hams.filter(isDirty).length;
  if (s.lost.some((l) => l.at <= 0)) return "§eThe Hamster Rescue has found a lost hamster!";
  if (s.hams.some((h) => h.food < RULES.HUNGRY) && s.rooms.every((r) => r.bowls.every((b) => !b.length))) return "§eYour hamsters are hungry and every bowl is empty!";
  if (dirty) return s.rooms.some((r) => ROOM[r.kind].wash) ? `§e${many(dirty, "hamster")} need${dirty === 1 ? "s" : ""} a bath.` : "§eSomebody is dirty. Build a Bath Room, or buy a Bubble Sponge!";
  if (!s.tubes.length) return "§eTap one of the green + hatches in the walls to build your first tube!";
  if (s.rooms.length < 2) return "§eTap the green + at the end of the tube to build a room there!";
  if (s.hams.length + s.lost.length < beds() && money() >= 50) return "§eYou have free beds. How about another hamster?";
  if (s.raids.stolen && !s.blocks.length) return "§eRobbers got away with a hamster. Look at the Safety page!";
  const next = [...ROOMS].filter((r) => r.need > parts()).sort((a, b) => a.need - b.need)[0];
  return next ? `§7At ${next.need} rooms and tubes you can build the ${next.name}.` : "§7Your habitat is the best in the world!";
}

/** The kinds of tubes for one hatch. s: 0 = straight, 1 = spiral up, -1 = spiral down */
function openTubes(player, h, s) {
  const why = whyNoTube(h.c, h.d, s);
  if (why) return tell(player, `§c${why}`);
  const joins = roomAt(h.down ? h.c : [h.to[0], h.to[1] + s, h.to[2]]);
  return page(player, s ? `Build a spiral ${s > 0 ? "UP" : "DOWN"}` : "Build a tube", `A new tube ${h.down ? "going DOWN" : HATCH[h.d]}${s ? `, winding ${s > 0 ? "UP" : "DOWN"} to another floor` : ""}. ${joins ? `It will join the ${ROOM[joins.kind].name}!` : "At its end you can build a room."}${tricks() ? `\n\n${tricks()}` : ""}\n\n§fYou have §a$${commas(money())}§f.${EARNS}${TUBES.some((t) => parts() < t.need) ? NEEDS : ""}`,
    shopTubes().map((t) => [`${newName(t.name, isNewTube(t))}\n${price(tubePrice(t.key, s), t.need, `$${short(t.pay * (s ? SPIRAL : 1))}`)}`, `${ICON}tube_${t.key}`, () => buyTube(h, t.key, s)]));
}
/** A tube that can be built by now, but never was. */
const isNewTube = (t) => parts() >= t.need && !state().tubes.some((x) => x.kind === t.key);
/** The tubes for sale: new ones first (the finest on top), then all the others, the cheapest first. */
const shopTubes = () => [...TUBES.filter(isNewTube).sort(dearest((t) => t.price)), ...TUBES.filter((t) => !isNewTube(t)).sort(cheapest((t) => t.price))];
const TRICKS = [["zoom", "makes everybody super fast"], ["wash", "washes hamsters"], ["notes", "plays music"], ["snack", "feeds hamsters"], ["joy", "makes hamsters happy"]];
/** What the special tubes do, for those that can be built by now. */
const tricks = () => TUBES.filter((t) => parts() >= t.need).flatMap((t) => {
  const does = TRICKS.filter(([k]) => t[k]).map(([, what]) => what);
  return does.length ? [`§d${t.name}:§r ${does.join(", ")}`] : [];
}).join("\n");
const HATCH = ["to the north", "to the east", "to the south", "to the west", "going UP"];
export function openHatch(player, h) {
  if (isBusy()) return tell(player, "§eThe builders are still busy. Just a moment!");
  if (h.what === "tube") {
    if (h.d === 4) return openTubes(player, h, 0);
    const go = (s) => () => openTubes(player, h, s);
    return page(player, "Build a tube", `Which way will it go?\n\n§fYou have §a$${commas(money())}§f.`, [
      ["Straight\n§8to a room next door", `${ICON}tube_clear`, go(0)],
      ["Spiral UP\n§8to the floor above", `${ICON}tube_spiral_up`, go(1)],
      ["Spiral DOWN\n§8to the floor below", `${ICON}tube_spiral_down`, go(-1)]]);
  }
  const why = whyNoRoom(h.to);
  if (why) return tell(player, `§c${why}`);
  return page(player, "Build a room", `What will be at the end of this tube?\n\n§fYou have §a$${commas(money())}§f.${EARNS}${ROOMS.some((r) => parts() < r.need) ? NEEDS : ""}`,
    shopRooms().map((r) => [`${newName(r.name, isNew(r))}\n${price(roomPrice(r.key), r.need, `$${short(r.pay)}`)}`, `${ICON}room_${r.key}`, () => confirmRoom(player, h, r)]));
}
/** A room that can be built by now, but never was. */
const isNew = (r) => parts() >= r.need && !state().rooms.some((x) => x.kind === r.key);
/** The rooms for sale: new ones first (the finest on top), then all the others, the cheapest first (a second one of a kind costs more). */
function shopRooms() {
  const all = ROOMS.filter((r) => r.key !== "home");
  return [...all.filter(isNew).sort(dearest((r) => r.price)), ...all.filter((r) => !isNew(r)).sort(cheapest((r) => roomPrice(r.key)))];
}
async function confirmRoom(player, h, r) {
  const form = new MessageFormData().title(r.name).body(`${r.what}\n\nPrice: §a$${commas(roomPrice(r.key))}§r (you have §a$${commas(money())}§r)\nEarns: §a$${commas(r.pay)}§r every ${RULES.PAY_EVERY} seconds\nBeds for ${r.beds} more hamsters${parts() < r.need ? `\n\n§cNeeds ${r.need} rooms and tubes; you have ${parts()}.` : ""}`).button1("Back").button2("Build it!");
  const got = await showForm(player, form);
  if (!got || got.canceled) return undefined;
  if (got.selection === 0) return openHatch(player, h);
  return buyRoom(h, r.key);
}
function openRooms(player) {
  const s = state();
  const list = ROOMS.map((r) => {
    const n = s.rooms.filter((x) => x.kind === r.key).length;
    return `${n ? `§a\u2714 ${r.name}${n > 1 ? ` x${n}` : ""}` : parts() >= r.need ? `§f${r.name} §7($${commas(roomPrice(r.key))})` : `§8${r.name} (at ${r.need} rooms and tubes)`}§r`;
  });
  const tubes = TUBES.map((t) => {
    const n = s.tubes.filter((x) => x.kind === t.key).length;
    return `${n ? `§a\u2714 ${t.name}${n > 1 ? ` x${n}` : ""}` : parts() >= t.need ? `§f${t.name} §7($${commas(t.price)})` : `§8${t.name} (at ${t.need} rooms and tubes)`}§r`;
  });
  return page(player, "Rooms and tubes", `§eHow to build:§r tap a §agreen +§r in a wall for a tube. Then tap the §agreen +§r at the end of the tube for a room. The one in the roof goes UP, and one in the floor goes DOWN to the room below! A tube from a wall can also be a spiral that winds up or down to another floor.\n\n${list.join("\n")}\n\n§e§lTubes§r\n${tubes.join("\n")}`, [["Back", undefined, () => openMain(player)]]);
}
function openShop(player) {
  const s = state();
  return page(player, "Buy a hamster", `Beds: ${s.hams.length + s.lost.length} of ${beds()} taken${beds() >= RULES.MOST_HAMSTERS ? " (the most there can be)" : ""}. A happy hamster makes your whole habitat earn more.\n\n§fYou have §a$${commas(s.money)}§f.`, [
    ...[...HAMSTERS].sort(cheapest((h) => h.price)).map((h) => [`${h.name}\n${price(h.price, 0, `${Math.round(h.bonus * 100)}%`)}`, `${ICON}look_${h.key}`, () => buyHamster(h.key)]), ["Back", undefined, () => openMain(player)]], () => openShop(player));
}
function openFood(player) {
  return page(player, "Food", `Feed a hamster by hand (hold food and tap it) or put food in the bowls.\n§eA vegetable, a fruit, a nut and a cheese make a healthy meal: +$${commas(RULES.BALANCED_TIP)}!§r Bugs give the most joy.\nEvery hamster has one favorite food. Can you find it?\nThe Bubble Sponge washes a dirty hamster.\n\n§fYou have §a$${commas(money())}§f.`, [
    [`Healthy Mix (3 of each)\n${price(MIX, 0)}`, `${ICON}shop_bowl_full`, () => buyMix(player)],
    ...FOOD_GROUPS.map((g) => [`${g.name}\n§8${g.what}`, `${ICON}${{ veg: "broccoli", fruit: "strawberry", nut: "peanut", cheese: "swiss", bug: "mealworm", green: "dandelion" }[g.key]}`, () => openGroup(player, g)]),
    [`Bubble Sponge\n${price(SPONGE, 0)}`, `${ICON}sponge`, () => buySponge(player)], ["Back", undefined, () => openMain(player)]], () => openFood(player));
}
function openGroup(player, g) {
  return page(player, g.name, `Bags of ${RULES.PACK}.\n\n§fYou have §a$${commas(money())}§f.`, [
    ...FOODS.filter((f) => f.group === g.key).sort(cheapest((f) => f.price)).map((f) => [`${f.name}\n${price(f.price, 0)}`, `${ICON}${f.key}`, () => buyFood(player, f.key)]), ["Back", undefined, () => openFood(player)]], () => openGroup(player, g));
}
function openSafety(player) {
  const s = state();
  const lock = DOORS[s.door];
  const rows = SAFETY.map((d) => [d.price, `${d.name}\n${price(d.price, d.need)}`, `${ICON}${d.kind === "item" ? d.key : `shop_${d.key}`}`, () => confirmSafety(player, d.name, d.what, d.price, () => buySafety(player, d.key))]);
  if (lock) rows.push([lock.price, `${lock.name}\n${price(lock.price, lock.need)}`, `${ICON}lock_${s.door}`, () => confirmSafety(player, lock.name, `Robbers need ${lock.seconds} seconds to open the front door. Time to bonk them!`, lock.price, buyDoor)]);
  for (const g of GUARDS) if (!s.guards.includes(g.key)) rows.push([g.price, `${g.name}\n${price(g.price, g.need)}`, `${ICON}look_${g.key}`, () => confirmSafety(player, g.name, g.what, g.price, () => buyGuard(g.key))]);
  return page(player, "Safety", `${s.raids.off ? "§7Robbers are switched off (Mend and settings).§r" : `Robbers come through the front door and steal hamsters! Bonk them.\nCaught: §a${s.raids.caught}§r   Got away with a hamster: §c${s.raids.stolen}§r`}\n\n§fYou have §a$${commas(s.money)}§f.${[...SAFETY, ...GUARDS].some((d) => parts() < d.need) ? NEEDS : ""}`,
    [...rows.sort(cheapest((r) => r[0])).map((r) => r.slice(1)), ["Back", undefined, () => openMain(player)]], () => openSafety(player));
}
/** Pays and digs; if somebody built something down there, it asks first. */
async function digHall(player) {
  const why = buyHall(false);
  if (!why.startsWith("Something is in the way")) return why;
  const sure = await showForm(player, new MessageFormData().title("Something is down there").body(`${why}\n\nThe hall is dug right under your habitat, 43 blocks wide and 10 deep. §cEverything that was built down there will be gone!§r If you have a chest or a secret room there, empty it first.`).button1("Wait, not yet!").button2("Dig anyway"));
  return sure?.selection === 1 ? buyHall(true) : undefined;
}
function openHall(player) {
  if (!hallRoom()) {
    return page(player, HALL.name, `${HALL.what}\n\nEarns: §a$${commas(HALL.pay)}§r every ${RULES.PAY_EVERY} seconds, and every toy earns more\nBeds for ${HALL.beds} more hamsters\n\nYou have §a$${commas(money())}§r.${parts() < HALL.need ? `\n§cNeeds ${HALL.need} rooms and tubes; you have ${parts()}.` : ""}`, [
      [`Dig it!\n${price(HALL.price, HALL.need)}`, `${ICON}shop_arcade`, () => digHall(player)], ["Back", undefined, () => openMain(player)]], () => openHall(player));
  }
  const toys = toysOf();
  const free = HALL.stations.length - toys.length;
  return page(player, HALL.name, `Down the ladder in the Cozy Home. ${free ? `Space for ${many(free, "more toy")}.` : "§eEvery place is taken. Sell a toy to make space.§r"}\nToys earn §a$${commas(toys.reduce((n, t) => n + TOY[t.key].pay, 0))}§r every ${RULES.PAY_EVERY} seconds.\n\n§fYou have §a$${commas(money())}§f.`, [
    ...[...TOYS].sort(cheapest((t) => toyPrice(t.key))).map((t) => {
      const n = toys.filter((x) => x.key === t.key).length;
      return [`${t.name}${n ? ` (x${n})` : ""}\n${price(toyPrice(t.key), 0, `$${short(t.pay)}`)}`, `${ICON}toy_${t.key}`, () => confirmToy(player, t)];
    }),
    ["Sell a toy", `${ICON}hammer`, () => openSell(player)], ["Back", undefined, () => openMain(player)]], () => openHall(player));
}
async function confirmToy(player, t) {
  const got = await showForm(player, new MessageFormData().title(t.name).body(`${t.what}\n\nPrice: §a$${commas(toyPrice(t.key))}§r (you have §a$${commas(money())}§r)\nEarns: §a$${commas(t.pay)}§r every ${RULES.PAY_EVERY} seconds\nFor ${many(t.spots.length, "hamster")} at a time`).button1("Back").button2("Buy it!"));
  if (!got || got.canceled) return undefined;
  return got.selection === 1 ? buyToy(t.key) : openHall(player);
}
function openSell(player) {
  return page(player, "Sell a toy", "You get back half of what the last toy of that kind cost.", [
    ...toysOf().map((t) => [`${TOY[t.key].name}\n§2+$${commas(toyBack(t.key))}`, `${ICON}toy_${t.key}`, () => sellToy(t.s)]), ["Back", undefined, () => openHall(player)]], () => openSell(player));
}
function openPhones(player) {
  const s = state();
  const without = s.hams.filter((h) => !h.phone);
  const mode = { on: "on the screen", chat: "on the screen and in the chat", off: "OFF" }[s.texts ?? "on"];
  const news = log.length ? log.slice(0, 10).map((m) => `§e${m.from}§7 to §e${m.to}§7:§f ${m.text}`).join("\n") : "§7No texts yet.";
  const rows = [];
  if (without.length) rows.push([`A phone for ${without[0].name}\n${price(PHONE.PRICE, 0)}`, `${ICON}phone`, () => buyPhones([without[0]])]);
  if (without.length > 1) rows.push([`Phones for ${without.length} hamsters\n${price(PHONE.PRICE * without.length, 0)}`, `${ICON}phone`, () => buyPhones(without)]);
  return page(player, "Hamster phones", `Hamsters who have a phone text each other, and you can read it!\n§d${owners().length} of ${s.hams.length} hamsters have a phone.§r${owners().length < 2 ? "\n§eIt takes two to text.§r" : ""}\n\n§lThe last texts§r\n${news}`, [
    ...rows, [`Texts: ${mode}\n§8Tap to change`, `${ICON}handbook`, () => (nextMode(), "")], ["Back", undefined, () => openMain(player)]], () => openPhones(player));
}
function openCall(player) {
  return page(player, "Call a robber", `Feeling brave? Choose who comes to your front door. Bonk them for the reward!\n\n§eWatch out:§r they really steal hamsters, just like the robbers who come by themselves.${state().raids.off ? "\n§7(This works with robbers switched off, too.)§r" : ""}`, [
    ...ROBBERS.map((r) => [`${r.name}\n§8${many(r.hp, "bonk")}, §2+$${commas(callReward(r.key))}`, `${ICON}robber_${r.key}`, () => callRobbers(player, r.key)]),
    [`A surprise gang!\n§8${CALL.GANG} robbers at once`, `${ICON}shop_alarm`, () => callRobbers(player, "gang")],
    ["Back", undefined, () => openMain(player)]]);
}
async function confirmSafety(player, name, what, cost, act) {
  const got = await showForm(player, new MessageFormData().title(name).body(`${what}\n\nPrice: §a$${commas(cost)}§r (you have §a$${commas(money())}§r)`).button1("Back").button2("Buy it!"));
  if (!got || got.canceled) return undefined;
  return got.selection === 1 ? act() : openSafety(player);
}
function openHamsters(player) {
  const s = state();
  return page(player, "My hamsters", `${many(s.hams.length, "hamster")}, ${s.hams.filter(isHappy).length} happy.\n§7(Sneak and tap a hamster to open its page.)`, [
    ...s.hams.map((h) => [`${h.name}\n${moodWord(h)}`, `${ICON}look_${h.kind}`, () => openHamster(player, h)]), ["Back", undefined, () => openMain(player)]]);
}
const isOdd = (rec) => typeof rec.id !== "number";
const bar = (n) => `§a${"|".repeat(Math.round(n / 5))}§8${"|".repeat(20 - Math.round(n / 5))}§r ${Math.round(n)}%`;
export function openHamster(player, h) {
  const left = MEAL.filter((g) => !h.ate.includes(g.key)).map((g) => g.name.toLowerCase());
  const fav = FOOD[h.fav];
  const hint = h.knows ? `§d${fav.name}!§r` : `§7??? (a hint: look at the ${FOOD_GROUPS.find((g) => g.key === fav.group).name.toLowerCase()})§r`;
  return page(player, h.name, `${KIND[h.kind].name}, ${moodWord(h)}§r\n\nTummy  ${bar(h.food)}\nJoy  ${bar(h.joy)}\nClean  ${bar(h.clean)}\n\nFavorite food: ${hint}\nFor a healthy meal still needs: ${left.join(", ")}\nHappy: your habitat earns ${Math.round(KIND[h.kind].bonus * 100)}% more`, [
    ["Take a bath, please!", `${ICON}room_bath`, () => (anyById(h.id) ? sendToBath(anyById(h.id)) : "Just a moment...")],
    ...(state().odd.off ? [] : [["It's an anomaly!\n§8Are you sure?", `${ICON}glass`, () => accuse(player, anyById(h.id))]]),
    ...(h.phone ? [] : [[`Buy a phone\n${price(PHONE.PRICE, 0)}`, `${ICON}phone`, () => (isOdd(h) ? "It does not want a phone. How odd!" : buyPhones([h]))]]),
    ["Give a new name", `${ICON}handbook`, () => (isOdd(h) ? "It does not want another name. How odd!" : rename(player, h))],
    ["Back", undefined, () => openHamsters(player)]]);
}
export function setName(h, name) {
  const clean = `${name}`.replace(/§./g, "").trim().slice(0, 20);
  if (!clean) return "A name needs some letters.";
  h.name = clean;
  saveState();
  return "";
}
async function rename(player, h) {
  const got = await showForm(player, new ModalFormData().title("A new name").textField("What is this hamster called?", h.name, { defaultValue: h.name }));
  if (!got || got.canceled) return undefined;
  return setName(h, got.formValues[0]);
}
function openMe(player) {
  const n = meOf(player);
  const views = { rides: "while you play", always: "always", never: "never" };
  return page(player, n ? "Me, the hamster" : "Be a hamster!", `${n ? `You are a §e${HAMSTERS[n - 1].name}§r!` : "You are a human just now."}\n\n§dHow to play:§r go into a room and tap a pink paw. You ride, bounce, swim or dance there like all the others. Sneak to hop off. An empty hand on a full bowl: you nibble from it!\n\nHamsters are happier when you play with them.`, [
    [`See yourself\n§8${views[viewOf(player)]}`, `${ICON}shop_camera`, () => (nextView(player), "")],
    ...HAMSTERS.map((h, i) => [`${h.name}${n === i + 1 ? "\n§2This is you" : ""}`, `${ICON}look_${h.key}`, () => become(player, i + 1)]),
    ...(n ? [["Be a human again", undefined, () => become(player, 0)]] : []), ["Back", undefined, () => openMain(player)]], () => openMe(player));
}
const TELLS = { color: "a strange color", name: "a glitched name", item: "a thing it should not have" };
/** The Anomaly Book: those that were caught, with their pictures, and how many there still are to find. */
function openOdd(player) {
  const { found, caught, off } = state().odd;
  const n = Object.keys(found).length;
  return page(player, "Anomaly Book", `${off ? "§7Anomalies are switched off (Mend and settings).§r" : "Sometimes something moves in that only LOOKS like a hamster. One thing gives it away: a strange color, a glitched name, or a thing no hamster should have."}\n\n§eHold the Magnifying Glass§r: it says where something is odd. Then §etap the one that isn't a hamster§r. Careful: a real hamster is sad when you get it wrong!\n\nFound: §d${n} of ${ANOMALIES.length}§r${n === ANOMALIES.length ? " §6§lAll of them! What a detective!§r" : ""}   Caught: §a${caught}§r`, [
    ...ANOMALIES.map((a) => (found[a.key] ? [`${a.name}\n§8Caught ${found[a.key]}x`, `${ICON}${a.icon}`, () => openOddOne(player, a)] : [`???\n§8${TELLS[a.tell]}`, `${ICON}odd_unknown`, () => "Nobody has found this one yet."])),
    ["Back", undefined, () => openMain(player)]], () => openOdd(player));
}
function openOddOne(player, a) {
  return page(player, a.name, `${a.what}\n\nWhat gave it away: §d${TELLS[a.tell]}§r\nCaught: §a${state().odd.found[a.key]}x`, [["Back", `${ICON}${a.icon}`, () => openOdd(player)]]);
}
function openLost(player) {
  return page(player, "Hamster Rescue", "These hamsters were stolen. The Hamster Rescue finds every one of them and looks after them until you come.", [
    ...state().lost.map((l, i) => [`${l.ham.name}\n${l.at > 0 ? "§8Still looking..." : price(l.price, 0)}`, `${ICON}look_${l.ham.kind}`, () => rescue(i)]), ["Back", undefined, () => openMain(player)]], () => (state().lost.length ? openLost(player) : openMain(player)));
}
function openSettings(player) {
  const off = state().raids.off;
  return page(player, "Mend and settings", "Is a wall broken? Mending puts every block of the habitat back. It is free.", [
    ["Mend my habitat", `${ICON}hammer`, async () => {
      tell(player, "§eMending...");
      await mendAll();
      title(player, "§aGood as new!");
      return "";
    }],
    [off ? "Robbers: OFF\n§8Tap to switch them on" : "Robbers: ON\n§8Tap to switch them off", `${ICON}blaster`, () => (setRobbers(!!off), "")],
    [state().odd.off ? "Anomalies: OFF\n§8Tap to switch them on" : "Anomalies: ON\n§8Tap to switch them off", `${ICON}glass`, () => (setOdd(!!state().odd.off), "")],
    ["Back", undefined, () => openMain(player)]], () => openSettings(player));
}
function openHelp(player) {
  return page(player, "How to play", [
    "§6§lBuild§r\nTap a green + hatch to build a tube, then tap the + at its end to build a room. The hatch in the roof goes up to the next floor, a hatch in the floor goes down to the room below. Spiral tubes wind up or down to another floor: run down them! Some tubes do special things: they play music, wash hamsters, or make everybody zoom.",
    `§6§lMoney§r\nEvery ${RULES.PAY_EVERY} seconds each room and tube earns dollars. Happy hamsters make it more!`,
    "§6§lFood§r\nHold food and tap a hamster, or tap a bowl to fill it. They eat from bowls by themselves. Vegetables, fruit, nuts and cheese together make a healthy meal. Bugs are special treats, and they love greens and grains. Each hamster has one favorite food.",
    "§6§lBath§r\nHamsters get dirty. In the Bath Room they wash by themselves, or you wash them with a Bubble Sponge.",
    "§6§lLove§r\nTap a hamster with an empty hand to stroke it. Sneak and tap it to see its page and change its name.",
    "§6§lYou are a hamster§r\nTap a pink paw in a room to play there: ride, bounce, swim, dance. Sneak to hop off. Nibble from a bowl with an empty hand.",
    "§6§lPlay§r\nDig the Grand Playroom under your home and fill it with toys: trampolines, arcade games, rides. Buy phones, and your hamsters text each other!",
    "§6§lRobbers§r\nNow and then a robber comes in through the front door and grabs a hamster. Bonk him until he gives up! The Safety page has alarms, locks, honey mats, cannons and brave guard hamsters. If one gets away, the Hamster Rescue finds your hamster. Can't wait? Call a robber from the menu!",
    "§6§lAnomalies§r\nNow and then something sneaks in that only looks like a hamster. Find it with the Magnifying Glass (Safety page): it has a strange color, a glitched name, or a thing no hamster should have. Tap it with the glass for a reward!",
  ].join("\n\n"), [["Back", undefined, () => openMain(player)]]);
}

// ------------------------------------------------------------------------------- tests: everything a button does
const nums = (w) => w.map(Number);
addDebugCommand("buy", (player, w) => {
  const [what, key] = w;
  const hatch = () => {
    const c = nums(w.slice(2, 5));
    const d = Number(w[5]);
    const D = [[0, 0, -1], [1, 0, 0], [0, 0, 1], [-1, 0, 0], [0, 1, 0]][d];
    return { c, d, to: [c[0] + D[0], c[1] + D[1], c[2] + D[2]] };
  };
  const acts = { tube: () => buyTube(hatch(), key, Number(w[6] ?? 0)), room: () => buyRoom(hatch(), key), hamster: () => buyHamster(key), food: () => buyFood(player, key), mix: () => buyMix(player), fill: fillAll, safety: () => buySafety(player, key), door: buyDoor, hall: () => buyHall(key === "anyway"), toy: () => buyToy(key), selltoy: () => sellToy(Number(key)), phones: () => buyPhones(state().hams.filter((h) => !h.phone).slice(0, Number(key))), guard: () => buyGuard(key), sponge: () => buySponge(player), rescue: () => rescue(Number(key)) };
  reply(acts[what]());
});
// page <name>: make that page (a test player cannot see it) -> its words and pictures
addDebugCommand("page", (player, w) => {
  const s = state();
  const h = s.hams[0];
  // (a hatch where a spiral up can be built)
  const free = s.rooms.flatMap((r) => [0, 1, 2, 3].map((d) => ({ c: r.c, d, what: "tube" }))).find((x) => !whyNoTube(x.c, x.d, 1));
  if (free) free.to = [free.c[0] + [0, 1, 0, -1][free.d], free.c[1], free.c[2] + [-1, 0, 1, 0][free.d]];
  const pages = { main: () => openMain(player), hamsters: () => openHamsters(player), hamster: () => openHamster(player, h), shop: () => openShop(player), food: () => openFood(player), rooms: () => openRooms(player), spiral: () => openTubes(player, free, 1), ways: () => openHatch(player, free), safety: () => openSafety(player), call: () => openCall(player), hall: () => openHall(player), sell: () => openSell(player), phones: () => openPhones(player),
    lost: () => openLost(player), odd: () => openOdd(player), odd1: () => openOddOne(player, ANOMALIES.find((a) => s.odd.found[a.key])), settings: () => openSettings(player), help: () => openHelp(player), me: () => openMe(player), tube: () => openHatch(player, { c: [0, 0, 0], d: 4, to: [0, 1, 0], what: "tube" }), down: () => openHatch(player, { c: [0, 0, 0], d: 4, to: [0, 1, 0], what: "tube", down: true }), room: () => openHatch(player, { c: [0, 0, 0], d: 3, to: [-1, 0, 0], what: "room" }) };
  for (const g of FOOD_GROUPS) pages[g.key] = () => openGroup(player, g);
  seen = undefined;
  Promise.resolve(pages[w[0]]()).catch((e) => console.warn(`[hamster] page ${w[0]}: ${e}`));
  const rows = seen?.rows ?? [];
  reply({ name: seen?.name ?? null, body: (seen?.body ?? "").length, cut: seen?.cut ?? [], first: rows.map((r) => r[0]), bad: /undefined|NaN|\[object/.test(JSON.stringify(seen ?? "undefined")), rows: rows.length, icons: rows.map((r) => r[1]).filter(Boolean).map((i) => i.split("/").pop()) });
});
// labels: the button of every room, tube and toy, as it looks when it is new and can be bought, and when the habitat is too small for it
addDebugCommand("labels", () => {
  const all = [...ROOMS, ...TUBES.flatMap((t) => [t, { ...t, price: t.price * SPIRAL, pay: t.pay * SPIRAL }]), ...TOYS].flatMap((r) => [newName(r.name, true), price(r.price, 0, `$${short(r.pay)}`), ...(r.need ? [price(r.price, r.need, "", 0)] : [])]);
  reply({ n: all.length, cut: all.filter((x) => wide(x) > LINE), last: all.slice(ROOMS.length * 3 - 4, ROOMS.length * 3 - 1), fit: fit("§eA hamster with a really very long name") });
});
addDebugCommand("price", (player, w) => reply([roomPrice(w[0]), price(roomPrice(w[0]), ROOM[w[0]].need)]));
addDebugCommand("words", (player, w) => reply([commas(Number(w[0])), short(Number(w[0]))]));
addDebugCommand("tip", () => reply(tip()));
addDebugCommand("name", (player, w) => reply(setName(state().hams.find((h) => h.id === Number(w[0])), w.slice(1).join(" "))));
addDebugCommand("bath", (player, w) => reply(sendToBath(hamById(Number(w[0])))));
addCommand("menu", (player) => player && openMain(player));
