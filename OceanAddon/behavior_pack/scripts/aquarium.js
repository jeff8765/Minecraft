// The Aquarium (a Shack Desk upgrade): put the fish and sea creatures you caught in its tanks, and visitors come to
// look. Grown-ups walk round and look into the tanks; kids look too, and climb the ladder and go down the slide.
// Visitors pay on their way out - more the more they like the aquarium.
//
//   Tank glass       tap it holding a catch: the creature goes in that tank (one at a time).
//                    tap it with anything else (not a block): what is in that tank; tap one to take it back out.
//   Aquarium Desk    how much visitors like it (one to five stars) and what would make it better; put creatures in,
//                    take them out, mend the aquarium.
//   A visitor        tap one: they tell you what they think.
//   Upgrades         (Aquarium Desk) Bigger Tanks (more room), Sea Decorations (more points), Gift Shop (visitors stop
//                    there on the way out and spend more), Big Signs (visitors come more often, more at once), and
//                    three new FLOORS: the Play Floor (upstairs), the Sky Gallery (on top; needs the Play Floor) and the
//                    Deep Sea Room (under the water, glass walls on the real sea). A stairwell with real stairs joins
//                    them (tools/ocean/aquarium_floors.py). Paid from the shack's Sand Dollars; the levels are saved
//                    with the aquarium (ocean:aquarium .up).
//
//   How much they like it ("points", then stars): every kind on show, every creature by its rarity (a second of the
//   same kind counts half), tanks with something in them, a slide that works, and every extra floor with something on
//   show. Only tanks that still have their water count, and only on floors that are bought. No creatures, no stars:
//   nobody comes.
//
//   The creatures you see in a tank are little mobs (ocean:tank_fish) wearing the same model as that creature in the
//   sea, shrunk to fit, swimming about by animation (aquarium_models.py). Each one carries "<tank>:<id>" (dynamic property ocean:aq); every second the
//   script makes the mobs in each tank match what the tank holds (saved: ocean:aquarium), so they come back after a
//   reload, go when a tank loses its water and come back when it is mended.
//   Visitors (ocean:visitor) are moved by the script along a path over the floor they are on (like the restaurant's
//   customers), and up and down the stairwell along the real stairs; they are not saved: after a reload new ones come.
//
//   For other scripts (the kids' rides): hasFloor, standY, addAquariumButton, addLike, addVisitorPlan, addVisitorStep,
//   visitorWalk, visitorLine, visitorPose, visitorSay, visitorNext, visitorMob, planPoint, planCell (see "hooks").
//
// Numbers and words: tools/ocean/aquarium_gen.py (-> aquarium_table.js). The building: shack.py AQUARIUM and
// aquarium_floors.py.
import { world, system, ItemStack, BlockTypes, BlockPermutation, BlockVolume } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { A, LIKE, STARS, HOLDS, SAYS, STAR_WORDS, HINTS, PLAN, FISH, POSES, KIDS, GROWN_UPS, VISITOR, TANK_FISH, DESK, UPGRADE } from "./aquarium_table.js";
import { AQ_UPGRADES, MORE_ROOM, DECOR_POINTS, GIFT, GIFT_STOP, SIGN, FLOOR_BONUS, STAIRS_SPEED, SEA_LOOK } from "./aquarium_table.js";
import { BY_ITEM, BY_KEY, RARITY } from "./catch_table.js";
import { named } from "./catch.js";
import { addMoney, spend, money, upgradeLevel, $ } from "./state.js";
import { shackSite, shackBounds, at, worldDir, buildParts, addPartsWanted } from "./shack.js";
import { findPath, standable, openDoorFor } from "./workers.js";
import { OW, tell, tellAll, actionBar, title, sound, ding, particle, rand, randInt, pick, blockAt, load, save, giveItem, takeItem, heldItem, turn } from "./util.js";
import { showForm, onTap, catchIcon } from "./ui.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

const KEY = "ocean:aquarium"; // saved: what each tank holds, the visitors and what they paid
const TAG = "ocean:aq"; // on a tank creature mob: "<tank>:<id>"
const TAG_V = "ocean:aqv"; // ...and which kind of tank creature it is (SHOW_VERSION)
const YAW = { south: 0, west: 90, north: 180, east: -90 };
const STEP = { "+x": [1, 0], "-x": [-1, 0], "+z": [0, 1], "-z": [0, -1] };
const now = () => system.currentTick;
const ALL_TANKS = PLAN.tanks; // every tank of every floor (each with .floor and .y, the height you stand at to look in)
const TANK = Object.fromEntries(ALL_TANKS.map((t) => [t.key, t]));
const FLOORS = PLAN.floors; // key -> {name, y}
const ORDER = PLAN.floor_order; // bottom to top
const ST = PLAN.stairs;
const VISIT = { ground: 0, floor2: 1, floor3: 2, basement: 3 }; // the order visitors see the floors in

let saved;
const D = () => {
  if (!saved) {
    saved = { tanks: {}, next: 1, visitors: 0, earned: 0, best: 0, up: {}, ...load(KEY, {}) };
    saved.up ??= {};
    for (const t of ALL_TANKS) saved.tanks[t.key] ??= [];
  }
  return saved;
};
const store = () => save(KEY, D());

const entityById = (id) => {
  try {
    const e = id ? world.getEntity(id) : undefined;
    return e?.isValid ? e : undefined;
  } catch {
    return undefined;
  }
};
const setProp = (e, name, value) => {
  try {
    e?.setProperty(name, value);
  } catch {}
};
const r2 = (v) => Math.round(v * 100) / 100;
export const starText = (n) => "§6" + "★".repeat(n) + "§8" + "★".repeat(5 - n) + "§r";
const fill = (text, name) => text.split("{name}").join(name).split("{tank}").join(name);

// ------------------------------------------------------------------------------- where things are
export const hasAquarium = () => upgradeLevel(UPGRADE) > 0 && !!shackSite()?.built;
/** A square of the plan, at standing height (y 1: the ground floor) unless given. */
const cell = (x, z, y = 1) => at(shackSite(), x, y, z);
const cellMid = (c) => ({ x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
/** A place in the plan given with fractions (the square (x, z) runs from x to x + 1) -> the same place in the world. */
function point(lx, ly, lz) {
  const site = shackSite();
  const [dx, dz] = turn(lx - 0.5, lz - 0.5, site.facing);
  return { x: site.x + 0.5 + dx, y: site.y + ly, z: site.z + 0.5 + dz };
}
/** A block in the world -> its square in the plan {x, y, z}. */
function toPlan(pos) {
  const site = shackSite();
  const [x, z] = turn(pos.x - site.x, pos.z - site.z, (4 - site.facing) & 3);
  return { x, y: pos.y - site.y, z };
}
const yawOf = (look) => YAW[worldDir(shackSite(), look)];
const yawTo = (dx, dz) => (Math.atan2(-dx, dz) * 180) / Math.PI;
const mid = () => point(PLAN.mid[0] + 0.5, 1, PLAN.mid[1] + 0.5);
const playersNear = (r) => {
  const m = mid();
  return world.getAllPlayers().filter((p) => p.dimension.id === "minecraft:overworld" && (p.location.x - m.x) ** 2 + (p.location.z - m.z) ** 2 <= r * r);
};

// ------------------------------------------------------------------------------- the floors
const AQ_UP = Object.fromEntries(AQ_UPGRADES.map((u) => [u.key, u]));
export const aqLevel = (key) => D().up[key] ?? 0;
/** Is this floor there ("ground" | "floor2" | "floor3" | "basement"): bought (its tanks count, visitors go there)? */
export function hasFloor(key) {
  if (!FLOORS[key] || !hasAquarium()) return false;
  if (key === "ground") return true;
  if (key === "floor3" && aqLevel("floor2") <= 0) return false;
  return aqLevel(key) > 0;
}
/** The plan y you stand at on a floor (ground 1, Play Floor 7, Sky Gallery 13, Deep Sea Room -5). */
export const standY = (key) => FLOORS[key]?.y;
const floorName = (key) => FLOORS[key]?.name ?? key;
const levelY = (key) => shackSite().y + FLOORS[key].y; // the world y you stand at on a floor
/** The tanks there are now (on the floors that are bought). */
const tanks = () => ALL_TANKS.filter((t) => hasFloor(t.floor));
const extraFloors = () => ORDER.filter((k) => k !== "ground" && hasFloor(k));

/** The parts the floors need (in the order they are built), from what is bought. */
function floorParts() {
  if (!hasAquarium()) return [];
  const f2 = aqLevel("floor2") > 0;
  const f3 = f2 && aqLevel("floor3") > 0;
  const b = aqLevel("basement") > 0;
  const out = [];
  if (f2 || b) out.push("aq_stairs_0");
  if (b) out.push("aq_stairs_down", "aq_basement");
  if (f2) out.push("aq_stairs_up1", "aq_floor2");
  if (f3) out.push("aq_stairs_up2", "aq_floor3");
  return out;
}

// ------------------------------------------------------------------------------- the tanks
/** The tank a block belongs to (its glass box, lid included), or undefined. */
function tankAt(pos) {
  if (!hasAquarium()) return undefined;
  const p = toPlan(pos);
  return tanks().find((t) => {
    const [x0, x1, z0, z1] = t.water;
    return p.y >= t.y && p.y <= t.y + 3 && p.x >= x0 - 1 && p.x <= x1 + 1 && p.z >= z0 - 1 && p.z <= z1 + 1;
  });
}
const holdsOf = (t) => D().tanks[t.key];
/** How many creatures a tank holds (more with Bigger Tanks). */
export const roomIn = (t) => HOLDS[t.key] + MORE_ROOM[t.key] * aqLevel("tanks");
/** The parts the aquarium's upgrades have built (they are built again when the aquarium is mended). */
const upParts = () => (hasAquarium() ? AQ_UPGRADES.filter((u) => u.part && aqLevel(u.key) > 0).map((u) => u.part) : []);
addPartsWanted(() => [...floorParts(), ...upParts()]);
const isFull = (t) => holdsOf(t).length >= roomIn(t);
const tankLabel = (t) => (t.floor === "ground" ? t.name : `${t.name} §8(${floorName(t.floor)})§r`);

const tankOk = {}; // tank key -> does it have its water? (from the last look; true until we know)
const WET = /^minecraft:(water|flowing_water|kelp|seagrass|tall_seagrass)$/; // (Sea Decorations: kelp, sea grass)
/** Does this tank still have its water? (undefined: not loaded, we can't tell) */
function lookAtTank(t) {
  const dim = OW();
  const [x0, x1, z0, z1] = t.water;
  let all = 0,
    wet = 0;
  for (let x = x0; x <= x1; x++) {
    for (let z = z0; z <= z1; z++) {
      for (let y = t.y; y <= t.y + 2; y++) {
        const b = blockAt(dim, cell(x, z, y));
        if (!b) return undefined;
        all++;
        if (WET.test(b.typeId)) wet++;
      }
    }
  }
  return wet >= all * A.WORKS;
}
const works = (t) => tankOk[t.key] !== false;

let slideOk = true;
/** Can kids use the slide? (the tower, the slide's blocks, room on top, the ladder, the mat to land on) */
function lookAtSlide() {
  const dim = OW();
  const S = PLAN.slide;
  const b = (p) => blockAt(dim, cell(p[0], p[2], p[1]));
  for (const p of [...S.solid, ...S.room, ...S.ladder]) if (!b(p)) return undefined;
  if (S.solid.some((p) => b(p).isAir || b(p).isLiquid)) return false;
  if (S.room.some((p) => !b(p).isAir)) return false;
  if (S.ladder.some((p) => !(b(p).isAir || b(p).typeId === "minecraft:ladder"))) return false;
  const land = cell(Math.floor(S.end[0] - 0.5), Math.floor(S.end[2]));
  return standable(dim, cell(S.foot[0], S.foot[1])) && standable(dim, cell(S.out[0], S.out[1])) && standable(dim, land);
}

// ---- the stairwell: the stairs from a storey up to the next are there while the floor they lead to is bought
const stairsOk = {}; // lower storey -> are its stairs up whole? (from the last look)
const sectionOk = (lower) => hasFloor(ST.leads_to[lower]) && stairsOk[lower] !== false;
function lookAtStairs() {
  const dim = OW();
  for (const [lower, to] of Object.entries(ST.leads_to)) {
    if (!hasFloor(to)) {
      delete stairsOk[lower];
      continue;
    }
    const F = FLOORS[lower].y - 1;
    const bs = ST.blocks.map(([x, dy, z]) => blockAt(dim, cell(x, z, F + dy)));
    if (bs.some((b) => !b)) continue; // (not loaded)
    stairsOk[lower] = bs.every((b) => b.typeId.endsWith("_stairs"));
  }
}
const stairsBroken = () => Object.entries(stairsOk).filter(([, ok]) => ok === false).map(([lower]) => ST.leads_to[lower]);

// ------------------------------------------------------------------------------- hooks (for other scripts)
const extraButtons = []; // {label: text or (player) => text, icon, open(player)}
const likes = []; // () => {points, lines?, hints?}
const planHooks = []; // (visitor) => [steps]
const CUSTOM = new Map(); // step kind -> go(visitor, step)
/** addAquariumButton({label, icon, open}) - one more button on the Aquarium Desk's front page (label: text, or a
 * function of the player). */
export const addAquariumButton = (b) => extraButtons.push(b);
/** addLike(fn) - fn() -> {points, lines?, hints?}: added into the score (only while something is on show). */
export const addLike = (fn) => likes.push(fn);
/** addVisitorPlan(fn) - fn(visitor) -> extra steps [{k: kind, ...}] put into a new visitor's plan after their first tank
 * (a step with last: true goes at the very end instead: after the Gift Shop, just before they go home). */
export const addVisitorPlan = (fn) => planHooks.push(fn);
/** addVisitorStep(kind, go) - go(visitor, step) starts a custom step. While it runs the visitor's state is "custom" and
 * v.until is the tick by which it must be over (30 s on, unless go changes it): the every-second check leaves the
 * visitor alone until then, and sends them on (visitorNext) if it overruns. A step ends with visitorNext(v). */
export const addVisitorStep = (kind, go) => CUSTOM.set(kind, go);

// ------------------------------------------------------------------------------- how much visitors like it
/** {points, stars, kinds, creatures, filled, tanks, slide, onShow, floors, next, hints, lines} */
export function score() {
  const d = D();
  const live = tanks();
  let pts = 0,
    filled = 0,
    creatures = 0,
    best = 0;
  const kinds = new Map();
  const list = [];
  const shown = new Set(); // floors with something on show
  for (const t of live) {
    const held = d.tanks[t.key];
    list.push({ key: t.key, name: t.name, floor: t.floor, n: held.length, holds: roomIn(t), works: works(t) });
    if (!works(t)) continue;
    if (held.length) {
      filled++;
      shown.add(t.floor);
    }
    for (const rec of held) {
      const row = BY_KEY[rec.k];
      if (!row) continue;
      const seen = kinds.get(rec.k) ?? 0;
      pts += LIKE.RARITY[row.rarity] * (seen ? LIKE.SAME : 1);
      kinds.set(rec.k, seen + 1);
      creatures++;
      best = Math.max(best, row.rarity);
    }
  }
  const onShow = [...shown].filter((k) => k !== "ground").length; // extra floors with something on show
  const lines = [];
  const more = [];
  if (creatures) {
    pts += kinds.size * LIKE.KIND + filled * LIKE.TANK + (filled === live.length ? LIKE.ALL_TANKS : 0);
    if (slideOk) pts += LIKE.SLIDE;
    if (aqLevel("decor") > 0) pts += DECOR_POINTS;
    pts += onShow * FLOOR_BONUS.points;
    for (const fn of likes) {
      try {
        const r = fn() ?? {};
        pts += Number(r.points) || 0;
        lines.push(...(r.lines ?? []));
        more.push(...(r.hints ?? []));
      } catch (e) {
        console.warn(`[ocean] aquarium like: ${e}`);
      }
    }
  }
  pts = Math.round(pts * 10) / 10;
  const stars = creatures ? STARS.filter((s) => pts >= s).length : 0;
  // what would make it better
  const hints = [];
  const total = live.reduce((n, t) => n + roomIn(t), 0);
  if (!live.some((t) => d.tanks[t.key].length)) hints.push(HINTS.start);
  for (const t of list) if (!t.works) hints.push(fill(HINTS.dry, t.name));
  for (const f of stairsBroken()) hints.push(fill(HINTS.stairs, floorName(f)));
  for (const t of list) if (t.works && !t.n && creatures && t.floor === "ground") hints.push(fill(HINTS.empty, t.name));
  for (const f of extraFloors()) if (creatures && !shown.has(f)) hints.push(fill(HINTS.floor_empty, floorName(f)));
  if (!slideOk) hints.push(HINTS.slide);
  if (creatures && kinds.size < Math.min(creatures + 1, total)) hints.push(HINTS.kinds);
  if (creatures && best < 3) hints.push(HINTS.rare);
  else if (creatures && best < 5) hints.push(HINTS.legend);
  const unbuilt = AQ_UPGRADES.some((u) => u.floor && !aqLevel(u.key));
  if (list.every((t) => t.n >= t.holds)) hints.push(unbuilt ? HINTS.full_floors : HINTS.full);
  if (creatures && !aqLevel("decor") && stars >= 3) hints.push(HINTS.decor);
  if (creatures && stars >= 2 && !extraFloors().length) hints.push(HINTS.floors);
  hints.push(...more);
  if (!hints.length) hints.push(HINTS.top);
  const floors = Object.fromEntries(ORDER.filter(hasFloor).map((k) => [k, { name: floorName(k), onShow: shown.has(k) }]));
  return { points: pts, stars, kinds: kinds.size, creatures, filled, tanks: list, slide: slideOk, onShow, floors, next: STARS[stars] ?? null, hints, lines };
}
/** What one visitor pays now (a kid who went down the slide pays a bit more). */
export const payNow = (stars, slid) => (stars ? A.PAY[stars - 1] + (slid ? A.KID_TIP : 0) : 0);
/** What a visitor spends at the Gift Shop (0 without one). */
export const giftNow = () => (aqLevel("gift") > 0 ? GIFT[aqLevel("gift") - 1] : 0);
/** ...and pays more for the extra floors with something on show. */
const floorPay = (onShow) => FLOOR_BONUS.pay * onShow;
/** Visitors at once and seconds between them, for this many stars (more with the Big Signs and the floors). */
const mostNow = (stars, onShow = score().onShow) => A.MOST[stars - 1] + (aqLevel("sign") > 0 ? SIGN.more : 0) + FLOOR_BONUS.most * onShow;
const everyNow = (stars) => A.EVERY[stars - 1].map((s) => s * (aqLevel("sign") > 0 ? SIGN.faster : 1));

// ------------------------------------------------------------------------------- putting creatures in, taking them out
/** Put a catch from a player's bag in a tank. -> what happened: "in", "full", "dry", "none" */
export function putIn(player, t, row, fromBag = true) {
  if (!works(t)) {
    if (player) tell(player, `§bAquarium§r: the ${t.name} has no water! Mend it at the Aquarium Desk first.`);
    return "dry";
  }
  if (isFull(t)) {
    if (player) tell(player, `§bAquarium§r: the ${t.name} is full (${roomIn(t)}). Try another tank, or take one out first.`);
    return "full";
  }
  if (fromBag && !takeItem(player, row.item, 1)) return "none";
  const before = score().stars;
  const d = D();
  holdsOf(t).push({ k: row.key, id: d.next++ });
  store();
  const sc = score();
  system.run(syncShows);
  const c = point((t.water[0] + t.water[1] + 1) / 2, t.y + 1, (t.water[2] + t.water[3] + 1) / 2);
  sound(OW(), "bucket.empty_fish", c);
  particle(OW(), "minecraft:water_splash_particle_manual", c);
  if (player) {
    tell(player, `§bAquarium§r: in goes the ${named(row)}! §7(${t.name}: ${holdsOf(t).length}/${roomIn(t)})§r Visitors like it: ${starText(sc.stars)}`);
    if (sc.stars > before) {
      title(player, starText(sc.stars), `§aVisitors like your aquarium ${before ? "even more" : ""}!`, 50);
      ding(player, "random.levelup", 1.3);
    } else ding(player, "random.pop", 1.2);
  }
  return "in";
}

/** Take a creature out of a tank, back into a player's bag. -> the catch's key, or null */
export function takeOut(player, t, id) {
  const list = holdsOf(t);
  const i = list.findIndex((r) => r.id === id);
  if (i < 0) return null;
  const [rec] = list.splice(i, 1);
  store();
  system.run(syncShows);
  const row = BY_KEY[rec.k];
  if (player && row) {
    giveItem(player, new ItemStack(row.item, 1));
    tell(player, `§bAquarium§r: you take the ${named(row)} out of the ${t.name}. Visitors like it: ${starText(score().stars)}`);
    ding(player, "random.pop", 0.9);
  }
  return rec.k;
}

async function tankMenu(player, t) {
  const list = holdsOf(t);
  const form = new ActionFormData()
    .title(t.name)
    .body(`${list.length} of ${roomIn(t)} places taken.${works(t) ? "" : " §cIt has lost its water!§r"}\n\nTo put a creature in, hold it and tap the glass. Tap one below to take it back out.`);
  for (const rec of list) {
    const row = BY_KEY[rec.k];
    form.button(row ? `${named(row)}\n§8take it out` : rec.k, row ? catchIcon(row) : undefined);
  }
  form.button("Close");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined || r.selection >= list.length) return;
  takeOut(player, t, list[r.selection].id);
}

/** A tap on a tank's glass. -> "in" / "full" / "dry" / "menu" */
function tapTank(player, t) {
  const row = BY_ITEM[heldItem(player)?.typeId];
  if (row) return putIn(player, t, row);
  tankMenu(player, t);
  return "menu";
}

/** The catches a player carries: [[row, how many]], rarest first. */
function bagCatches(player) {
  const have = new Map();
  try {
    const bag = player.getComponent("minecraft:inventory").container;
    for (let i = 0; i < bag.size; i++) {
      const it = bag.getItem(i);
      const row = it && BY_ITEM[it.typeId];
      if (row) have.set(row, (have.get(row) ?? 0) + it.amount);
    }
  } catch {}
  return [...have.entries()].sort((a, b) => b[0].rarity - a[0].rarity || b[0].price - a[0].price);
}

async function putMenu(player) {
  const rows = bagCatches(player);
  if (!rows.length) return tell(player, "§bAquarium§r: you have nothing to put in. Go and catch something!");
  const form = new ActionFormData().title("Put a creature in").body("Which one?");
  for (const [row, n] of rows) form.button(`${named(row)} §8x${n}`, catchIcon(row));
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const row = rows[r.selection][0];
  const room = tanks().filter((t) => works(t) && !isFull(t));
  if (!room.length) return tell(player, "§bAquarium§r: every tank is full (or dry). Take one out first.");
  const f2 = new ActionFormData().title(`The ${row.name} goes in...`).body("Which tank?");
  for (const t of room) f2.button(`${tankLabel(t)}\n§8${holdsOf(t).length}/${roomIn(t)}`);
  const r2_ = await showForm(player, f2);
  if (!r2_ || r2_.canceled || r2_.selection === undefined) return;
  putIn(player, room[r2_.selection], row);
}

async function takeMenu(player) {
  const live = tanks();
  const form = new ActionFormData().title("Take a creature out").body("From which tank?");
  for (const t of live) form.button(`${tankLabel(t)}\n§8${holdsOf(t).length}/${roomIn(t)}`);
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined || !live[r.selection]) return;
  await tankMenu(player, live[r.selection]);
}

/** Build the aquarium again as it was (water, glass, slide, the floors and their stairs...). Its creatures stay.
 * (With the Play Floor, the ground floor's part that leaves its floor in place: aquarium_floors.py.) */
export function mend() {
  if (!hasAquarium()) return false;
  const ground = aqLevel("floor2") > 0 ? "aq_ground_mend" : "aquarium";
  return buildParts([ground, ...floorParts(), ...upParts()], () => {
    for (const t of ALL_TANKS) tankOk[t.key] = undefined;
    for (const k of Object.keys(stairsOk)) delete stairsOk[k];
    clearWindow();
    lookAround();
  });
}

/** The Deep Sea Room's long window must look out at water: natural ground in the strip outside it (a shallow sea)
 * becomes water. -> blocks changed, or -1 (not loaded / no Deep Sea Room) */
const GROUND = ["minecraft:sand", "minecraft:red_sand", "minecraft:gravel", "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:clay",
  "minecraft:mud", "minecraft:grass_block", "minecraft:stone", "minecraft:sandstone", "minecraft:andesite", "minecraft:diorite",
  "minecraft:granite", "minecraft:deepslate", "minecraft:tuff"];
function clearWindow() {
  if (!hasFloor("basement")) return -1;
  const [x0, x1, z0, z1, y0, y1] = PLAN.window_strip;
  const dim = OW();
  const a = cell(x0, z0, y0);
  const b = cell(x1, z1, y1);
  if (!blockAt(dim, a) || !blockAt(dim, b)) return -1;
  try {
    const n = dim.fillBlocks(new BlockVolume(a, b), BlockPermutation.resolve("minecraft:water"), { blockFilter: { includeTypes: GROUND } });
    return typeof n === "number" ? n : (n?.getCapacity?.() ?? 0);
  } catch (e) {
    console.warn(`[ocean] aquarium window: ${e}`);
    return -1;
  }
}

function deskText() {
  const sc = score();
  const d = D();
  const many = Object.keys(sc.floors).length > 1;
  const lines = [
    `§lVisitors like it: ${starText(sc.stars)}§r  §7${STAR_WORDS[sc.stars]}§r`,
    sc.next ? `§7${sc.points} points - ${sc.next} for the next star§r` : `§7${sc.points} points - the most stars there are!§r`,
    "",
  ];
  for (const f of ORDER.filter(hasFloor).sort((a, b) => VISIT[a] - VISIT[b])) {
    if (many) lines.push(`§b${floorName(f)}§r`);
    for (const t of sc.tanks.filter((q) => q.floor === f)) lines.push(`${many ? "  " : ""}${t.name}: ${t.n}/${t.holds}${t.works ? "" : " §c(no water!)§r"}`);
  }
  lines.push(
    `${sc.creatures} creatures, ${sc.kinds} different kinds.${sc.slide ? "" : " §cThe slide is broken.§r"}${stairsBroken().length ? " §cThe stairs are broken.§r" : ""}`,
    ...sc.lines,
    sc.stars
      ? `A visitor pays ${$(payNow(sc.stars, false) + floorPay(sc.onShow))} (a kid who goes down the slide: ${payNow(sc.stars, true) + floorPay(sc.onShow)}).${giftNow() ? ` At the Gift Shop: ${giftNow()} more.` : ""}`
      : "No stars yet: nobody comes.",
    `Visitors so far: ${d.visitors}, and they paid ${$(d.earned)}.`,
    "",
    "§eTo make it better:§r",
    ...sc.hints.slice(0, 3).map((h) => `- ${h}`)
  );
  return lines.join("\n");
}

/** Buy the next level of an aquarium upgrade with the shack's Sand Dollars. -> what to say (null = bought) */
export function buyAqUpgrade(player, key) {
  if (!hasAquarium()) return "Buy the Aquarium at the Shack Desk first.";
  const up = AQ_UP[key];
  if (!up) return "No such upgrade.";
  if (up.needs && aqLevel(up.needs) <= 0) return `§7The ${up.name} needs the ${AQ_UP[up.needs].name} first.`;
  const level = aqLevel(key);
  if (level >= up.prices.length) return `§7${up.name} is already as good as it gets!`;
  const price = up.prices[level];
  if (!spend(price)) return `§cNot enough Sand Dollars.§r ${up.name} costs ${$(price)}; the shack has ${$(money())}.`;
  const had = floorParts();
  D().up[key] = level + 1;
  if (key === "sign") D().signsMoved = 1; // (a new Big Signs goes up in the new place)
  store();
  const name = up.prices.length > 1 ? `${up.name} ${level + 1}` : up.name;
  let parts = up.part ? [up.part] : [];
  if (up.floor) {
    parts = floorParts().filter((p) => !had.includes(p));
    for (const t of ALL_TANKS) if (t.floor === up.floor) tankOk[t.key] = undefined;
  }
  if (parts.length) {
    buildParts(parts, () => {
      if (up.floor) {
        clearWindow();
        tellAll(`§bThe ${up.name} is ready!§r Go and see - and put some creatures in its tanks.`);
      }
      lookAround();
    });
  }
  if (player) {
    title(player, `§b${name}!`, up.floor ? "§fThe builders are building it now" : "§fAquarium upgrade bought", 50);
    ding(player, "random.levelup", 1.2);
  }
  tellAll(`§b${player?.name ?? "Someone"} bought §l${name}§r§b for the Aquarium!§r ${up.says[level]}${up.floor ? " §7(The builders are building it now.)§r" : ""}`);
  return null;
}

async function upgradesMenu(player) {
  const form = new ActionFormData().title("Aquarium Upgrades").body(`The shack has ${$(money())}.`);
  for (const up of AQ_UPGRADES) {
    const level = aqLevel(up.key);
    const max = level >= up.prices.length;
    const levels = up.prices.length > 1 ? ` (${level}/${up.prices.length})` : level ? " (bought)" : "";
    if (!max && up.needs && aqLevel(up.needs) <= 0) form.button(`§8${up.name}\n§8needs the ${AQ_UP[up.needs].name} first`, up.icon);
    else form.button(max ? `§2${up.name}${levels}\n§8all done!` : `${up.name}${levels}\n§8${up.prices[level]} Sand Dollars`, up.icon);
  }
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const up = AQ_UPGRADES[r.selection];
  if (!up) return openDesk(player);
  const level = aqLevel(up.key);
  if (level >= up.prices.length) {
    tell(player, `§7${up.name} is already as good as it gets!`);
    return upgradesMenu(player);
  }
  if (up.needs && aqLevel(up.needs) <= 0) {
    tell(player, `§7The ${up.name} needs the ${AQ_UP[up.needs].name} first: buy that, then come back!`);
    return upgradesMenu(player);
  }
  const ask = new MessageFormData()
    .title(up.name)
    .body(`${up.says[level]}\n\nPrice: ${$(up.prices[level])}\nThe shack has: ${$(money())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return upgradesMenu(player);
  const say = buyAqUpgrade(player, up.key);
  if (say) tell(player, say);
}

/** The buttons on the Aquarium Desk's front page: [{label, icon, run}]. */
function deskButtons(player) {
  const sc = score();
  const out = [
    { label: "Put a creature in", icon: "textures/ocean/items/clownfish", run: () => putMenu(player) },
    { label: "Take a creature out", icon: "textures/items/bucket_empty", run: () => takeMenu(player) },
    { label: "Aquarium Upgrades", icon: "textures/ui/icon_book_writable", run: () => upgradesMenu(player) },
  ];
  for (const b of extraButtons) {
    let label;
    try {
      label = typeof b.label === "function" ? b.label(player) : b.label;
    } catch {}
    if (label) out.push({ label, icon: b.icon, run: () => b.open(player) });
  }
  if (sc.tanks.some((t) => !t.works) || !sc.slide || stairsBroken().length) {
    out.push({
      label: "§cMend the aquarium§r\n§8puts back every block as it was built",
      icon: "textures/items/iron_pickaxe",
      run: () => {
        mend();
        tell(player, "§bAquarium Desk§r: the builders are mending the aquarium...");
      },
    });
  }
  return out;
}

export async function openDesk(player) {
  if (!hasAquarium()) return tell(player, "§bAquarium Desk§r: buy the §lAquarium§r at the Shack Desk first.");
  const form = new ActionFormData().title("Aquarium Desk").body(deskText());
  const buttons = deskButtons(player);
  for (const b of buttons) form.button(b.label, b.icon);
  form.button("Close");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  await buttons[r.selection]?.run();
}

// ------------------------------------------------------------------------------- the creatures you see in the tanks
function showProps(t, rec) {
  const f = FISH[rec.k];
  const [x0, x1, z0, z1] = t.water;
  const along = x1 - x0 >= z1 - z0; // the tank is long along the plan's x
  const long = along ? x1 - x0 + 1 : z1 - z0 + 1;
  const wide = along ? z1 - z0 + 1 : x1 - x0 + 1;
  return {
    kind: f.kind,
    style: f.style,
    size: f.size,
    span: Math.max(0, long / 2 - f.len / 2 - 0.1),
    deep: Math.max(0, wide / 2 - f.wide / 2 - 0.08),
    high: Math.max(0, 3 - 0.2 - f.tall),
    speed: f.speed * rand(0.85, 1.15),
    seed: rand(0, 60),
    along,
  };
}

const SHOW_VERSION = 2; // (2: the sea creatures' own models; mobs from before are made again)
function spawnShow(t, rec) {
  const [x0, x1, z0, z1] = t.water;
  const c = point((x0 + x1 + 1) / 2, t.y + 0.08, (z0 + z1 + 1) / 2);
  const props = showProps(t, rec);
  // the creature moves along the model's x: line that up with the tank's long side, and of the two ways that does,
  // take the one that faces the visitors (a crab or a jellyfish shows them its front)
  const axisX = ["east", "west"].includes(worldDir(shackSite(), props.along ? "+x" : "+z"));
  const s = t.spots[0];
  const sp = point(s[0] + 0.5, t.y, s[1] + 0.5);
  const want = yawTo(sp.x - c.x, sp.z - c.z);
  const base = axisX ? 0 : 90;
  const diff = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
  const yaw = diff(base, want) <= 90 ? base : base - 180;
  try {
    const e = OW().spawnEntity(TANK_FISH, c);
    e.setRotation({ x: 0, y: yaw });
    for (const k of ["kind", "style", "size", "span", "deep", "high", "speed", "seed"]) setProp(e, `ocean:${k}`, props[k]);
    e.setDynamicProperty(TAG, `${t.key}:${rec.id}`);
    e.setDynamicProperty(TAG_V, SHOW_VERSION);
    return e;
  } catch (err) {
    console.warn(`[ocean] aquarium creature: ${err}`);
    return undefined;
  }
}

let shows = { tick: 0, spawned: 0, removed: 0 };
/** Make the creature mobs in every tank match what the tank holds (none in a tank without water, or on a floor that
 * is not there). */
function syncShows() {
  if (!shackSite()?.built) return;
  const dim = OW();
  let all;
  try {
    all = dim.getEntities({ type: TANK_FISH });
  } catch {
    return;
  }
  const want = new Map();
  if (hasAquarium()) {
    for (const t of tanks()) {
      if (tankOk[t.key] === undefined) {
        // (not loaded, or not looked at yet: leave its creatures as they are)
        for (const e of all) if (String(e.getDynamicProperty(TAG) ?? "").startsWith(t.key + ":")) want.set(e.getDynamicProperty(TAG), null);
        continue;
      }
      if (!tankOk[t.key]) continue;
      for (const rec of holdsOf(t)) want.set(`${t.key}:${rec.id}`, { t, rec });
    }
  }
  const have = new Set();
  for (const e of all) {
    const tag = e.getDynamicProperty(TAG);
    if (!want.has(tag) || have.has(tag) || e.getDynamicProperty(TAG_V) !== SHOW_VERSION) {
      try {
        e.remove();
        shows.removed++;
      } catch {}
      continue;
    }
    have.add(tag);
  }
  for (const [tag, w] of want) {
    if (!w || have.has(tag)) continue;
    if (spawnShow(w.t, w.rec)) shows.spawned++;
  }
  shows.tick = now();
}

// ------------------------------------------------------------------------------- the sign over the door
let signSaid = "";
function showSign(stars) {
  const p = PLAN.sign;
  const b = blockAt(OW(), cell(p[0], p[2], p[1]));
  if (!b?.typeId.endsWith("wall_sign")) return;
  const text = `§1§lAquarium§r\n${starText(stars)}\n§7${STAR_WORDS[stars]}`;
  try {
    const s = b.getComponent("minecraft:sign");
    if (s.getText() !== text) s.setText(text);
    signSaid = text;
  } catch {}
}

/** Worlds that bought the Big Signs before the floors came had them where the stairwell stands now: take those away
 * (once) and put the signs up in their new place. */
let signsMovedNow = 0;
function moveOldSigns() {
  const d = D();
  if (d.signsMoved || aqLevel("sign") <= 0) return;
  const dim = OW();
  const olds = PLAN.sign_old.map((p) => blockAt(dim, cell(p[0], p[2], p[1])));
  if (olds.some((b) => !b)) return; // (not loaded)
  for (const b of olds) {
    if (!b.typeId.endsWith("wall_sign")) continue;
    try {
      b.setPermutation(BlockPermutation.resolve("minecraft:air"));
      signsMovedNow++;
    } catch {}
  }
  d.signsMoved = 1;
  store();
  buildParts(["aq_sign"]);
}

/** Look at the tanks, the slide and the stairs (when they are loaded), and put the stars on the sign. */
function lookAround() {
  if (!hasAquarium()) return;
  for (const t of tanks()) {
    const ok = lookAtTank(t);
    if (ok !== undefined) tankOk[t.key] = ok;
  }
  const s = lookAtSlide();
  if (s !== undefined) slideOk = s;
  lookAtStairs();
  moveOldSigns();
  showSign(score().stars);
}

// ------------------------------------------------------------------------------- visitors
const visitors = []; // {eid, no, kid, look, steps, i, state, walk, line, until, spot, floor, slid, paid, from}
let visitorNo = 0;
let nextVisitor = 0;
let emptySince = 0;
let wasNear = false;
let slideBusy = 0; // the visitor on the slide (their number), or 0

const mob = (v) => entityById(v.eid);
function setPose(v, pose) {
  setProp(mob(v), "ocean:pose", POSES[pose]);
  v.pose = pose;
}
function say(v, text) {
  try {
    const e = mob(v);
    if (e) e.nameTag = text;
  } catch {}
}
const cellOf = (e) => ({ x: Math.floor(e.location.x), y: Math.floor(e.location.y + 0.2), z: Math.floor(e.location.z) });
const spotKey = (floor, s) => `${floor}:${s[0]},${s[1]}`;

/** Where visitors come from and go back to: the land end of the bridge (or, if nobody can stand there, the deck). */
function arrival() {
  const site = shackSite();
  const dim = OW();
  const far = (site.bridge ?? 0) + 2;
  for (const [x, z] of [[0, -far], [1, -far], [-1, -far], [0, -far - 1], [0, -far + 1], [0, -1], [0, 1]]) {
    const c = at(site, x, 1, z);
    if (standable(dim, c)) return c;
  }
  return cell(PLAN.deck[0], PLAN.deck[1]);
}

/** Move a visitor in a straight line to a place in `secs` seconds (climbing, sliding, the stairs). */
function lineTo(v, to, secs, yaw, then) {
  const e = mob(v);
  if (!e) return;
  v.walk = null;
  v.line = { from: { ...e.location }, to, n: Math.max(1, Math.round(secs * 20)), t: 0, yaw, then };
}

/** Walk a visitor along a path of squares (from findPath), then(). */
function walkPath(v, path, then) {
  const e = mob(v);
  if (!e) return;
  const p = e.location;
  v.walk = { pts: path.slice(1).map(cellMid), i: 0, pos: { x: p.x, y: path[0].y, z: p.z }, y: path[0].y, then };
  v.line = null;
  setPose(v, "walk");
}

/** The storeys from one floor to another, both included, in the order you pass them. */
function storeysBetween(a, b) {
  const i = ORDER.indexOf(a);
  const j = ORDER.indexOf(b);
  const out = [];
  for (let k = i; ; k += Math.sign(j - i)) {
    out.push(ORDER[k]);
    if (k === j) break;
  }
  return out;
}

/** Up or down the stairs between two storeys next to each other (a line along the real stairs). */
function takeStairs(v, leg, then) {
  const F = FLOORS[leg.lower].y - 1;
  const pts = (leg.up ? ST.up : [...ST.up].reverse()).map(([x, dy, z]) => point(x, F + dy, z));
  setPose(v, "walk");
  if (Math.random() < 0.5) say(v, `§f${pick(leg.up ? SAYS.up : SAYS.down)}`);
  const step = (k) => {
    if (k >= pts.length) return then();
    const e = mob(v);
    if (!e) return;
    const a = e.location;
    const b = pts[k];
    const d = Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z);
    const yaw = Math.hypot(b.x - a.x, b.z - a.z) > 0.01 ? yawTo(b.x - a.x, b.z - a.z) : e.getRotation().y;
    lineTo(v, b, Math.max(0.05, d / STAIRS_SPEED), yaw, () => step(k + 1));
  };
  step(0);
}

/** Send a visitor to a square on any floor ({floor, x, z} in the plan, or {floor, cell} in the world): a path over
 * the floor they are on to the stairwell, the stairs, a path over the next floor... -> false if there is no way
 * (nothing is changed then). */
function routeTo(v, goal, then) {
  const e = mob(v);
  if (!e) return false;
  const to = goal.floor ?? "ground";
  if (!hasFloor(to)) return false;
  const dim = OW();
  let here = v.floor && hasFloor(v.floor) ? v.floor : "ground";
  let start = cellOf(e);
  if (Math.abs(e.location.y - levelY(here)) > 0.35) {
    // (stopped half way up the stairs, or somewhere odd: on the nearest floor's stairwell square)
    here = ORDER.filter(hasFloor).reduce((a, b) => (Math.abs(e.location.y - levelY(b)) < Math.abs(e.location.y - levelY(a)) ? b : a), "ground");
    if (Math.abs(e.location.y - levelY(here)) > 0.35) {
      start = cell(ST.down_at[0], ST.down_at[1], FLOORS[here].y);
      try {
        e.teleport(cellMid(start));
      } catch {}
    }
    v.floor = here;
  }
  const plan = planRoute(dim, here, { x: start.x, y: levelY(here), z: start.z }, goal);
  if (!plan.legs) return false;
  const legs = plan.legs;
  const run = (i) => {
    if (i >= legs.length) return then?.();
    const L = legs[i];
    if (L.walk) return walkPath(v, L.walk, () => run(i + 1));
    takeStairs(v, L, () => {
      v.floor = L.to;
      run(i + 1);
    });
  };
  v.walk = v.line = null;
  run(0);
  return true;
}
/** The way from a square on one floor to a square on any floor: {legs: [{walk: squares} | {lower, up, to}]}, or
 * {why: what is in the way} (for routeTo, and the debug command "route"). */
function planRoute(dim, here, start, goal) {
  const to = goal.floor ?? "ground";
  if (!hasFloor(to)) return { why: `no ${to}` };
  const target = goal.cell ? { ...goal.cell } : cell(goal.x, goal.z, FLOORS[to].y);
  const way = storeysBetween(here, to);
  const legs = [];
  let from = start;
  for (let k = 0; k < way.length; k++) {
    const key = way[k];
    const after = way[k + 1];
    let end = target;
    let leg;
    if (after) {
      const up = ORDER.indexOf(after) > ORDER.indexOf(key);
      leg = { lower: up ? key : after, up, to: after };
      if (!sectionOk(leg.lower)) return { why: `the stairs between ${key} and ${after} (ok: ${stairsOk[leg.lower]})` };
      const sq = up ? ST.up_at : ST.down_at;
      end = cell(sq[0], sq[1], FLOORS[key].y);
    }
    const walk = findPath(dim, from, end, levelY(key));
    if (!walk) return { why: `no path on ${key}`, from, end, level: levelY(key), fromOk: standable(dim, from), endOk: standable(dim, end) };
    legs.push({ walk });
    if (leg) {
      legs.push(leg);
      const sq = leg.up ? ST.down_at : ST.up_at; // (you come out on the other side of the stairwell)
      from = cell(sq[0], sq[1], FLOORS[after].y);
    }
  }
  return { legs };
}

/** Walk a visitor to a square on the ground floor (or the land). -> false if there is no way */
const walkTo = (v, to, then) => routeTo(v, { floor: "ground", cell: to }, then);

/** What the visitor thinks of what they see in a tank. */
function remark(v, t) {
  const rows = holdsOf(t).map((r) => BY_KEY[r.k]).filter(Boolean);
  if (!rows.length || !works(t)) return { text: `§7${pick(SAYS.empty)}`, wow: false };
  const best = rows.reduce((a, b) => (b.rarity > a.rarity ? b : a));
  const row = Math.random() < 0.6 ? best : pick(rows);
  const wow = row.rarity >= 4;
  return { text: "§f" + fill(pick(SAYS[wow ? "wow" : v.kid ? "kid" : "look"]), `${named(row)}§f`), wow, key: row.key };
}

/** A new visitor walks up (a kid or a grown-up, or whoever; `only`: just that floor's tanks; `hook`: for tests).
 * -> the visitor, or why not */
export function newVisitor(kind, only, hook = false) {
  if (!hasAquarium()) return "no aquarium";
  const sc = score();
  if (!sc.stars) return "nothing to see";
  const kid = kind === "kid" ? true : kind === "adult" ? false : Math.random() < A.KIDS;
  const dim = OW();
  const from = arrival();
  let e;
  try {
    e = dim.spawnEntity(VISITOR, cellMid(from));
  } catch (err) {
    return `can't spawn: ${err}`;
  }
  const v = { eid: e.id, no: ++visitorNo, kid, look: pick(kid ? KIDS : GROWN_UPS), i: -1, state: "coming", slid: 0, paid: null, from, seen: [], floor: "ground", hook, t0: now() };
  setProp(e, "ocean:look", v.look);
  // the plan: two or three tanks with something to see (one more for every extra floor with something on show),
  // floor by floor (the ground floor, up, then down to the Deep Sea Room - and out of its windows); kids: the slide
  // after the first one; then home
  const live = tanks().filter((t) => works(t) && holdsOf(t).length && (!only || t.floor === only));
  const n = Math.max(1, randInt(A.VIEWS[0], A.VIEWS[1]) + FLOOR_BONUS.views * sc.onShow);
  const chosen = live.sort(() => Math.random() - 0.5).slice(0, n).sort((a, b) => VISIT[a.floor] - VISIT[b.floor]);
  v.steps = chosen.map((t) => ({ k: "view", tank: t.key }));
  const deep = chosen.some((t) => t.floor === "basement");
  if (hasFloor("basement") && (deep || only === "basement" || (!only && Math.random() < SEA_LOOK))) v.steps.push({ k: "sea" });
  if (kid && slideOk) {
    const slides = Array.from({ length: randInt(A.SLIDES[0], A.SLIDES[1]) }, () => ({ k: "slide" }));
    v.steps.splice(Math.min(1, v.steps.length), 0, ...slides);
  }
  for (const fn of planHooks) {
    const was = v.steps.map((q) => ({ ...q })); // (a hook may change the plan in place: put it back if it throws)
    try {
      const extra = fn(v) ?? [];
      if (!Array.isArray(v.steps)) throw new Error("the plan is gone");
      if (Array.isArray(extra) && extra.length) v.steps.splice(Math.min(1, v.steps.length), 0, ...extra);
    } catch (err) {
      v.steps = was;
      warnOnce(`plan ${err}`, `[ocean] aquarium visitor plan: ${err}`);
    }
  }
  v.steps = v.steps.filter((q) => q && typeof q.k === "string" && (KNOWN.has(q.k) || CUSTOM.has(q.k)));
  const last = v.steps.filter((q) => q.last); // (steps a hook wants at the very end, after the Gift Shop: the café)
  v.steps = v.steps.filter((q) => !q.last);
  if (aqLevel("gift") > 0) v.steps.push({ k: "shop" });
  v.steps.push(...last, { k: "leave" });
  visitors.push(v);
  say(v, kid ? "§7Kid visitor" : "§7Visitor");
  const inside = cell(PLAN.inside[0], PLAN.inside[1]);
  if (!walkTo(v, inside, () => next(v))) {
    // no way in on foot (something is in the way): they are just there, at the door - or anywhere they can stand
    const there = [inside, ...TANKS_GROUND().flatMap((t) => t.spots.map((s) => cell(s[0], s[1])))].find((c) => standable(dim, c));
    if (!there) {
      removeVisitor(v);
      return "no room";
    }
    try {
      e.teleport(cellMid(there));
    } catch {}
    particle(dim, "minecraft:villager_happy", cellMid(there));
    next(v);
  }
  return v;
}
const TANKS_GROUND = () => ALL_TANKS.filter((t) => t.floor === "ground");

/** The visitor's next step. */
function next(v) {
  v.i++;
  v.walk = v.line = null;
  const step = v.steps[v.i];
  if (!step) return removeVisitor(v);
  const custom = CUSTOM.get(step.k);
  if (custom) {
    v.state = "custom";
    v.spot = null;
    v.until = now() + 30 * 20;
    v.latest = now() + CUSTOM_MOST * 20; // (however a step sets v.until, it is over by then)
    try {
      custom(v, step);
    } catch (err) {
      warnOnce(`step ${step.k} ${err}`, `[ocean] aquarium visitor step ${step.k}: ${err}`);
      if (v.steps[v.i] === step && visitors.includes(v)) next(v);
    }
    return;
  }
  if (step.k === "view") return goView(v, TANK[step.tank]);
  if (step.k === "sea") return goSea(v);
  if (step.k === "slide") return goSlide(v);
  if (step.k === "shop") return goShop(v);
  if (step.k === "leave") return leave(v);
  return next(v); // (a step nobody knows how to do: on to the next one)
}
const KNOWN = new Set(["view", "sea", "slide", "shop", "leave"]);
const CUSTOM_MOST = 180; // seconds: the longest any custom step may take
const warned = new Set();
/** Say what went wrong once (not every tick). */
function warnOnce(key, text) {
  if (warned.has(key)) return;
  warned.add(key);
  console.warn(text);
}
/** Something went wrong with a visitor: stop what they were doing and send them on (or away, if that goes wrong too). */
function unstick(v, err) {
  warnOnce(`visitor ${err}`, `[ocean] aquarium visitor: ${err}`);
  v.walk = v.line = null;
  try {
    if (visitors.includes(v)) next(v);
  } catch {
    removeVisitor(v);
  }
}

function goView(v, t) {
  const dim = OW();
  if (!t || !hasFloor(t.floor)) return next(v);
  const taken = new Set(visitors.filter((q) => q !== v && q.spot).map((q) => q.spot));
  const spots = t.spots.filter((s) => !taken.has(spotKey(t.floor, s))).sort(() => Math.random() - 0.5);
  for (const s of spots) {
    const c = cell(s[0], s[1], t.y);
    if (!standable(dim, c)) continue;
    v.spot = spotKey(t.floor, s);
    v.state = "going";
    if (routeTo(v, { floor: t.floor, x: s[0], z: s[1] }, () => look(v, t, s))) return;
    v.spot = null;
  }
  next(v); // no way to this tank: on to the next thing
}

function look(v, t, s) {
  const e = mob(v);
  try {
    e?.teleport(cellMid(cell(s[0], s[1], t.y)), { rotation: { x: 0, y: yawOf(s[2]) } });
  } catch {}
  const r = remark(v, t);
  v.state = "view";
  v.until = now() + Math.round(rand(A.VIEW[0], A.VIEW[1]) * 20);
  v.seen.push(t.key);
  setPose(v, Math.random() < (v.kid ? 0.7 : 0.3) || r.wow ? "point" : "look");
  say(v, r.text);
  if (e && r.wow) particle(e.dimension, "minecraft:villager_happy", { x: e.location.x, y: e.location.y + 2, z: e.location.z });
}

// ---- the Deep Sea Room's windows: look out at the real sea (and say so if something real swims past)
const VANILLA_SEA = { "minecraft:cod": "cod", "minecraft:salmon": "salmon", "minecraft:tropicalfish": "tropical_fish", "minecraft:pufferfish": "pufferfish" };
function seaRemark(w) {
  const [dx, dz] = STEP[w[2]];
  const out = point(w[0] + 0.5 + dx * 5, FLOORS.basement.y + 1, w[1] + 0.5 + dz * 5);
  try {
    for (const e of OW().getEntities({ location: out, maxDistance: 8 })) {
      const row = e.typeId.startsWith("ocean:") ? BY_KEY[e.typeId.slice(6)] : BY_KEY[VANILLA_SEA[e.typeId]];
      if (row) return { text: "§b" + fill(pick(SAYS.wild), `${named(row)}§b`), wild: true, key: row.key };
    }
  } catch {}
  return { text: `§b${pick(SAYS.sea)}`, wild: false };
}

function goSea(v) {
  if (!hasFloor("basement")) return next(v);
  const dim = OW();
  const taken = new Set(visitors.filter((q) => q !== v && q.spot).map((q) => q.spot));
  const wins = PLAN.sea_windows.filter((w) => !taken.has(spotKey("basement", w))).sort(() => Math.random() - 0.5);
  for (const w of wins) {
    if (!standable(dim, cell(w[0], w[1], FLOORS.basement.y))) continue;
    v.spot = spotKey("basement", w);
    v.state = "going";
    if (routeTo(v, { floor: "basement", x: w[0], z: w[1] }, () => lookOut(v, w))) return;
    v.spot = null;
  }
  next(v);
}

function lookOut(v, w) {
  const e = mob(v);
  try {
    e?.teleport(cellMid(cell(w[0], w[1], FLOORS.basement.y)), { rotation: { x: 0, y: yawOf(w[2]) } });
  } catch {}
  const r = seaRemark(w);
  v.state = "view";
  v.until = now() + Math.round(rand(A.VIEW[0], A.VIEW[1]) * 20);
  v.sea = (v.sea ?? 0) + 1;
  setPose(v, r.wild || Math.random() < 0.5 ? "point" : "look");
  say(v, r.text);
}

// ---- the slide: walk to the ladder, climb, step onto the tower, sit down, slide, land on the mat, cheer
function goSlide(v) {
  if (!slideOk) return next(v);
  if (slideBusy && slideBusy !== v.no && visitors.some((q) => q.no === slideBusy)) {
    // somebody else is on it: wait a moment (at most three times), then do something else
    v.waits = (v.waits ?? 0) + 1;
    if (v.waits > 3) return next(v);
    v.state = "queue";
    v.until = now() + 60;
    setPose(v, "stand");
    v.i--; // (try this step again)
    return;
  }
  const S = PLAN.slide;
  slideBusy = v.no;
  v.spot = null;
  v.state = "slide";
  if (!walkTo(v, cell(S.foot[0], S.foot[1]), () => climb(v))) {
    slideBusy = 0;
    next(v);
  }
}

function climb(v) {
  const S = PLAN.slide;
  const up = point(S.foot[0] + 0.5, S.up, S.foot[1] + 0.5);
  const face = yawOf("+z"); // (the ladder hangs on the tower's side toward the plan's -z: face +z to climb it)
  try {
    mob(v)?.teleport(point(S.foot[0] + 0.5, 1, S.foot[1] + 0.5), { rotation: { x: 0, y: face } });
  } catch {}
  setPose(v, "climb");
  say(v, `§f${pick(SAYS.climb)}`);
  lineTo(v, up, A.CLIMB, face, () => {
    setPose(v, "walk");
    const top = point(...S.top);
    lineTo(v, top, 0.3, face, () => {
      const down = yawOf("-x"); // (the slide goes down toward the plan's -x)
      lineTo(v, point(...S.start), 0.4, down, () => slide(v, down));
    });
  });
}

function slide(v, yaw) {
  const S = PLAN.slide;
  setPose(v, "slide");
  say(v, `§e${pick(SAYS.slide)}`);
  sound(OW(), "random.swim", mob(v)?.location ?? point(...S.start), { pitch: 1.6, volume: 0.5 });
  lineTo(v, point(...S.bend), A.SLIDE * 0.75, yaw, () => {
    lineTo(v, point(...S.end), A.SLIDE * 0.25, yaw, () => {
      lineTo(v, point(...S.land), 0.2, yaw, () => {
        const e = mob(v);
        v.slid++;
        v.state = "land";
        v.until = now() + Math.round(A.LAND * 20);
        setPose(v, "happy");
        say(v, `§a${pick(SAYS.land)}`);
        if (e) {
          particle(e.dimension, "minecraft:heart_particle", { x: e.location.x, y: e.location.y + 1.4, z: e.location.z });
          sound(e.dimension, "random.pop", e.location, { pitch: 1.4 });
        }
      });
    });
  });
}

function getUp(v) {
  const S = PLAN.slide;
  slideBusy = 0;
  try {
    mob(v)?.teleport(cellMid(cell(S.out[0], S.out[1])));
  } catch {}
  v.floor = "ground";
  next(v);
}

// ---- the Gift Shop (an upgrade): walk to it, stand there a moment buying a toy, then home
function goShop(v) {
  const G = PLAN.gift;
  const dim = OW();
  const c = cell(G.stand[0], G.stand[1]);
  const shop = blockAt(dim, cell(G.block[0], G.block[2], G.block[1]));
  if (!giftNow() || !shop || shop.isAir || shop.isLiquid || !standable(dim, c)) return next(v);
  v.state = "going";
  v.spot = null;
  if (!walkTo(v, c, () => shopping(v))) next(v);
}

function shopping(v) {
  const G = PLAN.gift;
  const e = mob(v);
  try {
    e?.teleport(cellMid(cell(G.stand[0], G.stand[1])), { rotation: { x: 0, y: yawOf(G.stand[2]) } });
  } catch {}
  // a toy of the best creature they saw (or of anything on show)
  const rows = v.seen.flatMap((k) => holdsOf(TANK[k]).map((r) => BY_KEY[r.k])).filter(Boolean);
  const all = tanks().flatMap((t) => holdsOf(t).map((r) => BY_KEY[r.k])).filter(Boolean);
  const list = rows.length ? rows : all;
  const row = list.length ? list.reduce((a, b) => (b.rarity > a.rarity ? b : a)) : null;
  v.shopped = true;
  v.state = "shop";
  v.until = now() + Math.round(GIFT_STOP * 20);
  setPose(v, v.kid ? "happy" : "point");
  say(v, `§e${fill(pick(SAYS.shop), row ? row.name : "fish")}`);
  if (e) {
    sound(e.dimension, "random.orb", e.location, { pitch: 1.5, volume: 0.6 });
    particle(e.dimension, "minecraft:villager_happy", { x: e.location.x, y: e.location.y + 2, z: e.location.z });
  }
}

// ---- going home (and paying on the way out)
function leave(v) {
  v.state = "leaving";
  v.spot = null;
  if (v.paid === null) {
    const sc = score();
    const gift = v.shopped && sc.stars ? giftNow() : 0;
    const floors = sc.stars ? floorPay(sc.onShow) : 0;
    const pay = payNow(sc.stars, v.slid > 0) + gift + floors;
    v.gift = gift;
    v.floorPay = floors;
    v.paid = pay;
    v.stars = sc.stars;
    if (pay > 0) {
      addMoney(pay);
      const d = D();
      d.visitors++;
      d.earned += pay;
      d.best = Math.max(d.best, pay);
      store();
      for (const p of playersNear(A.NEAR)) actionBar(p, `§a+${pay} Sand Dollars§r from a ${v.kid ? "kid" : "visitor"} at the Aquarium${gift ? ` (${gift} at the Gift Shop)` : ""} ${starText(sc.stars)}`);
    }
    say(v, `§a${pick(SAYS.bye[Math.max(1, sc.stars)])}\n${starText(sc.stars)}`);
    const e = mob(v);
    if (e && sc.stars >= 4) particle(e.dimension, "minecraft:heart_particle", { x: e.location.x, y: e.location.y + 2, z: e.location.z });
  }
  if (!walkTo(v, v.from, () => removeVisitor(v))) {
    const e = mob(v);
    if (e) particle(e.dimension, "minecraft:villager_happy", e.location);
    removeVisitor(v);
  }
}

function removeVisitor(v) {
  if (slideBusy === v.no) slideBusy = 0;
  try {
    mob(v)?.remove();
  } catch {}
  const i = visitors.indexOf(v);
  if (i >= 0) visitors.splice(i, 1);
}

/** A player taps a visitor: they say what they think. */
function talk(player, v) {
  const sc = score();
  const words = v.state === "leaving" ? pick(SAYS.bye[Math.max(1, sc.stars)]) : sc.hints[0];
  tell(player, `§b${v.kid ? "Kid" : "Visitor"}§r: "I'd give it ${starText(sc.stars)}§r! ${words}"`);
  return sc.stars;
}

// ---- hooks to move visitors (for other scripts' custom steps)
/** Can kids use the slide (its tower, its blocks, room on top, the ladder, the mat: from the last look)? */
export const slideWorks = () => slideOk;
/** Walk a visitor to a square on any floor ({floor, x, z}, plan), stairs and all. -> false if there is no way */
export const visitorWalk = (v, to, then) => routeTo(v, to, then);
/** Move a visitor in a straight line to a world point in `seconds`, facing `yaw`, then(). */
export const visitorLine = (v, worldPoint, seconds, yaw, then) => lineTo(v, worldPoint, seconds, yaw, then);
/** Pose a visitor: a name from aquarium_models.POSES ("stand", "walk", "look", "point", "climb", "slide", "happy"). */
export const visitorPose = (v, pose) => setPose(v, pose);
/** What a visitor says (over their head). */
export const visitorSay = (v, text) => say(v, text);
/** On to the visitor's next step (ends a custom step). */
export const visitorNext = (v) => next(v);
/** The visitor's mob (or undefined). */
export const visitorMob = (v) => mob(v);
/** A place in the plan with fractions -> the world (the square (x, z) runs from x to x + 1). */
export const planPoint = (lx, ly, lz) => point(lx, ly, lz);
/** A square of the plan (x, z, at height y; 1 = standing on the ground floor) -> the world block. */
export const planCell = (x, z, y) => cell(x, z, y);

// ---- every tick: walking, climbing, sliding
system.runInterval(() => {
  for (const v of [...visitors]) {
    try {
      moveVisitor(v);
    } catch (err) {
      unstick(v, err);
    }
  }
}, 1);
function moveVisitor(v) {
  {
    const e = v.walk || v.line ? mob(v) : undefined;
    if (!e) return;
    if (v.walk && !Array.isArray(v.walk.pts)) {
      v.walk = null;
      return;
    }
    if (v.line) {
      const L = v.line;
      L.t++;
      const u = Math.min(1, L.t / L.n);
      const p = { x: L.from.x + (L.to.x - L.from.x) * u, y: L.from.y + (L.to.y - L.from.y) * u, z: L.from.z + (L.to.z - L.from.z) * u };
      try {
        e.teleport(p, { rotation: { x: 0, y: L.yaw } });
      } catch {}
      if (L.t >= L.n) {
        v.line = null;
        try {
          L.then?.();
        } catch (err) {
          unstick(v, err);
        }
      }
      return;
    }
    const w = v.walk;
    let left = A.WALK / 20;
    let yaw;
    while (left > 0 && w.i < w.pts.length) {
      const t = w.pts[w.i];
      const dx = t.x - w.pos.x;
      const dz = t.z - w.pos.z;
      const d = Math.hypot(dx, dz);
      if (d > 0.001) yaw = yawTo(dx, dz);
      if (d <= left) {
        w.pos = { x: t.x, y: w.y, z: t.z };
        w.i++;
        left -= d;
      } else {
        w.pos = { x: w.pos.x + (dx / d) * left, y: w.y, z: w.pos.z + (dz / d) * left };
        left = 0;
      }
    }
    try {
      e.teleport(w.pos, yaw === undefined ? undefined : { rotation: { x: 0, y: yaw } });
      openDoorFor(e.dimension, w.pos);
    } catch {}
    if (w.i >= w.pts.length) {
      v.walk = null;
      try {
        w.then?.();
      } catch (err) {
        unstick(v, err);
      }
    }
  }
}

// ---- every second: the tanks, the sign, who comes, who has looked long enough
function checkVisitors() {
  if (!hasAquarium()) {
    for (const v of [...visitors]) removeVisitor(v);
    return;
  }
  const t = now();
  lookAround();
  const someone = playersNear(A.NEAR).length > 0;
  if (someone) {
    if (!wasNear) nextVisitor = Math.max(nextVisitor, t + A.FIRST * 20);
    emptySince = 0;
  } else if (visitors.length) {
    emptySince ||= t;
    if (t - emptySince >= A.AWAY * 20) for (const v of [...visitors]) removeVisitor(v);
  }
  wasNear = someone;
  for (const v of [...visitors]) {
    try {
      checkVisitor(v, t, someone);
    } catch (err) {
      unstick(v, err);
    }
  }
  spawnMore(t, someone);
}
function checkVisitor(v, t, someone) {
  {
    const e = mob(v);
    if (!e) {
      // (out of sight: gone for good after a while)
      v.lost = (v.lost ?? 0) + 1;
      if (v.lost > 20 && someone) removeVisitor(v);
      return;
    }
    v.lost = 0;
    if (v.state === "custom") {
      // (a custom step that went on too long, or lost its time: on to the next thing)
      const end = Number.isFinite(v.until) ? Math.min(v.until, v.latest ?? Infinity) : (v.latest ?? t);
      if (t >= end) {
        v.walk = v.line = null;
        next(v);
      }
      return;
    }
    if (v.walk || v.line) return;
    if ((v.state === "view" || v.state === "queue" || v.state === "shop") && t >= v.until) next(v);
    else if (v.state === "land" && t >= v.until) getUp(v);
    else if (v.state === "coming" || v.state === "going" || v.state === "slide") next(v); // (a walk that went nowhere)
    else if (v.state === "leaving") removeVisitor(v);
  }
}
function spawnMore(t, someone) {
  const sc = score();
  const here = visitors.filter((v) => v.state !== "leaving").length;
  if (someone && sc.stars && t >= nextVisitor && here < mostNow(sc.stars, sc.onShow)) {
    newVisitor();
    const [lo, hi] = everyNow(sc.stars);
    nextVisitor = t + Math.round(rand(lo, hi) * 20);
  }
}
system.runInterval(() => {
  try {
    checkVisitors();
  } catch (e) {
    console.warn(`[ocean] aquarium: ${e}`);
  }
}, 20);
system.runInterval(() => {
  try {
    if (hasAquarium() && playersNear(A.SHOW_NEAR).length) syncShows();
  } catch (e) {
    console.warn(`[ocean] aquarium creatures: ${e}`);
  }
}, 20);

// ---- visitors nobody knows about (after a reload, a crash) are taken away
function sweep() {
  let n = 0;
  try {
    const known = new Set(visitors.map((v) => v.eid));
    for (const e of OW().getEntities({ type: VISITOR })) {
      if (known.has(e.id)) continue;
      e.remove();
      n++;
    }
  } catch {}
  return n;
}
system.runInterval(sweep, 100);

// ------------------------------------------------------------------------------- taps
world.beforeEvents.playerInteractWithBlock.subscribe(onTap(DESK, (player) => openDesk(player)));

// a tank's glass: holding a catch puts it in; anything else that is not a block (an empty hand, a rod...) shows
// what is in that tank (holding a block, you can still build against the glass)
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (!ev.block.typeId.endsWith("glass")) return;
  const t = tankAt(ev.block.location);
  if (!t) return;
  const held = ev.itemStack?.typeId;
  if (held && !BY_ITEM[held] && BlockTypes.get(held)) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const player = ev.player;
  system.run(() => {
    try {
      if (player.isValid) tapTank(player, t);
    } catch (e) {
      console.warn(`[ocean] aquarium tank: ${e}`);
    }
  });
});

const tapped = new Map(); // player id -> tick (one tap, not one for every tick the button is held)
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target?.typeId !== VISITOR) return;
  ev.cancel = true;
  const { player, target } = ev;
  if (now() - (tapped.get(player.id) ?? -99) < 6) return;
  tapped.set(player.id, now());
  system.run(() => {
    const v = visitors.find((q) => q.eid === target.id);
    if (v && player.isValid) talk(player, v);
  });
});
world.afterEvents.dataDrivenEntityTrigger.subscribe(
  (ev) => {
    const e = ev.entity;
    if (e?.typeId !== VISITOR) return;
    const v = visitors.find((q) => q.eid === e.id);
    const player = e.dimension.getPlayers({ location: e.location, maxDistance: 8, closest: 1 })[0];
    if (!v || !player || now() - (tapped.get(player.id) ?? -99) < 6) return;
    tapped.set(player.id, now());
    system.run(() => talk(player, v));
  },
  { eventTypes: ["ocean:visitor_tapped"] }
);

// ------------------------------------------------------------------------------- for tests and grown-ups
//   /scriptevent ocean:aquarium visitor [kid|adult]   a visitor walks up now
//   /scriptevent ocean:aquarium mend                  build the aquarium again as it was (its creatures stay)
//   /scriptevent ocean:aquarium stars                 the points and stars, and what would make it better
addCommand("aquarium", (player, words) => {
  const say = (text) => (player ? tell(player, `§bAquarium§r: ${text}`) : console.warn(`[ocean] aquarium: ${text}`));
  if (!hasAquarium()) return say("buy the Aquarium at the Shack Desk first.");
  if (words[0] === "visitor") {
    const v = newVisitor(words[1]);
    return say(typeof v === "string" ? `no visitor: ${v}` : `a ${v.kid ? "kid" : "grown-up"} is on the way.`);
  }
  if (words[0] === "mend") return say(mend() ? "mending..." : "already busy.");
  const sc = score();
  say(`${starText(sc.stars)} (${sc.points} points; ${sc.next ? `${sc.next} for the next star` : "the most there are"}). ${sc.hints[0]}`);
});

addDebug("aquarium", () => {
  if (!shackSite()) return { has: false };
  const sc = score();
  const show = [];
  try {
    for (const e of OW().getEntities({ type: TANK_FISH })) {
      const p = {};
      for (const k of ["kind", "style", "size", "span", "deep", "high", "speed"]) p[k] = r2(e.getProperty(`ocean:${k}`) ?? -1);
      show.push({ tag: e.getDynamicProperty(TAG) ?? null, at: [e.location.x, e.location.y, e.location.z].map(r2), yaw: Math.round(e.getRotation().y), props: p });
    }
  } catch {}
  return {
    has: hasAquarium(),
    tanks: Object.fromEntries(ALL_TANKS.map((t) => [t.key, holdsOf(t).map((r) => r.k)])),
    tankOk: { ...tankOk },
    slideOk,
    slideBusy,
    stairsOk: { ...stairsOk },
    floors: Object.fromEntries(ORDER.map((k) => [k, hasFloor(k)])),
    score: sc,
    stats: { visitors: D().visitors, earned: D().earned, best: D().best },
    up: { ...D().up },
    room: Object.fromEntries(ALL_TANKS.map((t) => [t.key, roomIn(t)])),
    most: sc.stars ? mostNow(sc.stars, sc.onShow) : 0,
    every: sc.stars ? everyNow(sc.stars) : null,
    gift: giftNow(),
    sign: signSaid,
    signsMoved: { flag: D().signsMoved ?? 0, now: signsMovedNow },
    nextIn: nextVisitor - now(),
    tick: now(),
    shows: show,
    showLog: shows,
    visitors: visitors.map((v) => {
      const e = mob(v);
      return {
        no: v.no, kid: v.kid, look: v.look, state: v.state, step: v.steps[v.i]?.k ?? null, steps: v.steps.map((s) => s.tank ?? s.k),
        walking: !!v.walk, moving: !!v.line, slid: v.slid, paid: v.paid, seen: v.seen, spot: v.spot ?? null, floor: v.floor ?? null,
        sea: v.sea ?? 0, shopped: !!v.shopped, gift: v.gift ?? null, floorPay: v.floorPay ?? null,
        at: e ? [e.location.x, e.location.y, e.location.z].map(r2) : null,
        yaw: e ? Math.round(e.getRotation().y) : null,
        pose: e ? e.getProperty("ocean:pose") : null,
        tag: e?.nameTag ?? null,
      };
    }),
  };
});

/** World places of the aquarium's things (tests). */
function where() {
  const S = PLAN.slide;
  const blockOf = (x, y, z) => cell(x, z, y);
  return {
    desk: blockOf(...PLAN.desk),
    gift: { block: blockOf(...PLAN.gift.block), stand: cell(PLAN.gift.stand[0], PLAN.gift.stand[1]) },
    sign: blockOf(...PLAN.sign),
    inside: cell(PLAN.inside[0], PLAN.inside[1]),
    arrival: arrival(),
    mid: mid(),
    tanks: Object.fromEntries(
      ALL_TANKS.map((t) => {
        const s = t.spots[0];
        const step = STEP[s[2]];
        const [x0, x1, z0, z1] = t.water;
        const a = cell(x0, z0, t.y);
        const b = cell(x1, z1, t.y + 2);
        return [t.key, {
          floor: t.floor,
          glass: blockOf(s[0] + step[0], t.y + 1, s[1] + step[1]),
          spots: t.spots.map((q) => ({ ...cell(q[0], q[1], t.y), yaw: yawOf(q[2]) })),
          box: { x0: Math.min(a.x, b.x), x1: Math.max(a.x, b.x) + 1, y0: a.y, y1: b.y + 1, z0: Math.min(a.z, b.z), z1: Math.max(a.z, b.z) + 1 },
          water: cell(x0, z0, t.y + 1),
        }];
      })
    ),
    slide: { foot: cell(S.foot[0], S.foot[1]), top: point(...S.top), start: point(...S.start), end: point(...S.end), land: point(...S.land),
             out: cell(S.out[0], S.out[1]), solid: S.solid.map((p) => blockOf(...p)), ladder: S.ladder.map((p) => blockOf(...p)) },
    floors: Object.fromEntries(ORDER.map((k) => {
      const y = FLOORS[k].y;
      return [k, { y: levelY(k), door: cell(ST.door[0], ST.door[1], y), inside: cell(ST.inside[0], ST.inside[1], y),
                   upAt: cell(ST.up_at[0], ST.up_at[1], y), downAt: cell(ST.down_at[0], ST.down_at[1], y),
                   stairs: ST.blocks.map(([x, dy, z]) => cell(x, z, y - 1 + dy)) }];
    })),
    windows: PLAN.sea_windows.map((w) => ({ ...cell(w[0], w[1], FLOORS.basement.y), yaw: yawOf(w[2]),
                                            glass: cell(w[0] + STEP[w[2]][0], w[1] + STEP[w[2]][1], FLOORS.basement.y + 1) })),
    signs: { old: PLAN.sign_old.map((p) => blockOf(...p)), now: PLAN.sign_new.map((p) => blockOf(...p)) },
    strip: (() => {
      const [x0, x1, z0, z1, y0, y1] = PLAN.window_strip;
      const a = cell(x0, z0, y0);
      const b = cell(x1, z1, y1);
      return { x0: Math.min(a.x, b.x), x1: Math.max(a.x, b.x), y0: a.y, y1: b.y, z0: Math.min(a.z, b.z), z1: Math.max(a.z, b.z) };
    })(),
  };
}

// test hooks: a desk button, a like, a plan step and a custom step that walks a visitor up to the Play Floor and hops
let hooksOn = false;
const hookLog = [];
function testHooks() {
  if (hooksOn) return;
  hooksOn = true;
  addAquariumButton({ label: (p) => `Test Button for ${p?.name ?? "nobody"}`, icon: "textures/items/stick", open: (p) => hookLog.push(`button ${p?.name}`) });
  addLike(() => ({ points: 5, lines: ["A test like: 5 points"], hints: ["A test hint"] }));
  addVisitorPlan((v) => (v.hook === "hook" ? [{ k: "hoptest", x: -13, z: 21 }] : []));
  // a hook that breaks the plan and throws (the plan must be as it was), and a step that never ends and loses its time
  addVisitorPlan((v) => {
    if (v.hook !== "broken") return [];
    v.steps.length = 0;
    v.steps.push({ k: "nobody-knows-this" });
    throw new Error("a broken test hook");
  });
  addVisitorPlan((v) => (v.hook === "stuck" ? [{ k: "stucktest" }, { k: "nobody-knows-this" }] : []));
  addVisitorStep("stucktest", (v) => {
    hookLog.push(`stuck ${v.no}`);
    visitorSay(v, "§7(stuck)");
    v.until = undefined;
  });
  addVisitorStep("hoptest", (v, step) => {
    hookLog.push(`start ${v.no} ${hasFloor("floor2")} ${standY("floor2")}`);
    v.until = now() + 40 * 20;
    const ok = visitorWalk(v, { floor: "floor2", x: step.x, z: step.z }, () => {
      hookLog.push(`arrived ${r2(visitorMob(v)?.location.y ?? -999)}`);
      visitorSay(v, "§eHop hop!");
      visitorPose(v, "happy");
      const up = planPoint(step.x + 0.5, standY("floor2") + 1, step.z + 0.5);
      visitorLine(v, up, 0.5, 0, () => {
        hookLog.push(`hopped ${r2(visitorMob(v)?.location.y ?? -999)}`);
        visitorLine(v, planPoint(step.x + 0.5, standY("floor2"), step.z + 0.5), 0.3, 0, () => system.runTimeout(() => visitorNext(v), 20));
      });
    });
    if (!ok) {
      hookLog.push("no way");
      visitorNext(v);
    }
  });
}

addDebugCommand("aquarium", (player, words) => {
  const [what, a, b, c] = words;
  if (what === "set") {
    if (a in A) A[a] = b.includes(";") ? b.split(";").map((x) => x.split(",").map(Number)) : b.includes(",") ? b.split(",").map(Number) : Number(b);
    return reply(A);
  }
  if (!shackSite()) return reply(null);
  if (what === "score") return reply(score());
  if (what === "where") return reply(where());
  if (what === "look") {
    lookAround();
    return reply({ tankOk, slideOk, stairsOk });
  }
  if (what === "sync") {
    lookAround();
    syncShows();
    return reply(shows);
  }
  if (what === "visitor") {
    // visitor [kid|adult] [floor|-] [hook]: only that floor's tanks; "hook": the test hooks' step too
    const v = newVisitor(a, b && b !== "-" ? b : undefined, c ?? false);
    return reply(typeof v === "string" ? { ok: false, why: v } : { ok: true, no: v.no, kid: v.kid, steps: v.steps.map((s) => s.tank ?? s.k) });
  }
  if (what === "put") {
    // put <tank> <key>: a creature in, without taking it from anybody's bag
    const t = TANK[a];
    const row = BY_KEY[b];
    return reply(t && row && hasFloor(t.floor) ? putIn(undefined, t, row, false) : null);
  }
  if (what === "clear") {
    for (const t of ALL_TANKS) D().tanks[t.key] = [];
    store();
    syncShows();
    return reply(true);
  }
  if (what === "sweep") return reply(sweep());
  if (what === "buy") return reply(buyAqUpgrade(player, a)); // buy <key>: the next level, paid from the shack
  if (what === "uplevel") {
    // uplevel <key> <n>: set an upgrade's level (no money, nothing built)
    D().up[a] = Number(b) || 0;
    store();
    return reply({ ...D().up });
  }
  if (what === "unmove") {
    // unmove: as if the Big Signs had never been moved (an old world)
    D().signsMoved = 0;
    store();
    return reply(true);
  }
  if (what === "mend") return reply(mend());
  if (what === "window") return reply(clearWindow());
  if (what === "floors") return reply({ has: Object.fromEntries(ORDER.map((k) => [k, hasFloor(k)])), standY: Object.fromEntries(ORDER.map((k) => [k, standY(k)])), parts: floorParts() });
  if (what === "hooks") {
    testHooks();
    return reply({ on: hooksOn, log: hookLog });
  }
  if (what === "wait") {
    // wait <no> <seconds>: as if that visitor had been looking (or cheering, or waiting) that much longer
    const v = visitors.find((q) => q.no === Number(a));
    if (v && v.until) v.until -= Math.round(Number(b) * 20);
    return reply(!!v);
  }
  if (what === "route") {
    // route <floor> <x> <z>: the way from the square inside the aquarium's door to there (or what is in the way)
    const r = planRoute(OW(), "ground", cell(PLAN.inside[0], PLAN.inside[1]), { floor: a, x: Number(b), z: Number(c) });
    const bx = shackBounds();
    return reply(r.legs ? { ok: true, legs: r.legs.map((L) => (L.walk ? L.walk.length : `${L.lower}${L.up ? " up" : " down"}`)) } : { ok: false, ...r, box: bx });
  }
  if (what === "blocks") {
    // blocks x0,x1 y0,y1 z0,z1: the blocks there, by plan square ("x,y,z" -> short name)
    const [x0, x1] = a.split(",").map(Number);
    const [y0, y1] = b.split(",").map(Number);
    const [z0, z1] = c.split(",").map(Number);
    const out = {};
    for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) out[`${x},${y},${z}`] = (blockAt(OW(), cell(x, z, y))?.typeId ?? "?").replace("minecraft:", "");
    return reply(out);
  }
  if (what === "rush") {
    // rush <no>: as if that visitor's custom step had gone on as long as any may
    const v = visitors.find((q) => q.no === Number(a));
    if (v) v.latest = now();
    return reply(!!v);
  }
  if (what === "next") {
    nextVisitor = now() + Math.round(Number(a ?? 0) * 20);
    return reply(true);
  }
  if (!player) return reply(null);
  if (what === "tap") return reply(TANK[a] ? tapTank(player, TANK[a]) : null);
  if (what === "take") {
    // take <tank> <n>: the nth creature in that tank back into the player's bag
    const t = TANK[a];
    const rec = t && holdsOf(t)[Number(b) || 0];
    return reply(rec ? takeOut(player, t, rec.id) : null);
  }
  if (what === "talk") {
    const v = visitors.find((q) => q.no === Number(a)) ?? visitors[0];
    return reply(v ? talk(player, v) : null);
  }
  if (what === "desk") return reply(deskText());
  if (what === "buttons") return reply(deskButtons(player).map((q) => q.label));
  if (what === "press") {
    // press <label start>: run the desk's button whose label starts so (not the forms behind it)
    const q = deskButtons(player).find((x) => x.label.startsWith(words.slice(1).join(" ")));
    if (q) q.run();
    return reply(q ? q.label : null);
  }
  reply(null);
});
