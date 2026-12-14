// Rich Guy's Mansion: a rare, huge manor with five floors - and the Rich Guy at the top.
//
// THE HOUSE: dark wood on a stone ground floor, 45 blocks wide, 33 deep and five floors high, with a
// kitchen, a dining hall, a library, bedrooms, an indoor garden, a toy room, a VAULT full of gold... Each
// floor has a long hall down the middle; the stairs are at the ends of the hall and swap ends from floor to
// floor, so you have to cross every floor on your way up. Butlers and security guards look after the first
// four floors. THE RICH GUY (top hat, monocle, golden cane) waits in his throne hall on the fifth.
//
// THE FIGHT: he hits with his cane, throws bags of gold coins at anyone who keeps away (you see where the
// bag will land - move!) and calls two butlers when he is half beaten. He never leaves his floor.
//
// CAUGHT, NOT BEATEN: nobody is beaten for good in a mansion. A player its people bring down to two hearts
// is CAUGHT and dropped into the PRISON CELL in the cellar, healed a little, with nothing lost. Two bricks in
// the cell's wall are loose (cracked): dig them out and a short tunnel leads up to the terrace. After
// M.PRISON_MAX seconds they fall out by themselves, and /scriptevent ants:mansion escape lets you out too.
// When somebody gets out, the mansion's people stand still for M.CALM seconds.
//
// CAGED ANTS: fifty Ant Cages stand about the house - five of every kind of ant, the commoner kinds
// downstairs, the rarer ones high up, two in the prison cell. A cage is a block that shows the ant inside
// (its state ants:kind); the real ant only appears when the cage is opened. Tap a cage and stay close while
// the lock is picked (M.PICK seconds): the ant comes out, follows you, and is a worker of YOUR colony from
// that moment - as its own kind, which it keeps. Nothing can hurt it until it is home (the mansion's people go
// for ants too, and a small ant would not last five seconds). At home it picks a job. A colony may grow M.RESCUE_OVER
// ants over its usual size this way; when it is that full, a freed ant thanks you and runs home to its
// own colony instead. Every rescue pays Ant Points (the "ant_rescued" row in tools/ants/shop.py).
//
// THE PRIZES go by how many Rich Guys your colony has beaten (each mansion has one):
//     1 = your nest's walls turn to GOLD     2 = DIAMOND     3 = EMERALD     4 = NETHERITE
//     5 = the Ant Shop becomes the GOLDEN ANT SHOP: everything costs a quarter less and a new page,
//         "Rich Guy's Vault", sells a Top Hat for your ant, a Money Rain, a Golden Cane and a Royal Banquet.
// Every win also pays Ant Points (the "mansion_won" row in tools/ants/shop.py). Wins never go backwards.
// The prize walls only LOOK like gold: dig one out and you get the old packed mud (see tools/ants/mansion.py).
// The walls are swapped by colony.js setNestWall: only blocks that ARE nest wall change, so chests and
// anything a player built stay as they are; rooms dug later (Drink Room, Resting Room) use the new wall.
//
// How a mansion gets into the world: no world generation. The Overworld is cut into big squares
// (SPOTS.cell blocks wide) and most squares have one spot, always the same for the same square. When a
// player first comes within M.BUILD_NEAR blocks of a spot, this file looks at the ground there and at a
// few places round it (not much water? not too hilly? nothing somebody built?) and builds the house, a few
// boxes of blocks every tick, from the plan in scripts/mansion_table.js (made by tools/ants/mansion_gen.py).
// Trees in the way are cleared, dips under the house get a stone foundation. So mansions also turn up in
// land that was explored long ago.   /scriptevent ants:mansion here   uses the same builder.
//
// Saved in the world:   ants:mansions (JSON: for every spot that was looked at, the corner of the house, its
//                       floor level, what state it is in and which of its cages are open - or why there is none),
//                       ants:mansions_off (true = no new ones).
// Saved on the player:  ants:mansion_wins (how many Rich Guys they have beaten), ants:hat_on (wearing the Top Hat),
//                       ants:prisoner (the mansion whose cell they are in), ants:mansion_caught (how often they were caught),
//                       ants:rescued (how many caged ants they have freed), ants:nest_room (how many ants their nest holds).
// Saved on the queen:   ants:mansion_wins and ants:rescued (the colony's copies), ants:nest_wall (colony.js).
// A rescued ant has the tags ants_colony and ants_rescued (it keeps its own kind: colony.js) and, until it is home, ants_coming_home.
// Saved on a mansion mob: ants:mansion (which mansion), ants:post ("x,y,z": where it belongs), and on the
//                       Rich Guy ants:hitters (the players who hurt him) and ants:called (he has called his butlers).
import { world, system, BlockPermutation, BlockVolume, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { NAME, BOSS, RICH, STAFF, COIN, CAGE, LOOSE, SPOTS, WALLS, PLAIN_WALL, GOLDEN, VAULT, LOOT, PLAN } from "./mansion_table.js";
import { CURRENCY } from "./shop_table.js";
import { BY_ID } from "./species.js";
import { tell, actionBar, sound, particle, effect, isAnt, isFriend, later } from "./util.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { queenOf, hasColony, nestOf, nestWall, setNestWall, addNestWallType, colonyAnts, colonySize, addFood, foodCap, getFood } from "./colony.js";
import { J, JOB, setJob, onColonyTick } from "./jobs.js";
import { award, spend, getPoints } from "./points.js";
import { setShopStyle, addShopPage, colonyValue } from "./shop.js";

// ---- things you can tune ----------------------------------------------------------------
// (blocks and seconds)
export const M = {
  // ---- where a mansion may stand
  BUILD_NEAR: 64, // a mansion is built when a player first comes this close to the middle of its spot...
  NOT_NEAR_NEST: 64, // ...but never this close to a player's own nest
  SHIFT: 16, // a spot whose ground does not suit looks for better ground this many blocks to every side...
  SHIFT_RINGS: 2, // ...and this many times as far (2 = up to 32 blocks from the spot: 25 places in all)
  PATIENCE: 30, // seconds it waits for land that is not loaded yet before it looks at the next place instead
  SAMPLE: 3, // it looks at the ground every this many blocks
  LEVEL: 0.6, // the floor is put where this share of the ground is at or below it (0.5 = the middle height)
  WATER: 0.25, // at most this share of the ground may be water...
  DIG: 8, // ...ground up to this much higher than the floor is dug away...
  FILL: 6, // ...and dips up to this deep get a stone foundation...
  ROUGH: 0.1, // ...but at most this share of the ground may be higher or deeper than that
  PER_TICK: 60, // boxes of blocks put down each tick while the house goes up (it takes a few seconds)
  SEE: 80, // "You found a mansion!" when you come this close
  STAFF: 1, // 1 = butlers and guards move in with the Rich Guy (0 = only the Rich Guy)
  LEASH: 4, // one of the staff that strays this far outside the house is fetched back to its place
  MOVE_IN_DAYS: 0, // 0 = a mansion whose Rich Guy is beaten stays empty; 20 = a new Rich Guy moves in 20 game days later
  SYNC: 1, // 1 = a colony's nest follows its wins (0 = the walls stay as they are: for tests)
  // ---- the fight
  CALL_AT: 0.5, // when the Rich Guy is down to this share of his health he calls for help...
  CALLS: 2, // ...and this many butlers come
  TOSS_EVERY: 7, // seconds between two bags of coins
  TOSS_RANGE: 14, // he throws at an enemy up to this far away...
  TOSS_MIN: 3, // ...but not at one who is this close (that is what the cane is for)
  TOSS_WARN: 1.2, // seconds you see where the bag will land before it does
  TOSS_RADIUS: 2.2, // everyone this close to where it lands is hit
  TOSS_DAMAGE: 3, // ...for this much (1 = half a heart)
  TAUNT_EVERY: 9, // seconds between the things he shouts
  CREDIT: 40, // players who hurt him and are within this many blocks when he falls get the win
  SAY_RANGE: 24, // players this close hear what he shouts
  // ---- caught: the prison
  CATCH_AT: 4, // health: a player the mansion's people bring down to this (4 = two hearts) is caught, not beaten...
  PRISON_HEAL: 10, // ...and is put in the cell with at least this much health (10 = five hearts)
  HINT_AFTER: 20, // seconds in the cell before the first hint about the loose bricks
  PRISON_MAX: 120, // seconds in the cell after which the loose bricks fall out by themselves (nobody is ever stuck)
  CALM: 10, // seconds the mansion's people stand still after somebody got out of the cell...
  CALM_RANGE: 40, // ...those within this many blocks of the cell
  // ---- the caged ants
  PICK: 2.5, // seconds it takes to pick a cage's lock...
  PICK_REACH: 3.5, // ...and you must stay this close to the cage meanwhile
  RESCUE_OVER: 20, // rescued ants may take a colony this many over its usual size (15, more with the Bigger Nest)
  HOME_NEAR: 24, // a rescued ant that comes this close to its new queen is home (it picks a job)
  SAFE: 1, // 1 = nothing can hurt a rescued ant until it is home (0 = it can be hurt like any ant)
};
const FOUNDATION = "minecraft:cobblestone"; // what goes under the house where the ground dips
const TAUNTS = [
  "Do you know how much this carpet cost?!",
  "I have more gold than you have legs, little ant!",
  "Shoo! Shoo! No bugs in my mansion!",
  "You scratched my monocle! That was my BEST monocle!",
  "You will never, ever get my top hat!",
  "I shall buy your whole anthill and turn it into a car park!",
];
const HURT_LINE = "Who let a BUG into my mansion?!";
const CALL_LINE = "BUTLERS! Throw this bug out of my house!";
// ground a mansion may stand on: what the world itself is made of (anything else on top of the ground = somebody built there)
const NATURAL = /^minecraft:(grass_block|dirt|coarse_dirt|podzol|mycelium|dirt_with_roots|moss_block|pale_moss_block|mud|muddy_mangrove_roots|sand|red_sand|gravel|suspicious_sand|suspicious_gravel|clay|snow|ice|packed_ice|blue_ice|powder_snow|stone|granite|diorite|andesite|deepslate|tuff|calcite|dripstone_block|sandstone|red_sandstone|terracotta|hardened_clay|[a-z_]+_terracotta|[a-z_]+_ore|basalt|smooth_basalt|blackstone|magma|obsidian|mossy_cobblestone|sulfur|cinnabar|bedrock)$/;
// small plants (they are simply cleared away)...
const SOFT = /(short_grass|tall_grass|fern|flower|tulip|dandelion|poppy|orchid|allium|azure_bluet|daisy|lily_of_the_valley|lilac|peony|bush$|snow_layer|leaf_litter|pink_petals|sapling|mushroom$|dry_grass|sugar_cane|reeds|seagrass|kelp|waterlily|lily_pad|vine|moss_carpet|hanging_moss|dripleaf|deadbush|torchflower|pitcher|wildflowers|cactus_flower|firefly_bush|^ants:.*_(plant|tree)$)/;
// ...and trees and other things that grow: the ground is what is under them
const GROWN = /(leaves|_log$|_wood$|_stem$|mushroom_block$|^minecraft:(bamboo|cactus|bee_nest|pumpkin|melon_block|mangrove_roots|azalea|flowering_azalea|cocoa|web|pointed_dripstone)$)/;
// ---------------------------------------------------------------------------------------

const [SX, SY, SZ] = PLAN.size;
const [HW, , HD] = PLAN.house;
const OVERWORLD = "minecraft:overworld";
const STATE = { BUILDING: 0, HOME: 1, BEATEN: 2 };
const VAULT_BY_KEY = Object.fromEntries(VAULT.map((v) => [v.key, v]));
const VAULT_BY_ID = Object.fromEntries(VAULT.map((v) => [v.id, v]));
for (const wall of WALLS) addNestWallType(wall.id);

let enabled = true;
// (for the debug dump, so tests can see what a player was told and given)
const lastSaid = new Map(); // player id -> the last chat line from this file
const lastTitle = new Map(); // player id -> the last big title
const saidLog = new Map(); // player id -> the last few chat lines and titles, oldest first
function logFor(player, text) {
  const log = saidLog.get(player.id) ?? [];
  saidLog.set(player.id, log);
  log.push(text);
  if (log.length > 10) log.shift();
}
const lastBuy = new Map(); // player id -> what the last try to buy in the vault gave
const heard = []; // the last things the Rich Guy shouted
const buildLog = []; // what became of the spots: { key, did }
const stats = { built: 0, tosses: 0, tossHits: 0, lastToss: null, called: 0, fetched: 0, wins: 0, swaps: [], bonks: 0, rains: 0, respawned: 0, badBlocks: [],
  caught: 0, escapes: 0, calmed: 0, fellOut: 0, freed: 0, joined: 0, sentHome: 0, letGo: 0, cameHome: 0,
  antHits: 0, lost: [] }; // (antHits: how often the mansion's people hit a rescued ant; lost: rescued ants that fell: { kind, by, cause, home })

// ---- small helpers ----------------------------------------------------------------------
function say(player, text) {
  tell(player, text);
  lastSaid.set(player.id, text);
  logFor(player, text);
}
function title(player, text, subtitle, stay = 70) {
  lastTitle.set(player.id, `${text} | ${subtitle ?? ""}`);
  logFor(player, `${text} | ${subtitle ?? ""}`);
  try {
    player.onScreenDisplay.setTitle(text, { subtitle, fadeInDuration: 8, stayDuration: stay, fadeOutDuration: 15 });
  } catch {}
}
function blockAt(dim, p) {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined; // (that part of the world is not loaded right now)
  }
}
const mod = (n, m) => ((n % m) + m) % m;
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const far3 = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const between = (low, high) => low + Math.floor(Math.random() * (Math.max(low, high) - low + 1));
const number = (thing, name) => {
  try {
    const v = thing.getDynamicProperty(name);
    return typeof v === "number" ? v : 0;
  } catch {
    return 0;
  }
};
const day = () => Math.floor(world.getAbsoluteTime() / 24000);
function fighter(p) {
  try {
    const mode = String(p.getGameMode()).toLowerCase();
    return mode !== "creative" && mode !== "spectator";
  } catch {
    return true;
  }
}
function healthOf(e) {
  try {
    const h = e.getComponent("minecraft:health");
    return { now: h.currentValue, max: h.effectiveMax };
  } catch {
    return { now: 0, max: 1 };
  }
}
function give(player, item) {
  const left = player.getComponent("minecraft:inventory")?.container?.addItem(item);
  if (left) player.dimension.spawnItem(left, player.location); // full pockets: it drops at your feet
}
const WORDS = ["south", "south-west", "west", "north-west", "north", "north-east", "east", "south-east"];
/** "about 430 blocks to the north-east (x 1200, z -340)" */
function whereText(from, to) {
  const yaw = (Math.atan2(-(to.x - from.x), to.z - from.z) * 180) / Math.PI; // 0 = south, 90 = west
  const far = Math.round(flat(from, to));
  if (far <= 30) return "right here";
  return `about ${far >= 100 ? Math.round(far / 10) * 10 : far} blocks to the ${WORDS[mod(Math.round(yaw / 45), 8)]} (x ${Math.round(to.x)}, z ${Math.round(to.z)})`;
}

// ---- where things are in a mansion -------------------------------------------------------
// A "site" is { x, y, z }: the corner of the plan with the smallest x and z, and the level of the ground
// floor's own floor blocks (you stand at y + 1). A mansion is never turned: its front door looks south.
const at = (site, p) => ({ x: site.x + p[0], y: site.y + p[1], z: site.z + p[2] });
const standAt = (site, p) => ({ x: site.x + p[0] + 0.5, y: site.y + p[1], z: site.z + p[2] + 0.5 });
const middleOf = (site) => ({ x: site.x + HW / 2, y: site.y + 1, z: site.z + HD / 2 });
const siteAround = (x, y, z) => ({ x: x - Math.floor(HW / 2), y, z: z - Math.floor(HD / 2) });
/** Which floor a height is on: 1 to 5 (0 = under the house). */
const floorOf = (site, y) => Math.max(0, Math.min(PLAN.floors, Math.floor((y - site.y - 0.5) / PLAN.floor_height) + 1));

// ---- the list of mansions this world knows -----------------------------------------------
// { key: [x, y, z, state, day, cages] }  (the site; state: 0 = still being built, 1 = the Rich Guy is at home, 2 = he is
// beaten; day = the game day he was beaten; cages = one letter for every cage of the plan, "1" = it was opened)
// or  { key: { no: "why" } }
// key = "<square x>,<square z>", or "h<x>,<z>" for one made with the "here" command.
let saved;
function all() {
  if (!saved) {
    try {
      saved = JSON.parse(world.getDynamicProperty("ants:mansions") ?? "{}");
    } catch {
      saved = {};
    }
  }
  return saved;
}
function save() {
  let text = JSON.stringify(all());
  // (a world property holds at most 32k letters: forget the spots that did not suit first)
  while (text.length > 30000) {
    const keys = Object.keys(saved);
    delete saved[keys.find((k) => saved[k].no) ?? keys[0]];
    text = JSON.stringify(saved);
  }
  world.setDynamicProperty("ants:mansions", text);
}
const siteOf = (rec) => ({ x: rec[0], y: rec[1], z: rec[2] });
/** The known mansions near a place (Overworld only), nearest first: [{ key, rec, site, far }, ...] */
function knownNear(loc, within = Infinity) {
  const out = [];
  for (const [key, rec] of Object.entries(all())) {
    if (!Array.isArray(rec)) continue;
    const site = siteOf(rec);
    const far = flat(middleOf(site), loc);
    if (far <= within) out.push({ key, rec, site, far });
  }
  return out.sort((a, b) => a.far - b.far);
}

// ---- where mansion spots are (the same sum as in tools/ants/mansion_gen.py) ------------------
function scramble(a, b, salt) {
  const t = (a * 211 + b * 467 + salt * 83 + 41) % 541;
  const u = (t * t + a * 59 + b * 97) % 521;
  return (u * u + t * 17 + 11) % 503;
}
/** The spot of square gx, gz (the middle of its mansion): { key, x, z } or undefined (this square has none). */
function spotOfCell(gx, gz) {
  const a = mod(gx, 1024), b = mod(gz, 1024);
  if (scramble(a, b, 1) % 100 >= SPOTS.chance * 100) return undefined;
  const n = SPOTS.cell - 2 * SPOTS.edge;
  return {
    key: `${gx},${gz}`,
    x: gx * SPOTS.cell + SPOTS.edge + ((scramble(a, b, 2) * 7 + scramble(a, b, 4)) % n),
    z: gz * SPOTS.cell + SPOTS.edge + ((scramble(a, b, 3) * 7 + scramble(a, b, 5)) % n),
  };
}
/** The spots of the squares round a place (`reach` squares to every side), nearest first: [{ key, x, z, far }, ...] */
function spotsNear(loc, reach = 1) {
  const gx = Math.floor(loc.x / SPOTS.cell), gz = Math.floor(loc.z / SPOTS.cell);
  const out = [];
  for (let i = -reach; i <= reach; i++) {
    for (let j = -reach; j <= reach; j++) {
      const s = spotOfCell(gx + i, gz + j);
      if (s) out.push({ ...s, far: Math.round(flat(s, loc)) });
    }
  }
  return out.sort((a, b) => a.far - b.far);
}

// ---- looking at the ground ---------------------------------------------------------------
/** What is at x, z: { kind: "ground" | "water" | "built" | "unloaded", h: the level of the ground (or water), by: a built block }. */
function surface(dim, x, z) {
  let top;
  try {
    top = dim.getBlockFromRay({ x: x + 0.5, y: dim.heightRange.max - 1, z: z + 0.5 }, { x: 0, y: -1, z: 0 },
      { maxDistance: dim.heightRange.max - dim.heightRange.min, includeLiquidBlocks: true, includePassableBlocks: false })?.block;
  } catch {}
  if (!top) return { kind: "unloaded" };
  // down through the trees, to the ground they stand on
  for (let y = top.y; y >= top.y - 60; y--) {
    const block = blockAt(dim, { x, y, z });
    if (!block) return { kind: "unloaded" };
    if (block.isAir) continue;
    if (block.isLiquid) return { kind: "water", h: y };
    const id = block.typeId;
    if (SOFT.test(id) || GROWN.test(id)) continue;
    if (!NATURAL.test(id) || id.includes("glazed")) return { kind: "built", h: y, by: id };
    // (measured in the game: the ray goes straight through water and stops at the bottom of the sea or the lake.
    //  So look what is on top of the ground: if it is water, the level is where the water ends.)
    let h = y;
    while (h - y < 80 && blockAt(dim, { x, y: h + 1, z })?.isLiquid) h++;
    return h > y ? { kind: "water", h } : { kind: "ground", h: y };
  }
  return { kind: "ground", h: top.y - 60 };
}

/**
 * Can a mansion stand at this site? -> { ok: true, y: the level for its floor }
 *    or  { ok: false, why: "water" | "blocked" | "bumpy" | "unloaded", by: a block somebody built }
 */
function survey(dim, site) {
  const heights = [];
  let water = 0;
  // (every M.SAMPLE blocks, and always the far edges: a hut that only just reaches into the place is seen too)
  const steps = (from, to) => {
    const out = [];
    for (let v = from; v < to; v += Math.max(1, M.SAMPLE)) out.push(v);
    return [...out, to];
  };
  for (const x of steps(site.x - 1, site.x + SX)) {
    for (const z of steps(site.z - 1, site.z + SZ)) {
      const s = surface(dim, x, z);
      if (s.kind === "unloaded") return { ok: false, why: "unloaded" };
      if (s.kind === "built") return { ok: false, why: "blocked", by: s.by };
      if (s.kind === "water") water++;
      heights.push(s.h);
    }
  }
  const share = (n) => Math.round((n / heights.length) * 100) / 100;
  if (water > heights.length * M.WATER) return { ok: false, why: "water", detail: { water: share(water) } };
  heights.sort((a, b) => a - b);
  const g = heights[Math.min(heights.length - 1, Math.floor(heights.length * M.LEVEL))];
  const rough = heights.filter((h) => h > g + M.DIG || h < g - M.FILL).length;
  if (rough > heights.length * M.ROUGH || g + SY + 1 >= dim.heightRange.max || g - PLAN.deep < dim.heightRange.min) {
    return { ok: false, why: "bumpy", detail: { rough: share(rough), from: heights[0], to: heights[heights.length - 1], level: g } };
  }
  return { ok: true, y: g };
}

// ---- building one ----------------------------------------------------------------------------------
let perms; // the plan's blocks, ready to place
function palette() {
  if (!perms) {
    perms = PLAN.palette.map(([id, states]) => {
      try {
        return BlockPermutation.resolve(id, states);
      } catch (e) {
        // (a block this version of the game does not know: plain planks instead, so the house still stands)
        stats.badBlocks.push(id);
        console.warn(`[ants] mansion: no block ${id} ${JSON.stringify(states)}: ${e}`);
        return BlockPermutation.resolve("minecraft:dark_oak_planks");
      }
    });
  }
  return perms;
}

/** What a chest of this kind holds: [ItemStack, ...] */
function rollLoot(kind) {
  const table = LOOT[kind];
  if (!table) return [];
  const pool = table.items.map((i) => [...i]);
  const out = [];
  for (let n = between(table.rolls[0], table.rolls[1]); n > 0 && pool.length; n--) {
    let roll = Math.random() * pool.reduce((sum, i) => sum + i[3], 0);
    const i = pool.findIndex((it) => (roll -= it[3]) < 0);
    const [id, least, most] = pool.splice(Math.max(0, i), 1)[0]; // (each thing at most once in a chest)
    try {
      out.push(new ItemStack(id, between(least, most)));
    } catch (e) {
      console.warn(`[ants] mansion loot: ${id}: ${e}`);
    }
  }
  return out;
}
function fillChests(dim, site) {
  let filled = 0;
  for (const [x, y, z, kind] of PLAN.chests) {
    try {
      const box = blockAt(dim, at(site, [x, y, z]))?.getComponent("minecraft:inventory")?.container;
      if (!box) continue;
      const slots = [...Array(box.size).keys()].sort(() => Math.random() - 0.5);
      for (const item of rollLoot(kind)) box.setItem(slots.pop(), item);
      filled++;
    } catch (e) {
      console.warn(`[ants] mansion chest: ${e}`);
    }
  }
  return filled;
}

/** Everyone who belongs to this mansion and is around right now. */
function mobsOf(dim, site, key) {
  try {
    return dim.getEntities({ tags: ["ants_mansion"], location: middleOf(site), maxDistance: 120 }).filter((e) => e.getDynamicProperty("ants:mansion") === key);
  } catch {
    return [];
  }
}
function bring(dim, site, key, type, place, event, name) {
  const mob = dim.spawnEntity(type, standAt(site, place), event ? { spawnEvent: event } : undefined);
  mob.addTag("ants_mansion");
  mob.setDynamicProperty("ants:mansion", key);
  mob.setDynamicProperty("ants:post", place.join(","));
  if (name) mob.nameTag = name;
  return mob;
}
const bringBoss = (dim, site, key) => bring(dim, site, key, RICH, PLAN.boss);
/** The Rich Guy and his staff move in (anyone of this mansion who is still around goes first). */
function populate(dim, site, key) {
  for (const old of mobsOf(dim, site, key)) old.remove();
  if (M.STAFF) {
    for (const [x, y, z, kind] of PLAN.staff) {
      bring(dim, site, key, STAFF, [x, y, z], kind === "guard" ? "ants:as_guard" : undefined, kind === "guard" ? "Security Guard" : undefined);
    }
  }
  bringBoss(dim, site, key);
}

/**
 * The work of building one mansion, cut into small steps (one step a tick): clear the place, lay the
 * foundation, put the plan's boxes down, fill the chests, bring the people. Throws when part of the land
 * goes away half way (the builder then starts again when a player is near).
 */
function* buildSteps(dim, site, key) {
  const top = Math.min(site.y + SY - 1, dim.heightRange.max - 1);
  // 1. clear the place (and one block round it): trees, hills, anything in the way
  for (let y = site.y + 1; y <= top; y += 8) {
    dim.fillBlocks(new BlockVolume({ x: site.x - 1, y, z: site.z - 1 }, { x: site.x + SX, y: Math.min(top, y + 7), z: site.z + SZ }), "minecraft:air");
    yield;
  }
  // 2. a foundation where the ground dips under the house
  const found = BlockPermutation.resolve(FOUNDATION);
  let n = 0;
  for (let x = site.x; x < site.x + SX; x++) {
    for (let z = site.z; z < site.z + SZ; z++) {
      for (let d = 1; d <= M.FILL; d++) {
        const y = site.y - d;
        if (y < dim.heightRange.min) break;
        const block = dim.getBlock({ x, y, z });
        if (!block) throw new Error("not loaded");
        if (!(block.isAir || block.isLiquid || SOFT.test(block.typeId) || GROWN.test(block.typeId))) break;
        block.setPermutation(found);
      }
      if (++n % 250 === 0) yield;
    }
  }
  // 3. the house: walls and floors first, then what hangs or stands on them, then the water
  const blocks = palette();
  n = 0;
  for (const list of [PLAN.first, PLAN.late, PLAN.wet]) {
    for (let i = 0; i < list.length; i += 7) {
      const a = at(site, [list[i + 1], list[i + 2], list[i + 3]]), b = at(site, [list[i + 4], list[i + 5], list[i + 6]]);
      if (a.x === b.x && a.y === b.y && a.z === b.z) {
        const block = dim.getBlock(a);
        if (!block) throw new Error("not loaded");
        block.setPermutation(blocks[list[i]]);
      } else dim.fillBlocks(new BlockVolume(a, b), blocks[list[i]]);
      if (++n % M.PER_TICK === 0) yield;
    }
    yield;
  }
  // 4. treasure in the chests, the cages that were opened before stay open, and the people who live here
  fillChests(dim, site);
  reopenCages(dim, site, key);
  yield;
  populate(dim, site, key);
  const rec = all()[key];
  if (Array.isArray(rec)) {
    rec[3] = STATE.HOME;
    save();
  }
  stats.built++;
  note(key, "built");
}

const jobs = new Map(); // key -> { steps, since } : the mansions going up right now
const retryAt = new Map(); // key -> the tick a failed build may be tried again
function startBuild(dim, site, key) {
  if (jobs.has(key)) return;
  jobs.set(key, { steps: buildSteps(dim, site, key), since: system.currentTick });
}
system.runInterval(() => {
  for (const [key, job] of jobs) {
    try {
      if (job.steps.next().done) jobs.delete(key);
    } catch (e) {
      // (the land went away half way, e.g. the player left: start again later; the record stays "being built")
      jobs.delete(key);
      retryAt.set(key, system.currentTick + 100);
      note(key, `stopped: ${e}`);
    }
  }
}, 1);

function remember(key, site, state) {
  all()[key] = [site.x, site.y, site.z, state, 0, ""];
  save();
}

/** Take a mansion away again: its people leave and the house is cleared (its floor stays, as a terrace). */
function unbuild(dim, site, key) {
  jobs.delete(key);
  for (const mob of mobsOf(dim, site, key)) mob.remove();
  const top = Math.min(site.y + SY - 1, dim.heightRange.max - 1);
  for (let y = site.y + 1; y <= top; y += 8) {
    try {
      dim.fillBlocks(new BlockVolume({ x: site.x, y, z: site.z }, { x: site.x + SX - 1, y: Math.min(top, y + 7), z: site.z + SZ - 1 }), "minecraft:air");
    } catch {}
  }
  delete all()[key];
  save();
}

// ---- mansion spots: built when a player comes near -------------------------------------------------
function note(key, did, by) {
  buildLog.push(by ? { key, did, by } : { key, did }); // (by: a block that was in the way, for the tests' printout)
  if (buildLog.length > 30) buildLog.shift();
}
function notNearNests(spot) {
  for (const p of world.getAllPlayers()) {
    try {
      const nest = nestOf(p);
      if (nest && nest.dimension.id === OVERWORLD && flat(nest.location, spot) < M.NOT_NEAR_NEST) return false;
    } catch {}
  }
  return true;
}
// A spot may shift its mansion to find ground that suits: right over the spot first, then every M.SHIFT
// blocks round it, out to M.SHIFT_RINGS rings.
function shiftsOf() {
  const out = [[0, 0]];
  for (let ring = 1; ring <= M.SHIFT_RINGS; ring++) {
    for (let i = -ring; i <= ring; i++) {
      for (let j = -ring; j <= ring; j++) {
        if (Math.max(Math.abs(i), Math.abs(j)) === ring) out.push([i * M.SHIFT, j * M.SHIFT]);
      }
    }
  }
  return out;
}
const searching = new Map(); // spot key -> { i: the next shift to try, whys: { why: how often }, by, waits, skipped }
const tries = []; // (for the tests' printout) every place that did not suit: { key, at: [x, z], why, by }

/**
 * A spot wakes up: build the mansion if the ground allows (or remember why not). One place is looked at
 * each time this is called (once a second while a player is near), so looking never makes the game stutter.
 * Land that is not loaded yet is looked at again next time; after M.PATIENCE tries the next place has its
 * turn, and a spot is never given up for good because of land that was not there yet.
 */
function wakeSpot(dim, spot) {
  if (all()[spot.key]) return;
  const shifts = shiftsOf();
  const st = searching.get(spot.key) ?? { i: 0, whys: {}, waits: 0, skipped: 0 };
  searching.set(spot.key, st);
  if (st.i < shifts.length) {
    const x = spot.x + shifts[st.i][0], z = spot.z + shifts[st.i][1];
    let look = { ok: false, why: "near_nest" };
    if (notNearNests({ x, z })) look = survey(dim, siteAround(x, 0, z));
    if (look.why === "unloaded") {
      if (++st.waits < M.PATIENCE) return;
      st.skipped++;
    }
    st.waits = 0;
    if (look.ok) {
      searching.delete(spot.key);
      const site = siteAround(x, look.y, z);
      remember(spot.key, site, STATE.BUILDING);
      startBuild(dim, site, spot.key);
      note(spot.key, "building");
      return;
    }
    if (look.why !== "unloaded") st.whys[look.why] = (st.whys[look.why] ?? 0) + 1;
    if (look.by) st.by = look.by;
    tries.push({ key: spot.key, at: [x, z], why: look.why, ...(look.by ? { by: look.by } : {}), ...(look.detail ?? {}) });
    if (tries.length > 60) tries.shift();
    st.i++;
    if (st.i < shifts.length) return; // more places to try next time
  }
  searching.delete(spot.key);
  if (st.skipped) return; // (some of the land was never there: start over the next time a player is near)
  // nowhere: remember the reason that came up most
  const why = Object.entries(st.whys).sort((a, b) => b[1] - a[1])[0]?.[0] ?? "bumpy";
  saved[spot.key] = { no: why };
  note(spot.key, why, st.by);
  save();
}

// ---- wins and prizes -----------------------------------------------------------------------------------
/** How many Rich Guys this player (their colony) has beaten. */
export const winsOf = (player) => number(player, "ants:mansion_wins");
/** Has this player's colony won the Golden Ant Shop? */
export const goldenShop = (player) => winsOf(player) >= GOLDEN.wins;
/** The prize wall for this many wins (undefined = plain packed mud). */
const wallRow = (wins) => WALLS.filter((w) => wins >= w.wins).pop();
const wallFor = (wins) => wallRow(wins)?.id ?? PLAIN_WALL;
const wallWord = (row) => row.key.toUpperCase(); // "GOLD"
const ordinal = (n) => (n === 1 ? "first" : n === 2 ? "second" : n === 3 ? "third" : n === 4 ? "fourth" : n === 5 ? "fifth" : `${n}th`);

/**
 * Bring a colony up to date with its owner's wins: the queen keeps the colony's copy of the count, and the
 * nest's walls are swapped for the prize wall those wins earn. Called on every colony tick (so it also
 * happens when the owner comes home from a far-away mansion) and right after a win.
 */
function syncColony(queen, owner) {
  if (!M.SYNC) return;
  let wins = number(queen, "ants:mansion_wins");
  if (owner) {
    // (how many ants the nest holds and how many were rescued: kept on the player too, for when the queen is far away)
    const room = J.MAX_COLONY + colonyValue(queen, "nest_size");
    if (number(owner, "ants:nest_room") !== room) owner.setDynamicProperty("ants:nest_room", room);
    if (number(owner, "ants:rescued") > number(queen, "ants:rescued")) queen.setDynamicProperty("ants:rescued", number(owner, "ants:rescued"));
    const mine = winsOf(owner);
    if (mine > wins) {
      wins = mine;
      queen.setDynamicProperty("ants:mansion_wins", wins);
    } else if (wins > mine) owner.setDynamicProperty("ants:mansion_wins", wins);
  }
  const want = wallFor(wins);
  if (nestWall(queen) === want) return;
  const changed = setNestWall(queen, want);
  if (changed < 0) return; // (part of the nest is not loaded: next time)
  const row = wallRow(wins);
  stats.swaps.push({ wins, wall: want, changed });
  if (stats.swaps.length > 12) stats.swaps.shift();
  if (!row || !owner) return;
  const loc = queen.location;
  sound(queen, "random.levelup", { pitch: 0.8 });
  sound(queen, "random.anvil_use", { pitch: 1.4, volume: 0.5 });
  for (let i = 0; i < 24; i++) particle(queen.dimension, "minecraft:totem_particle", { x: loc.x + Math.random() * 6 - 3, y: loc.y + 0.3 + Math.random() * 2, z: loc.z + Math.random() * 6 - 3 });
  title(owner, `§6Your nest is ${wallWord(row)}!`, "The prize for beating the Rich Guy");
  say(owner, `§6★ Your ants turned the walls of your nest into ${row.key}!§r Go and look. (It is for showing off: dig a piece out and it is plain mud again.)`);
}
onColonyTick((queen, dt, ants, owner) => {
  syncColony(queen, owner);
  welcomeHome(queen, ants, owner);
});

/** What the next win brings, in a few words. */
function nextPrize(wins) {
  const wall = WALLS.find((w) => w.wins > wins);
  if (wall) return `Rich Guy number ${wall.wins}: your nest turns to ${wall.key}`;
  if (wins < GOLDEN.wins) return `Rich Guy number ${GOLDEN.wins}: the ${GOLDEN.name}!`;
  return `every Rich Guy pays ${CURRENCY}`;
}

/** This player has beaten a Rich Guy (cheat / test: `/scriptevent ants:mansion win`). Returns their wins. */
export function win(player) {
  const wins = winsOf(player) + 1;
  player.setDynamicProperty("ants:mansion_wins", wins);
  stats.wins++;
  award(player, "mansion_won");
  try {
    player.playSound("random.levelup", { pitch: 0.7 });
    player.playSound("random.toast", { pitch: 1.0 });
  } catch {}
  const row = WALLS.find((w) => w.wins === wins);
  if (row) {
    const what = row.key;
    title(player, "§6You beat the Rich Guy!", hasColony(player) ? `Your nest turns to ${wallWord(row)}!` : `That makes ${wins}!`);
    say(player, `§6★ You beat your ${ordinal(wins)} Rich Guy!§r ` + (hasColony(player)
      ? `Your ants are turning the walls of your nest into §l${what}§r. Go home and look! §7(Next: ${nextPrize(wins)}.)`
      : `Start a colony and its nest will be made of §l${what}§r! §7(Next: ${nextPrize(wins)}.)`));
  } else if (wins === GOLDEN.wins) {
    const pct = Math.round(GOLDEN.discount * 100);
    title(player, `§6§l${GOLDEN.name.toUpperCase()}!`, `Everything costs ${pct}% less. Look in the Vault!`, 100);
    say(player, `§6★ ${ordinal(wins)[0].toUpperCase()}${ordinal(wins).slice(1)} Rich Guy beaten: your Ant Shop is the §l${GOLDEN.name}§r§6 now!§r Every tool and upgrade costs ${pct}% less, and there is a new page, §6${GOLDEN.vault}§r, with a Top Hat for your ant and other fancy things. Open the Ant Shop and look!`);
  } else {
    title(player, "§6You beat the Rich Guy!", `That makes ${wins}!`);
    say(player, `§6★ You beat your ${ordinal(wins)} Rich Guy!§r §7(${nextPrize(wins)[0].toUpperCase()}${nextPrize(wins).slice(1)}.)`);
  }
  const queen = queenOf(player);
  if (queen) later(30, () => syncColony(queen, player));
  return wins;
}

// ---- the Golden Ant Shop and the Rich Guy's Vault --------------------------------------------------------
setShopStyle((player) => (goldenShop(player)
  ? { name: GOLDEN.name, icon: "textures/ants/items/golden_shop", title: `§6§l★ ${GOLDEN.name} ★§r`, line: `§6You beat ${GOLDEN.wins} Rich Guys: everything costs ${Math.round(GOLDEN.discount * 100)}% less!§r`, discount: GOLDEN.discount }
  : undefined));

/** A new thing from the vault: it says what it does, and the fancy ones stay with you when you are beaten. */
function makeVaultItem(row) {
  const item = new ItemStack(row.id, 1);
  if (row.keep) item.keepOnDeath = true;
  item.setLore([`§r§6From ${GOLDEN.vault}`, `§r§7${row.text}`]);
  return item;
}
/** Buy one thing in the vault. Never throws, never shows a screen. -> { ok, key, cost, points } or { ok: false, reason, missing } */
export function buyVault(player, key) {
  const row = VAULT_BY_KEY[key];
  let result;
  if (!row) result = { ok: false, reason: "unknown" };
  else if (!goldenShop(player)) result = { ok: false, reason: "locked" };
  else if (getPoints(player) < row.price) result = { ok: false, reason: "need_points", missing: row.price - getPoints(player) };
  else if (!spend(player, row.price)) result = { ok: false, reason: "need_points", missing: row.price - getPoints(player) };
  else {
    give(player, makeVaultItem(row));
    result = { ok: true, key, cost: row.price, points: getPoints(player) };
  }
  lastBuy.set(player.id, result);
  return result;
}
const vaultButton = (player, row) => `${row.name}\n${getPoints(player) >= row.price ? `§2Buy: ${row.price}` : `§8Costs ${row.price}`}`;

async function vaultScreen(player, back) {
  const form = new ActionFormData()
    .title(`§6§l${GOLDEN.vault}§r`)
    .body(`You have §l${getPoints(player)} ${CURRENCY}§r.\nFancy things you can only get here.`);
  for (const row of VAULT) form.button(vaultButton(player, row), row.icon);
  form.button("Back");
  let res;
  try {
    res = await form.show(player);
  } catch {
    return; // test players can't see forms
  }
  if (res.canceled || res.selection === undefined) return;
  const row = VAULT[res.selection];
  if (!row) return back();
  const missing = row.price - getPoints(player);
  const page = new ActionFormData()
    .title(`§6§l${row.name}§r`)
    .body([row.text, "", `Costs §l${row.price}§r ${CURRENCY}. You have §l${getPoints(player)}§r.`, missing > 0 ? `§cYou need ${missing} more ${CURRENCY}.§r` : ""].join("\n"));
  if (missing <= 0) page.button("Buy it!", row.icon);
  page.button("Back");
  try {
    res = await page.show(player);
  } catch {
    return;
  }
  if (res.canceled) return;
  if (missing <= 0 && res.selection === 0) {
    const result = buyVault(player, row.key);
    if (result.ok) {
      title(player, `§6${row.name}!`, "It's yours!", 40);
      try {
        player.playSound("random.levelup", { volume: 0.7, pitch: 1.2 });
      } catch {}
      say(player, `§6You got the ${row.name}!§r ${row.text} §7(-${result.cost} ${CURRENCY})`);
    }
  }
  return vaultScreen(player, back);
}
addShopPage({
  label: () => `§6${GOLDEN.vault}§r\n§8Fancy things, only here`,
  icon: "textures/ants/items/vault",
  show: goldenShop,
  first: true,
  run: (player, back) => vaultScreen(player, back),
});

// ---- the vault's things ---------------------------------------------------------------------------------
const rains = new Map(); // player id -> the tick the Money Rain over them stops

/** The Top Hat: on or off. */
function wearHat(player, on) {
  player.setDynamicProperty("ants:hat_on", on ? true : undefined);
  try {
    player.setProperty("ants:hat", !!on);
  } catch (e) {
    console.warn(`[ants] top hat: ${e}`);
  }
}
const hatOn = (player) => player.getDynamicProperty("ants:hat_on") === true;

function useVaultItem(player, row, item) {
  if (row.key === "top_hat") {
    if (!isAnt(player)) {
      say(player, "§eOnly an ant can wear this little hat. Choose an ant in the Ant Guide first.");
      return;
    }
    wearHat(player, !hatOn(player));
    sound(player, "armor.equip_leather", { pitch: 1.2 });
    say(player, hatOn(player) ? "§6You put your Top Hat on.§r Very fancy! (Use it again to take it off.)" : "§7You took your Top Hat off.");
  } else if (row.key === "money_rain") {
    try {
      if (player.getItemCooldown(row.category) > 0) return; // (a real player's game already refuses; test players' doesn't)
      item.getComponent("minecraft:cooldown")?.startCooldown(player);
    } catch {}
    rains.set(player.id, system.currentTick + row.seconds * 20);
    stats.rains++;
    for (const p of player.dimension.getPlayers({ location: player.location, maxDistance: row.range })) {
      effect(p, "speed", row.party * 20, 0);
      effect(p, "jump_boost", row.party * 20, 1);
      actionBar(p, "§6It's raining money! Party time!");
    }
    sound(player, "random.levelup", { pitch: 1.4 });
    say(player, "§6Money Rain!§r Gold coins everywhere! (They are party coins: they melt away.)");
  } else if (row.key === "royal_banquet") {
    const queen = queenOf(player);
    if (!queen || queen.dimension.id !== player.dimension.id || far3(queen.location, player.location) > row.range) {
      say(player, "§eTake the Royal Banquet home and use it next to your queen.");
      return;
    }
    const room = foodCap(queen) - getFood(queen);
    if (room <= 0) {
      say(player, "§7The food store is full already. Keep the banquet for later.");
      return;
    }
    addFood(queen, room, player);
    const inv = player.getComponent("minecraft:inventory")?.container;
    const held = inv?.getItem(player.selectedSlotIndex);
    if (held?.typeId === row.id) {
      if (held.amount > 1) {
        held.amount -= 1;
        inv.setItem(player.selectedSlotIndex, held);
      } else inv.setItem(player.selectedSlotIndex, undefined);
    }
    sound(queen, "random.burp", { pitch: 1.1 });
    for (let i = 0; i < 8; i++) particle(queen.dimension, "minecraft:heart_particle", { x: queen.location.x + Math.random() * 2 - 1, y: queen.location.y + 0.6 + Math.random(), z: queen.location.z + Math.random() * 2 - 1 });
    say(player, `§6A Royal Banquet!§r Your queen and her ants feast: the food store is full (+${room} food).`);
  }
}
world.afterEvents.itemUse.subscribe((ev) => {
  const row = VAULT_BY_ID[ev.itemStack?.typeId];
  if (!row || ev.source?.typeId !== "minecraft:player") return;
  try {
    useVaultItem(ev.source, row, ev.itemStack);
  } catch (e) {
    console.warn(`[ants] vault item ${row.key} failed: ${e}`);
  }
});

// the Golden Cane: whatever you hit with it goes flying
world.afterEvents.entityHitEntity.subscribe((ev) => {
  try {
    const player = ev.damagingEntity, target = ev.hitEntity;
    if (player?.typeId !== "minecraft:player" || !target?.isValid) return;
    const held = player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex);
    const row = VAULT_BY_ID[held?.typeId];
    if (row?.key !== "golden_cane" || isFriend(player, target)) return;
    const from = player.location;
    later(1, () => {
      if (!target.isValid) return;
      const d = { x: target.location.x - from.x, z: target.location.z - from.z };
      const l = Math.hypot(d.x, d.z) || 1;
      target.applyKnockback({ x: (d.x / l) * row.push, z: (d.z / l) * row.push }, row.lift);
      stats.bonks++;
    });
    sound(player, "random.anvil_land", { pitch: 1.8, volume: 0.4 });
    actionBar(player, "§6BONK!");
  } catch (e) {
    console.warn(`[ants] golden cane failed: ${e}`);
  }
});

// the Money Rain: coins fall round the player, and their ants hop about
system.runInterval(() => {
  if (!rains.size) return;
  const now = system.currentTick;
  const row = VAULT_BY_KEY.money_rain;
  for (const player of world.getAllPlayers()) {
    const until = rains.get(player.id);
    if (until === undefined) continue;
    if (now >= until || !row) {
      rains.delete(player.id);
      continue;
    }
    try {
      const loc = player.location, dim = player.dimension;
      for (let i = 0; i < 10; i++) {
        const a = Math.random() * Math.PI * 2, r = Math.random() * (row.range * 0.6);
        particle(dim, COIN, { x: loc.x + Math.cos(a) * r, y: loc.y + 2.5 + Math.random() * 2, z: loc.z + Math.sin(a) * r });
      }
      particle(dim, "minecraft:totem_particle", { x: loc.x + Math.random() * 4 - 2, y: loc.y + 2 + Math.random(), z: loc.z + Math.random() * 4 - 2 });
      if (now % 8 < 4) dim.playSound("random.orb", loc, { pitch: 0.8 + Math.random() * 0.8, volume: 0.4 });
      if (now % 12 < 4) {
        const queen = queenOf(player);
        for (const ant of queen ? colonyAnts(queen) : []) {
          if (ant.isOnGround && far3(ant.location, loc) <= row.range) ant.applyImpulse({ x: 0, y: 0.3, z: 0 });
        }
      }
    } catch {}
  }
}, 4);

// a player who comes back (or is an ant again) gets their hat back on
world.afterEvents.playerSpawn.subscribe((ev) => {
  try {
    if (hatOn(ev.player)) later(20, () => wearHat(ev.player, true));
  } catch {}
});

// ---- the Rich Guy's fight ------------------------------------------------------------------------------
const fights = new Map(); // the Rich Guy's id -> { key, hitters: Set of player ids, nextToss, nextTaunt, dim, at }
function fightOf(boss) {
  let f = fights.get(boss.id);
  if (!f) {
    let hitters = [], key;
    try {
      key = boss.getDynamicProperty("ants:mansion");
      hitters = String(boss.getDynamicProperty("ants:hitters") ?? "").split(",").filter(Boolean);
    } catch {}
    f = { key, hitters: new Set(hitters), nextToss: 0, nextTaunt: 0 };
    fights.set(boss.id, f);
  }
  try {
    f.dim = boss.dimension;
    f.at = { ...boss.location };
  } catch {} // (he is gone already: where he was last seen)
  return f;
}
function shout(dim, where, line) {
  heard.push(line);
  if (heard.length > 12) heard.shift();
  for (const p of dim.getPlayers({ location: where, maxDistance: M.SAY_RANGE })) say(p, `§6<${BOSS}>§r ${line}`);
}
/** The player behind a hit: the player, or the owner of a colony ant. */
function playerBehind(entity) {
  try {
    if (!entity?.isValid) return undefined;
    if (entity.typeId === "minecraft:player") return entity;
    if (entity.typeId === "ants:ant" && entity.hasTag("ants_colony")) return entity.getComponent("minecraft:tameable")?.tamedToPlayer;
  } catch {}
  return undefined;
}
world.afterEvents.entityHurt.subscribe((ev) => {
  try {
    const boss = ev.hurtEntity;
    if (boss?.typeId !== RICH || !boss.isValid) return;
    const f = fightOf(boss);
    const player = playerBehind(ev.damageSource?.damagingEntity);
    if (!player) return;
    if (!f.hitters.size) shout(boss.dimension, boss.location, HURT_LINE);
    if (!f.hitters.has(player.id)) {
      f.hitters.add(player.id);
      boss.setDynamicProperty("ants:hitters", [...f.hitters].join(","));
    }
  } catch (e) {
    console.warn(`[ants] mansion hurt: ${e}`);
  }
});

/** Who the Rich Guy is after right now (the game's own choice, or the nearest fighter on his floor). */
function targetOf(boss) {
  try {
    const t = boss.target;
    if (t?.isValid) return t;
  } catch {}
  let best, bestFar = M.TOSS_RANGE;
  for (const p of boss.dimension.getPlayers({ location: boss.location, maxDistance: M.TOSS_RANGE })) {
    const far = far3(p.location, boss.location);
    if (fighter(p) && Math.abs(p.location.y - boss.location.y) < 3 && far < bestFar) [best, bestFar] = [p, far];
  }
  return best;
}

/** A bag of coins: everyone sees where it will land; a moment later it bursts there. */
function toss(boss, target) {
  const dim = boss.dimension;
  const aim = { x: target.location.x, y: target.location.y, z: target.location.z };
  stats.tosses++;
  stats.lastToss = { at: [aim.x, aim.y, aim.z].map((n) => Math.round(n * 100) / 100), tick: system.currentTick, hit: null };
  const mine = stats.lastToss;
  sound(boss, "random.bow", { pitch: 0.6 });
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2;
    particle(dim, "minecraft:basic_flame_particle", { x: aim.x + Math.cos(a) * M.TOSS_RADIUS, y: aim.y + 0.15, z: aim.z + Math.sin(a) * M.TOSS_RADIUS });
  }
  for (const p of dim.getPlayers({ location: aim, maxDistance: M.TOSS_RADIUS + 2 })) actionBar(p, "§eA bag of coins is coming down - MOVE!");
  system.runTimeout(() => {
    try {
      dim.playSound("random.glass", aim, { pitch: 1.5, volume: 0.7 });
      for (let i = 0; i < 16; i++) particle(dim, COIN, { x: aim.x + Math.random() * 2 - 1, y: aim.y + 1 + Math.random(), z: aim.z + Math.random() * 2 - 1 });
      particle(dim, "minecraft:large_explosion", { x: aim.x, y: aim.y + 0.5, z: aim.z });
      let hit = 0;
      for (const e of dim.getEntities({ location: aim, maxDistance: M.TOSS_RADIUS, excludeTags: ["ants_mansion"] })) {
        const victim = e.typeId === "minecraft:player" ? fighter(e) : e.typeId === "ants:ant" && e.hasTag("ants_colony");
        if (!victim) continue;
        e.applyDamage(M.TOSS_DAMAGE, boss.isValid ? { cause: "entityAttack", damagingEntity: boss } : { cause: "entityAttack" });
        hit++;
      }
      stats.tossHits += hit;
      mine.hit = hit;
    } catch (e) {
      console.warn(`[ants] mansion toss: ${e}`);
    }
  }, Math.max(1, Math.round(M.TOSS_WARN * 20)));
}

/** Once a second while a player is near: he calls his butlers when half beaten, throws coins, shouts. */
function fightTick(dim, site, key, boss) {
  const f = fightOf(boss);
  const now = system.currentTick;
  if ((calmUntil.get(key) ?? 0) > now) return; // (somebody just got out of the prison: everyone stands still)
  const hp = healthOf(boss);
  if (f.hitters.size && hp.now <= hp.max * M.CALL_AT && !boss.getDynamicProperty("ants:called")) {
    boss.setDynamicProperty("ants:called", true);
    shout(dim, boss.location, CALL_LINE);
    for (let i = 0; i < M.CALLS; i++) {
      const helper = bring(dim, site, key, STAFF, PLAN.calls[i % PLAN.calls.length]);
      particle(dim, "minecraft:large_explosion", { x: helper.location.x, y: helper.location.y + 1, z: helper.location.z });
      stats.called++;
    }
  }
  const target = targetOf(boss);
  if (!target) return;
  const far = far3(target.location, boss.location);
  if (now >= f.nextToss && far <= M.TOSS_RANGE && far >= M.TOSS_MIN) {
    f.nextToss = now + M.TOSS_EVERY * 20;
    toss(boss, target);
  }
  if (f.hitters.size && now >= f.nextTaunt) {
    f.nextTaunt = now + M.TAUNT_EVERY * 20;
    shout(dim, boss.location, TAUNTS[Math.floor(Math.random() * TAUNTS.length)]);
  }
}

world.afterEvents.entityDie.subscribe((ev) => {
  const dead = ev.deadEntity;
  try {
    if (dead?.typeId !== RICH) return;
  } catch {
    return;
  }
  try {
    const f = fights.get(dead.id) ?? fightOf(dead);
    fights.delete(dead.id);
    const killer = playerBehind(ev.damageSource?.damagingEntity);
    if (killer) f.hitters.add(killer.id);
    const where = f.at, dim = f.dim;
    if (!where || !dim) return;
    const rec = all()[f.key];
    if (Array.isArray(rec)) {
      rec[3] = STATE.BEATEN;
      rec[4] = day();
      save();
    }
    const winners = world.getAllPlayers().filter((p) => f.hitters.has(p.id) && p.dimension.id === dim.id && far3(p.location, where) <= M.CREDIT);
    for (const p of winners) win(p);
    for (const p of dim.getPlayers({ location: where, maxDistance: M.SAY_RANGE })) {
      if (!winners.includes(p)) say(p, `§6The Rich Guy is beaten!§r He grabs his top hat and runs.`);
    }
    // his staff give up their jobs
    if (Array.isArray(rec)) {
      later(40, () => {
        let gone = 0;
        for (const mob of mobsOf(dim, siteOf(rec), f.key)) {
          if (mob.typeId !== STAFF) continue;
          particle(dim, "minecraft:large_explosion", { x: mob.location.x, y: mob.location.y + 1, z: mob.location.z });
          mob.remove();
          gone++;
        }
        if (gone) for (const p of winners) say(p, "§7The butlers and guards throw down their trays and go home. The mansion's treasure is yours!");
      });
    }
  } catch (e) {
    console.warn(`[ants] mansion: the Rich Guy's end failed: ${e}`);
  }
});

// ---- caught: the prison ----------------------------------------------------------------------------------------
const prisoners = new Map(); // player id -> { key, since: the tick they were put in, hinted, open } (ants:prisoner on the player is what lasts)
const calmUntil = new Map(); // mansion key -> the tick until which its people stand still
const prisonKey = (player) => {
  try {
    const key = player.getDynamicProperty("ants:prisoner");
    return typeof key === "string" ? key : undefined;
  } catch {
    return undefined;
  }
};
function inCell(site, loc) {
  const [x0, y0, z0, x1, y1, z1] = PLAN.cell.inside;
  return loc.x > site.x + x0 - 0.2 && loc.x < site.x + x1 + 1.2 && loc.z > site.z + z0 - 0.2 && loc.z < site.z + z1 + 1.2
    && loc.y > site.y + y0 - 0.7 && loc.y < site.y + y1 + 1.5;
}
/** Put the loose bricks back (true), or take them out (false). Returns whether the cell was there to do it. */
function setBricks(dim, site, there) {
  let ok = true;
  for (const b of PLAN.cell.bricks) {
    const block = blockAt(dim, at(site, b));
    if (!block) ok = false;
    else if (there ? block.typeId !== LOOSE : block.typeId === LOOSE) block.setType(there ? LOOSE : "minecraft:air");
  }
  return ok;
}

/** Drop a player into the prison cell of this mansion. by: the one who caught them (for the message). */
function catchPlayer(player, key, by) {
  const rec = all()[key];
  if (!Array.isArray(rec) || player.dimension.id !== OVERWORLD) return false;
  const site = siteOf(rec);
  const dim = player.dimension;
  if (!setBricks(dim, site, true)) return false; // (the cell is not loaded: no prison this time)
  let who = "The guards";
  try {
    who = by?.typeId === RICH ? BOSS : by?.getComponent("minecraft:variant")?.value === 1 ? "A security guard" : by ? "A butler" : who;
  } catch {}
  player.teleport(standAt(site, PLAN.cell.stand), { dimension: dim });
  try {
    const h = player.getComponent("minecraft:health");
    if (h.currentValue < M.PRISON_HEAL) h.setCurrentValue(Math.min(h.effectiveMax, M.PRISON_HEAL));
    player.extinguishFire();
  } catch {}
  player.setDynamicProperty("ants:prisoner", key);
  player.setDynamicProperty("ants:mansion_caught", number(player, "ants:mansion_caught") + 1);
  prisoners.set(player.id, { key, since: system.currentTick, hinted: false, open: false });
  stats.caught++;
  try {
    player.playSound("random.door_close", { pitch: 0.6 });
  } catch {}
  title(player, "§cCAUGHT!", "You are in the mansion's prison. Find the way out!");
  say(player, `§6${who} caught you!§r You were dropped into the prison under the mansion. Nothing is lost, and you feel a bit better. There must be a way out... look closely at the walls.`);
  return true;
}

world.afterEvents.entityHurt.subscribe((ev) => {
  try {
    const player = ev.hurtEntity;
    if (player?.typeId !== "minecraft:player") return;
    const by = ev.damageSource?.damagingEntity;
    if (!by?.isValid || !by.hasTag("ants_mansion") || !fighter(player)) return;
    const h = healthOf(player);
    if (h.now <= 0 || h.now > M.CATCH_AT) return;
    const key = by.getDynamicProperty("ants:mansion");
    later(1, () => {
      if (player.isValid && healthOf(player).now > 0) catchPlayer(player, key, by);
    });
  } catch (e) {
    console.warn(`[ants] mansion catch: ${e}`);
  }
});

/** Somebody is out of the cell: tell them, and the mansion's people stand still for a moment. */
function escaped(player, key, site, near) {
  player.setDynamicProperty("ants:prisoner", undefined);
  prisoners.delete(player.id);
  if (!near) return; // (they went somewhere else altogether)
  stats.escapes++;
  const dim = player.dimension;
  const ticks = Math.round(M.CALM * 20);
  calmUntil.set(key, system.currentTick + ticks);
  const cell = standAt(site, PLAN.cell.stand);
  for (const mob of mobsOf(dim, site, key)) {
    if (far3(mob.location, cell) > M.CALM_RANGE) continue;
    effect(mob, "slowness", ticks, 255);
    effect(mob, "weakness", ticks, 255);
    stats.calmed++;
  }
  try {
    player.playSound("random.levelup", { pitch: 1.5, volume: 0.6 });
  } catch {}
  title(player, "§aYou escaped!", "Quick, before the guards notice", 50);
  say(player, `§aYou are out of the prison!§r The mansion's people have not noticed yet: you have about ${Math.round(M.CALM)} seconds.`);
}

/** Once a second for a player who is in a cell: are they out? A hint after a while; and nobody is ever stuck. */
function tendPrisoner(player, key) {
  const rec = all()[key];
  if (!Array.isArray(rec)) {
    escaped(player, key, undefined, false);
    return;
  }
  const site = siteOf(rec);
  const st = prisoners.get(player.id) ?? { key, since: system.currentTick, hinted: false, open: false };
  prisoners.set(player.id, st);
  if (player.dimension.id !== OVERWORLD || !inCell(site, player.location)) {
    escaped(player, key, site, player.dimension.id === OVERWORLD && flat(player.location, middleOf(site)) < 120);
    return;
  }
  const seconds = (system.currentTick - st.since) / 20;
  if (!st.hinted && seconds >= M.HINT_AFTER) {
    st.hinted = true;
    say(player, "§ePsst!§r Two of the bricks in the wall look §lcracked§r... they are loose. Dig them out!");
  }
  if (!st.open && seconds >= M.PRISON_MAX) {
    st.open = true;
    setBricks(player.dimension, site, false);
    stats.fellOut++;
    sound(player, "dig.stone", { pitch: 0.8 });
    say(player, "§eCRACK!§r The loose bricks fall out of the wall by themselves. Off you go, through the hole and up the stairs!");
  }
}

// ---- the caged ants -------------------------------------------------------------------------------------------
const picks = new Map(); // player id -> { dim, pos, kind, start, until }: the lock they are picking right now
const lastRescue = new Map(); // player id -> { kind, joined, id, n } (for the debug dump)
function cageKind(block) {
  try {
    return block?.typeId === CAGE ? (block.permutation.getState("ants:kind") ?? 0) : 0;
  } catch {
    return 0;
  }
}
const openPerm = () => BlockPermutation.resolve(CAGE, { "ants:kind": 0 });
/** The cages that were opened in a mansion are remembered with it (so they are still open if it is ever built again). */
function noteOpened(pos) {
  const near = knownNear(pos, 80)[0];
  if (!near) return;
  const i = PLAN.cages.findIndex((c) => near.site.x + c[0] === pos.x && near.site.y + c[1] === pos.y && near.site.z + c[2] === pos.z);
  if (i < 0) return;
  const bits = String(near.rec[5] ?? "").padEnd(PLAN.cages.length, "0").split("");
  bits[i] = "1";
  near.rec[5] = bits.join("");
  save();
}
function reopenCages(dim, site, key) {
  const bits = String(all()[key]?.[5] ?? "");
  PLAN.cages.forEach((c, i) => {
    if (bits[i] !== "1") return;
    const block = blockAt(dim, at(site, c));
    if (block?.typeId === CAGE) block.setPermutation(openPerm());
  });
}
/** How many ants this player's colony has, and how many it may have with rescued ants: { size, cap }. */
function roomFor(player) {
  return { size: colonySize(player), cap: (number(player, "ants:nest_room") || J.MAX_COLONY) + M.RESCUE_OVER };
}
const pickBar = (part) => {
  const n = Math.max(0, Math.min(8, Math.round(part * 8)));
  return `§ePicking the lock... §a${"▮".repeat(n)}§8${"▯".repeat(8 - n)}`;
};

function tapCage(player, block) {
  const kind = cageKind(block);
  if (!kind) {
    if (block.typeId === CAGE) actionBar(player, "§7This cage is open: its ant is free.");
    return;
  }
  if (picks.has(player.id)) return;
  const sp = BY_ID[kind];
  if (!hasColony(player)) {
    say(player, `§eThe ${sp?.name ?? "ant"} in this cage wants to join a colony.§r Start yours first (choose an ant in the Ant Guide and use the Queen Egg), then come back and set it free!`);
    return;
  }
  const now = system.currentTick;
  picks.set(player.id, { dim: block.dimension, pos: { ...block.location }, kind, start: now, until: now + Math.round(M.PICK * 20) });
  sound(player, "random.click", { pitch: 1.4 });
  actionBar(player, pickBar(0));
}

/** The lock is open: the cage is empty from now on and its ant is out. */
function openCage(player, pick) {
  const block = blockAt(pick.dim, pick.pos);
  if (cageKind(block) !== pick.kind) return;
  block.setPermutation(openPerm());
  noteOpened(pick.pos);
  const sp = BY_ID[pick.kind];
  const n = number(player, "ants:rescued") + 1;
  player.setDynamicProperty("ants:rescued", n);
  stats.freed++;
  // the ant comes out on the free side of the cage that is nearest to the player
  const mid = { x: pick.pos.x + 0.5, y: pick.pos.y, z: pick.pos.z + 0.5 };
  let spot;
  for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const q = { x: mid.x + dx, y: mid.y, z: mid.z + dz };
    const here = blockAt(pick.dim, q);
    if (here?.isAir && (!spot || far3(q, player.location) < far3(spot, player.location))) spot = q;
  }
  spot ??= { ...player.location };
  const room = roomFor(player);
  const joins = room.size < room.cap;
  const ant = pick.dim.spawnEntity("ants:ant", spot, { spawnEvent: `ants:colony_${sp.key}` });
  sound(player, "random.door_open", { pitch: 1.3 });
  for (let i = 0; i < 6; i++) particle(pick.dim, "minecraft:heart_particle", { x: spot.x + Math.random() - 0.5, y: spot.y + 0.4 + Math.random() * 0.6, z: spot.z + Math.random() - 0.5 });
  if (joins) {
    ant.addTag("ants_colony");
    ant.addTag("ants_rescued");
    ant.addTag("ants_coming_home");
    if (M.SAFE) shield(ant);
    ant.setDynamicProperty("ants:queen", player.getDynamicProperty("ants:queen_id"));
    later(2, () => {
      ant.getComponent("minecraft:tameable")?.tame(player);
      setJob(ant, JOB.FOLLOW, false);
    });
    player.setDynamicProperty("ants:colony_size", room.size + 1);
    stats.joined++;
    say(player, `§a<${sp.name}>§r Thank you! I am coming with you - I belong to your colony now! §7(${n} ${n === 1 ? "ant" : "ants"} rescued. She follows you home, and nothing can hurt her on the way.)`);
  } else {
    // (tagged as a colony ant although it joins no colony: without the tag points.js takes it for a wild ant
    //  and pays "You spotted a wild Green Ant!" on top - found in the tests as 16 points instead of 8)
    ant.addTag("ants_colony");
    ant.addTag("ants_going_home");
    stats.sentHome++;
    later(60, () => {
      for (let i = 0; i < 8; i++) particle(pick.dim, "minecraft:villager_happy", { x: ant.location.x + Math.random() - 0.5, y: ant.location.y + 0.3 + Math.random() * 0.5, z: ant.location.z + Math.random() - 0.5 });
      ant.remove();
    });
    say(player, `§a<${sp.name}>§r Thank you! Your nest is full to the top, so I will run home to my own colony. Here - a little something for you! §7(${n} ants rescued.)`);
  }
  award(player, "ant_rescued");
  lastRescue.set(player.id, { kind: sp.key, joined: joins, id: ant.id, n, size: room.size, cap: room.cap });
  if (prisonKey(player)) say(player, `§a<${sp.name}>§r Psst - two bricks in this wall are §lloose§r. That is the way out!`);
}

// the lock picks itself while the player stays close
system.runInterval(() => {
  if (!picks.size) return;
  const now = system.currentTick;
  for (const [id, pick] of picks) {
    const player = world.getAllPlayers().find((p) => p.id === id);
    try {
      const mid = { x: pick.pos.x + 0.5, y: pick.pos.y + 0.5, z: pick.pos.z + 0.5 };
      if (!player || player.dimension.id !== pick.dim.id || far3(player.location, mid) > M.PICK_REACH || cageKind(blockAt(pick.dim, pick.pos)) !== pick.kind) {
        picks.delete(id);
        stats.letGo++;
        if (player) actionBar(player, "§7You let go of the lock. Stay close to the cage while you pick it.");
      } else if (now >= pick.until) {
        picks.delete(id);
        openCage(player, pick);
      } else actionBar(player, pickBar((now - pick.start) / Math.max(1, pick.until - pick.start)));
    } catch (e) {
      picks.delete(id);
      console.warn(`[ants] mansion cage: ${e}`);
    }
  }
}, 4);

// tapping a cage (or biting it: a cage never breaks)
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block?.typeId !== CAGE) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  system.run(() => {
    try {
      if (player.isValid && block.isValid) tapCage(player, block);
    } catch (e) {
      console.warn(`[ants] mansion cage tap failed: ${e}`);
    }
  });
});
world.afterEvents.entityHitBlock.subscribe((ev) => {
  if (ev.damagingEntity?.typeId !== "minecraft:player" || ev.hitBlock?.typeId !== CAGE) return;
  try {
    tapCage(ev.damagingEntity, ev.hitBlock);
  } catch (e) {
    console.warn(`[ants] mansion cage bite failed: ${e}`);
  }
});

// A rescued ant is safe until it is home. (Found in the tests: the mansion's people go for colony ants as they go
// for players, and a freed Ghost Ant - 6 health - waiting on the terrace was gone within half a minute.) While it
// is on its way it has the game's own Resistance at full strength, topped up twice a second.
function shield(ant) {
  effect(ant, "resistance", 60, 4);
}
system.runInterval(() => {
  if (!M.SAFE) return;
  const seen = new Set();
  for (const player of world.getAllPlayers()) {
    try {
      const dim = player.dimension;
      if (seen.has(dim.id)) continue;
      seen.add(dim.id);
      for (const ant of dim.getEntities({ type: "ants:ant", tags: ["ants_coming_home"] })) shield(ant);
    } catch {}
  }
}, 10);
// (for the tests' printout: is a rescued ant hit by the mansion's people, and does one ever fall?)
world.afterEvents.entityHurt.subscribe((ev) => {
  try {
    const ant = ev.hurtEntity;
    if (ant?.typeId !== "ants:ant" || !ant.hasTag("ants_rescued")) return;
    if (ev.damageSource?.damagingEntity?.hasTag("ants_mansion")) stats.antHits++;
  } catch {}
});
world.afterEvents.entityDie.subscribe((ev) => {
  try {
    const ant = ev.deadEntity;
    if (ant?.typeId !== "ants:ant" || !ant.hasTag("ants_rescued")) return;
    stats.lost.push({ kind: BY_ID[ant.getProperty("ants:type")]?.key ?? null, by: ev.damageSource?.damagingEntity?.typeId ?? null, cause: ev.damageSource?.cause ?? null, home: !ant.hasTag("ants_coming_home") });
    if (stats.lost.length > 10) stats.lost.shift();
  } catch {}
});

/** Rescued ants that have reached their new queen pick a job like any new ant. */
function welcomeHome(queen, ants, owner) {
  let home = 0, last;
  for (const ant of ants) {
    if (!ant.hasTag("ants_coming_home") || far3(ant.location, queen.location) > M.HOME_NEAR) continue;
    ant.removeTag("ants_coming_home");
    try {
      ant.removeEffect("resistance"); // (at home she is a worker like any other)
    } catch {}
    ant.setDynamicProperty("ants:jobn", undefined); // (jobs.js gives an ant with no job one on its next look)
    last = BY_ID[ant.getProperty("ants:type")];
    home++;
  }
  if (!home) return;
  stats.cameHome += home;
  if (owner) say(owner, home === 1 ? `§aYour rescued ${last?.name ?? "ant"} is home!§r She is one of your workers now and picks herself a job.` : `§aYour ${home} rescued ants are home!§r They are your workers now and pick themselves jobs.`);
}

// ---- looking after the mansions near players -------------------------------------------------------------
const missing = new Map(); // mansion key -> how many times in a row its Rich Guy was not there

/** Keep a mansion's people where they belong, run the fight, and bring a new Rich Guy when it is time. */
function tend(dim, key, rec) {
  const site = siteOf(rec);
  const bossPost = at(site, PLAN.boss);
  if (!blockAt(dim, bossPost) || !blockAt(dim, at(site, PLAN.front))) return; // (not all there right now)
  if (rec[3] === STATE.BEATEN && M.MOVE_IN_DAYS > 0 && day() - (rec[4] ?? 0) >= M.MOVE_IN_DAYS) {
    rec[3] = STATE.HOME;
    save();
    populate(dim, site, key);
    note(key, "moved in");
    return;
  }
  const topFloor = site.y + PLAN.top_floor;
  let boss;
  for (const mob of mobsOf(dim, site, key)) {
    const l = mob.location;
    const out = l.x < site.x - M.LEASH || l.x > site.x + SX + M.LEASH || l.z < site.z - M.LEASH || l.z > site.z + SZ + M.LEASH || l.y < site.y - 2;
    if (mob.typeId === RICH) {
      boss = mob;
      if (out || l.y < topFloor - 1.5) {
        mob.teleport(standAt(site, PLAN.boss));
        stats.fetched++;
      }
    } else if (out) {
      const post = String(mob.getDynamicProperty("ants:post") ?? "").split(",").map(Number);
      if (post.length === 3 && post.every(Number.isFinite)) mob.teleport(standAt(site, post));
      stats.fetched++;
    }
  }
  if (rec[3] !== STATE.HOME) return;
  if (boss) {
    missing.delete(key);
    fightTick(dim, site, key, boss);
  } else {
    // (he should be here: after a few looks, a new one walks in)
    const n = (missing.get(key) ?? 0) + 1;
    missing.set(key, n);
    if (n >= 4) {
      missing.delete(key);
      bringBoss(dim, site, key);
      stats.respawned++;
    }
  }
}

// Every second: build the mansions of spots near players, look after the ones near players, tell players who come close.
const found = new Map(); // player id -> Set of mansions they have been told about
system.runInterval(() => {
  const tended = new Set();
  for (const player of world.getAllPlayers()) {
    try {
      const dim = player.dimension;
      const cell = prisonKey(player);
      if (cell) tendPrisoner(player, cell);
      if (dim.id !== OVERWORLD) continue;
      const loc = player.location;
      if (enabled) {
        for (const spot of spotsNear(loc)) {
          if (spot.far > M.BUILD_NEAR + M.SHIFT * M.SHIFT_RINGS) break;
          if (!all()[spot.key] && spot.far <= M.BUILD_NEAR) wakeSpot(dim, spot);
        }
      }
      const told = found.get(player.id) ?? new Set();
      found.set(player.id, told);
      for (const { key, rec, site, far } of knownNear(loc, M.SEE + 40)) {
        if (!tended.has(key)) {
          tended.add(key);
          if (rec[3] === STATE.BUILDING) {
            if (!jobs.has(key) && system.currentTick >= (retryAt.get(key) ?? 0)) startBuild(dim, site, key); // (it was stopped half way)
          } else tend(dim, key, rec);
        }
        if (far > M.SEE) {
          told.delete(key);
          continue;
        }
        if (told.has(key) || rec[3] === STATE.BUILDING) continue;
        told.add(key);
        if (rec[3] === STATE.HOME) {
          say(player, `§6You found a ${NAME}!§r Five floors, butlers, guards and a vault full of gold - and the Rich Guy at the very top. Beat him and your colony wins a prize! §7(Next: ${nextPrize(winsOf(player))}.)`);
          title(player, `§6${NAME}`, "The Rich Guy lives on the fifth floor", 60);
        } else say(player, `§7This is a ${NAME} whose Rich Guy is beaten. Its rooms are quiet now.`);
        try {
          player.playSound("random.orb", { pitch: 0.6 });
        } catch {}
      }
    } catch (e) {
      console.warn(`[ants] mansion look-out failed: ${e}`);
    }
  }
}, 20);

function readSwitch() {
  enabled = world.getDynamicProperty("ants:mansions_off") !== true;
}
world.afterEvents.worldLoad.subscribe(readSwitch);
try {
  readSwitch(); // (when the scripts are loaded again with /reload the world is already there)
} catch {}

// ---- finding one -------------------------------------------------------------------------------------------
/** The nearest mansion with a Rich Guy at home, and the nearest place where one MAY be: { home, maybe, beaten } (each { x, z, far } or undefined). */
function nearest(loc) {
  const known = knownNear(loc);
  const pick = (state) => {
    const k = known.find((m) => m.rec[3] === state);
    return k ? { ...middleOf(k.site), far: Math.round(k.far) } : undefined;
  };
  const maybe = spotsNear(loc, 2).find((s) => !all()[s.key]);
  return { home: pick(STATE.HOME) ?? pick(STATE.BUILDING), beaten: pick(STATE.BEATEN), maybe };
}
function findText(player) {
  if (player.dimension.id !== OVERWORLD) return `A ${NAME} only stands in the normal world (the Overworld).`;
  const n = nearest(player.location);
  const lines = [];
  if (n.home) lines.push(`§6The nearest ${NAME}§r is ${whereText(player.location, n.home)}.`);
  if (n.maybe && (!n.home || n.maybe.far < n.home.far)) {
    lines.push(`${n.home ? "People say there is another one" : `§6People say there is a ${NAME}§r`} ${whereText(player.location, n.maybe)}. (It is built when you come near - if the ground there suits.)`);
  }
  if (!lines.length) lines.push(`Nobody knows of a ${NAME} near here. Travel on and ask again.`);
  if (n.beaten && n.beaten.far < 200) lines.push(`§7(The one ${whereText(player.location, n.beaten)} is the one whose Rich Guy is beaten.)`);
  return lines.join("\n");
}

// ---- the Ant Guide page ------------------------------------------------------------------------------------
function prizeLines(wins) {
  const tick = (n) => (wins >= n ? "§a✔§r" : "§7-§r");
  const lines = WALLS.map((w) => `${tick(w.wins)} ${w.wins}: your nest's walls turn to §l${w.key}§r`);
  lines.push(`${tick(GOLDEN.wins)} ${GOLDEN.wins}: the §6${GOLDEN.name}§r (everything ${Math.round(GOLDEN.discount * 100)}% cheaper, and ${GOLDEN.vault})`);
  return lines;
}
async function guidePage(player) {
  const wins = winsOf(player);
  const form = new ActionFormData()
    .title(NAME)
    .body(
      [
        findText(player),
        "",
        "§lThe house§r has FIVE floors. The stairs are at the ends of the long hall, and they swap ends on every floor. Butlers and security guards will try to throw you out.",
        "§lThe Rich Guy§r waits in his throne hall on the fifth floor. He hits with his cane and throws bags of gold coins: when you see the ring of fire on the floor, MOVE. Half beaten, he calls two butlers.",
        `§lBring help:§r your ants fight for you (the Alarm Scent calls them). Look in the vault on the fourth floor!`,
        "§lCaught!§r Nobody is beaten for good in the mansion: at two hearts you are caught and dropped into the prison in the cellar. Nothing is lost. Look for the cracked bricks in the wall...",
        `§lCaged ants:§r the Rich Guy keeps ${PLAN.cages.length} ants in cages, five of every kind. Tap a cage and stay close while the lock is picked: the ant follows you home and joins your colony (nothing can hurt it on the way). You have rescued §l${number(player, "ants:rescued")}§r.`,
        "",
        `§lYou have beaten ${wins} Rich Guy${wins === 1 ? "" : "s"}.§r Each mansion has one. The prizes:`,
        ...prizeLines(wins),
        `Every win also pays ${CURRENCY}.`,
      ].join("\n"),
    )
    .button("OK");
  await form.show(player);
}
addGuideButton({
  label: NAME,
  icon: "textures/ants/items/mansion",
  run: (player) => guidePage(player).catch((e) => console.warn(`[ants] mansion page failed: ${e}`)),
});

// ---- commands ---------------------------------------------------------------------------------------
// /scriptevent ants:mansion here        build one right in front of you (north of you; its front door looks at you)
// /scriptevent ants:mansion find        where the nearest one is (or where one may be)
// /scriptevent ants:mansion win         as if you had just beaten a Rich Guy (the next prize)
// /scriptevent ants:mansion wins <n>    set how many you have beaten (0 = start again; the nest follows)
// /scriptevent ants:mansion buy <thing> buy from the Rich Guy's Vault without the screen (top_hat, money_rain, golden_cane, royal_banquet)
// /scriptevent ants:mansion escape      out of the prison cell, on to the terrace
// /scriptevent ants:mansion catch       be caught: into the prison cell of the mansion you are at
// /scriptevent ants:mansion remove      take the one you are at away again
// /scriptevent ants:mansion on | off    new mansions turn up by themselves / no new ones
const NO_BUY = {
  locked: `§eThe ${GOLDEN.vault} opens when you have beaten ${GOLDEN.wins} Rich Guys.`,
  unknown: `§cNo such thing in the vault. There are: ${VAULT.map((v) => v.key).join(", ")}.`,
};
addCommand("mansion", (player, words) => {
  const dim = player.dimension;
  if (words[0] === "here") {
    const px = Math.floor(player.location.x), pz = Math.floor(player.location.z);
    const site = { x: px - Math.floor(SX / 2), y: Math.floor(player.location.y + 0.01) - 1, z: pz - 3 - SZ };
    if (!blockAt(dim, site) || !blockAt(dim, at(site, [SX - 1, 0, SZ - 1])) || !blockAt(dim, at(site, [SX - 1, 0, 0])) || !blockAt(dim, at(site, [0, 0, SZ - 1]))) {
      say(player, "§eThat part of the world is not ready yet.§r Try again in a moment.");
      return;
    }
    if (site.y - PLAN.deep < dim.heightRange.min || site.y + SY >= dim.heightRange.max) {
      say(player, "§eNot here: the mansion (and its cellar) would not fit between the bottom and the top of the world.");
      return;
    }
    const nest = nestOf(player);
    if (nest && nest.dimension.id === dim.id && flat(nest.location, middleOf(site)) < 48) {
      say(player, "§eNot on top of your own nest!§r Walk a bit further away from it and try again.");
      return;
    }
    const key = `h${site.x},${site.z}`;
    remember(key, site, STATE.BUILDING);
    startBuild(dim, site, key);
    (found.get(player.id) ?? found.set(player.id, new Set()).get(player.id)).add(key);
    say(player, `§6A ${NAME}!§r It is going up right in front of you (to the north). The front door looks your way.`);
  } else if (words[0] === "find") {
    say(player, findText(player));
  } else if (words[0] === "win") {
    win(player);
  } else if (words[0] === "wins") {
    const n = Math.max(0, Math.floor(Number(words[1]) || 0));
    player.setDynamicProperty("ants:mansion_wins", n);
    const queen = queenOf(player);
    if (queen) {
      queen.setDynamicProperty("ants:mansion_wins", n);
      syncColony(queen, player);
    }
    say(player, `§7Rich Guys beaten: ${n}.`);
  } else if (words[0] === "buy") {
    const result = buyVault(player, words[1]);
    say(player, result.ok ? `§6You got the ${VAULT_BY_KEY[words[1]].name}!§r §7(-${result.cost} ${CURRENCY})` : (NO_BUY[result.reason] ?? `§cYou need ${result.missing} more ${CURRENCY}.`));
  } else if (words[0] === "escape") {
    const key = prisonKey(player);
    const rec = key ? all()[key] : undefined;
    if (!Array.isArray(rec)) say(player, "§7You are not in a mansion's prison.");
    else player.teleport(standAt(siteOf(rec), PLAN.cell.out), { dimension: dim });
  } else if (words[0] === "catch") {
    const near = dim.id === OVERWORLD ? knownNear(player.location, 120)[0] : undefined;
    if (!near || !catchPlayer(player, near.key)) say(player, `There is no ${NAME} right here.`);
  } else if (words[0] === "remove") {
    const near = dim.id === OVERWORLD ? knownNear(player.location, 80)[0] : undefined;
    if (!near) say(player, `There is no ${NAME} right here.`);
    else {
      unbuild(dim, near.site, near.key);
      say(player, `The ${NAME} is gone.`);
    }
  } else if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:mansions_off", !enabled);
    tell(player, enabled ? `New ${NAME}s turn up by themselves.` : `No new ${NAME}s turn up by themselves.`);
  } else {
    tell(player, "mansion: here | find | win | wins <n> | buy <thing> | escape | catch | remove | on | off");
  }
});

// for tests:  /scriptevent ants:debug mset TOSS_EVERY 2      change one of the M numbers above until the world is closed
addDebugCommand("mset", (player, words) => {
  if (words[0] in M && Number.isFinite(Number(words[1]))) M[words[0]] = Number(words[1]);
});

addDebug("mansion", (player) => {
  const dim = player.dimension;
  const round = (n) => Math.round(n * 100) / 100;
  const near = dim.id === OVERWORLD ? knownNear(player.location, 120)[0] : undefined;
  const queen = queenOf(player);
  let people = null;
  if (near) {
    people = mobsOf(dim, near.site, near.key).map((e) => ({
      id: e.id, kind: e.typeId === RICH ? "rich_guy" : e.getComponent("minecraft:variant")?.value === 1 ? "guard" : "butler",
      at: [round(e.location.x), round(e.location.y), round(e.location.z)], floor: floorOf(near.site, e.location.y),
      hp: healthOf(e).now, max: healthOf(e).max, post: e.getDynamicProperty("ants:post") ?? null, name: e.nameTag,
    }));
  }
  return {
    M, on: enabled, wins: winsOf(player), golden: goldenShop(player), next: nextPrize(winsOf(player)),
    queenWins: queen ? number(queen, "ants:mansion_wins") : null, wall: queen ? nestWall(queen) : null, wantWall: wallFor(winsOf(player)),
    hat: hatOn(player), rain: Math.max(0, (rains.get(player.id) ?? 0) - system.currentTick),
    prisoner: prisonKey(player) ?? null, caught: number(player, "ants:mansion_caught"),
    calm: near ? Math.max(0, (calmUntil.get(near.key) ?? 0) - system.currentTick) : 0,
    rescued: number(player, "ants:rescued"), queenRescued: queen ? number(queen, "ants:rescued") : null, room: roomFor(player),
    pick: picks.has(player.id) ? { ...picks.get(player.id).pos, kind: picks.get(player.id).kind, left: picks.get(player.id).until - system.currentTick } : null,
    rescue: lastRescue.get(player.id) ?? null,
    known: knownNear(player.location).length, find: dim.id === OVERWORLD ? nearest(player.location) : null, findText: findText(player),
    spots: spotsNear(player.location).slice(0, 4).map((s) => ({ ...s, rec: all()[s.key] ?? null })),
    log: buildLog.slice(-12), tries: tries.slice(-30), stats, jobs: [...jobs.keys()], heard: heard.slice(-6),
    said: lastSaid.get(player.id) ?? null, title: lastTitle.get(player.id) ?? null, buy: lastBuy.get(player.id) ?? null,
    told: saidLog.get(player.id) ?? [],
    prizes: prizeLines(winsOf(player)), vault: VAULT.map((row) => vaultButton(player, row)),
    site: near
      ? { key: near.key, ...near.site, state: near.rec[3], day: near.rec[4] ?? 0, far: round(near.far), middle: middleOf(near.site),
          opened: String(near.rec[5] ?? "").split("").filter((c) => c === "1").length, inCell: inCell(near.site, player.location),
          floor: floorOf(near.site, player.location.y), people }
      : null,
  };
});
