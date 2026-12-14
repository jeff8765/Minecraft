// The Big Picnic: a large picnic out in the world, with villagers who never leave it.
//
// Three checked blankets, a picnic table with benches, a parasol, a basket and two lanterns. A few
// villagers SIT there (on a blanket, on the bench) and a child runs about between the blankets. They
// stay for ever: day and night, rain or shine. They munch away, and nothing can hurt them. Monsters
// that come close to a picnic vanish in a puff of smoke (so no creeper blows the blankets away).
//
// THE FOOD depends on the time of day: BREAKFAST in the morning, LUNCH around noon, DINNER from the
// afternoon on (the three tables in tools/ants/meals.py; the hours are in the M block of meals.js).
// Every plate shows the food it holds. When the meal changes, every plate is filled with the new meal.
//
// PINCHING: tap or bite a plate to take the food (it fills up again after a while). But a villager who
// is LOOKING YOUR WAY catches you: walking, it notices you from B.SEE blocks away; crouching, only from
// B.SNEAK_SEE blocks. So crouch and keep your distance, or come up behind their backs. Being caught
// never hurts: the villager tells you off and you get nothing for a moment. Food pinched from under
// their noses earns Prankster Points (scripts/pranks.js). At night the villagers doze and notice nothing.
//
// How a Big Picnic gets into the world: no world generation. The Overworld is cut into squares
// (SPOTS.cell blocks wide) and most squares have one spot, always the same for the same square. When a
// player first comes within B.BUILD_NEAR blocks of a spot, this file looks at the ground there and a
// few blocks round it (dry? fairly flat? no tree trunk in the way?) and lays the picnic out, block by
// block, from the plan in tools/ants/bigpicnic.py: the lawn is levelled a little and low branches are
// trimmed. So Big Picnics also turn up in land that was explored long ago.
// /scriptevent ants:bigpicnic here uses the same builder.
//
// How the villagers stay: each grown-up rides an invisible seat (ants:picnic_seat) that has no legs
// and no weight, so it sits exactly where the script puts it - a little sunk into the blanket, which
// makes the villager look seated. A villager that is not sitting (the child) is on a leash: when it
// strays more than B.LEASH blocks from the middle it is fetched back. The basket is the heart of the
// picnic: every few seconds it checks that everyone is still there and sitting.
//
// Saved in the world:   ants:bigpicnics (JSON: for every spot that was looked at, where the basket is - or why not),
//                       ants:bigpicnics_off (true = no new picnics by themselves).
// Saved on a villager:  ants:bp (JSON: { k: its basket "x,y,z", s: its seat (-1 = no seat), own: 1 = the picnic brought it }).
// Saved on a seat:      ants:bp (JSON: { k, s }).
// Saved on the player:  ants:bp_pinched, ants:bp_caught (how often; only used for first-time hints).
import { world, system, BlockPermutation, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { NAME, PLATE, BASKET, SEAT, MEAL_ORDER, SPOTS, CHECK, GUESTS, CHILDREN, CHILD_EVENT, PLAN } from "./bigpicnic_table.js";
import { tell, actionBar, sound, particle, effect, flatLook, isAnt } from "./util.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { M, mealNow, mealTable } from "./meals.js";
import { nestOf } from "./colony.js";
import { seesYou, earnPrankPoints } from "./pranks.js";

// ---- things you can tune ----------------------------------------------------------------
// (blocks and seconds)
export const B = {
  BUILD_NEAR: 48, // a Big Picnic is laid out when a player first comes this close to its spot...
  NOT_NEAR_NEST: 24, // ...but never this close to a player's own nest
  BUMPS: 0.35, // ...and only where at most this share of its lawn is a bump or a dip (those are levelled)...
  BIG_BUMPS: 0.1, // ...and at most this share is two blocks too high or too low
  SHIFT: 8, // a spot whose ground does not suit looks for better ground this many blocks to every side...
  SHIFT_RINGS: 3, // ...and this many times as far (3 = up to 24 blocks from the spot: 49 places in all)
  TRIES: 4, // places looked at each second while a player is near (looking at the ground takes a little time)
  SMELL: 48, // "You smell a picnic!" when you come this close to one
  SEE: 6, // a villager who is looking your way notices you from this far when you walk or stand...
  SNEAK_SEE: 2.5, // ...and from this far when you sneak (crouch)
  CALM: 3, // seconds after you were caught before a plate gives you anything
  TAKE_MIN: 1, // a full plate gives you at least this many...
  TAKE_MAX: 2, // ...and at most this many
  POINTS: 2, // Prankster Points for a plate pinched at a picnic that has villagers (0 = none)
  REFILL: 240, // seconds (about) until an empty plate has food again (a new meal fills every plate at once)
  LEASH: 6, // a picnic villager that is not sitting (the child) is fetched back when it strays this far from the middle
  SIT_DEEP: 0.6, // how far a sitting villager is sunk into its blanket or bench, so that it looks seated
  ADOPT: 12, // villagers this close to a new picnic are asked to sit down (the picnic brings its own for the seats left over)
  REPLACE: 300, // seconds before the picnic brings a new villager for one that has gone missing
  SAFE: 1, // 1 = nothing can hurt a picnic villager (0 = they can be hurt like any villager)
  NO_MONSTERS: 12, // a monster that comes this close to the middle of a picnic is gone in a puff of smoke (0 = monsters may come)
  MUNCH: 8, // seconds (about) between two bites you can hear at a picnic
  NAP_FROM: 13000, // the time of day the villagers doze off (0 = sunrise, 6000 = noon, 12000 = sunset, 18000 = midnight)...
  NAP_TO: 23000, // ...and wake up again (asleep they notice nothing, so the plates are all yours)
  SAY_RANGE: 12, // players this close hear what a villager says (a line in the chat)
};
// what a villager says when it catches you (one after the other)
const CAUGHT_LINES = ["Hey! That's our {meal}!", "Hands off the {meal}, little ant!", "I saw that! Shoo!", "No ants on the picnic blanket!"];
const CAUGHT_LINES_HUMAN = ["Hey! That's our {meal}!", "Get your own {meal}!", "I saw that!"];
// ground a Big Picnic may be laid out on (grass, a beach, snow; not bare rock)
const GROUND = new Set(
  ["grass_block", "dirt", "coarse_dirt", "podzol", "mycelium", "dirt_with_roots", "moss_block", "sand", "red_sand", "snow", "gravel", "clay", "mud"].map((n) => "minecraft:" + n),
);
// small plants that are mown where the picnic lies
const SOFT = /(short_grass|tall_grass|fern|flower|tulip|dandelion|poppy|orchid|allium|azure_bluet|daisy|lily_of_the_valley|lilac|peony|bush$|snow_layer|leaf_litter|pink_petals|sapling|mushroom$|dry_grass|^ants:.*_plant$)/;
// the branches of a tree may hang over a picnic (its trunk may not stand in it); low ones are trimmed
const LEAVES = /(leaves|vine)$/;
const TRIM = 4; // layers above the grass that are cleared of leaves
// ---------------------------------------------------------------------------------------

const [SX, SY, SZ] = PLAN.size;
const OVERWORLD = "minecraft:overworld";
const WHO = ["minecraft:villager_v2", "minecraft:villager"];
const RIDE_UP = 0; // how far above its seat the game puts a riding villager (measured: see tools/test_ant_bigpicnic.py)
const ZZZ = "§7Z z z";
const WHY = {
  water: "§eThere is water (or lava) in the way.§r Try a dry, flat spot.",
  blocked: "§eSomething is in the way: a tree, or something somebody built.§r Try an open spot.",
  bumpy: "§eThe ground is too bumpy here.§r Try a flatter spot.",
  unloaded: "§eThat part of the world is not ready yet.§r Try again in a moment.",
};

let enabled = true;
// (for the debug dump, so tests can see what a player was told, shown and given)
const lastSaid = new Map(); // player id -> the last chat line from this file
const lastBar = new Map(); // player id -> the last line above the hotbar
const lastTook = new Map(); // player id -> { item, n, points }
const lastCaught = new Map(); // player id -> { tick, line, by }
const buildLog = []; // what became of the spots: { key, did }
const stats = { munch: 0, lastMunch: null, fetched: 0, seated: 0, brought: 0, adopted: 0, shooed: 0 };

// ---- small helpers ----------------------------------------------------------------------
function say(player, text) {
  tell(player, text);
  lastSaid.set(player.id, text);
}
function bar(player, text) {
  actionBar(player, text);
  lastBar.set(player.id, text);
}
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined; // (that part of the world is not loaded right now)
  }
}
function setBlock(dim, p, perm) {
  try {
    dim.getBlock(p).setPermutation(perm);
    return true;
  } catch {
    return false;
  }
}
const keyOf = (p) => `${p.x},${p.y},${p.z}`;
function unKey(key) {
  const [x, y, z] = String(key).split(",").map(Number);
  return Number.isFinite(x) && Number.isFinite(y) && Number.isFinite(z) ? { x, y, z } : undefined;
}
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const mod = (n, m) => ((n % m) + m) % m;
const inHours = (t, from, to) => (from <= to ? t >= from && t < to : t >= from || t < to);
const between = (low, high) => low + Math.floor(Math.random() * (Math.max(low, high) - low + 1));
function give(player, typeId, amount) {
  const left = player.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(typeId, amount));
  if (left) player.dimension.spawnItem(left, player.location);
}
function guarded(player) {
  const mode = String(player.getGameMode()).toLowerCase();
  return mode !== "creative" && mode !== "spectator"; // (the villagers let builders be)
}
/** Are the picnic villagers dozing right now? */
const isNap = () => inHours(world.getTimeOfDay(), B.NAP_FROM, B.NAP_TO);
const isBaby = (e) => {
  try {
    return !!e.getComponent("minecraft:is_baby");
  } catch {
    return false;
  }
};
/** Every villager within `range` blocks of a place, each one once (asking for "minecraft:villager" also finds villager_v2). */
function villagersNear(dim, location, range) {
  const seen = new Map();
  for (const type of WHO) {
    try {
      for (const v of dim.getEntities({ type, location, maxDistance: range })) seen.set(v.id, v);
    } catch {}
  }
  return [...seen.values()];
}
/** What the script wrote on a villager or a seat: { k, s, own } or undefined. */
function markOf(entity) {
  try {
    const m = JSON.parse(entity.getDynamicProperty("ants:bp"));
    return typeof m?.k === "string" ? m : undefined;
  } catch {
    return undefined;
  }
}
const mark = (entity, m) => entity.setDynamicProperty("ants:bp", m ? JSON.stringify(m) : undefined);

const SIDES = ["straight ahead", "ahead on your right", "to your right", "behind you on your right", "behind you", "behind you on your left", "to your left", "ahead on your left"];
/** "23 blocks away, ahead on your right" */
function whereText(player, spot) {
  const to = { x: spot.x + 0.5 - player.location.x, z: spot.z + 0.5 - player.location.z };
  const look = flatLook(player);
  const a = Math.atan2(look.x * to.z - look.z * to.x, look.x * to.x + look.z * to.z); // 0 = straight ahead, positive = to your right
  const far = Math.round(Math.hypot(to.x, to.z));
  return far <= 8 ? "right here" : `${far} blocks away, ${SIDES[((Math.round(a / (Math.PI / 4)) % 8) + 8) % 8]}`;
}
/** 4000 -> "10 in the morning" (the time of day in words) */
function clockWords(t) {
  const h = Math.round(mod(t / 1000 + 6, 24)) % 24;
  if (h === 0) return "midnight";
  if (h === 12) return "noon";
  return h < 12 ? `${h} in the morning` : h < 18 ? `${h - 12} in the afternoon` : `${h - 12} in the evening`;
}
/** The meal after this one and when it starts: { meal, at } */
function nextMeal(meal) {
  if (meal === "breakfast") return { meal: "lunch", at: M.MORNING_TO };
  return meal === "lunch" ? { meal: "dinner", at: M.DINNER_FROM } : { meal: "breakfast", at: M.MORNING_FROM };
}

// ---- where things are in a picnic ---------------------------------------------------------
// A "site" is { x, y, z }: the corner of the picnic with the smallest x and z, and the level of the
// blankets (the first layer of air above the grass). A picnic is never turned: its back row is north.
const at = (site, [lx, ly, lz]) => ({ x: site.x + lx, y: site.y + ly, z: site.z + lz });
const siteOfBasket = (b) => ({ x: b.x - PLAN.basket[0], y: b.y - PLAN.basket[1], z: b.z - PLAN.basket[2] });
const basketOf = (site) => at(site, PLAN.basket);
const middleOf = (site) => ({ x: site.x + SX / 2, y: site.y, z: site.z + SZ / 2 });
/** Where a villager on seat i has its feet when it just stands there (on top of the blanket or the bench). */
const seatTop = (site, i) => ({ x: site.x + PLAN.seats[i].at[0], y: site.y + PLAN.seats[i].at[1], z: site.z + PLAN.seats[i].at[2] });
/** Where the invisible seat itself goes: sunk by B.SIT_DEEP, so the villager looks seated. */
const seatSpot = (site, i) => {
  const top = seatTop(site, i);
  return { x: top.x, y: top.y - B.SIT_DEEP - RIDE_UP, z: top.z };
};
const seatLooksAt = (site, i) => ({ x: site.x + PLAN.seats[i].faces[0], y: site.y + PLAN.seats[i].at[1] - B.SIT_DEEP + 1.5, z: site.z + PLAN.seats[i].faces[1] });
const playSpot = (site) => ({ x: site.x + PLAN.play[0], y: site.y, z: site.z + PLAN.play[1] });
const plateBlocks = (dim, site) => PLAN.plates.map((p) => blockAt(dim, at(site, p))).filter((b) => b?.typeId === PLATE);

// ---- the list of Big Picnics this world knows -----------------------------------------------
// { key: [x, y, z, invited] }  (the basket; invited: 1 = its villagers were asked to sit down once)  or  { key: { no: "why" } }
// key = "<square x>,<square z>", or "h<x>,<z>" for one made with the "here" command or by putting a basket down.
let saved;
function all() {
  if (!saved) {
    try {
      saved = JSON.parse(world.getDynamicProperty("ants:bigpicnics") ?? "{}");
    } catch {
      saved = {};
    }
  }
  return saved;
}
function save() {
  let text = JSON.stringify(all());
  // (a world property holds at most 32k letters: forget the spots that did not suit first, then the oldest picnics)
  while (text.length > 30000) {
    const keys = Object.keys(saved);
    delete saved[keys.find((k) => saved[k].no) ?? keys[0]];
    text = JSON.stringify(saved);
  }
  world.setDynamicProperty("ants:bigpicnics", text);
}
/** The record of the picnic whose basket stands here: [key, record] or undefined. */
function recordAt(basket) {
  for (const [key, rec] of Object.entries(all())) {
    if (Array.isArray(rec) && rec[0] === basket.x && rec[1] === basket.y && rec[2] === basket.z) return [key, rec];
  }
  return undefined;
}
function remember(key, basket) {
  all()[key] = [basket.x, basket.y, basket.z, 0];
  save();
}
function forget(basket) {
  const found = recordAt(basket);
  if (!found) return;
  delete saved[found[0]];
  save();
}
/** The known picnics near a place (Overworld only), nearest first: [{ key, basket, far }, ...] */
function knownNear(loc, within = Infinity) {
  const out = [];
  for (const [key, rec] of Object.entries(all())) {
    if (!Array.isArray(rec)) continue;
    const far = Math.hypot(rec[0] + 0.5 - loc.x, rec[2] + 0.5 - loc.z);
    if (far <= within) out.push({ key, basket: { x: rec[0], y: rec[1], z: rec[2] }, far });
  }
  return out.sort((a, b) => a.far - b.far);
}

// ---- where picnic spots are (the same sum as in tools/ants/bigpicnic_gen.py) ------------------
function scramble(a, b, salt) {
  const t = (a * 373 + b * 139 + salt * 59 + 23) % 523;
  const u = (t * t + a * 41 + b * 89) % 509;
  return (u * u + t * 13 + 7) % 499;
}
/** The spot of square gx, gz (the middle of its picnic): { key, x, z } or undefined (this square has none). */
function spotOfCell(gx, gz) {
  const a = mod(gx, 1024), b = mod(gz, 1024);
  if (scramble(a, b, 1) % 100 >= SPOTS.chance * 100) return undefined;
  const n = SPOTS.cell - 2 * SPOTS.edge;
  return { key: `${gx},${gz}`, x: gx * SPOTS.cell + SPOTS.edge + (scramble(a, b, 2) % n), z: gz * SPOTS.cell + SPOTS.edge + (scramble(a, b, 3) % n) };
}
/** The spots of the squares round a place, nearest first: [{ key, x, z, far }, ...] */
function spotsNear(loc) {
  const gx = Math.floor(loc.x / SPOTS.cell), gz = Math.floor(loc.z / SPOTS.cell);
  const out = [];
  for (let i = -1; i <= 1; i++) {
    for (let j = -1; j <= 1; j++) {
      const s = spotOfCell(gx + i, gz + j);
      if (s) out.push({ ...s, far: Math.round(Math.hypot(s.x + 0.5 - loc.x, s.z + 0.5 - loc.z)) });
    }
  }
  return out.sort((a, b) => a.far - b.far);
}

// ---- looking at the ground ---------------------------------------------------------------
function kindOf(block) {
  if (!block) return "unloaded";
  if (block.isAir) return "air";
  if (block.isLiquid) return "liquid";
  const id = block.typeId;
  if (SOFT.test(id)) return "soft";
  if (LEAVES.test(id)) return "leaves";
  return GROUND.has(id) ? "ground" : "other";
}

/** The ground at x, z, under the sky or under the leaves of a tree: its level (a number), "unloaded", "water", or undefined (a trunk, a roof, rock...). */
function surfaceAt(dim, x, z) {
  let top;
  try {
    const hit = dim.getBlockFromRay({ x: x + 0.5, y: dim.heightRange.max - 1, z: z + 0.5 }, { x: 0, y: -1, z: 0 },
      { maxDistance: dim.heightRange.max - dim.heightRange.min, includeLiquidBlocks: true, includePassableBlocks: false });
    top = hit?.block;
  } catch {}
  if (!top) return "unloaded";
  // down through leaves, flowers and the air under a tree
  for (let y = top.y; y >= top.y - 40; y--) {
    const kind = kindOf(blockAt(dim, { x, y, z }));
    if (kind === "unloaded") return kind;
    if (kind === "ground") return y;
    if (kind === "liquid") return "water";
    if (kind === "other") return undefined;
  }
  return undefined;
}

/**
 * Can a picnic lie at this site? strict = the rules for the wild: the lawn is put at the level most of
 * the ground there is at, and only a few bumps and dips are levelled (B.BUMPS, B.BIG_BUMPS). Not strict =
 * the rules for the "here" command: the lawn is at the level given, and anything up to three blocks off is levelled.
 * -> { ok: true, y: the level of the blankets, fix: [columns to level] }
 *    or  { ok: false, why: "water" | "blocked" | "bumpy" | "unloaded", by: a block in the way }
 */
function survey(dim, site, strict) {
  const reach = strict ? 2 : 3;
  const cols = [];
  for (let x = site.x; x < site.x + SX; x++) {
    for (let z = site.z; z < site.z + SZ; z++) {
      let h, type;
      for (let y = site.y + SY + reach; y >= site.y - 2 - reach; y--) {
        const block = blockAt(dim, { x, y, z });
        const kind = kindOf(block);
        if (kind === "unloaded") return { ok: false, why: "unloaded" };
        if (kind === "liquid") return { ok: false, why: "water" };
        if (kind === "other") return { ok: false, why: "blocked", by: block.typeId }; // a trunk, a rock, or something somebody built
        if (kind === "ground") {
          [h, type] = [y, block.typeId];
          break;
        }
      }
      if (h === undefined) return { ok: false, why: "bumpy" };
      cols.push({ x, z, h, type });
    }
  }
  let g = site.y - 1; // the level the grass should be at
  if (strict) {
    // ...out in the world: the level most of the ground is at
    const count = {};
    for (const c of cols) count[c.h] = (count[c.h] ?? 0) + 1;
    g = Number(Object.entries(count).sort((a, b) => b[1] - a[1])[0][0]);
  }
  const fix = cols.filter((c) => c.h !== g);
  if (fix.some((c) => Math.abs(c.h - g) > reach)) return { ok: false, why: "bumpy" };
  if (strict && (fix.length > cols.length * B.BUMPS || fix.filter((c) => Math.abs(c.h - g) > 1).length > cols.length * B.BIG_BUMPS)) {
    return { ok: false, why: "bumpy" };
  }
  return { ok: true, y: g + 1, fix };
}

// ---- the plates --------------------------------------------------------------------------------
const mealIndex = (meal) => Math.max(0, MEAL_ORDER.indexOf(meal));
/** A plate full of one of this meal's foods (picked by the "picnic" column of meals.py). */
function platePerm(meal = mealNow()) {
  const table = mealTable(meal);
  const rows = table.filter((m) => m.picnic > 0);
  let roll = Math.random() * rows.reduce((sum, m) => sum + m.picnic, 0);
  const row = rows.find((m) => (roll -= m.picnic) < 0) ?? rows[rows.length - 1];
  return BlockPermutation.resolve(PLATE, { "ants:meal": mealIndex(meal), "ants:dish": row ? table.indexOf(row) + 1 : 0 });
}
/** What is on a plate: { meal, row } (row undefined = it is empty). */
function onPlate(block) {
  const meal = MEAL_ORDER[block.permutation.getState("ants:meal") ?? 0] ?? MEAL_ORDER[0];
  const dish = block.permutation.getState("ants:dish") ?? 0;
  return { meal, row: dish > 0 ? mealTable(meal)[dish - 1] : undefined };
}
/** A plate's own clock: a new meal fills it at once; an empty plate fills up again after a while (refill = roll for that now). */
function tickPlate(block, refill = true) {
  if (block.typeId !== PLATE) return; // (its clock can tick once more after the plate was taken away)
  const { meal, row } = onPlate(block);
  const now = mealNow();
  if (meal !== now || (!row && refill && Math.random() < CHECK / Math.max(CHECK, B.REFILL))) block.setPermutation(platePerm(now));
}

// ---- laying one out -----------------------------------------------------------------------------
/** Lay the picnic out (the site was surveyed first). Returns where its basket is. */
function build(dim, site, look, key) {
  const g = site.y - 1;
  const air = BlockPermutation.resolve("minecraft:air");
  const grass = BlockPermutation.resolve("minecraft:grass_block");
  // level the lawn: shave the bumps, fill the dips
  for (const f of look.fix) {
    if (f.h > g) {
      for (let y = f.h; y > g; y--) setBlock(dim, { x: f.x, y, z: f.z }, air);
      if (blockAt(dim, { x: f.x, y: g, z: f.z })?.typeId === "minecraft:dirt") setBlock(dim, { x: f.x, y: g, z: f.z }, grass);
    } else {
      const under = BlockPermutation.resolve(f.type === "minecraft:grass_block" ? "minecraft:dirt" : f.type);
      for (let y = f.h; y < g; y++) setBlock(dim, { x: f.x, y, z: f.z }, under);
      setBlock(dim, { x: f.x, y: g, z: f.z }, BlockPermutation.resolve(f.type));
    }
  }
  // trim the branches that hang into the picnic
  for (let x = site.x; x < site.x + SX; x++) {
    for (let z = site.z; z < site.z + SZ; z++) {
      for (let y = site.y; y < site.y + TRIM; y++) {
        if (kindOf(blockAt(dim, { x, y, z })) === "leaves") setBlock(dim, { x, y, z }, air);
      }
    }
  }
  const perms = {};
  for (const [ch, [id, states]] of Object.entries(PLAN.legend)) perms[ch] = BlockPermutation.resolve(id, states);
  const meal = mealNow();
  let missing = 0;
  for (let ly = 0; ly < SY; ly++) {
    for (let lz = 0; lz < SZ; lz++) {
      for (let lx = 0; lx < SX; lx++) {
        const ch = PLAN.layers[ly][lz][lx];
        if (ch === " ") continue;
        const p = at(site, [lx, ly, lz]);
        if (ch === ".") {
          const b = blockAt(dim, p);
          if (b && !b.isAir) setBlock(dim, p, air); // (grass, flowers and low leaves are mown)
        } else if (!setBlock(dim, p, perms[ch].type.id === PLATE ? platePerm(meal) : perms[ch])) missing++;
      }
    }
  }
  if (missing) console.warn(`[ants] big picnic at ${keyOf(site)}: ${missing} blocks could not be placed`);
  const basket = basketOf(site);
  if (dim.id === OVERWORLD) remember(key ?? `h${basket.x},${basket.z}`, basket);
  const block = blockAt(dim, basket);
  if (block?.typeId === BASKET) {
    try {
      tend(block);
    } catch (e) {
      console.warn(`[ants] big picnic villagers failed: ${e}`);
    }
  }
  return basket;
}

/** Let a villager go: it is an ordinary villager again. */
function release(v) {
  try {
    mark(v, undefined);
    if (v.nameTag === ZZZ) v.nameTag = "";
  } catch {}
}

/** Take a picnic away again: blankets, table and parasol go, the villagers the picnic brought go home, the others are let go. */
function unbuild(dim, site) {
  const air = BlockPermutation.resolve("minecraft:air");
  const basket = basketOf(site);
  const key = keyOf(basket);
  for (const v of villagersNear(dim, middleOf(site), 48)) {
    const m = markOf(v);
    if (m?.k !== key) continue;
    if (m.own) v.remove();
    else release(v);
  }
  for (const s of dim.getEntities({ type: SEAT, location: middleOf(site), maxDistance: 24 })) if (markOf(s)?.k === key) s.remove();
  for (let ly = SY - 1; ly >= 0; ly--) {
    for (let lz = 0; lz < SZ; lz++) {
      for (let lx = 0; lx < SX; lx++) {
        const ch = PLAN.layers[ly][lz][lx];
        if (ch !== " " && ch !== ".") setBlock(dim, at(site, [lx, ly, lz]), air);
      }
    }
  }
  forget(basket);
}

// ---- picnic spots: laid out when a player comes near ---------------------------------------------
function note(key, did, by) {
  buildLog.push(by ? { key, did, by } : { key, did }); // (by: a block that was in the way, for the tests' printout)
  if (buildLog.length > 30) buildLog.shift();
}
function notNearNests(spot) {
  for (const p of world.getAllPlayers()) {
    try {
      const nest = nestOf(p);
      if (nest && nest.dimension.id === OVERWORLD && flat(nest.location, spot) < B.NOT_NEAR_NEST) return false;
    } catch {}
  }
  return true;
}
// A spot may shift its picnic to find open, flat ground: right over the spot first, then every
// B.SHIFT blocks round it, out to B.SHIFT_RINGS rings (a clearing between the trees is often close by).
function shiftsOf() {
  const out = [[0, 0]];
  for (let ring = 1; ring <= B.SHIFT_RINGS; ring++) {
    for (let i = -ring; i <= ring; i++) {
      for (let j = -ring; j <= ring; j++) {
        if (Math.max(Math.abs(i), Math.abs(j)) === ring) out.push([i * B.SHIFT, j * B.SHIFT]);
      }
    }
  }
  return out;
}
const searching = new Map(); // spot key -> { i: the next shift to try, whys: { why: how often }, by, waits }

/**
 * A spot wakes up: lay the picnic out if the ground allows (or remember why not). A few places are tried
 * each time this is called (once a second while a player is near), so looking never makes the game stutter.
 */
function wakeSpot(dim, spot) {
  if (all()[spot.key]) return;
  const shifts = shiftsOf();
  const st = searching.get(spot.key) ?? { i: 0, whys: {}, waits: 0 };
  searching.set(spot.key, st);
  const failed = (why, by) => {
    st.whys[why] = (st.whys[why] ?? 0) + 1;
    if (by) st.by = by;
    st.i++;
    st.waits = 0;
  };
  // that part of the land is not there yet: try again next time (but do not wait for ever for a far corner)
  const wait = () => {
    if (++st.waits > 20) failed("unloaded");
  };
  for (let n = 0; n < B.TRIES && st.i < shifts.length; n++) {
    const x = spot.x + shifts[st.i][0], z = spot.z + shifts[st.i][1];
    if (!notNearNests({ x, z })) {
      failed("near_nest");
      continue;
    }
    const g = surfaceAt(dim, x, z);
    if (g === "unloaded") return wait();
    if (typeof g !== "number") {
      failed(g === "water" ? "water" : "no_ground");
      continue;
    }
    const site = { x: x - Math.floor(SX / 2), y: g + 1, z: z - Math.floor(SZ / 2) };
    const look = survey(dim, site, true);
    if (look.ok) {
      searching.delete(spot.key);
      build(dim, { ...site, y: look.y }, look, spot.key);
      note(spot.key, "built");
      return;
    }
    if (look.why === "unloaded") return wait();
    failed(look.why, look.by);
  }
  if (st.i < shifts.length) return; // more places to try next time
  // nowhere: remember the reason that came up most
  searching.delete(spot.key);
  const why = Object.entries(st.whys).sort((a, b) => b[1] - a[1])[0]?.[0] ?? "no_ground";
  saved[spot.key] = { no: why };
  note(spot.key, why, st.by);
  save();
}

// ---- the villagers ---------------------------------------------------------------------------------
const roamers = new Map(); // basket key -> { dim, home, kids }: the children on a leash (looked at four times a second)
const missingSince = new Map(); // basket key -> the tick since when a villager has been missing
const askedHere = new Set(); // basket keys of picnics with no record (not in the Overworld) whose villagers were asked once
const yawTo = (from, to) => (Math.atan2(-(to.x - from.x), to.z - from.z) * 180) / Math.PI;
function ridingOn(v) {
  try {
    return v.getComponent("minecraft:riding")?.entityRidingOn;
  } catch {
    return undefined;
  }
}

/** Ask villagers to the picnic: one for every empty seat and the children. Villagers close by first, then the picnic's own. */
function invite(dim, site, key, sitters, kids) {
  const free = villagersNear(dim, middleOf(site), B.ADOPT).filter((v) => {
    try {
      return !markOf(v) && !v.isSleeping && !ridingOn(v);
    } catch {
      return false;
    }
  });
  const take = (baby) => {
    const i = free.findIndex((v) => isBaby(v) === baby);
    return i < 0 ? undefined : free.splice(i, 1)[0];
  };
  for (let i = 0; i < PLAN.seats.length; i++) {
    if (sitters[i]) continue;
    let v = take(false), own = 0;
    if (!v) {
      v = dim.spawnEntity("minecraft:villager_v2", seatTop(site, i), { spawnEvent: GUESTS[i % GUESTS.length] });
      own = 1;
    }
    mark(v, { k: key, s: i, own });
    sitters[i] = v;
    stats[own ? "brought" : "adopted"]++;
  }
  while (kids.length < CHILDREN) {
    let v = take(true), own = 0;
    if (!v) {
      v = dim.spawnEntity("minecraft:villager_v2", playSpot(site), { spawnEvent: CHILD_EVENT });
      own = 1;
    }
    mark(v, { k: key, s: -1, own });
    kids.push(v);
    stats[own ? "brought" : "adopted"]++;
  }
}

/** The leash: a child that has strayed too far from the middle of the lawn is put back there. */
function fetchBack(v, home) {
  if (flat(v.location, home) <= B.LEASH && Math.abs(v.location.y - home.y) <= 4) return;
  v.teleport({ x: home.x + Math.random() * 2 - 1, y: home.y, z: home.z + Math.random() * 2 - 1 });
  stats.fetched++;
}
system.runInterval(() => {
  for (const [key, r] of roamers) {
    try {
      r.kids = r.kids.filter((v) => v.isValid && markOf(v)?.k === key); // (not one that was let go meanwhile)
      if (!r.kids.length) roamers.delete(key);
      for (const v of r.kids) fetchBack(v, r.home);
    } catch {
      roamers.delete(key); // (that part of the world went to sleep)
    }
  }
}, 5);

/**
 * The basket looks after its picnic: every seat is there, every grown-up sits on its seat, the children
 * are near, nobody can be hurt, and missing villagers are replaced after a while. Returns { sitters, kids }.
 */
function tend(basketBlock) {
  const dim = basketBlock.dimension;
  const basket = basketBlock.location;
  const key = keyOf(basket);
  const site = siteOfBasket(basket);
  const mid = middleOf(site);
  const now = system.currentTick;
  let found = recordAt(basket);
  if (!found && dim.id === OVERWORLD) {
    remember(`h${basket.x},${basket.z}`, basket); // (a basket somebody put down: it starts a picnic too)
    found = recordAt(basket);
  }
  // the seats
  const seats = new Array(PLAN.seats.length).fill(undefined);
  for (const s of dim.getEntities({ type: SEAT, location: mid, maxDistance: 24 })) {
    const m = markOf(s);
    if (m?.k !== key) continue;
    if (!(m.s >= 0 && m.s < seats.length) || seats[m.s]) s.remove();
    else seats[m.s] = s;
  }
  for (let i = 0; i < seats.length; i++) {
    const want = seatSpot(site, i);
    if (!seats[i]) {
      seats[i] = dim.spawnEntity(SEAT, want);
      mark(seats[i], { k: key, s: i });
    } else if (dist(seats[i].location, want) > 0.05) seats[i].teleport(want);
  }
  // who is here
  const sitters = new Array(seats.length).fill(undefined); // (filled, so that the empty seats can be counted)
  const kids = [];
  for (const v of villagersNear(dim, mid, 48)) {
    const m = markOf(v);
    if (m?.k !== key) continue;
    if (m.s >= 0 && m.s < sitters.length && !sitters[m.s]) sitters[m.s] = v;
    else if (m.s < 0 && kids.length < CHILDREN) kids.push(v);
    else if (m.own) v.remove(); // one too many (it was brought while the first one was out of sight)
    else release(v);
  }
  const missing = sitters.filter((v) => !v).length + CHILDREN - kids.length;
  if (missing > 0) {
    const since = missingSince.get(key) ?? now;
    missingSince.set(key, since);
    const first = found ? found[1][3] !== 1 : !askedHere.has(key);
    if (first || now - since >= B.REPLACE * 20) {
      invite(dim, site, key, sitters, kids);
      missingSince.delete(key);
      askedHere.add(key);
      if (found && found[1][3] !== 1) {
        found[1][3] = 1;
        save();
      }
    }
  } else missingSince.delete(key);
  // everybody sits
  const nap = isNap();
  sitters.forEach((v, i) => {
    if (!v) return;
    const on = ridingOn(v);
    if (!on || on.id !== seats[i].id) {
      let ok = false;
      try {
        ok = seats[i].getComponent("minecraft:rideable").addRider(v);
      } catch {}
      if (ok) {
        stats.seated++;
        try {
          v.setRotation({ x: 0, y: yawTo(seatTop(site, i), seatLooksAt(site, i)) });
        } catch {}
      } else if (dist(v.location, seatTop(site, i)) > 0.75) {
        v.teleport(seatTop(site, i), { facingLocation: seatLooksAt(site, i) }); // (no seat to be had: at least it stays put)
        stats.fetched++;
      }
    }
  });
  // the children stay near
  const home = playSpot(site);
  roamers.set(key, { dim, home, kids });
  for (const v of kids) {
    fetchBack(v, home);
    if (nap) effect(v, "slowness", 100, 255); // (dozing on its feet)
  }
  // no monsters at the picnic (only the game's own: zombies, skeletons, creepers...)
  if (B.NO_MONSTERS > 0) {
    for (const e of dim.getEntities({ families: ["monster"], location: mid, maxDistance: B.NO_MONSTERS })) {
      if (!e.typeId.startsWith("minecraft:")) continue;
      for (let i = 0; i < 5; i++) particle(dim, "minecraft:basic_smoke_particle", { x: e.location.x, y: e.location.y + 0.3 + i * 0.3, z: e.location.z });
      e.remove();
      stats.shooed++;
    }
  }
  for (const v of [...sitters, ...kids]) {
    if (!v) continue;
    if (B.SAFE) effect(v, "resistance", 200, 4);
    try {
      if (nap && !v.nameTag) v.nameTag = ZZZ;
      else if (!nap && v.nameTag === ZZZ) v.nameTag = "";
    } catch {}
  }
  return { sitters, kids, seats };
}

/** The picnic villagers who could catch somebody at this place: awake grown-ups of any picnic, within 16 blocks. */
function watchersNear(dim, location) {
  if (isNap()) return [];
  return villagersNear(dim, location, 16).filter((v) => markOf(v) && !isBaby(v));
}
/** Does this villager notice this player right now? (looking their way, and near enough - sneaking players must be much nearer) */
function notices(villager, player) {
  if (dist(villager.location, player.location) > (player.isSneaking ? B.SNEAK_SEE : B.SEE)) return false;
  return seesYou(villager, player);
}

// a bite now and then (and villagers and seats whose basket is gone are let go)
function munch(dim, sitters) {
  const awake = sitters.filter((v) => v?.isValid);
  if (!awake.length || isNap() || Math.random() >= 1 / Math.max(1, B.MUNCH)) return;
  const v = awake[Math.floor(Math.random() * awake.length)];
  const pitch = 0.9 + Math.random() * 0.3;
  for (const wait of [0, 5, 10]) {
    system.runTimeout(() => {
      if (v.isValid) sound(v, "random.eat", { volume: 0.6, pitch });
    }, wait);
  }
  particle(dim, "minecraft:villager_happy", { x: v.location.x, y: v.location.y + 1.5, z: v.location.z });
  stats.munch++;
  stats.lastMunch = { tick: system.currentTick, villager: v.id };
}

function letGoOrphans(dim, location) {
  for (const v of villagersNear(dim, location, 40)) {
    const m = markOf(v);
    const b = m && unKey(m.k);
    const block = b && blockAt(dim, b);
    if (block && block.typeId !== BASKET) release(v);
  }
  for (const s of dim.getEntities({ type: SEAT, location, maxDistance: 40 })) {
    const m = markOf(s);
    const b = m && unKey(m.k);
    const block = b && blockAt(dim, b);
    if (block && block.typeId !== BASKET) s.remove();
  }
}

// ---- pinching food --------------------------------------------------------------------------------
const calm = new Map(); // player id -> the tick until which the villagers are still watching them

function caught(villager, player, meal) {
  const now = system.currentTick;
  calm.set(player.id, now + B.CALM * 20);
  const times = (player.getDynamicProperty("ants:bp_caught") ?? 0) + 1;
  player.setDynamicProperty("ants:bp_caught", times);
  const lines = isAnt(player) ? CAUGHT_LINES : CAUGHT_LINES_HUMAN;
  const line = lines[(times - 1) % lines.length].replace("{meal}", meal);
  try {
    for (const p of villager.dimension.getPlayers({ location: villager.location, maxDistance: B.SAY_RANGE })) {
      if (p.id !== player.id) tell(p, `§6Villager:§r "${line}"`);
    }
  } catch {}
  say(player, `§6Villager:§r "${line}"` + (times === 1 ? " A villager saw you! Crouch and keep your distance, or sneak up behind their backs." : ""));
  bar(player, "§cCaught!§r Crouch and keep your distance, or come from behind.");
  sound(villager, "mob.villager.no", { volume: 0.9 });
  particle(villager.dimension, "minecraft:villager_angry", { x: villager.location.x, y: villager.location.y + 1.8, z: villager.location.z });
  lastCaught.set(player.id, { tick: now, line, by: villager.id });
}

function takeFood(player, block) {
  const { meal, row } = onPlate(block);
  if (!row) {
    bar(player, "§7This plate is empty. There will be more in a little while - or at the next meal.");
    return;
  }
  const now = system.currentTick;
  const grownUps = villagersNear(block.dimension, block.location, 16).filter((v) => markOf(v) && !isBaby(v));
  if (guarded(player)) {
    const seenBy = watchersNear(block.dimension, block.location).find((v) => notices(v, player));
    if (seenBy) {
      caught(seenBy, player, meal);
      return;
    }
    if (now < (calm.get(player.id) ?? 0)) {
      bar(player, "§eThe villagers are still watching.§r Wait a moment!");
      return;
    }
  }
  const n = between(B.TAKE_MIN, B.TAKE_MAX);
  block.setPermutation(block.permutation.withState("ants:dish", 0));
  give(player, row.id, n);
  sound(player, "random.pop", { pitch: 1.2 });
  bar(player, `§aYou pinched ${n > 1 ? `${n} x ` : "a "}${row.name}!§r Carry it home, or have a bite.`);
  let points = 0;
  if (B.POINTS > 0 && grownUps.length && guarded(player)) {
    try {
      points = earnPrankPoints(player, B.POINTS, `Pinched ${row.name}!`);
    } catch {}
  }
  lastTook.set(player.id, { item: row.id, n, points });
  const times = (player.getDynamicProperty("ants:bp_pinched") ?? 0) + 1;
  player.setDynamicProperty("ants:bp_pinched", times);
  if (times === 1) say(player, "§6Yum!§r Every plate fills up again after a few minutes - and at every new meal: breakfast, lunch and dinner.");
}

function basketSays(player) {
  const meal = mealNow();
  const next = nextMeal(meal);
  const nap = isNap() ? " The villagers are dozing: tiptoe in!" : "";
  bar(player, `§6It is ${meal} time§r at the ${NAME}. (${next.meal[0].toUpperCase()}${next.meal.slice(1)} comes at ${clockWords(next.at)}.)${nap}`);
}

const lastUse = new Map(); // player id -> tick (a tap and a bite in the same moment count once)
function useThing(player, block) {
  const now = system.currentTick;
  if (now - (lastUse.get(player.id) ?? -99) < 4) return;
  lastUse.set(player.id, now);
  if (block.typeId === BASKET) basketSays(player);
  else takeFood(player, block);
}
const isOurs = (block) => block && (block.typeId === PLATE || block.typeId === BASKET);

// tapping...
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (!isOurs(ev.block)) return;
  ev.cancel = true; // (so the food in your hand is not eaten)
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (player.isValid && block.isValid && isOurs(block)) useThing(player, block);
    } catch (e) {
      console.warn(`[ants] picnic plate tap failed: ${e}`);
    }
  });
});
// ...or biting (plates and the basket never break in Survival, so a bite just takes the food)
world.afterEvents.entityHitBlock.subscribe((ev) => {
  if (ev.damagingEntity?.typeId !== "minecraft:player" || !isOurs(ev.hitBlock)) return;
  try {
    useThing(ev.damagingEntity, ev.hitBlock);
  } catch (e) {
    console.warn(`[ants] picnic plate bite failed: ${e}`);
  }
});

// ---- the blocks' own clocks -------------------------------------------------------------------
system.beforeEvents.startup.subscribe((ev) => {
  const reg = ev.blockComponentRegistry;
  reg.registerCustomComponent("ants:picnic_plate", {
    onTick: ({ block }) => {
      try {
        tickPlate(block);
      } catch {}
    },
  });
  reg.registerCustomComponent("ants:picnic_basket", {
    onTick: ({ block }) => {
      try {
        if (block.typeId === BASKET) tend(block); // (its clock can tick once more after the basket was taken away)
      } catch (e) {
        console.warn(`[ants] big picnic basket failed: ${e}`);
      }
    },
  });
});

// Every second: lay out the picnics of spots near players, look after the picnics near players (the
// children's leash, the meal on the plates, a bite to hear) and tell players who come close.
const smelled = new Map(); // player id -> Set of picnics they have been told about
let beat = 0;
system.runInterval(() => {
  beat++;
  const tended = new Set();
  for (const player of world.getAllPlayers()) {
    try {
      const dim = player.dimension;
      if (dim.id !== OVERWORLD) continue;
      const loc = player.location;
      if (enabled) {
        for (const spot of spotsNear(loc)) {
          if (spot.far > B.BUILD_NEAR) break;
          if (!all()[spot.key]) wakeSpot(dim, spot);
        }
      }
      if (beat % 5 === 0) letGoOrphans(dim, loc);
      const told = smelled.get(player.id) ?? new Set();
      smelled.set(player.id, told);
      for (const { key, basket, far } of knownNear(loc, B.SMELL + 24)) {
        if (far > B.SMELL) {
          told.delete(key);
          continue;
        }
        const block = blockAt(dim, basket);
        if (block && block.typeId !== BASKET) {
          forget(basket); // somebody took it away
          continue;
        }
        if (block && far <= 40 && !tended.has(key)) {
          tended.add(key);
          const { sitters } = tend(block);
          for (const plate of plateBlocks(dim, siteOfBasket(basket))) tickPlate(plate, false);
          munch(dim, sitters);
        }
        if (told.has(key)) continue;
        told.add(key);
        if (far > 14) {
          say(player, `§6You smell a picnic!§r There is a ${NAME} ${whereText(player, basket)}. The villagers there never leave. Sneak up and pinch a bite - but don't let them see you!`);
          try {
            player.playSound("random.orb", { pitch: 0.9 });
          } catch {}
        }
      }
    } catch (e) {
      console.warn(`[ants] big picnic look-out failed: ${e}`);
    }
  }
}, 20);

world.afterEvents.worldLoad.subscribe(() => {
  enabled = world.getDynamicProperty("ants:bigpicnics_off") !== true;
});

// ---- the Ant Guide page ---------------------------------------------------------------------------
async function guidePage(player) {
  const near = player.dimension.id === OVERWORLD ? knownNear(player.location)[0] : undefined;
  const meal = mealNow();
  const next = nextMeal(meal);
  const form = new ActionFormData()
    .title(NAME)
    .body(
      [
        near ? `§6The nearest ${NAME}§r is ${whereText(player, near.basket)}.` : `Out in the world there are Big Picnics: look for a red and yellow parasol and checked blankets on open, flat ground.`,
        "",
        "§lThe villagers never leave.§r They sit on the blankets and at the table, day and night, and a child runs about.",
        `§lThe food changes with the time of day:§r breakfast in the morning, lunch around noon, dinner from the afternoon on. Right now it is §6${meal} time§r (${next.meal} comes at ${clockWords(next.at)}).`,
        "§lPinch food:§r tap or bite a plate. It fills up again after a few minutes, and at every new meal.",
        `§lDon't get caught!§r A villager who is looking your way notices you from ${B.SEE} blocks away - or only from ${B.SNEAK_SEE} blocks if you crouch. Come from behind, or crouch and keep your distance. Being caught never hurts.`,
        "§lPrankster Points:§r every plate you pinch from under their noses earns some.",
        "§lAt night§r the villagers doze (Z z z) and notice nothing. Monsters keep away from a picnic.",
      ].join("\n"),
    )
    .button("OK");
  await form.show(player);
}

addGuideButton({
  label: NAME,
  icon: "textures/ants/items/picnic_basket",
  run: (player) => guidePage(player).catch((e) => console.warn(`[ants] big picnic page failed: ${e}`)),
});

// ---- commands ---------------------------------------------------------------------------------------
// /scriptevent ants:bigpicnic here      lay one out right in front of you
// /scriptevent ants:bigpicnic find      which way to the nearest one (or where the next ones may be)
// /scriptevent ants:bigpicnic meal      which meal it is, and fill every plate of the picnic you are at
//                             meal breakfast | lunch | dinner    make it that time of day first
// /scriptevent ants:bigpicnic remove    take the one you are at away again
// /scriptevent ants:bigpicnic on | off  new Big Picnics turn up by themselves / no new ones
const MEAL_TIME = { breakfast: 1000, lunch: 6000, dinner: 12000 };

/** The site of a picnic laid out in front of the player (its nearest edge three blocks ahead). */
function siteAhead(player) {
  const look = flatLook(player);
  const d = Math.abs(look.x) > Math.abs(look.z) ? { x: Math.sign(look.x), z: 0 } : { x: 0, z: Math.sign(look.z) || 1 };
  const dim = player.dimension;
  const px = Math.floor(player.location.x), pz = Math.floor(player.location.z);
  let g = Math.floor(player.location.y + 0.01) - 1;
  for (let i = 0; i < 4 && kindOf(blockAt(dim, { x: px, y: g, z: pz })) !== "ground"; i++) g--;
  const half = d.x ? Math.ceil(SX / 2) : Math.ceil(SZ / 2);
  const cx = px + d.x * (half + 2), cz = pz + d.z * (half + 2);
  return { x: cx - Math.floor(SX / 2), y: g + 1, z: cz - Math.floor(SZ / 2) };
}
/** The picnic the player is at: its site, or undefined. */
function siteNear(player, within = 32) {
  const near = player.dimension.id === OVERWORLD ? knownNear(player.location, within)[0] : undefined;
  return near ? siteOfBasket(near.basket) : undefined;
}

addCommand("bigpicnic", (player, words) => {
  const dim = player.dimension;
  if (words[0] === "here") {
    const site = siteAhead(player);
    const look = survey(dim, site, false);
    if (!look.ok) {
      say(player, WHY[look.why]);
      return;
    }
    const basket = build(dim, site, look);
    (smelled.get(player.id) ?? smelled.set(player.id, new Set()).get(player.id)).add(recordAt(basket)?.[0]);
    say(player, `§6A ${NAME}!§r Right in front of you. It is ${mealNow()} time. Pinch a bite - but don't let the villagers see you!`);
  } else if (words[0] === "find") {
    const near = dim.id === OVERWORLD ? knownNear(player.location)[0] : undefined;
    if (near) {
      say(player, `The nearest ${NAME} is ${whereText(player, near.basket)} (x ${near.basket.x}, z ${near.basket.z}).`);
    } else {
      const spots = spotsNear(player.location).filter((s) => !all()[s.key]).slice(0, 3).map((s) => `x ${s.x}, z ${s.z}`).join("; ");
      say(player, `No ${NAME} found yet. They are laid out on open, flat, dry ground when you come near.` + (spots ? ` Places where one MAY be: ${spots}.` : "") + " Or lay one out: /scriptevent ants:bigpicnic here");
    }
  } else if (words[0] === "meal") {
    if (words[1] in MEAL_TIME) world.setTimeOfDay(MEAL_TIME[words[1]]);
    const meal = mealNow();
    const site = siteNear(player);
    if (site) for (const plate of plateBlocks(dim, site)) plate.setPermutation(platePerm(meal));
    say(player, `It is ${meal} time.` + (site ? ` Every plate of this ${NAME} is full.` : ` (There is no ${NAME} right here.)`));
  } else if (words[0] === "remove") {
    const site = siteNear(player);
    if (!site) say(player, `There is no ${NAME} right here.`);
    else {
      unbuild(dim, site);
      say(player, `The ${NAME} is packed up and gone.`);
    }
  } else if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:bigpicnics_off", !enabled);
    tell(player, enabled ? `New ${NAME}s turn up by themselves.` : `No new ${NAME}s turn up by themselves.`);
  } else {
    tell(player, "bigpicnic: here | find | meal [breakfast|lunch|dinner] | remove | on | off");
  }
});

// for tests:  /scriptevent ants:debug bpset REFILL 5      change one of the B numbers above until the world is closed
addDebugCommand("bpset", (player, words) => {
  if (words[0] in B && Number.isFinite(Number(words[1]))) B[words[0]] = Number(words[1]);
});

addDebug("bigpicnic", (player) => {
  const now = system.currentTick;
  const dim = player.dimension;
  const round = (n) => Math.round(n * 100) / 100;
  const near = dim.id === OVERWORLD ? knownNear(player.location, 48)[0] : undefined;
  const site = near && siteOfBasket(near.basket);
  let guests = null;
  if (site) {
    const key = keyOf(near.basket);
    guests = villagersNear(dim, middleOf(site), 64).filter((v) => markOf(v)?.k === key).map((v) => {
      const m = markOf(v);
      const on = ridingOn(v);
      return {
        id: v.id, seat: m.s, own: !!m.own, baby: isBaby(v), at: [round(v.location.x), round(v.location.y), round(v.location.z)],
        riding: on?.typeId === SEAT, far: round(m.s >= 0 ? dist(v.location, seatTop(site, m.s)) : flat(v.location, playSpot(site))),
        yaw: round(v.getRotation().y), notices: guarded(player) && !isNap() && !isBaby(v) && notices(v, player), tag: v.nameTag,
        safe: v.getEffect("resistance")?.amplifier ?? -1,
      };
    }).sort((a, b) => (a.seat < 0 ? 99 : a.seat) - (b.seat < 0 ? 99 : b.seat));
  }
  return {
    B, on: enabled, meal: mealNow(), nap: isNap(), known: knownNear(player.location).length,
    nearest: dim.id === OVERWORLD ? (knownNear(player.location)[0] ?? null) : null,
    spots: spotsNear(player.location).slice(0, 4).map((s) => ({ ...s, rec: all()[s.key] ?? null })),
    log: buildLog.slice(-12), stats,
    said: lastSaid.get(player.id) ?? null, bar: lastBar.get(player.id) ?? null,
    took: lastTook.get(player.id) ?? null, caught: lastCaught.get(player.id) ?? null,
    pinched: player.getDynamicProperty("ants:bp_pinched") ?? 0, caughtTimes: player.getDynamicProperty("ants:bp_caught") ?? 0,
    calm: Math.max(0, (calm.get(player.id) ?? 0) - now),
    site: site
      ? { ...site, basket: near.basket, middle: middleOf(site), play: playSpot(site),
          plates: PLAN.plates.map((p) => {
            const where = at(site, p);
            const block = blockAt(dim, where);
            const food = block?.typeId === PLATE ? onPlate(block) : undefined;
            return { ...where, meal: food?.meal ?? null, food: food?.row?.id ?? null };
          }),
          seats: PLAN.seats.map((s, i) => ({ top: seatTop(site, i), seat: seatSpot(site, i), looks: seatLooksAt(site, i) })),
          seatsThere: dim.getEntities({ type: SEAT, location: middleOf(site), maxDistance: 24 }).length,
          guests }
      : null,
  };
});
