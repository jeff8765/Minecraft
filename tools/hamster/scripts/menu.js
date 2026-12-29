// The Habitat Computer and the Hamster Handbook (the same menu), and the pages of hatches and hamsters.
// Everything that can be bought is a function here that answers "" (done) or says why not; the forms only call them.
import { system, ItemStack } from "@minecraft/server";
import { ActionFormData, ModalFormData, MessageFormData } from "@minecraft/server-ui";
import { tell, tellAll, ding, giveItem, countItem, pick, title } from "./util.js";
import { showForm } from "./ui.js";
import { RULES, ROOMS, TUBES, HAMSTERS, GUARDS, FOODS, FOOD_GROUPS, SAFETY, DOORS, ROBBERS, CALL, SPIRAL } from "./table.js";
import { state, saveState, saveMap, spend, money, poor, parts } from "./state.js";
import { ROOM, TUBE, roomPrice, tubePrice, roomAt, buildRoom, buildTube, whyNoRoom, whyNoTube, refreshRoom, mendAll, showBowl, homeRoom, isBusy } from "./build.js";
import { KIND, FOOD, beds, newHamster, gather, hamById, isHappy, isDirty, moodWord, sendToBath } from "./hamsters.js";
import { pay } from "./money.js";
import { setRobbers, callRobbers, callReward } from "./robbers.js";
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
  return buy(MIX, "The Healthy Mix", "", () => FOOD_GROUPS.forEach((g) => giveItem(player, new ItemStack(`hamster:${pick(FOODS.filter((f) => f.group === g.key)).key}`, 3))));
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

// ------------------------------------------------------------------------------- pages
/** Show a page of buttons. rows: [text, icon, fn]; fn may answer with a reason (then it is told and the page opens again). */
let seen; // (tests: the page that was made last)
async function page(player, name, body, rows, again) {
  seen = { name, body, rows: rows.map(([text, icon]) => [text, icon ?? null]) };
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
const price = (n, needs) => (parts() < needs ? `§8Needs ${needs} rooms and tubes` : money() < n ? `§4$${n}` : `§2$${n}`);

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
  const body = `§fYou have §a$${s.money}§f.\n${many(s.rooms.length, "room")} §7(+$${p.rooms})§f and ${many(s.tubes.length, "tube")} §7(+$${p.tubes})§f\n§d${happy} of ${s.hams.length} hamsters are happy §7(x${p.times.toFixed(2)})§f\n= §a$${p.all}§f every ${RULES.PAY_EVERY} seconds\n\n${tip()}`;
  const back = () => openMain(player);
  const rows = [
    ["My hamsters", `${ICON}look_golden`, () => openHamsters(player)],
    ["Buy a hamster", `${ICON}look_panda`, () => openShop(player)],
    ["Food", `${ICON}cheddar`, () => openFood(player)],
    [`Fill every bowl\n${roomInBowls() ? price(roomInBowls() * RULES.FILL_PRICE, 0) : "§2All full"}`, `${ICON}shop_bowl_full`, fillAll],
    ["Rooms and tubes", `${ICON}room_wheel`, () => openRooms(player)],
    ["Safety", `${ICON}shop_alarm`, () => openSafety(player)],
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
  const joins = roomAt([h.to[0], h.to[1] + s, h.to[2]]);
  return page(player, s ? `Build a spiral ${s > 0 ? "UP" : "DOWN"}` : "Build a tube", `A new tube ${HATCH[h.d]}${s ? `, winding ${s > 0 ? "UP" : "DOWN"} to another floor` : ""}. ${joins ? `It will join the ${ROOM[joins.kind].name}!` : "At its end you can build a room."}\n\n§fYou have §a$${money()}§f.`,
    TUBES.map((t) => [`${t.name}  §1+$${t.pay * (s ? SPIRAL : 1)}\n${price(tubePrice(t.key, s), t.need)}`, `${ICON}tube_${t.key}`, () => buyTube(h, t.key, s)]));
}
const HATCH = ["to the north", "to the east", "to the south", "to the west", "going UP"];
export function openHatch(player, h) {
  if (isBusy()) return tell(player, "§eThe builders are still busy. Just a moment!");
  if (h.what === "tube") {
    if (h.d === 4) return openTubes(player, h, 0);
    const go = (s) => () => openTubes(player, h, s);
    return page(player, "Build a tube", `Which way will it go?\n\n§fYou have §a$${money()}§f.`, [
      ["Straight\n§8to a room next door", `${ICON}tube_clear`, go(0)],
      ["Spiral UP\n§8to the floor above", `${ICON}tube_spiral_up`, go(1)],
      ["Spiral DOWN\n§8to the floor below", `${ICON}tube_spiral_down`, go(-1)]]);
  }
  const why = whyNoRoom(h.to);
  if (why) return tell(player, `§c${why}`);
  return page(player, "Build a room", `What will be at the end of this tube?\n\n§fYou have §a$${money()}§f. (+$ = what it earns every ${RULES.PAY_EVERY} seconds)`,
    ROOMS.filter((r) => r.key !== "home").map((r) => [`${r.name}  §1+$${r.pay}\n${price(roomPrice(r.key), r.need)}`, `${ICON}room_${r.key}`, () => confirmRoom(player, h, r)]));
}
async function confirmRoom(player, h, r) {
  const form = new MessageFormData().title(r.name).body(`${r.what}\n\nPrice: §a$${roomPrice(r.key)}§r (you have §a$${money()}§r)\nEarns: §a$${r.pay}§r every ${RULES.PAY_EVERY} seconds\nBeds for ${r.beds} more hamsters${parts() < r.need ? `\n\n§cNeeds ${r.need} rooms and tubes; you have ${parts()}.` : ""}`).button1("Back").button2("Build it!");
  const got = await showForm(player, form);
  if (!got || got.canceled) return undefined;
  if (got.selection === 0) return openHatch(player, h);
  return buyRoom(h, r.key);
}
function openRooms(player) {
  const s = state();
  const list = ROOMS.map((r) => {
    const n = s.rooms.filter((x) => x.kind === r.key).length;
    return `${n ? `§a\u2714 ${r.name}${n > 1 ? ` x${n}` : ""}` : parts() >= r.need ? `§f${r.name} §7($${roomPrice(r.key)})` : `§8${r.name} (at ${r.need} rooms and tubes)`}§r`;
  });
  return page(player, "Rooms and tubes", `§eHow to build:§r tap a §agreen +§r in a wall for a tube. Then tap the §agreen +§r at the end of the tube for a room. The one in the roof goes UP! A tube from a wall can also be a spiral that winds up or down to another floor.\n\n${list.join("\n")}`, [["Back", undefined, () => openMain(player)]]);
}
function openShop(player) {
  const s = state();
  return page(player, "Buy a hamster", `Beds: ${s.hams.length + s.lost.length} of ${beds()} taken${beds() >= RULES.MOST_HAMSTERS ? " (the most there can be)" : ""}. A happy hamster makes your whole habitat earn more.\n\n§fYou have §a$${s.money}§f.`, [
    ...HAMSTERS.map((h) => [`${h.name}  §1+${Math.round(h.bonus * 100)}%\n${price(h.price, 0)}`, `${ICON}look_${h.key}`, () => buyHamster(h.key)]), ["Back", undefined, () => openMain(player)]], () => openShop(player));
}
function openFood(player) {
  return page(player, "Food", `Feed a hamster by hand (hold food and tap it) or put food in the bowls.\n§eSomething from all four groups makes a healthy meal: +$${RULES.BALANCED_TIP}!§r\nEvery hamster has one favorite food. Can you find it?\n\n§fYou have §a$${money()}§f.`, [
    [`Healthy Mix: 3 of each group\n${price(MIX, 0)}`, `${ICON}shop_bowl_full`, () => buyMix(player)],
    ...FOOD_GROUPS.map((g) => [`${g.name}\n§8${g.what}`, `${ICON}${{ veg: "broccoli", fruit: "strawberry", nut: "peanut", cheese: "swiss" }[g.key]}`, () => openGroup(player, g)]),
    [`Bubble Sponge (to wash hamsters)\n${price(SPONGE, 0)}`, `${ICON}sponge`, () => buySponge(player)], ["Back", undefined, () => openMain(player)]], () => openFood(player));
}
function openGroup(player, g) {
  return page(player, g.name, `Bags of ${RULES.PACK}.\n\n§fYou have §a$${money()}§f.`, [
    ...FOODS.filter((f) => f.group === g.key).map((f) => [`${f.name}\n${price(f.price, 0)}`, `${ICON}${f.key}`, () => buyFood(player, f.key)]), ["Back", undefined, () => openFood(player)]], () => openGroup(player, g));
}
function openSafety(player) {
  const s = state();
  const lock = DOORS[s.door];
  const rows = SAFETY.map((d) => [`${d.name}\n${price(d.price, d.need)}`, `${ICON}${d.kind === "item" ? d.key : `shop_${d.key}`}`, () => confirmSafety(player, d.name, d.what, d.price, () => buySafety(player, d.key))]);
  if (lock) rows.push([`${lock.name} for the front door\n${price(lock.price, lock.need)}`, `${ICON}lock_${s.door}`, () => confirmSafety(player, lock.name, `Robbers need ${lock.seconds} seconds to open the front door. Time to bonk them!`, lock.price, buyDoor)]);
  for (const g of GUARDS) if (!s.guards.includes(g.key)) rows.push([`${g.name}\n${price(g.price, g.need)}`, `${ICON}look_${g.key}`, () => confirmSafety(player, g.name, g.what, g.price, () => buyGuard(g.key))]);
  return page(player, "Safety", `${s.raids.off ? "§7Robbers are switched off (Mend and settings).§r" : `Robbers come through the front door and steal hamsters! Bonk them.\nCaught: §a${s.raids.caught}§r   Got away with a hamster: §c${s.raids.stolen}§r`}\n\n§fYou have §a$${s.money}§f.`,
    [...rows, ["Back", undefined, () => openMain(player)]], () => openSafety(player));
}
function openCall(player) {
  return page(player, "Call a robber", `Feeling brave? Choose who comes to your front door. Bonk them for the reward!\n\n§eWatch out:§r they really steal hamsters, just like the robbers who come by themselves.${state().raids.off ? "\n§7(This works with robbers switched off, too.)§r" : ""}`, [
    ...ROBBERS.map((r) => [`${r.name}\n§8${many(r.hp, "bonk")}, §2+$${callReward(r.key)}`, `${ICON}robber_${r.key}`, () => callRobbers(player, r.key)]),
    [`A surprise gang!\n§8${CALL.GANG} robbers at once`, `${ICON}shop_alarm`, () => callRobbers(player, "gang")],
    ["Back", undefined, () => openMain(player)]]);
}
async function confirmSafety(player, name, what, cost, act) {
  const got = await showForm(player, new MessageFormData().title(name).body(`${what}\n\nPrice: §a$${cost}§r (you have §a$${money()}§r)`).button1("Back").button2("Buy it!"));
  if (!got || got.canceled) return undefined;
  return got.selection === 1 ? act() : openSafety(player);
}
function openHamsters(player) {
  const s = state();
  return page(player, "My hamsters", `${many(s.hams.length, "hamster")}, ${s.hams.filter(isHappy).length} happy.\n§7(Sneak and tap a hamster to open its page.)`, [
    ...s.hams.map((h) => [`${h.name}\n${moodWord(h)}`, `${ICON}look_${h.kind}`, () => openHamster(player, h)]), ["Back", undefined, () => openMain(player)]]);
}
const bar = (n) => `§a${"|".repeat(Math.round(n / 5))}§8${"|".repeat(20 - Math.round(n / 5))}§r ${Math.round(n)}%`;
export function openHamster(player, h) {
  const left = FOOD_GROUPS.filter((g) => !h.ate.includes(g.key)).map((g) => g.name.toLowerCase());
  const fav = FOOD[h.fav];
  const hint = h.knows ? `§d${fav.name}!§r` : `§7??? (a hint: one of the ${FOOD_GROUPS.find((g) => g.key === fav.group).name.toLowerCase()})§r`;
  return page(player, h.name, `${KIND[h.kind].name}, ${moodWord(h)}§r\n\nTummy  ${bar(h.food)}\nJoy  ${bar(h.joy)}\nClean  ${bar(h.clean)}\n\nFavorite food: ${hint}\nFor a healthy meal still needs: ${left.join(", ")}\nHappy: your habitat earns ${Math.round(KIND[h.kind].bonus * 100)}% more`, [
    ["Take a bath, please!", `${ICON}room_bath`, () => (hamById(h.id) ? sendToBath(hamById(h.id)) : "Just a moment...")],
    ["Give a new name", `${ICON}handbook`, () => rename(player, h)],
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
    ["Back", undefined, () => openMain(player)]], () => openSettings(player));
}
function openHelp(player) {
  return page(player, "How to play", [
    "§6§lBuild§r\nTap a green + hatch to build a tube, then tap the + at its end to build a room. The hatch in the roof goes up to the next floor. Spiral tubes wind up or down to another floor: run down them!",
    `§6§lMoney§r\nEvery ${RULES.PAY_EVERY} seconds each room and tube earns dollars. Happy hamsters make it more!`,
    "§6§lFood§r\nHold food and tap a hamster, or tap a bowl to fill it. They eat from bowls by themselves. Vegetables, fruit, nuts and cheese together make a healthy meal. Each hamster has one favorite food.",
    "§6§lBath§r\nHamsters get dirty. In the Bath Room they wash by themselves, or you wash them with a Bubble Sponge.",
    "§6§lLove§r\nTap a hamster with an empty hand to stroke it. Sneak and tap it to see its page and change its name.",
    "§6§lRobbers§r\nNow and then a robber comes in through the front door and grabs a hamster. Bonk him until he gives up! The Safety page has alarms, locks, honey mats, cannons and brave guard hamsters. If one gets away, the Hamster Rescue finds your hamster. Can't wait? Call a robber from the menu!",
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
  const acts = { tube: () => buyTube(hatch(), key, Number(w[6] ?? 0)), room: () => buyRoom(hatch(), key), hamster: () => buyHamster(key), food: () => buyFood(player, key), mix: () => buyMix(player), fill: fillAll, safety: () => buySafety(player, key), door: buyDoor, guard: () => buyGuard(key), sponge: () => buySponge(player), rescue: () => rescue(Number(key)) };
  reply(acts[what]());
});
// page <name>: make that page (a test player cannot see it) -> its words and pictures
addDebugCommand("page", (player, w) => {
  const s = state();
  const h = s.hams[0];
  // (a hatch where a spiral up can be built)
  const free = s.rooms.flatMap((r) => [0, 1, 2, 3].map((d) => ({ c: r.c, d, what: "tube" }))).find((x) => !whyNoTube(x.c, x.d, 1));
  if (free) free.to = [free.c[0] + [0, 1, 0, -1][free.d], free.c[1], free.c[2] + [-1, 0, 1, 0][free.d]];
  const pages = { main: () => openMain(player), hamsters: () => openHamsters(player), hamster: () => openHamster(player, h), shop: () => openShop(player), food: () => openFood(player), rooms: () => openRooms(player), spiral: () => openTubes(player, free, 1), ways: () => openHatch(player, free), safety: () => openSafety(player), call: () => openCall(player),
    lost: () => openLost(player), settings: () => openSettings(player), help: () => openHelp(player), tube: () => openHatch(player, { c: [0, 0, 0], d: 4, to: [0, 1, 0], what: "tube" }), room: () => openHatch(player, { c: [0, 0, 0], d: 3, to: [-1, 0, 0], what: "room" }) };
  for (const g of FOOD_GROUPS) pages[g.key] = () => openGroup(player, g);
  seen = undefined;
  Promise.resolve(pages[w[0]]()).catch((e) => console.warn(`[hamster] page ${w[0]}: ${e}`));
  const rows = seen?.rows ?? [];
  reply({ name: seen?.name ?? null, body: (seen?.body ?? "").length, bad: /undefined|NaN|\[object/.test(JSON.stringify(seen ?? "undefined")), rows: rows.length, icons: rows.map((r) => r[1]).filter(Boolean).map((i) => i.split("/").pop()) });
});
addDebugCommand("tip", () => reply(tip()));
addDebugCommand("name", (player, w) => reply(setName(state().hams.find((h) => h.id === Number(w[0])), w.slice(1).join(" "))));
addDebugCommand("bath", (player, w) => reply(sendToBath(hamById(Number(w[0])))));
addCommand("menu", (player) => player && openMain(player));
