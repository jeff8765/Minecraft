// Building Upgrades (Shack Desk -> Building Upgrades): cool things for the cabin, the Lighthouse and the Fish Restaurant.
//
//   The cabin (always)
//     Upstairs Bedroom   a second storey: stairs inside, beds for the family, a balcony over the sea. Sleep up there at
//                        night and everybody is well rested: more luck for every catch all the next day.
//     Trophy Wall        the family's best catches mounted on the cabin's wall (rarest, biggest, tiniest, the newest
//                        rare one), each under a sign saying who caught it. A new Rarest / Biggest / Tiniest pays a prize.
//     Cosy Stove         a stove with a smoking chimney: tap it for a hot fish supper (full tummy, and breathe and see
//                        underwater for a while).
//   The Lighthouse (once bought)
//     Brighter Lamp x3   more lights at the top, a beam that sweeps the sea at night, more luck at night.
//     Telescope          (up top) tap it: what is biting by the dock now, what swims near, where the super-rare ones live.
//     Fog Horn           (by the door) tap it: a shoal of sea creatures that live in this sea comes to the dock's end.
//   The Fish Restaurant (once bought)
//     More Tables x2     more chairs, more customers at once, and they come more often.
//     Music Corner       a jukebox; a tune plays while it is open, and customers wait longer.
//     Ice Cream Stand    customers who liked their meal buy an ice cream on the way out.
//
// Levels are saved in ocean:buildings (.up) and paid from the shack's Sand Dollars. Each level builds its plan parts at
// once (shack.js buildParts), and they are built again whenever the building under them is built again, or mended from
// the Building Upgrades page. The mounted trophies are little mobs (ocean:trophy_fish, wearing the aquarium creature's
// model) that this script keeps in step with what is saved, like the aquarium's tank creatures.
//
// Numbers and words: tools/ocean/buildings_gen.py (-> buildings_table.js). The parts: tools/ocean/building_plan.py.
// Notes: design/buildings.md.  Cheats/tests: /scriptevent ocean:debug buildings ... (see the end of this file).
import { world, system } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { BUILDINGS, B_UPGRADES, REST, LAMP, TELE, HORN, STOVE, TABLES, MUSIC, ICE, TROPHY, SPOT, WHERE_WORDS, HOW_WORDS, TROPHY_MOB, TROPHY_FISH } from "./buildings_table.js";
import { CATCHES, RARITY, BY_KEY } from "./catch_table.js";
import { SWIMMERS } from "./dive_table.js";
import { contextAt, rollCatch, onCatch, fmtSize } from "./catch.js";
import { addLuck, placeLuck } from "./luck.js";
import { addMoney, spend, money, upgradeLevel, me, knownKinds, $ } from "./state.js";
import { shackSite, at, worldDir, buildParts, addPartsWanted, onShackBuilt } from "./shack.js";
import { addDeskButton, openDesk } from "./desk.js";
import { setRestaurantExtras, isOpen } from "./restaurant.js";
import { OW, tell, tellAll, actionBar, title, sound, ding, particle, pick, pickWeighted, randInt, blockAt, load, save, isNight, turn, isWater } from "./util.js";
import { showForm, onTap } from "./ui.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";

const KEY = "ocean:buildings"; // saved: levels, the trophies, the rest, the ice creams sold
const TAG = "ocean:trophy"; // on a trophy mob: "<slot>:<catch key>"
const YAW = { south: 0, west: 90, north: 180, east: -90 };
const UP = Object.fromEntries(B_UPGRADES.map((u) => [u.key, u]));
const now = () => system.currentTick;

let saved;
const D = () => {
  if (!saved) {
    saved = { up: {}, trophies: {}, rest: { on: false, seenDay: false }, ice: { n: 0, earned: 0 }, ...load(KEY, {}) };
    saved.up ??= {};
    saved.trophies ??= {};
    saved.rest ??= { on: false, seenDay: false };
    saved.ice ??= { n: 0, earned: 0 };
  }
  return saved;
};
const store = () => save(KEY, D());

/** The level of one of these upgrades (0 = not bought). */
export const bLevel = (key) => Math.min(D().up[key] ?? 0, UP[key]?.prices.length ?? 0);
/** Does the family have this building? (the cabin always; the others once bought at the Shack Desk) */
const hasBuilding = (b) => !BUILDINGS[b].needs || upgradeLevel(BUILDINGS[b].needs) > 0;
const built = () => !!shackSite()?.built;

// ------------------------------------------------------------------------------- where things are
/** A place in the plan given with fractions (the square (x, z) runs from x to x + 1) -> the same place in the world. */
function point(lx, ly, lz) {
  const site = shackSite();
  const [dx, dz] = turn(lx - 0.5, lz - 0.5, site.facing);
  return { x: site.x + 0.5 + dx, y: site.y + ly, z: site.z + 0.5 + dz };
}
/** A square of the plan -> the middle of its block in the world. */
const middle = ([x, y, z]) => point(x + 0.5, y + 0.5, z + 0.5);
/** A block in the world -> its square in the plan. */
function toPlan(pos) {
  const site = shackSite();
  const [x, z] = turn(Math.floor(pos.x) - site.x, Math.floor(pos.z) - site.z, (4 - site.facing) & 3);
  return { x, y: Math.floor(pos.y) - site.y, z };
}
const yawOf = (look) => YAW[worldDir(shackSite(), look)];
const close = (a, b, r) => (a.x - b.x) ** 2 + (a.z - b.z) ** 2 <= r * r;
const playersNear = (c, r) => world.getAllPlayers().filter((p) => p.dimension.id === "minecraft:overworld" && close(p.location, c, r));

// ------------------------------------------------------------------------------- the parts each upgrade builds
const chimney = () => (bLevel("cabin_upstairs") ? "cabin_chimney_up" : "cabin_chimney_low");
const partName = (p) => (p === "@chimney" ? chimney() : p);
/** The parts a building's upgrades have built, in the order to build them. */
function partsOf(b) {
  const out = [];
  if (!hasBuilding(b)) return out;
  for (const up of B_UPGRADES) {
    if (up.building !== b) continue;
    for (let i = 0; i < bLevel(up.key); i++) out.push(...up.parts[i].map(partName));
  }
  return out;
}
const allParts = () => Object.keys(BUILDINGS).flatMap(partsOf);
addPartsWanted(allParts);

/** After any building job: the trophies' signs say what they should. */
function afterBuilt() {
  refreshSigns();
  syncTrophies();
}

// A building built again (a new shack, a cheat, a mend of the building itself) has wiped its upgrades: build them again.
let rebuilt = 0;
onShackBuilt((names) => {
  for (const b of Object.keys(BUILDINGS)) {
    if (!names.includes(BUILDINGS[b].part)) continue;
    const mine = partsOf(b);
    if (mine.length && !mine.some((p) => names.includes(p))) {
      rebuilt++;
      buildParts(mine, afterBuilt);
    }
  }
  if (names.includes("cabin_trophies")) system.run(afterBuilt);
});

/** Build a building's upgrades again as they were bought (the Building Upgrades page, cheats). */
export function mend(b) {
  const parts = partsOf(b);
  if (!parts.length || !built()) return false;
  return buildParts(parts, afterBuilt);
}

// ------------------------------------------------------------------------------- buying
/** Buy the next level of a building upgrade with the shack's Sand Dollars. -> what to say (null = bought) */
export function buyBuildingUpgrade(player, key) {
  const up = UP[key];
  if (!up) return "No such upgrade.";
  if (!built()) return "The shack has to be built first.";
  const home = BUILDINGS[up.building];
  if (!hasBuilding(up.building)) return `Buy ${home.name.replace(/^The /, "the ")} at the Shack Desk first.`;
  const lv = bLevel(key);
  if (lv >= up.prices.length) return `§7${up.name} is already as good as it gets!`;
  const price = up.prices[lv];
  if (!spend(price)) return `§cNot enough Sand Dollars.§r ${up.name} costs ${$(price)}; the shack has ${$(money())}.`;
  D().up[key] = lv + 1;
  store();
  const parts = up.parts[lv].map(partName);
  if (key === "cabin_upstairs" && bLevel("cabin_stove")) parts.push("cabin_chimney_up"); // (the old roof and its chimney top go)
  buildParts(parts, afterBuilt);
  if (key === "cabin_trophies") seedTrophies();
  const name = up.prices.length > 1 ? `${up.name} ${lv + 1}` : up.name;
  if (player) {
    title(player, `§a${name}!`, `§f${home.name} upgrade bought`, 50);
    ding(player, "random.levelup", 1.15);
  }
  tellAll(`§a${player?.name ?? "Someone"} bought §l${name}§r§a for ${home.name.replace(/^The /, "the ")}!§r ${up.says[lv]}`);
  return null;
}

const upsOf = (b) => B_UPGRADES.filter((u) => u.building === b);

async function buildingsMenu(player) {
  const list = Object.keys(BUILDINGS).filter(hasBuilding);
  const more = Object.keys(BUILDINGS).filter((b) => !hasBuilding(b));
  const form = new ActionFormData()
    .title("Building Upgrades")
    .body(`Make your buildings even better! The shack has ${$(money())}.${more.length ? `\n§7Buy ${more.map((b) => BUILDINGS[b].name.replace(/^The /, "the ")).join(" or ")} (Shack Desk, Upgrades) for more.` : ""}`);
  for (const b of list) {
    const ups = upsOf(b);
    const have = ups.reduce((n, u) => n + bLevel(u.key), 0);
    const all = ups.reduce((n, u) => n + u.prices.length, 0);
    form.button(have >= all ? `§2${BUILDINGS[b].name}\n§8all done!` : `${BUILDINGS[b].name}\n§8${have} of ${all} bought`, BUILDINGS[b].icon);
  }
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const b = list[r.selection];
  if (!b) return openDesk(player);
  return buildingMenu(player, b);
}

async function buildingMenu(player, b) {
  const ups = upsOf(b);
  const form = new ActionFormData().title(BUILDINGS[b].name).body(`The shack has ${$(money())}.`);
  for (const up of ups) {
    const lv = bLevel(up.key);
    const max = lv >= up.prices.length;
    const levels = up.prices.length > 1 ? ` (${lv}/${up.prices.length})` : lv ? " (bought)" : "";
    form.button(max ? `§2${up.name}${levels}\n§8all done!` : `${up.name}${levels}\n§8${up.prices[lv]} Sand Dollars`, up.icon);
  }
  const canMend = partsOf(b).length > 0;
  if (canMend) form.button("Mend these upgrades\n§8the builders put back every block", "textures/items/iron_pickaxe");
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  if (r.selection === ups.length && canMend) {
    mend(b);
    tell(player, `§bBuilders§r: mending the upgrades of ${BUILDINGS[b].name.replace(/^The /, "the ")}...`);
    return;
  }
  const up = ups[r.selection];
  if (!up) return buildingsMenu(player);
  const lv = bLevel(up.key);
  if (lv >= up.prices.length) {
    tell(player, `§7${up.name} is already as good as it gets!`);
    return buildingMenu(player, b);
  }
  const ask = new MessageFormData()
    .title(up.name)
    .body(`${up.says[lv]}\n\nPrice: ${$(up.prices[lv])}\nThe shack has: ${$(money())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return buildingMenu(player, b);
  const say = buyBuildingUpgrade(player, up.key);
  if (say) tell(player, say);
}

addDeskButton({ label: "Building Upgrades", icon: "textures/items/door_spruce", open: (player) => buildingsMenu(player) });

// ------------------------------------------------------------------------------- luck: the lamp at night, a good rest by day
addLuck((ctx) => {
  let luck = 0;
  const lamp = bLevel("lh_lamp");
  if (ctx?.night && lamp && hasBuilding("lighthouse")) luck += LAMP.luck[lamp - 1];
  if (!ctx?.night && bLevel("cabin_upstairs") && D().rest.on) luck += REST.luck;
  return luck;
});

// ------------------------------------------------------------------------------- Upstairs Bedroom: a good night's sleep
// Sleeping in the Upstairs Bedroom at night: everybody is well rested until the next nightfall (the luck above).
const sleepers = new Set();
function inUpstairs(player) {
  const p = toPlan(player.location);
  const [x0, x1, y0, y1, z0, z1] = SPOT.upstairs;
  return p.x >= x0 && p.x <= x1 && p.y >= y0 && p.y <= y1 && p.z >= z0 && p.z <= z1;
}
system.runInterval(() => {
  if (!built() || !bLevel("cabin_upstairs")) return;
  const r = D().rest;
  const night = isNight();
  if (r.on && !night && !r.seenDay) {
    r.seenDay = true;
    store();
  } else if (r.on && night && r.seenDay) {
    r.on = false; // nightfall: the rest is used up
    store();
  }
  for (const p of world.getAllPlayers()) {
    let sleeping = false;
    try {
      sleeping = p.isSleeping && inUpstairs(p);
    } catch {}
    if (sleeping) {
      sleepers.add(p.id);
      if (!r.on || r.seenDay) {
        Object.assign(r, { on: true, seenDay: false, by: p.name });
        store();
      }
    } else if (sleepers.has(p.id) && !p.isSleeping) {
      sleepers.delete(p.id);
      if (r.on && !isNight()) {
        title(p, "§eGood morning!", "§fWell rested: more luck all day!", 60);
        tell(p, `§eGood morning!§r Everybody slept well in the Upstairs Bedroom: §l+${REST.luck} luck§r for every catch until it gets dark.`);
        ding(p, "random.levelup", 1.4, 0.6);
      }
    }
  }
}, 10);

// ------------------------------------------------------------------------------- Trophy Wall
const SLOTS = SPOT.trophies;
const PRIZED = new Set(["rarest", "biggest", "tiniest"]);
/** Does a catch beat what a trophy slot holds now? */
function beats(slot, cur, rec) {
  if (slot === "newest") return rec.r >= TROPHY.newest;
  if (!cur) return true;
  if (slot === "biggest") return rec.s > cur.s;
  if (slot === "tiniest") return rec.s < cur.s;
  // rarest: the rarer, then the one that sells for more, then the bigger
  return rec.r > cur.r || (rec.r === cur.r && (rec.p > cur.p || (rec.p === cur.p && rec.s > cur.s)));
}
let lastTrophy = null;
/** A catch is offered to the Trophy Wall. -> the slots it took */
export function offerTrophy(row, size, who, { quiet = false, only = null } = {}) {
  if (!bLevel("cabin_trophies") || !row || !(size > 0)) return [];
  const t = D().trophies;
  const rec = { k: row.key, s: size, who, r: row.rarity, p: row.price };
  const took = [];
  let prize = 0;
  for (const slot of SLOTS) {
    if (only && !only.includes(slot.key)) continue;
    if (!beats(slot.key, t[slot.key], rec)) continue;
    const before = t[slot.key];
    t[slot.key] = rec;
    took.push(slot.key);
    // a prize for a new Rarest / Biggest / Tiniest (the rarest only when it is a new kind up there)
    if (!quiet && PRIZED.has(slot.key) && (slot.key !== "rarest" || before?.k !== rec.k)) prize += TROPHY.prize;
  }
  if (!took.length) return took;
  store();
  refreshSigns();
  syncTrophies();
  lastTrophy = { who, k: row.key, took, prize };
  if (!quiet) {
    const names = took.map((k) => SLOTS.find((s) => s.key === k).title).join(" and ");
    if (prize) {
      addMoney(prize);
      tellAll(`§6§lNEW TROPHY!§r ${who}'s ${RARITY[row.rarity].colour}${row.name}§r (${fmtSize(size)}) goes on the Trophy Wall: §l${names}§r! Prize: +${$(prize)}`);
    } else tellAll(`§6Trophy Wall:§r ${who}'s ${RARITY[row.rarity].colour}${row.name}§r goes up as the §l${names}§r.`);
  }
  return took;
}
onCatch((player, row, size) => offerTrophy(row, size, player.name));

/** When the wall is bought, the family's records so far go up (their biggest of every kind they caught). */
function seedTrophies() {
  for (const p of world.getAllPlayers()) {
    const best = me(p).best ?? {};
    for (const [key, size] of Object.entries(best)) offerTrophy(BY_KEY[key], size, p.name, { quiet: true, only: ["rarest", "biggest"] });
  }
  refreshSigns();
}

function signText(slot) {
  const r = D().trophies[slot.key];
  const row = r && BY_KEY[r.k];
  if (!row) return `§l${slot.title}§r\n\n§7nothing yet:\n§7go fishing!`;
  return `§l${slot.title}§r\n${RARITY[row.rarity].colour}${row.name}§r\n${fmtSize(r.s)}\n§7by ${r.who}`;
}
/** Write the trophies' signs. -> how many were written */
function refreshSigns() {
  if (!built() || !bLevel("cabin_trophies")) return 0;
  let n = 0;
  for (const slot of SLOTS) {
    try {
      const sign = blockAt(OW(), at(shackSite(), ...slot.sign))?.getComponent("minecraft:sign");
      if (!sign) continue;
      const text = signText(slot);
      if (sign.getText() !== text) sign.setText(text);
      n++;
    } catch {}
  }
  return n;
}

/** Where a trophy hangs and which way it faces. */
function trophyPlace(slot, key) {
  const f = TROPHY_FISH[key];
  const [x, y, z] = slot.fish;
  const at_ = point(x + 0.5, y + TROPHY.lift, z + f[3] / 2 + 0.04); // against the board, in the middle of the square
  // a fish swims head first along its z: turned so its side shows; a crab or a jellyfish faces the room
  const yaw = yawOf(f[1] === "side" || f[1] === "float" ? "+z" : "+x");
  return { at: at_, yaw };
}
const trophyStats = { spawned: 0, removed: 0 };
/** Make the mounted trophies match the saved ones (a mob per filled slot, in its place). */
function syncTrophies() {
  if (!built()) return;
  const dim = OW();
  let all;
  try {
    all = dim.getEntities({ type: TROPHY_MOB });
  } catch {
    return;
  }
  const want = new Map();
  if (bLevel("cabin_trophies")) for (const slot of SLOTS) {
    const r = D().trophies[slot.key];
    if (r && TROPHY_FISH[r.k]) want.set(slot.key, r.k);
  }
  const have = new Set();
  for (const e of all) {
    const [slot, key] = String(e.getDynamicProperty(TAG) ?? "").split(":");
    if (want.get(slot) !== key || have.has(slot)) {
      try {
        e.remove();
        trophyStats.removed++;
      } catch {}
      continue;
    }
    have.add(slot);
    const place = trophyPlace(SLOTS.find((s) => s.key === slot), key);
    try {
      const l = e.location;
      if (Math.abs(l.x - place.at.x) + Math.abs(l.y - place.at.y) + Math.abs(l.z - place.at.z) > 0.05) e.teleport(place.at, { rotation: { x: 0, y: place.yaw } });
    } catch {}
  }
  for (const [slotKey, key] of want) {
    if (have.has(slotKey)) continue;
    const slot = SLOTS.find((s) => s.key === slotKey);
    if (!blockAt(dim, at(shackSite(), ...slot.fish))) continue; // (the cabin is not loaded)
    try {
      const place = trophyPlace(slot, key);
      const e = dim.spawnEntity(TROPHY_MOB, place.at);
      e.setRotation({ x: 0, y: place.yaw });
      e.setProperty("ocean:kind", TROPHY_FISH[key][0]);
      e.setProperty("ocean:size", TROPHY_FISH[key][2]);
      e.setDynamicProperty(TAG, `${slotKey}:${key}`);
      trophyStats.spawned++;
    } catch (err) {
      console.warn(`[ocean] trophy: ${err}`);
    }
  }
}
system.runInterval(() => {
  try {
    syncTrophies();
    if (now() % 200 < 40) refreshSigns();
  } catch (e) {
    console.warn(`[ocean] trophy wall: ${e}`);
  }
}, 40);
world.afterEvents.worldLoad.subscribe(() => system.runTimeout(afterBuilt, 60));

// ------------------------------------------------------------------------------- Cosy Stove
let lastStove = -1e9;
let stoveLog = null;
/** A tap on the stove: a hot supper for everybody near it. -> {ok, fed} or {ok: false, wait} */
export function tapStove(player, block) {
  if (!bLevel("cabin_stove")) return { ok: false, why: "not bought" };
  const wait = Math.ceil((lastStove + STOVE.every * 20 - now()) / 20);
  if (wait > 0) {
    tell(player, `§6Cosy Stove§r: the next supper is cooking... ready in ${wait} seconds.`);
    return { ok: false, wait };
  }
  lastStove = now();
  const c = block?.center() ?? player.location;
  const fed = [];
  for (const p of playersNear(c, STOVE.near)) {
    try {
      p.addEffect("saturation", 20, { amplifier: 4, showParticles: false });
      p.addEffect("regeneration", 100, { amplifier: 0, showParticles: false });
      p.addEffect("water_breathing", STOVE.secs * 20, { amplifier: 0, showParticles: false });
      p.addEffect("night_vision", STOVE.secs * 20, { amplifier: 0, showParticles: false });
      fed.push(p.name);
      tell(p, `§6Cosy Stove§r: a hot fish supper! Yum! Now you can breathe and see underwater for ${Math.round(STOVE.secs / 60)} minutes.`);
      ding(p, "random.burp", 1.0, 0.7);
    } catch {}
  }
  sound(player.dimension, "random.fizz", c, { volume: 0.6 });
  for (let i = 0; i < 4; i++) particle(player.dimension, "minecraft:basic_smoke_particle", { x: c.x, y: c.y + 0.6 + i * 0.2, z: c.z });
  stoveLog = { tick: now(), fed };
  return { ok: true, fed };
}

// ------------------------------------------------------------------------------- Brighter Lamp: the beam at night
const beam = { on: false, a: 0, steps: 0, len: 0 };
system.runInterval(() => {
  beam.on = false;
  const lv = bLevel("lh_lamp");
  if (!lv || !hasBuilding("lighthouse") || !built() || !isNight()) return;
  const c = point(...SPOT.lamp);
  if (!playersNear(c, LAMP.see).length) return;
  beam.on = true;
  beam.a = (beam.a + LAMP.turn[lv - 1]) % 360;
  beam.len = LAMP.beam[lv - 1];
  beam.steps++;
  const rad = (beam.a * Math.PI) / 180;
  const dx = Math.cos(rad),
    dz = Math.sin(rad);
  const dim = OW();
  for (let d = LAMP.start; d <= beam.len; d += LAMP.gap) particle(dim, LAMP.particle, { x: c.x + dx * d, y: c.y - d * LAMP.dip, z: c.z + dz * d });
}, LAMP.every);

// ------------------------------------------------------------------------------- Telescope
/** The sea just past the dock's end. */
const seaPoint = () => point(SPOT.look[0] + 0.5, SPOT.look[1] + 0.5, SPOT.look[2] + 0.5);
const swimmerById = Object.fromEntries(SWIMMERS.map((s) => [s.id, s]));
/** What the telescope sees: {ctx, biting: [[key, %]], rare: %, seen: {key: n}} */
export function telescopeReport() {
  const dim = OW();
  const ctx = contextAt(dim, seaPoint(), undefined);
  ctx.luck += placeLuck(ctx);
  const counts = {};
  let n = 0;
  for (let i = 0; i < TELE.rolls; i++) {
    const row = rollCatch("rod", ctx);
    if (!row) continue;
    counts[row.key] = (counts[row.key] ?? 0) + 1;
    n++;
  }
  const biting = Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, TELE.show)
    .map(([k, c]) => [k, Math.round((1000 * c) / n) / 10]);
  const rare = n ? Math.round((1000 * Object.entries(counts).reduce((s, [k, c]) => s + (BY_KEY[k].rarity >= 3 ? c : 0), 0)) / n) / 10 : 0;
  const seen = {};
  try {
    for (const e of dim.getEntities({ families: ["ocean_swimmer"], location: point(...SPOT.lamp), maxDistance: TELE.see })) {
      const sw = swimmerById[e.typeId];
      if (sw) seen[sw.key] = (seen[sw.key] ?? 0) + 1;
    }
  } catch {}
  return { ctx: { depth: ctx.depth, deep: ctx.deep, warm: ctx.warm, cold: ctx.cold, night: ctx.night, luck: ctx.luck }, biting, rare, seen };
}

const nameOf = (row) => `${RARITY[row.rarity].colour}${row.name}§r`;
/** The super-rare creatures and where each one lives (a Secret one nobody here has caught stays "???"). */
export function rareGuide(player, ctx) {
  const mine = player ? me(player).kinds ?? {} : {};
  const anyone = new Set(Object.keys(knownKinds())); // (every kind anyone at the shack has caught or sold)
  return CATCHES.filter((r) => r.rarity >= 6)
    .sort((a, b) => a.rarity - b.rarity)
    .map((r) => {
      const hidden = r.rarity === 8 && !anyone.has(r.key);
      const how = r.how.filter((h) => h !== "harpoon").map((h) => HOW_WORDS[h]).join(" or ");
      const spots = r.where.filter((w) => w !== "sea" || r.where.length === 1);
      const where = spots.length ? spots.map((w) => WHERE_WORDS[w]).join(", ") : "anywhere";
      const away = (r.where.includes("warm") && !ctx.warm) || (r.where.includes("cold") && !ctx.cold);
      const tier = `${RARITY[r.rarity].colour}${RARITY[r.rarity].name}§r`;
      return { key: r.key, text: `${tier} ${hidden ? "§5???§r" : nameOf(r)}: ${how} - ${where}${away ? " §7(not your sea: go and find one!)§r" : ""}${mine[r.key] ? " §a- caught!§r" : ""}`, away, hidden };
    });
}

async function telescopeMenu(player) {
  const rep = telescopeReport();
  const c = rep.ctx;
  const sea = `${c.warm ? "a warm sea" : c.cold ? "a cold sea" : "the sea"}, ${c.depth >= 32 ? "very deep" : `${c.depth} blocks deep`}${c.night ? ", at night" : ""}`;
  const seen = Object.entries(rep.seen)
    .sort((a, b) => b[1] - a[1])
    .map(([k, n]) => `${n > 1 ? `${n} x ` : "a "}${nameOf(BY_KEY[k])}`);
  const lines = [
    `§lBy the end of the dock§r: ${sea}.`,
    "",
    "§lWhat bites on a rod right now:§r",
    ...rep.biting.map(([k, pct]) => `  ${nameOf(BY_KEY[k])} §7${pct}%§r`),
    `  Rare or better: §9${rep.rare}%§r of catches`,
    "",
    "§lSwimming near the Lighthouse:§r",
    seen.length ? `  ${seen.join(", ")}` : "  §7nothing to see right now - try the Fog Horn!§r",
  ];
  const form = new ActionFormData().title("Telescope").body(lines.join("\n"));
  form.button("Where the super-rare ones live", "textures/items/spyglass");
  form.button("Close");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection !== 0) return;
  const guide = rareGuide(player, c);
  const f2 = new ActionFormData()
    .title("Super-rare creatures")
    .body(["Each one lives in one special place. Go there, and be patient!", "", ...guide.map((g) => g.text)].join("\n"));
  f2.button("Back");
  f2.button("Close");
  const r2 = await showForm(player, f2);
  if (r2 && !r2.canceled && r2.selection === 0) return telescopeMenu(player);
}

// ------------------------------------------------------------------------------- Fog Horn
let lastHorn = -1e9;
let hornLog = null;
/** Does a sea creature live in this sea? (dive_gen lives: "sea", "warm", "cold", "deep", "night" joined by +) */
const livesHere = (sw, ctx) => ctx.sea && sw.lives.split("+").every((w) => w === "sea" || !!ctx[w]);
/** Blow the horn: a shoal of creatures that live here swims up past the dock's end. -> what came */
export function blowHorn(player) {
  if (!bLevel("lh_horn") || !hasBuilding("lighthouse") || !built()) return { ok: false, why: "not bought" };
  const wait = Math.ceil((lastHorn + HORN.every * 20 - now()) / 20);
  if (wait > 0) {
    if (player) tell(player, `§bFog Horn§r: the horn needs ${wait} more seconds to get its breath back.`);
    return { ok: false, why: "wait", wait };
  }
  const dim = OW();
  const site = shackSite();
  lastHorn = now();
  const hornAt = middle(SPOT.horn);
  sound(dim, "raid.horn", hornAt, { volume: 6, pitch: 1.1 });
  const ctx = contextAt(dim, seaPoint(), undefined);
  const fits = SWIMMERS.filter((sw) => !sw.crawler && sw.rarity <= HORN.top && livesHere(sw, ctx));
  const common = fits.filter((sw) => sw.rarity <= 2);
  const main = pickWeighted((common.length ? common : fits).map((sw) => [sw, RARITY[sw.rarity].weight]));
  if (!main) {
    if (player) tell(player, "§bFog Horn§r: BWAAAMP! ...but nothing lives in this water.");
    return (hornLog = { ok: false, why: "nothing lives here" });
  }
  const [x0, x1, z0, z1, y] = SPOT.shoal;
  const mid = point((x0 + x1 + 1) / 2, y, (z0 + z1 + 1) / 2);
  let near = 0;
  try {
    near = dim.getEntities({ families: ["ocean_swimmer"], location: mid, maxDistance: 24 }).length;
  } catch {}
  const kinds = [];
  for (let i = randInt(HORN.main[0], HORN.main[1]); i > 0; i--) kinds.push(main);
  // the others: rarer ones turn up much more often than on a rod (square root of the rarity weights)
  for (let i = randInt(HORN.extra[0], HORN.extra[1]); i > 0; i--) kinds.push(pickWeighted(fits.map((sw) => [sw, Math.sqrt(RARITY[sw.rarity].weight)])));
  kinds.splice(Math.max(0, HORN.most - near));
  const ids = [];
  const came = {};
  for (const sw of kinds) {
    for (let tries = 0; tries < 12; tries++) {
      const lx = randInt(x0, x1),
        lz = randInt(z0, z1);
      const b = blockAt(dim, at(site, lx, y, lz));
      if (!b || !(isWater(b) || b.isWaterlogged)) continue;
      try {
        const e = dim.spawnEntity(sw.id, point(lx + 0.5, y + 0.2, lz + 0.5));
        e.setDynamicProperty("ocean:shoal", now());
        ids.push(e.id);
        came[sw.key] = (came[sw.key] ?? 0) + 1;
      } catch {}
      break;
    }
  }
  const words = Object.entries(came).map(([k, n]) => `${n > 1 ? `${n} x ` : "a "}${nameOf(BY_KEY[k])}`);
  for (const p of playersNear(hornAt, 64)) {
    actionBar(p, "§b§lBWAAAMP!§r §fA shoal is coming to the end of the dock!");
    if (words.length) tell(p, `§bFog Horn§r: BWAAAMP! Here they come, by the end of the dock: ${words.join(", ")}.`);
  }
  if (!words.length && player) tell(player, "§bFog Horn§r: BWAAAMP! ...the sea by the dock is full already. Try again later!");
  hornLog = { ok: ids.length > 0, main: main.key, came, ids, near };
  return hornLog;
}

// ------------------------------------------------------------------------------- the restaurant's upgrades
const lv = (key, list) => list[Math.min(bLevel(key), list.length - 1)];
let iceLog = null;
function iceCream(g, why, mob) {
  if (!bLevel("rs_icecream") || (why !== "happy" && why !== "fine") || !g?.pay) return;
  const pay = Math.max(ICE.least, Math.round(g.pay.total * ICE.share));
  addMoney(pay);
  const ice = D().ice;
  ice.n++;
  ice.earned += pay;
  store();
  iceLog = { no: g.no, pay, why };
  try {
    if (mob) {
      mob.nameTag = `§d${pick(ICE.says)}`;
      sound(mob.dimension, "random.pop", mob.location, { pitch: 1.4 });
      particle(mob.dimension, "minecraft:heart_particle", { x: mob.location.x, y: mob.location.y + 1.8, z: mob.location.z });
    }
  } catch {}
  const c = mob?.location ?? middle(SPOT.cart);
  for (const p of playersNear(c, 32)) actionBar(p, `§d+${pay} Sand Dollars§r: an ice cream for the way home!`);
}
setRestaurantExtras({
  seats: () => (hasBuilding("restaurant") ? TABLES.seats.slice(0, bLevel("rs_tables")).flat() : []),
  more: () => lv("rs_tables", TABLES.more),
  every: () => lv("rs_tables", TABLES.every),
  patience: () => (bLevel("rs_music") ? MUSIC.patience : 1),
  leaving: iceCream,
});

// the Music Corner: a tune while the restaurant is open and somebody is near
const music = { playing: false, notes: 0, i: 0 };
system.runInterval(() => {
  music.playing = false;
  if (!bLevel("rs_music") || !hasBuilding("restaurant") || !built() || !isOpen()) return;
  const c = middle(SPOT.jukebox);
  if (!playersNear(c, MUSIC.near).length) return;
  music.playing = true;
  const n = MUSIC.tune[music.i++ % MUSIC.tune.length];
  if (n === null) return;
  const dim = OW();
  sound(dim, MUSIC.sound, c, { pitch: 2 ** ((n - 12) / 12), volume: 0.7 });
  particle(dim, "minecraft:note_particle", { x: c.x, y: c.y + 1.4, z: c.z });
  music.notes++;
}, MUSIC.beat);

// ------------------------------------------------------------------------------- taps
world.beforeEvents.playerInteractWithBlock.subscribe(onTap("ocean:cosy_stove", (player, block) => tapStove(player, block)));
world.beforeEvents.playerInteractWithBlock.subscribe(onTap("ocean:telescope", (player) => telescopeMenu(player)));
world.beforeEvents.playerInteractWithBlock.subscribe(onTap("ocean:fog_horn", (player) => blowHorn(player)));
world.beforeEvents.playerInteractWithBlock.subscribe(
  onTap("ocean:ice_cream_cart", (player) => {
    const ice = D().ice;
    tell(player, `§dIce Cream Stand§r: customers who liked their meal buy an ice cream on the way out. Sold so far: ${ice.n} (${$(ice.earned)}).`);
  })
);

// ------------------------------------------------------------------------------- for tests and grown-ups
// /scriptevent ocean:debug buildings buy <key>        buy the next level with the shack's money
//                                     set <key> <n>     set a level (nothing is built: "mend" builds)
//                                     mend <building>   build a building's upgrades again (cabin, lighthouse, restaurant)
//                                     trophy <key> <cm> [who]   offer a catch to the Trophy Wall
//                                     horn [reset] | stove [reset] | telescope | rest [on|off] | sync
const trophyMobs = () => {
  try {
    return OW()
      .getEntities({ type: TROPHY_MOB })
      .map((e) => ({ tag: e.getDynamicProperty(TAG), kind: e.getProperty("ocean:kind"), at: [e.location.x, e.location.y, e.location.z].map((v) => Math.round(v * 100) / 100), yaw: Math.round(e.getRotation().y) }));
  } catch {
    return null;
  }
};
// (the dump is one console line for everything: only a little here; "buildings info" tells the rest)
addDebug("buildings", () => ({
  up: D().up,
  rest: D().rest.on ? 1 : 0,
  ice: D().ice.n,
  beam: beam.on ? 1 : 0,
  music: music.playing ? 1 : 0,
  trophies: Object.keys(D().trophies).length,
}));
const info = () => ({
  up: D().up,
  parts: allParts(),
  trophies: D().trophies,
  rest: D().rest,
  ice: { ...D().ice, last: iceLog },
  horn: { wait: Math.max(0, Math.ceil((lastHorn + HORN.every * 20 - now()) / 20)), last: hornLog && { ok: hornLog.ok, main: hornLog.main, came: hornLog.came, n: hornLog.ids?.length ?? 0 } },
  stove: { wait: Math.max(0, Math.ceil((lastStove + STOVE.every * 20 - now()) / 20)), last: stoveLog },
  beam: { ...beam },
  music: { playing: music.playing, notes: music.notes },
  tables: { seats: TABLES.seats.slice(0, bLevel("rs_tables")).flat().length, more: lv("rs_tables", TABLES.more), every: lv("rs_tables", TABLES.every) },
  mobs: trophyMobs(),
  trophyStats,
  lastTrophy,
  rebuilt,
});
addDebugCommand("buildings", (player, words) => {
  const [what, a, b, c] = words;
  if (what === "info") return reply(info());
  // list: what the Building Upgrades page shows (the buildings you have, each upgrade's level and its next price)
  if (what === "list") return reply(Object.keys(BUILDINGS).filter(hasBuilding).map((bd) => [bd, upsOf(bd).map((u) => [u.key, bLevel(u.key), u.prices.length, u.prices[bLevel(u.key)] ?? null])]));
  if (what === "buy") return reply(buyBuildingUpgrade(player, a));
  if (what === "set") {
    D().up[a] = Math.max(0, Number(b) || 0);
    store();
    return reply(D().up);
  }
  if (what === "mend") return reply(mend(a ?? "cabin"));
  if (what === "trophy") return reply(offerTrophy(BY_KEY[a], Number(b), c ?? player?.name ?? "Someone"));
  if (what === "sync") {
    syncTrophies();
    return reply({ signs: refreshSigns(), mobs: trophyMobs() });
  }
  if (what === "signs") {
    return reply(SLOTS.map((s) => {
      try {
        return blockAt(OW(), at(shackSite(), ...s.sign))?.getComponent("minecraft:sign")?.getText() ?? null;
      } catch {
        return null;
      }
    }));
  }
  if (what === "horn") {
    if (a === "reset") lastHorn = -1e9;
    return reply(a === "reset" ? true : blowHorn(player));
  }
  if (what === "stove") {
    if (a === "reset") lastStove = -1e9;
    return reply(a === "reset" ? true : tapStove(player));
  }
  if (what === "telescope") {
    const rep = telescopeReport();
    return reply({ ...rep, guide: rareGuide(player, rep.ctx).map((g) => ({ key: g.key, away: g.away, hidden: g.hidden })) });
  }
  if (what === "rest") {
    if (a === "on") Object.assign(D().rest, { on: true, seenDay: true });
    if (a === "off") Object.assign(D().rest, { on: false, seenDay: false });
    store();
    return reply({ ...D().rest, upstairs: player ? inUpstairs(player) : null, sleeping: player?.isSleeping ?? null });
  }
  if (what === "where") return reply(SPOT[a] && shackSite() ? at(shackSite(), ...SPOT[a]) : null);
  reply(null);
});
