// Fast-food restaurants: little places to eat out in the world that an ant can sneak into.
//
// There are several KINDS (the rows of KINDS in tools/ants/restaurants.py): the BURGER BAR, and BILLY BOB'S
// NORMAL-SIZED SHRIMP, a seaside shack whose shrimp are completely normal sized... which to an ant is
// ENORMOUS. Every kind works the same way; what differs is the building, the food on the trays and what
// the cook says (the SAYS block below).
//
// Inside are trays of food (TAP or BITE a tray to pinch a meal; it fills up again after a while),
// a soda machine, and a COOK who stands at the grill.
//
// THE SNEAKING RULE: the cook shoos you out if it can SEE you. Walking, it sees you from right across
// the room (R.SEE blocks); crouching, only when you are very close (R.SNEAK_SEE blocks). It cannot see
// through walls, the counter or a table, so an ant right under the counter is hidden.
// Being shooed never hurts: a funny line, a little push toward the door, and a lid on the nearest tray.
//
// BEDTIME: upstairs (up the ladder in the kitchen) is the staff room with beds for the workers. At night
// (R.BEDTIME to R.WAKEUP) the cook goes to bed and sleeps, so nobody guards the trays. But tiptoe! Walk
// right up to a sleeping cook without crouching (R.WAKE_NEAR blocks) and it wakes up, goes back down to
// its grill and stays up for R.GRUMPY seconds. Beds are also where bedbugs live (scripts/bedbugs.js).
//
// How a restaurant gets into the world: in new land the game plants a few "restaurant spot" blocks
// (ants:restaurant_seed; ants:shrimp_seed for Billy Bob's) in one chosen chunk of every cell x cell chunks
// (behavior_pack/feature_rules/restaurant_seed_rule.json, shrimp_seed_rule.json). When a player comes near,
// this file checks the ground at a spot (flat? dry? nothing in the way?) and builds the restaurant block
// by block from the plan in tools/ants/restaurants.py (or shrimp.py); the other spots of that chunk then
// go away. A spot on bad ground just goes away. The same builder is behind /scriptevent ants:restaurant here.
//
// Saved in the world:  ants:restaurants (JSON: where the grills of the restaurants are, and which kind).
// Saved on the cook:   ants:home (JSON: its grill, which way the restaurant faces, and which kind).
// Saved on the player: ants:shooed, ants:pinched (how often; only used for first-time hints).
import { world, system, BlockPermutation, BlockVolume, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { SODA, COOK, CHECK, KINDS } from "./restaurants_table.js";
import { tell, actionBar, sound, isAnt, flatLook, later } from "./util.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { addFoodValues } from "./colony.js";
import { addVillagerDrops } from "./village.js";
import { first } from "./points.js";

// ---- things you can tune ----------------------------------------------------------------
export const R = {
  SEE: 7, // blocks: how far the cook sees an ant that is walking or standing up
  SNEAK_SEE: 2, // ...and an ant that is sneaking (crouching)
  WARN: 1.5, // seconds the cook looks at you before it shoos you (time to crouch or hide)
  CALM: 4, // seconds after a shoo before the cook shoos you again (and before a tray gives you anything)
  PUSH: 1.2, // how hard the push toward the door is (0 = no push)
  PUSH_UP: 0.3, // ...and how much it lifts you
  COVER: 30, // seconds the cook's lid stays on a tray
  COVER_NEAR: 4, // the lid goes on the tray nearest to you, if one is within this many blocks
  REFILL: 300, // seconds (about) until an empty tray has food again
  SODA_REFILL: 120, // seconds (about) until the soda machine has a drink ready again
  SMELL: 64, // blocks: "You smell French fries!" when you come this close to a restaurant
  BUMPS: 0.3, // out in the world a restaurant is only built where at most this share of its floor is a block too high or low
  WAKE: 80, // blocks: restaurant spots in a chosen chunk this close to a player are built (or given up) now
  BEDTIME: 13000, // the time of day the cook goes to bed (0 = morning, 6000 = noon, 12000 = sunset, 18000 = midnight)
  WAKEUP: 23000, // ...and gets up again (just before sunrise)
  WAKE_NEAR: 2.5, // blocks: walking (not crouching) this close to a sleeping cook wakes it up
  GRUMPY: 60, // seconds a cook that was woken up stays up at its grill before it goes back to bed
  NEIGHBOUR: 40, // blocks: no restaurant (of any kind) is built this close to another one
};
// What the cooks say, for each kind of restaurant (the keys of KINDS in tools/ants/restaurants.py).
// A kind that is not in here talks like the Burger Bar's cook. Lines in a list come one after the other.
//   shoo / shooHuman   when the cook shoos an ant / a person
//   woken              when somebody wakes the sleeping cook
//   smell              the first words of "there is one near you"
//   come               ...and its last words
//   pinched            said after "You pinched a ...!"
//   sign               how to spot one from far away (the Ant Guide)
//   guide              a few more words about this kind for the Ant Guide's Fast food page (may be left out)
const SAYS = {
  burger: {
    shoo: ["Shoo, ant!", "Out of my kitchen, little ant!", "No ants on the counter! Shoo!", "Shoo, shoo! Those fries are not for ants!"],
    shooHuman: ["Shoo! No pinching the food!", "Hey! Hands off the trays! Shoo!"],
    woken: ["Huh?! Who's there?", "Zzz... wha-? An ant?!", "Hmm? Is somebody pinching my fries?"],
    smell: "You smell French fries!",
    come: "Sneak in and pinch some food - but mind the cook!",
    pinched: ["Carry it home, or have a bite."],
    sign: "look for a giant burger on a teal roof",
  },
  // THE JOKE: the shrimp are normal sized. You are an ant. So every shrimp is as long as you are.
  shrimp: {
    shoo: ["Shoo, ant! Normal-sized customers only!", "Out of my shack, little ant!", "Shoo! That shrimp is bigger than you are!", "No ants on the barrels! Shoo, shoo!"],
    shooHuman: ["Shoo! No pinching Billy Bob's shrimp!", "Hey! Hands off the trays! Shoo!"],
    woken: ["Huh?! Who's there? A JUMBO shrimp?!", "Zzz... completely normal... wha-? An ant?!", "Hmm? Is somebody pinching my shrimp?"],
    smell: "You smell fried shrimp!",
    come: "Sneak in and pinch some shrimp - but mind Billy Bob!",
    pinched: ["It is bigger than you are!", "Normal sized, says Billy Bob. ENORMOUS, says the ant.", "How will you ever carry THAT home?"],
    sign: "look for a giant pink shrimp on a blue and white striped roof",
    guide: "§dBilly Bob's shrimp§r are completely NORMAL sized, says Billy Bob. But you are an ant! To you one shrimp is as long as you are, and the shrimp on his roof is just... normal.",
  },
};
// ---------------------------------------------------------------------------------------

// ---- the soda machine's drinks come from somewhere else (the Drink Room) ----------------------
let sodaSource;
/** offerSoda((player) => "some:drink_item" or undefined)  - undefined = that player's colony has no Drink Room. */
export const offerSoda = (fn) => {
  sodaSource = typeof fn === "function" ? fn : undefined;
};

// ---- the kinds of restaurant -----------------------------------------------------------------
const FIRST_KIND = KINDS[0]; // the Burger Bar: what "a restaurant" means where nothing says which kind
const BY_KEY = Object.fromEntries(KINDS.map((k) => [k.key, k]));
const BY_GRILL = Object.fromEntries(KINDS.map((k) => [k.grill, k]));
const BY_SEED = Object.fromEntries(KINDS.map((k) => [k.seed, k]));
const BY_BLOCK = {}; // tray block -> its row (what it gives)
for (const kind of [...KINDS].reverse()) for (const t of kind.trays) BY_BLOCK[t.block] = t;
/** The kind with this key (no key, or one this version does not know: the Burger Bar). */
const whichKind = (key) => BY_KEY[key] ?? FIRST_KIND;
const saysOf = (kind) => ({ ...SAYS[FIRST_KIND.key], ...SAYS[kind.key] });
/** "The cook" / "Billy Bob" (and "the cook" in the middle of a sentence). */
const cookName = (kind, start = true) => kind.cookName || (start ? "The cook" : "the cook");

// the foods a kind brings with it: worth something at the food pile, dropped by villagers now and then,
// and an ant that eats one gets a line about how HUGE it was
const eatLines = new Map(); // item -> line
for (const kind of KINDS) {
  addFoodValues(Object.fromEntries(kind.meals.map((m) => [m.id, m.food])));
  addVillagerDrops(Object.fromEntries(kind.meals.filter((m) => m.villager > 0).map((m) => [m.id, m.villager])));
  for (const m of kind.meals) if (m.say) eatLines.set(m.id, m.say);
}
const OVERWORLD = "minecraft:overworld";

// (for the debug dump, so tests can see what a player was told, shown and given)
const lastSaid = new Map(); // player id -> the last chat line from this file
const lastBar = new Map(); // player id -> the last line above the hotbar
const lastShoo = new Map(); // player id -> { tick, line, tray }
const lastTook = new Map(); // player id -> { item, n }
const lastAte = new Map(); // player id -> the line for the last shrimp meal they ate
const buildLog = []; // what became of the restaurant spots: { x, z, did, kind }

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
const between = ([low, high]) => low + Math.floor(Math.random() * (high - low + 1));
function give(player, typeId, amount) {
  const left = player.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(typeId, amount));
  if (left) player.dimension.spawnItem(left, player.location);
}
const keyOf = (p) => `${p.x},${p.y},${p.z}`;
const flatDist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
function guarded(player) {
  const mode = String(player.getGameMode()).toLowerCase();
  return mode !== "creative" && mode !== "spectator"; // (the cook lets builders be)
}

const SIDES = ["straight ahead", "ahead on your right", "to your right", "behind you on your right", "behind you", "behind you on your left", "to your left", "ahead on your left"];
/** "23 blocks away, ahead on your right" */
function whereText(player, spot) {
  const to = { x: spot.x + 0.5 - player.location.x, z: spot.z + 0.5 - player.location.z };
  const look = flatLook(player);
  const a = Math.atan2(look.x * to.z - look.z * to.x, look.x * to.x + look.z * to.z); // 0 = straight ahead, positive = to your right
  const far = Math.round(Math.hypot(to.x, to.z));
  return far <= 6 ? "right here" : `${far} blocks away, ${SIDES[((Math.round(a / (Math.PI / 4)) % 8) + 8) % 8]}`;
}

// ---- where things are in a restaurant ------------------------------------------------------
// A "site" is { x, y, z, r, kind }: the corner of the building with the smallest x and z, the level of its
// floor, how it is turned (r = 0: the door looks south, then quarter turns: west, north, east), and which
// kind of restaurant it is (a row of KINDS: its plan says where everything stands).
const OUT = [{ x: 0, z: 1 }, { x: -1, z: 0 }, { x: 0, z: -1 }, { x: 1, z: 0 }]; // which way the door looks
function turn(kind, r, lx, lz) {
  const [sx, , sz] = kind.plan.size;
  return r === 0 ? [lx, lz] : r === 1 ? [sz - 1 - lz, lx] : r === 2 ? [sx - 1 - lx, sz - 1 - lz] : [lz, sx - 1 - lx];
}
/** How wide the turned building is along x and along z. */
const spanOf = (kind, r) => (r % 2 ? [kind.plan.size[2], kind.plan.size[0]] : [kind.plan.size[0], kind.plan.size[2]]);
/** A place in the plan (x, layer, row) -> the block in the world. */
function at(site, [lx, ly, lz]) {
  const [dx, dz] = turn(site.kind, site.r, lx, lz);
  return { x: site.x + dx, y: site.y + ly, z: site.z + dz };
}
/** A point in the plan that is not a whole block (x, layer, row as fractions) -> the point in the world. */
function atPoint(site, [fx, fy, fz]) {
  const r = site.r;
  const [sx, , sz] = site.kind.plan.size;
  const [dx, dz] = r === 0 ? [fx, fz] : r === 1 ? [sz - fz, fx] : r === 2 ? [sx - fx, sz - fz] : [fz, sx - fx];
  return { x: site.x + dx, y: site.y + fy, z: site.z + dz };
}
/** A point in the world -> how many rows from the back wall of the plan it is (a fraction; the other way round from atPoint). */
function rowOf(site, loc) {
  const [sx, , sz] = site.kind.plan.size;
  const dx = loc.x - site.x, dz = loc.z - site.z;
  return site.r === 0 ? dz : site.r === 1 ? sz - dx : site.r === 2 ? sz - dz : dx;
}
function siteFromGrill(grill, r, kind = FIRST_KIND) {
  const [dx, dz] = turn(kind, r, kind.plan.grill[0], kind.plan.grill[2]);
  return { x: grill.x - dx, y: grill.y - kind.plan.grill[1], z: grill.z - dz, r, kind };
}
const grillOf = (site) => at(site, site.kind.plan.grill);
const middle = (p) => ({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 });
const cookSpot = (site) => middle(at(site, site.kind.plan.cook));
/** A point just outside the door. */
function doorOut(site, far = 1.5) {
  const d = middle(at(site, site.kind.plan.door));
  return { x: d.x + OUT[site.r].x * far, y: d.y, z: d.z + OUT[site.r].z * far };
}
/** Is this place inside the building (walls included; the roof and a porch at the front not)? */
function inside(site, loc) {
  const [w, d] = spanOf(site.kind, site.r);
  if (!(loc.x >= site.x && loc.x < site.x + w && loc.z >= site.z && loc.z < site.z + d && loc.y >= site.y + 0.5 && loc.y < site.y + 4)) return false;
  const porch = site.kind.plan.porch ?? 0;
  return !porch || rowOf(site, loc) < site.kind.plan.size[2] - porch;
}
/** The block outside the door and the block outside the ant hole (the hole is in the back wall). */
function frontsOf(site) {
  return [[site.kind.plan.door, site.r], [site.kind.plan.hole, (site.r + 2) % 4]].map(([p, r]) => {
    const b = at(site, p);
    return { x: b.x + OUT[r].x, y: b.y, z: b.z + OUT[r].z };
  });
}
const trayBlocks = (dim, site) => site.kind.plan.trays.map((t) => blockAt(dim, at(site, t))).filter((b) => b && b.typeId in BY_BLOCK);

// ---- the list of restaurants this world knows ------------------------------------------------
let knownList;
function known() {
  if (!knownList) {
    try {
      knownList = JSON.parse(world.getDynamicProperty("ants:restaurants") ?? "[]");
    } catch {
      knownList = [];
    }
  }
  return knownList; // [[x, y, z, r], ...]: the grills. A fifth entry says which kind (none = a Burger Bar).
}
function saveKnown() {
  while (knownList.length > 300) knownList.shift();
  world.setDynamicProperty("ants:restaurants", JSON.stringify(knownList));
}
function remember(grill, r, kind) {
  if (known().some((k) => k[0] === grill.x && k[1] === grill.y && k[2] === grill.z)) return;
  knownList.push(kind === FIRST_KIND ? [grill.x, grill.y, grill.z, r] : [grill.x, grill.y, grill.z, r, kind.key]);
  saveKnown();
}
function forget(grill) {
  const n = known().length;
  knownList = knownList.filter((k) => !(k[0] === grill.x && k[1] === grill.y && k[2] === grill.z));
  if (knownList.length !== n) saveKnown();
}
/** The known restaurant nearest to a place (Overworld only; of one kind, or of any): { grill, r, kind, far } or undefined. */
function nearestKnown(loc, within = Infinity, kind = undefined) {
  let best;
  for (const [x, y, z, r, key] of known()) {
    if (kind && whichKind(key) !== kind) continue;
    const far = Math.hypot(x + 0.5 - loc.x, z + 0.5 - loc.z);
    if (far <= within && (!best || far < best.far)) best = { grill: { x, y, z }, r, kind: whichKind(key), far };
  }
  return best;
}

// ---- where restaurant spots are planted (the same sum as in the feature rule: restaurants_gen.py) ----
const mod = (n, m) => ((n % m) + m) % m;
function scramble(a, b) {
  const t = (a * 311 + b * 127 + 29) % 509;
  const u = (t * t + a * 37 + b * 91) % 499;
  return (u * u + t * 7 + 3) % 487;
}
/** The one place in square gx, gz (squares are cell chunks wide) where a restaurant of this kind may stand. */
function spotOfCell(kind, gx, gz) {
  const { cell, edge, salt } = kind.spots;
  const v = scramble(mod(gx + salt[0], 512), mod(gz + salt[1], 512));
  const n = cell - 2 * edge;
  const cx = gx * cell + edge + (v % n);
  const cz = gz * cell + edge + (Math.floor(v / n) % n);
  return { x: cx * 16 + 8, z: cz * 16 + 8 };
}
/** The spots of the squares round a place, nearest first: [{ x, z, far }, ...] */
function spotsNear(kind, loc, reach = 1) {
  const wide = kind.spots.cell * 16;
  const gx = Math.floor(loc.x / wide);
  const gz = Math.floor(loc.z / wide);
  const out = [];
  for (let i = -reach; i <= reach; i++) {
    for (let j = -reach; j <= reach; j++) {
      const s = spotOfCell(kind, gx + i, gz + j);
      out.push({ ...s, far: Math.round(Math.hypot(s.x + 0.5 - loc.x, s.z + 0.5 - loc.z)) });
    }
  }
  return out.sort((a, b) => a.far - b.far);
}

// ---- looking at the ground ---------------------------------------------------------------
// plants and other small things a restaurant may be built over
const SOFT = /(leaves|short_grass|tall_grass|fern|flower|tulip|dandelion|poppy|orchid|allium|azure_bluet|daisy|lily_of_the_valley|lilac|peony|bush$|snow_layer|vine|leaf_litter|pink_petals|sapling|mushroom$|dry_grass|^ants:.*_(plant|tree)$)/;
// natural ground it may stand on, be dug into a little, or be propped up from
const GROUND = new Set(
  ["grass_block", "dirt", "coarse_dirt", "podzol", "mycelium", "dirt_with_roots", "moss_block", "mud", "sand", "red_sand", "gravel", "clay",
    "stone", "granite", "diorite", "andesite", "sandstone", "red_sandstone", "snow", "terracotta", "hardened_clay"].map((n) => "minecraft:" + n),
);
function kindOf(block) {
  if (!block) return "unloaded";
  if (block.isAir) return "air";
  if (block.isLiquid) return "liquid";
  const id = block.typeId;
  if (id in BY_SEED || SOFT.test(id)) return "soft";
  return GROUND.has(id) || id.endsWith("_terracotta") ? "ground" : "other";
}

/**
 * Can a restaurant stand at this site? strict = the rules for the wild (flat, not dug into a hill);
 * not strict = the rules for the "here" command (it digs and props up to three blocks).
 * -> { ok: true, fill: [columns to prop up] }  or  { ok: false, why: "water" | "blocked" | "bumpy" | "unloaded" }
 */
function survey(dim, site, strict) {
  const [w, d] = spanOf(site.kind, site.r);
  const [sx, sy, sz] = site.kind.plan.size;
  const g = site.y;
  const up = strict ? 1 : 3;
  const fronts = frontsOf(site).map((p) => keyOf({ x: p.x, y: 0, z: p.z }));
  const fill = [];
  let cols = 0, off = 0, ring = 0, ringHigh = 0;
  for (let x = site.x - 1; x <= site.x + w; x++) {
    for (let z = site.z - 1; z <= site.z + d; z++) {
      const inner = x >= site.x && x < site.x + w && z >= site.z && z < site.z + d;
      const front = fronts.includes(keyOf({ x, y: 0, z })); // the block outside the door, or outside the ant hole
      let h;
      for (let y = g + 4; y >= g - 3; y--) {
        const kind = kindOf(blockAt(dim, { x, y, z }));
        if (kind === "unloaded") return { ok: false, why: "unloaded" };
        if (kind === "liquid") return { ok: false, why: "water" };
        if (kind === "other") {
          if (inner || front) return { ok: false, why: "blocked" }; // a tree, or something somebody built
          h = y; // (next to the building it just counts as high ground)
          break;
        }
        if (kind === "ground") {
          h = y;
          break;
        }
      }
      if (inner) {
        cols++;
        if (h === undefined || h > g + up) return { ok: false, why: "bumpy" };
        if (h !== g) off++;
        if (h < g) fill.push({ x, z, h });
      } else {
        ring++;
        if (h !== undefined && h > g) ringHigh++;
        if (!strict) continue;
        if (h === undefined || h > g + 1 || (front && h !== g && h !== g - 1)) return { ok: false, why: "bumpy" };
      }
    }
  }
  if (strict && (off > cols * R.BUMPS || ringHigh > ring * R.BUMPS)) return { ok: false, why: "bumpy" };
  // room for the sign on the roof
  for (let ly = 5; ly < sy; ly++) {
    for (let lz = 0; lz < sz; lz++) {
      for (let lx = 0; lx < sx; lx++) {
        if (site.kind.plan.layers[ly][lz][lx] === " ") continue;
        const kind = kindOf(blockAt(dim, at(site, [lx, ly, lz])));
        if (kind === "unloaded") return { ok: false, why: "unloaded" };
        if (kind !== "air" && kind !== "soft") return { ok: false, why: kind === "liquid" ? "water" : "blocked" };
      }
    }
  }
  return { ok: true, fill };
}

// ---- building one ---------------------------------------------------------------------------
function setBlock(dim, p, perm) {
  try {
    dim.getBlock(p).setPermutation(perm);
    return true;
  } catch {
    return false;
  }
}

/** Write on the signs of a restaurant (and wax them, so nobody scribbles on them). Returns how many could not be written. */
function writeSigns(dim, site) {
  let missing = 0;
  for (const [lx, ly, lz, text] of site.kind.plan.signs ?? []) {
    try {
      const sign = dim.getBlock(at(site, [lx, ly, lz])).getComponent("minecraft:sign");
      sign.setText(text);
      sign.setWaxed(true);
    } catch {
      missing++;
    }
  }
  return missing;
}

/** Build the restaurant (the site was surveyed first). Returns where its grill is. */
function build(dim, site, look) {
  const plan = site.kind.plan;
  const [sx, sy, sz] = plan.size;
  const perms = {};
  for (const [ch, [id, states, turned]] of Object.entries(plan.legend)) {
    // a block that points one way (a bed, a ladder, a sign) is turned with the building: [state, values for S/W/N/E, side]
    const all = turned ? { ...states, [turned[0]]: turned[1][(turned[2] + site.r) % 4] } : states;
    perms[ch] = BlockPermutation.resolve(id, all);
  }
  perms.X = BlockPermutation.resolve(site.kind.grill, { "ants:rot": site.r });
  const bricks = BlockPermutation.resolve(plan.prop ?? "minecraft:stone_bricks");
  const air = BlockPermutation.resolve("minecraft:air");
  // prop up the floor where the ground dips
  for (const f of look.fill) for (let y = site.y - 1; y > f.h; y--) setBlock(dim, { x: f.x, y, z: f.z }, bricks);
  let missing = 0;
  for (let ly = 0; ly < sy; ly++) {
    for (let lz = 0; lz < sz; lz++) {
      for (let lx = 0; lx < sx; lx++) {
        const ch = plan.layers[ly][lz][lx];
        if (ch !== " " && !setBlock(dim, at(site, [lx, ly, lz]), perms[ch])) missing++;
      }
    }
  }
  // a clear step outside the door and outside the ant hole
  for (const { x, z } of frontsOf(site)) {
    for (const y of [site.y + 1, site.y + 2]) if (kindOf(blockAt(dim, { x, y, z })) !== "air") setBlock(dim, { x, y, z }, air);
    const under = kindOf(blockAt(dim, { x, y: site.y, z }));
    if (under === "air" || under === "soft") setBlock(dim, { x, y: site.y, z }, bricks);
  }
  if (writeSigns(dim, site)) later(5, () => writeSigns(dim, site)); // (a sign that was only just put up may not take words yet)
  if (missing) console.warn(`[ants] restaurant at ${keyOf(site)}: ${missing} blocks could not be placed`);
  const grill = grillOf(site);
  if (dim.id === OVERWORLD) remember(grill, site.r, site.kind);
  const block = blockAt(dim, grill);
  if (block?.typeId === site.kind.grill) ensureCook(block);
  return grill;
}

/** Take a restaurant away again: the building becomes air, its floor grass, and the cook leaves. */
function unbuild(dim, site) {
  const [sx, sy, sz] = site.kind.plan.size;
  const air = BlockPermutation.resolve("minecraft:air");
  const grass = BlockPermutation.resolve("minecraft:grass_block");
  const grill = grillOf(site);
  for (const cook of dim.getEntities({ type: COOK, location: cookSpot(site), maxDistance: 12 })) {
    const home = homeOf(cook);
    if (home && keyOf(home) === keyOf(grill)) cook.remove();
  }
  for (let ly = sy - 1; ly >= 0; ly--) {
    for (let lz = 0; lz < sz; lz++) {
      for (let lx = 0; lx < sx; lx++) {
        if (site.kind.plan.layers[ly][lz][lx] !== " ") setBlock(dim, at(site, [lx, ly, lz]), ly === 0 ? grass : air);
      }
    }
  }
  forget(grill);
}

// ---- restaurant spots: the game plants them, we turn them into restaurants ----------------------
function note(kind, x, z, did) {
  buildLog.push({ x, z, did, kind: kind.key });
  if (buildLog.length > 30) buildLog.shift();
}

/** The level of the ground at x, z, looking a few blocks up and down from y: a number, "unloaded", or undefined (no plain ground). */
function groundAt(dim, x, y, z) {
  for (let yy = y + 3; yy >= y - 4; yy--) {
    const kind = kindOf(blockAt(dim, { x, y: yy, z }));
    if (kind === "unloaded") return kind;
    if (kind === "ground") return yy;
    if (kind !== "air" && kind !== "soft") return undefined;
  }
  return undefined;
}

// a spot may shift its restaurant a few blocks to find flat ground: right over the spot first, then these
const SHIFTS = [[0, 0], [5, 0], [-5, 0], [0, 5], [0, -5]];

/** A restaurant spot wakes up: build the restaurant here if the ground allows, and take the spot away. */
function wakeSeed(block) {
  const kind = BY_SEED[block?.typeId];
  if (!kind) return;
  const dim = block.dimension;
  const s = block.location;
  if (dim.id === OVERWORLD && nearestKnown(s, R.NEIGHBOUR)) {
    block.setType("minecraft:air"); // another spot of this chunk already became the restaurant
    note(kind, s.x, s.z, "taken");
    return;
  }
  let did = "bumpy", wait = false;
  const firstTurn = Math.floor(Math.random() * 4); // which way it faces: by chance, or whichever way fits
  for (const [sx, sz] of SHIFTS) {
    const g = groundAt(dim, s.x + sx, s.y - 1, s.z + sz);
    if (g === "unloaded") wait = true;
    if (typeof g !== "number") continue;
    for (let i = 0; i < 4; i++) {
      const r = (firstTurn + i) % 4;
      const [w, d] = spanOf(kind, r);
      const site = { x: s.x + sx - Math.floor(w / 2), y: g, z: s.z + sz - Math.floor(d / 2), r, kind };
      const look = survey(dim, site, true);
      if (look.ok) {
        block.setType("minecraft:air");
        build(dim, site, look);
        note(kind, s.x, s.z, "built");
        return;
      }
      if (look.why === "unloaded") wait = true;
      else if (did === "bumpy") did = look.why; // (remember water or a tree rather than plain bumpiness)
    }
  }
  if (wait) return; // part of the land round it is not loaded yet: try again later
  block.setType("minecraft:air");
  note(kind, s.x, s.z, did);
}

// ---- the cook -----------------------------------------------------------------------------
function homeOf(cook) {
  try {
    const h = JSON.parse(cook.getDynamicProperty("ants:home"));
    return typeof h?.x === "number" ? h : undefined; // { x, y, z, r }: its grill, and how the restaurant is turned (+ kind, unless a Burger Bar)
  } catch {
    return undefined;
  }
}
/** The site of the restaurant a cook belongs to (from what homeOf gave). */
const siteOfHome = (home) => siteFromGrill(home, home.r, whichKind(home.kind));
function face(cook, target) {
  try {
    cook.teleport(cook.location, { facingLocation: target });
  } catch {}
}
// ---- bedtime --------------------------------------------------------------------------------
const sleeping = new Map(); // cook id -> true/false (what the script last set; the property reaches the game a tick later)
const grumpy = new Map(); // cook id -> the tick until which it stays up (somebody woke it)
const looksOn = new Set(); // cooks told "ants:wake" once since the world opened (cooks from before bedtime came in lack it)
const lastWoke = new Map(); // player id -> { tick, line } (for the debug dump)
const ZZZ = "§7Z z z";
/** The name over a cook: nothing (or its own name: "Billy Bob") while it is up, "Z z z" after it while it sleeps. */
const tagOf = (kind, sleeps) => (!sleeps ? kind.cookName : kind.cookName ? `${kind.cookName} ${ZZZ}` : ZZZ);

function isNight() {
  const t = world.getTimeOfDay();
  return R.BEDTIME < R.WAKEUP ? t >= R.BEDTIME && t < R.WAKEUP : t >= R.BEDTIME || t < R.WAKEUP;
}
/** The cook's bed (the pillow end), if this restaurant has one. (Restaurants built before the staff room came in have none.) */
function bedOf(dim, site) {
  const head = blockAt(dim, at(site, site.kind.plan.bed));
  return head?.typeId === "minecraft:bed" ? head : undefined;
}
function asleep(cook) {
  if (sleeping.has(cook.id)) return sleeping.get(cook.id);
  try {
    return cook.getProperty("ants:sleep") === true;
  } catch {
    return false;
  }
}
function setAsleep(cook, on, kind) {
  const was = asleep(cook);
  sleeping.set(cook.id, on);
  if (was !== on || !looksOn.has(cook.id)) {
    looksOn.add(cook.id);
    try {
      cook.setProperty("ants:sleep", on);
      cook.triggerEvent(on ? "ants:sleep" : "ants:wake"); // (looking round stops in bed, so it lies still)
    } catch {}
  }
  if (was !== on) {
    try {
      // (a cook somebody gave another name keeps it)
      if (cook.nameTag === tagOf(kind, !on)) cook.nameTag = tagOf(kind, on);
    } catch {}
  }
}
const yawTo = (from, to) => (Math.atan2(-(to.x - from.x), to.z - from.z) * 180) / Math.PI;
const turnGap = (a, b) => Math.abs((((a - b) % 360) + 540) % 360 - 180);

/** Off to bed at night, back to its post by day (or when something moved it). */
function leash(cook, site) {
  const bed = isNight() && system.currentTick >= (grumpy.get(cook.id) ?? 0) && bedOf(cook.dimension, site);
  setAsleep(cook, !!bed, site.kind);
  const spot = bed ? atPoint(site, site.kind.plan.sleep.at) : cookSpot(site);
  const look = bed ? atPoint(site, site.kind.plan.sleep.face) : doorOut(site);
  const far = Math.hypot(cook.location.x - spot.x, cook.location.y - spot.y, cook.location.z - spot.z);
  if (far > (bed ? 0.3 : 0.75) || (bed && turnGap(cook.getRotation().y, yawTo(spot, look)) > 10)) {
    cook.teleport(spot, { facingLocation: look });
  }
}

/** Somebody walked right up to the sleeping cook: it wakes, goes back down to the grill and stays up a while. */
function wakeCook(cook, site, player) {
  grumpy.set(cook.id, system.currentTick + R.GRUMPY * 20);
  leash(cook, site);
  const times = (player.getDynamicProperty("ants:woke_cook") ?? 0) + 1;
  player.setDynamicProperty("ants:woke_cook", times);
  const lines = saysOf(site.kind).woken;
  const line = lines[(times - 1) % lines.length];
  const who = cookName(site.kind, false);
  say(player, `§6${line}§r` + (times === 1 ? ` You woke ${who}! Crouch when you tiptoe past a sleeping cook.` : ` ${cookName(site.kind)} is up again!`));
  bar(player, `§6${line}§r`);
  sound(cook, "mob.villager.haggle");
  lastWoke.set(player.id, { tick: system.currentTick, line });
}
/** Every grill has exactly one cook, standing at its post. Returns the cook. */
function ensureCook(grillBlock) {
  const kind = BY_GRILL[grillBlock.typeId];
  if (!kind) return undefined;
  const dim = grillBlock.dimension;
  const grill = grillBlock.location;
  const r = grillBlock.permutation.getState("ants:rot") ?? 0;
  const site = siteFromGrill(grill, r, kind);
  const spot = cookSpot(site);
  const mine = dim.getEntities({ type: COOK, location: spot, maxDistance: 12 }).filter((c) => {
    const home = homeOf(c);
    return home && keyOf(home) === keyOf(grill);
  });
  for (const extra of mine.slice(1)) extra.remove();
  let cook = mine[0];
  if (cook) {
    leash(cook, site);
    return cook;
  }
  cook = dim.spawnEntity(COOK, spot);
  const home = { x: grill.x, y: grill.y, z: grill.z, r };
  if (kind !== FIRST_KIND) home.kind = kind.key;
  cook.setDynamicProperty("ants:home", JSON.stringify(home));
  if (kind.look) cook.setProperty("ants:look", kind.look); // (its clothes: Billy Bob's straw hat and beard)
  if (kind.cookName) cook.nameTag = kind.cookName;
  face(cook, doorOut(site));
  leash(cook, site); // (at night: straight to bed)
  return cook;
}

/** Can this cook see this player right now? (near enough - sneaking players must be much nearer - and nothing in between) */
function sees(cook, player) {
  if (asleep(cook)) return false;
  const reach = player.isSneaking ? R.SNEAK_SEE : R.SEE;
  if (flatDist(cook.location, player.location) > reach) return false;
  const eye = { x: cook.location.x, y: cook.location.y + 1.6, z: cook.location.z };
  const body = { x: player.location.x, y: player.location.y + (isAnt(player) ? 0.2 : 0.9), z: player.location.z };
  const to = { x: body.x - eye.x, y: body.y - eye.y, z: body.z - eye.z };
  const far = Math.hypot(to.x, to.y, to.z);
  if (far < 0.5) return true;
  const dir = { x: to.x / far, y: to.y / far, z: to.z / far };
  let hit;
  try {
    // (the ray can miss a block well inside maxDistance - measured for Santa's elves, scripts/santa.js clearLine -
    // so cast far past the ant and measure WHERE it met the first block)
    hit = cook.dimension.getBlockFromRay(eye, dir, { maxDistance: far * 2 + 8, includePassableBlocks: false, includeLiquidBlocks: false });
  } catch {
    return false;
  }
  if (!hit) return true;
  // (faceLocation.y on the top of a full block reads 0, measured: that is 1)
  const fy = hit.face === "Up" && hit.faceLocation.y === 0 ? 1 : hit.faceLocation.y;
  const p = { x: hit.block.location.x + hit.faceLocation.x, y: hit.block.location.y + fy, z: hit.block.location.z + hit.faceLocation.z };
  return Math.hypot(p.x - eye.x, p.y - eye.y, p.z - eye.z) >= far - 0.3; // (the floor right under the ant does not count)
}

const covered = new Map(); // "dimension|x,y,z" of a tray with a lid on -> the tick the lid comes off
const coverKey = (block) => `${block.dimension.id}|${keyOf(block.location)}`;
function cover(tray) {
  tray.setPermutation(tray.permutation.withState("ants:lid", 1));
  covered.set(coverKey(tray), system.currentTick + R.COVER * 20);
}

const watch = new Map(); // player id -> { cook: its id, since: tick }: the cook is looking at them
const calm = new Map(); // player id -> the tick until which the cook has had its say

/** "Shoo, ant!" - a line, a little push toward the door, and a lid on the tray they were after. Never any damage. */
function shoo(cook, player, site, tray) {
  const now = system.currentTick;
  calm.set(player.id, now + R.CALM * 20);
  watch.delete(player.id);
  const times = (player.getDynamicProperty("ants:shooed") ?? 0) + 1;
  player.setDynamicProperty("ants:shooed", times);
  const lines = isAnt(player) ? saysOf(site.kind).shoo : saysOf(site.kind).shooHuman;
  const line = lines[(times - 1) % lines.length];
  say(player, `§6${line}§r` + (times === 1 ? ` ${cookName(site.kind)} saw you! Crouch to sneak past, and hide behind the counter.` : ""));
  bar(player, `§6${line}§r`);
  face(cook, player.location);
  sound(cook, "mob.villager.no");
  try {
    cook.setProperty("ants:shoo", true);
    later(40, () => cook.setProperty("ants:shoo", false));
  } catch {}
  // the push
  const out = doorOut(site, 2.5);
  let dx = out.x - player.location.x, dz = out.z - player.location.z;
  const far = Math.hypot(dx, dz);
  if (far < 0.5) [dx, dz] = [OUT[site.r].x, OUT[site.r].z];
  else [dx, dz] = [dx / far, dz / far];
  if (R.PUSH > 0) {
    try {
      player.applyKnockback({ x: dx * R.PUSH, z: dz * R.PUSH }, R.PUSH_UP);
    } catch {}
  }
  // the lid: on the tray they tapped, or else on the nearest one (a tray they are looking at counts as a block nearer)
  let target = tray && tray.typeId in BY_BLOCK ? tray : undefined;
  if (!target) {
    const look = flatLook(player);
    let best = Infinity;
    for (const t of trayBlocks(player.dimension, site)) {
      const to = { x: t.location.x + 0.5 - player.location.x, y: t.location.y - player.location.y, z: t.location.z + 0.5 - player.location.z };
      const d = Math.hypot(to.x, to.y, to.z);
      if (d > R.COVER_NEAR) continue;
      const score = d - (to.x * look.x + to.z * look.z) / (Math.hypot(to.x, to.z) || 1);
      if (score < best) [best, target] = [score, t];
    }
  }
  if (target) cover(target);
  lastShoo.set(player.id, { tick: now, line, tray: target ? target.location : null });
}

/** The cook (and its site) that looks after this block, if there is one. */
function guardOf(block) {
  for (const cook of block.dimension.getEntities({ type: COOK, location: block.location, maxDistance: 14 })) {
    const home = homeOf(cook);
    if (!home) continue;
    const site = siteOfHome(home);
    if (inside(site, { x: block.location.x + 0.5, y: block.location.y, z: block.location.z + 0.5 })) return { cook, site };
  }
  return undefined;
}

// the cook keeps an eye on every player in its restaurant
system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    try {
      const dim = player.dimension;
      let seenBy;
      for (const cook of dim.getEntities({ type: COOK, location: player.location, maxDistance: 16 })) {
        const home = homeOf(cook);
        if (!home) continue; // (a cook somebody summoned: it just stands there)
        const site = siteOfHome(home);
        const grill = blockAt(dim, home);
        if (grill && grill.typeId !== site.kind.grill) {
          cook.remove(); // its grill is gone, so its restaurant is too
          forget(home);
          continue;
        }
        leash(cook, site);
        if (asleep(cook) && guarded(player) && !player.isSneaking && Math.hypot(cook.location.x - player.location.x,
          cook.location.y - player.location.y, cook.location.z - player.location.z) <= R.WAKE_NEAR) {
          wakeCook(cook, site, player);
          continue;
        }
        if (!seenBy && guarded(player) && inside(site, player.location) && sees(cook, player)) seenBy = { cook, site };
      }
      if (!seenBy) {
        watch.delete(player.id);
        continue;
      }
      if (now < (calm.get(player.id) ?? 0)) continue;
      const w = watch.get(player.id);
      if (!w || w.cook !== seenBy.cook.id) {
        watch.set(player.id, { cook: seenBy.cook.id, since: now });
        face(seenBy.cook, player.location);
        bar(player, `§e${cookName(seenBy.site.kind)} is looking your way!§r Crouch or hide!`);
      } else if (now - w.since >= R.WARN * 20) {
        shoo(seenBy.cook, player, seenBy.site);
      }
    } catch (e) {
      console.warn(`[ants] cook watch failed: ${e}`);
    }
  }
}, 5);

// ---- pinching food, pouring soda -------------------------------------------------------------
function takeFood(player, block, kind) {
  const tray = BY_BLOCK[block.typeId];
  if (block.permutation.getState("ants:lid") === 1) {
    bar(player, "§7The cook put a lid on this tray. It comes off in a little while.");
    return;
  }
  if (block.permutation.getState("ants:food") !== 1) {
    bar(player, "§7This tray is empty. The cook will fill it up again soon.");
    return;
  }
  const n = between(tray.take);
  block.setPermutation(block.permutation.withState("ants:food", 0));
  give(player, tray.meal, n);
  lastTook.set(player.id, { item: tray.meal, n });
  sound(player, "random.pop", { pitch: 1.2 });
  const times = (player.getDynamicProperty("ants:pinched") ?? 0) + 1;
  const tails = saysOf(kind).pinched;
  bar(player, `§aYou pinched ${n > 1 ? `${n} x ` : "a "}${tray.name}!§r ${tails[(times - 1) % tails.length]}`);
  player.setDynamicProperty("ants:pinched", times);
  if (times === 1) say(player, "§6Yum!§r Tap or bite the other trays too. Each tray fills up again after a few minutes.");
  if (kind.first) first(player, kind.first); // (Ant Points, once: tools/ants/shop.py FIRSTS)
}

function pour(player, block) {
  let drink;
  try {
    drink = sodaSource?.(player);
  } catch (e) {
    console.warn(`[ants] soda source failed: ${e}`);
  }
  if (typeof drink !== "string") {
    const line = "§bThe soda machine only pours for ants whose colony has a Drink Room.§r";
    say(player, line);
    bar(player, line);
    return;
  }
  if (block.permutation.getState("ants:full") !== 1) {
    bar(player, "§7The soda machine is fizzing up again. Try in a little while.");
    return;
  }
  block.setPermutation(block.permutation.withState("ants:full", 0));
  give(player, drink, 1);
  lastTook.set(player.id, { item: drink, n: 1 });
  sound(player, "random.fizz", { volume: 0.5, pitch: 1.4 });
  bar(player, "§bFizz!§r The soda machine poured you a drink.");
}

const lastUse = new Map(); // player id -> tick (a tap and a bite in the same moment count once)
function useThing(player, block) {
  const now = system.currentTick;
  if (now - (lastUse.get(player.id) ?? -99) < 4) return;
  lastUse.set(player.id, now);
  const guard = guardOf(block);
  if (guard && guarded(player)) {
    if (sees(guard.cook, player)) {
      shoo(guard.cook, player, guard.site, block);
      return;
    }
    if (now < (calm.get(player.id) ?? 0)) {
      bar(player, `§e${cookName(guard.site.kind)} is still watching.§r Wait a moment!`);
      return;
    }
  }
  if (block.typeId === SODA) pour(player, block);
  else takeFood(player, block, guard?.site.kind ?? FIRST_KIND);
}
const isOurs = (block) => block && (block.typeId in BY_BLOCK || block.typeId === SODA);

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
      console.warn(`[ants] tray tap failed: ${e}`);
    }
  });
});
// ...or biting (trays and the machine never break, so a bite just takes the food)
world.afterEvents.entityHitBlock.subscribe((ev) => {
  if (ev.damagingEntity?.typeId !== "minecraft:player" || !isOurs(ev.hitBlock)) return;
  try {
    useThing(ev.damagingEntity, ev.hitBlock);
  } catch (e) {
    console.warn(`[ants] tray bite failed: ${e}`);
  }
});

// an ant that has eaten one of a restaurant's own foods (a normal-sized shrimp...) is told how HUGE it was
world.afterEvents.itemCompleteUse.subscribe((ev) => {
  try {
    const line = eatLines.get(ev.itemStack?.typeId);
    if (!line || ev.source?.typeId !== "minecraft:player" || !isAnt(ev.source)) return;
    bar(ev.source, `§d${line}§r`);
    lastAte.set(ev.source.id, line);
  } catch {}
});

// ---- the blocks' own clocks -------------------------------------------------------------------
system.beforeEvents.startup.subscribe((ev) => {
  const reg = ev.blockComponentRegistry;
  reg.registerCustomComponent("ants:food_tray", {
    onTick: ({ block }) => {
      try {
        let perm = block.permutation;
        if (perm.getState("ants:lid") === 1) {
          const until = covered.get(coverKey(block));
          if (until === undefined || system.currentTick >= until) {
            covered.delete(coverKey(block));
            perm = perm.withState("ants:lid", 0);
          }
        }
        if (perm.getState("ants:food") !== 1 && Math.random() < CHECK / Math.max(CHECK, R.REFILL)) perm = perm.withState("ants:food", 1);
        if (perm !== block.permutation) block.setPermutation(perm);
      } catch {}
    },
  });
  reg.registerCustomComponent("ants:soda_machine", {
    onTick: ({ block }) => {
      try {
        if (block.permutation.getState("ants:full") !== 1 && Math.random() < CHECK / Math.max(CHECK, R.SODA_REFILL)) {
          block.setPermutation(block.permutation.withState("ants:full", 1));
        }
      } catch {}
    },
  });
  // (every kind's grill - the Burger Bar's grill, Billy Bob's fryer - has this one)
  reg.registerCustomComponent("ants:kitchen_grill", {
    onTick: ({ block }) => {
      try {
        ensureCook(block);
      } catch {}
    },
  });
  // (...and every kind's restaurant spot this one)
  reg.registerCustomComponent("ants:restaurant_seed", {
    onTick: ({ block }) => {
      try {
        wakeSeed(block);
      } catch (e) {
        console.warn(`[ants] restaurant spot failed: ${e}`);
      }
    },
  });
});

// A block's own clock does not always start in land the game has only just made, so every few seconds:
// wake the restaurant spots near players, make sure nearby grills have their cook, and let players
// who come close know that there is a restaurant about.
const looked = new Map(); // kind and chosen chunk -> the tick it was last searched for restaurant spots
const smelled = new Map(); // player id -> Set of restaurants they have been told about
system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      const dim = player.dimension;
      if (dim.id !== OVERWORLD) continue;
      const loc = player.location;
      for (const kind of KINDS) {
        for (const spot of spotsNear(kind, loc)) {
          const key = kind === FIRST_KIND ? `${spot.x},${spot.z}` : `${kind.key}|${spot.x},${spot.z}`;
          if (spot.far > R.WAKE || system.currentTick - (looked.get(key) ?? -9999) < 300) continue;
          if (!blockAt(dim, { x: spot.x, y: 64, z: spot.z })) continue; // not loaded yet
          looked.set(key, system.currentTick);
          const chunk = new BlockVolume({ x: spot.x - 8, y: -64, z: spot.z - 8 }, { x: spot.x + 7, y: 319, z: spot.z + 7 });
          for (const p of [...dim.getBlocks(chunk, { includeTypes: [kind.seed] }, true).getBlockLocationIterator()]) wakeSeed(blockAt(dim, p));
        }
      }
      const told = smelled.get(player.id) ?? new Set();
      smelled.set(player.id, told);
      for (const [x, y, z, , kindKey] of [...known()]) {
        const kind = whichKind(kindKey);
        const far = Math.hypot(x + 0.5 - loc.x, z + 0.5 - loc.z);
        const key = keyOf({ x, y, z });
        if (far > R.SMELL + 24) told.delete(key);
        if (far > R.SMELL) continue;
        const grill = blockAt(dim, { x, y, z });
        if (grill && grill.typeId !== kind.grill) {
          forget({ x, y, z }); // somebody took it down
          continue;
        }
        if (grill && far <= 32) ensureCook(grill);
        if (told.has(key)) continue;
        told.add(key);
        if (far > 12) {
          const says = saysOf(kind);
          say(player, `§6${says.smell}§r There is a ${kind.short} ${whereText(player, { x, z })}. ${says.come}`);
          try {
            player.playSound("random.orb", { pitch: 0.7 });
          } catch {}
        }
      }
    } catch (e) {
      console.warn(`[ants] restaurant look-out failed: ${e}`);
    }
  }
}, 60);

// ---- the Ant Guide page ---------------------------------------------------------------------------
/** A second page: the foods a kind of restaurant brings with it, and how to make them at home. */
async function menuPage(player, kind) {
  const lines = [`Everything at ${kind.short} is made from §l${kind.meals[0].name}§r. Pinch some from the trays and cook at home:`, ""];
  for (const m of kind.meals) {
    const how = m.madeFrom.length ? `Craft: ${m.madeFrom.join(" + ")}${m.makes > 1 ? ` (makes ${m.makes})` : ""}.` : `Pinch it at ${kind.short}.`;
    lines.push(`§l${m.name}§r - worth ${m.food} food. ${how}`);
  }
  await new ActionFormData().title(`${kind.short} menu`).body(lines.join("\n")).button("OK").show(player);
}

async function guidePage(player) {
  const here = player.dimension.id === OVERWORLD;
  const lines = [];
  for (const kind of KINDS) {
    const near = here ? nearestKnown(player.location, Infinity, kind) : undefined;
    if (near) lines.push(`§6The nearest ${kind.short}§r is ${whereText(player, near.grill)}.`);
    else if (kind === FIRST_KIND) lines.push(`Out in the world there are little restaurants: ${saysOf(kind).sign}. (They only come up in new land.)`);
    else lines.push(`§6${kind.name}§r: ${saysOf(kind).sign}.`);
  }
  const withMenu = KINDS.filter((k) => k.meals.length);
  const form = new ActionFormData()
    .title("Fast food")
    .body(
      [
        ...lines,
        "",
        "§lSneak in§r through the door, or through the ant hole in the back wall.",
        "§lPinch food:§r tap or bite a tray. It fills up again after a few minutes.",
        "§lMind the cook!§r If the cook sees you, it shoos you out and puts a lid on the tray. That never hurts.",
        `§lCrouch§r to sneak: walking, the cook sees you from ${R.SEE} blocks away; sneaking, only from ${R.SNEAK_SEE}. It cannot see through the counter, a table or a wall.`,
        "§lAt night§r the cook goes up the ladder to bed and sleeps, so the trays are all yours. Tiptoe (crouch) near the bed, or the cook wakes up!",
        "§lSoda:§r the soda machine pours a drink for ants whose colony has a Drink Room.",
        "§cBedbugs§r live in the beds (here and in villages) and crawl out to bite, mostly at night.",
        ...KINDS.filter((k) => SAYS[k.key]?.guide).flatMap((k) => ["", SAYS[k.key].guide]),
      ].join("\n"),
    )
    .button("OK");
  for (const kind of withMenu) form.button(`${kind.short} menu`, `textures/ants/items/${kind.meals[0].id.split(":")[1]}`);
  const answer = await form.show(player);
  const picked = withMenu[(answer.selection ?? 0) - 1];
  if (!answer.canceled && picked) await menuPage(player, picked);
}

addGuideButton({
  label: "Fast food",
  icon: "textures/ants/items/chef_hat",
  run: (player) => guidePage(player).catch((e) => console.warn(`[ants] fast food page failed: ${e}`)),
});

// ---- commands ---------------------------------------------------------------------------------------
// /scriptevent ants:restaurant here         build a Burger Bar right in front of you (the door faces you)
// /scriptevent ants:restaurant here shrimp  ...or another kind: Billy Bob's Normal-Sized Shrimp
// /scriptevent ants:restaurant find         which way to the nearest one of every kind (or where new land might have one)
// /scriptevent ants:restaurant fill         fill every tray and the soda machine of the one you are in (lids off)
// /scriptevent ants:restaurant remove       take the one you are standing in or next to away again
const WHY = {
  water: "§eThere is water (or lava) in the way.§r Try a dry, flat spot.",
  blocked: "§eSomething is in the way: a tree, or something somebody built.§r Try an open spot.",
  bumpy: "§eThe ground is too bumpy here.§r Try a flatter spot.",
  unloaded: "§eThat part of the world is not ready yet.§r Try again in a moment.",
};

/** The site of a restaurant in front of the player, its door facing them. */
function siteAhead(player, kind) {
  const look = flatLook(player);
  const d = Math.abs(look.x) > Math.abs(look.z) ? { x: Math.sign(look.x), z: 0 } : { x: 0, z: Math.sign(look.z) || 1 };
  const r = OUT.findIndex((o) => o.x === -d.x && o.z === -d.z);
  const dim = player.dimension;
  const px = Math.floor(player.location.x), pz = Math.floor(player.location.z);
  let g = Math.floor(player.location.y + 0.01) - 1;
  for (let i = 0; i < 4 && kindOf(blockAt(dim, { x: px, y: g, z: pz })) !== "ground"; i++) g--;
  const [dx, dz] = turn(kind, r, kind.plan.door[0], kind.plan.door[2]);
  return { x: px + d.x * 3 - dx, y: g, z: pz + d.z * 3 - dz, r, kind };
}
/** The restaurant the player is in or next to: its site, or undefined. */
function siteNear(player, within = 24) {
  const dim = player.dimension;
  for (const cook of dim.getEntities({ type: COOK, location: player.location, maxDistance: within, closest: 1 })) {
    const home = homeOf(cook);
    if (home) return siteOfHome(home);
  }
  const near = dim.id === OVERWORLD ? nearestKnown(player.location, within) : undefined;
  return near ? siteFromGrill(near.grill, near.r, near.kind) : undefined;
}

addCommand("restaurant", (player, words) => {
  const dim = player.dimension;
  if (words[0] === "here") {
    const kind = words[1] ? BY_KEY[words[1]] : FIRST_KIND;
    if (!kind) {
      tell(player, `restaurant here: no kind called "${words[1]}". The kinds: ${KINDS.map((k) => k.key).join(", ")}`);
      return;
    }
    const site = siteAhead(player, kind);
    const look = survey(dim, site, false);
    if (!look.ok) {
      say(player, WHY[look.why]);
      return;
    }
    const grill = build(dim, site, look);
    (smelled.get(player.id) ?? smelled.set(player.id, new Set()).get(player.id)).add(keyOf(grill));
    say(player, `§6A ${kind.short}!§r The door is right in front of you. ${saysOf(kind).come}`);
  } else if (words[0] === "find") {
    const lines = [];
    for (const kind of KINDS) {
      const near = dim.id === OVERWORLD ? nearestKnown(player.location, Infinity, kind) : undefined;
      if (near) {
        lines.push(`The nearest ${kind.short} is ${whereText(player, near.grill)} (x ${near.grill.x}, z ${near.grill.z}).`);
      } else {
        const spots = spotsNear(kind, player.location).slice(0, 3).map((s) => `x ${s.x}, z ${s.z}`).join("; ");
        const here = kind === FIRST_KIND ? "here" : `here ${kind.key}`;
        lines.push(`No ${kind.short} found yet. They only come up in new land, on flat dry ground. Places where one MAY stand (most do not have one): ${spots}. Or build one: /scriptevent ants:restaurant ${here}`);
      }
    }
    say(player, lines.join("\n"));
  } else if (words[0] === "fill" || words[0] === "remove") {
    const site = siteNear(player);
    if (!site) {
      say(player, `There is no ${FIRST_KIND.short} right here.`);
    } else if (words[0] === "remove") {
      unbuild(dim, site);
      say(player, `The ${site.kind.short} is gone.`);
    } else {
      for (const t of trayBlocks(dim, site)) t.setPermutation(BlockPermutation.resolve(t.typeId, { "ants:food": 1, "ants:lid": 0 }));
      const soda = site.kind.plan.soda ? blockAt(dim, at(site, site.kind.plan.soda)) : undefined;
      if (soda?.typeId === SODA) soda.setPermutation(BlockPermutation.resolve(SODA, { "ants:full": 1 }));
      say(player, "Every tray is full again.");
    }
  } else {
    tell(player, "restaurant: here [kind] | find | fill | remove");
  }
});

// for tests:
// /scriptevent ants:debug restset REFILL 5     change one of the R numbers above until the world is closed
// /scriptevent ants:debug soda honey         stand in for the Drink Room: the soda machine gives honey bottles
//                         soda none          ...a Drink Room source that says "this colony has none";  soda off = no source at all
// (not "rset": that one is the raids' R block, scripts/raids.js)
addDebugCommand("restset", (player, words) => {
  if (words[0] in R && Number.isFinite(Number(words[1]))) R[words[0]] = Number(words[1]);
});
addDebugCommand("soda", (player, words) => {
  if (words[0] === "honey") offerSoda(() => "minecraft:honey_bottle");
  else if (words[0] === "none") offerSoda(() => undefined);
  else offerSoda(undefined);
});

addDebug("restaurants", (player) => {
  const now = system.currentTick;
  const dim = player.dimension;
  const cook = dim.getEntities({ type: COOK, location: player.location, maxDistance: 24, closest: 1 })[0];
  const home = cook && homeOf(cook);
  const site = home && siteOfHome(home);
  const plan = site?.kind.plan;
  const round = (n) => Math.round(n * 100) / 100;
  const near = dim.id === OVERWORLD ? nearestKnown(player.location) : undefined;
  const signText = (p) => {
    try {
      return blockAt(dim, p)?.getComponent("minecraft:sign")?.getText() ?? null;
    } catch {
      return null;
    }
  };
  return {
    R,
    soda: sodaSource ? "on" : "off",
    known: known().length,
    nearest: near ? { grill: near.grill, r: near.r, far: near.far, kind: near.kind.key } : null,
    spots: spotsNear(FIRST_KIND, player.location).slice(0, 4),
    // the other kinds: where their spots are, and how many of them this world knows
    kinds: Object.fromEntries(KINDS.slice(1).map((k) => [k.key, { spots: spotsNear(k, player.location).slice(0, 4), known: known().filter((row) => row[4] === k.key).length }])),
    log: buildLog.slice(-12),
    said: lastSaid.get(player.id) ?? null,
    bar: lastBar.get(player.id) ?? null,
    shoo: lastShoo.get(player.id) ?? null,
    shooed: player.getDynamicProperty("ants:shooed") ?? 0,
    took: lastTook.get(player.id) ?? null,
    ate: lastAte.get(player.id) ?? null,
    watched: watch.has(player.id),
    calm: Math.max(0, (calm.get(player.id) ?? 0) - now),
    night: isNight(),
    woke: lastWoke.get(player.id) ?? null,
    cook: cook
      ? { id: cook.id, at: [round(cook.location.x), round(cook.location.y), round(cook.location.z)], home: home ?? null, far: round(flatDist(cook.location, player.location)),
          sees: sees(cook, player), inside: site ? inside(site, player.location) : false, asleep: asleep(cook),
          yaw: round(cook.getRotation().y), grumpy: Math.max(0, (grumpy.get(cook.id) ?? 0) - now), tag: cook.nameTag, look: cook.getProperty("ants:look") ?? 0 }
      : null,
    site: site
      ? { x: site.x, y: site.y, z: site.z, r: site.r, kind: site.kind.key, door: doorOut(site, 0), trays: plan.trays.map((t) => at(site, t)),
          soda: plan.soda ? at(site, plan.soda) : null, hole: at(site, plan.hole), post: cookSpot(site),
          beds: plan.beds.map((b) => at(site, b)), bed: !!bedOf(dim, site), sleep: atPoint(site, plan.sleep.at), sleepFace: atPoint(site, plan.sleep.face),
          signs: (plan.signs ?? []).map(([lx, ly, lz]) => signText(at(site, [lx, ly, lz]))) }
      : null,
  };
});
