// Santa's Workshop: a red-and-white house in a patch of magic snow, where elves make toys and bake treats
// and Santa fills the stockings that hang over the great fireplace.
//
// THE HOUSE: two floors under a thick snowy roof. Downstairs the TOY WORKSHOP (elves at their benches, a
// conveyor that runs, six toy shelves), the KITCHEN, the STOCKING HALL (the fireplace with its row of
// stockings, a big tree with presents under it) and the WRAPPING ROOM. Upstairs SANTA'S OFFICE (his big red
// chair, the Naughty & Nice List on a lectern), the elves' bunk room and a storeroom full of chests.
//
// NAUGHTY OR NICE: taking the thing out of a stocking, a toy off a toy shelf, or opening one of the
// workshop's chests is NAUGHTY (each one counts). So is biting Santa. A naughty ant must not be SEEN:
// an elf sees S.ELF_SEES blocks (half that if you sneak, and never through a wall) and shouts "SANTAAA!";
// Santa himself sees S.SANTA_SEES blocks. Then Santa comes for you. When he is within S.CATCH blocks
// (S.CATCH_CALLED after an elf called him):
//     NICE (you took nothing)        a present (one toy and one treat), once every game day
//     NAUGHTY                        "HO HO... NO!" - THE BATTLE
// Naughty goes back to nothing when you win the battle, when you are sent home, or after one game day.
//
// THE BATTLE: Santa has a health bar while he is cross. His moves: the BELLY BUMP (it sends you flying),
// the SNOWBALL STORM (a fan of snowballs at anyone who keeps away) and the LUMP OF COAL (a ring of
// snowflakes shows where it lands - move!). Half beaten he shouts "ELVES! Help me!" and for a while the
// elves throw snowballs too - SOFT ones, that only push. The elves never hurt anybody.
//     CAUGHT, NOT BEATEN: an ant he brings down to two hearts is put outside the front door, healed a
//     little; what they took from the workshop is taken back and they get a Lump of Coal. Nothing else is lost.
//     BEATEN: Santa never dies. At his last bit of health he laughs "You win!", gives everybody who fought
//     a Big Gift Sack and flies off in his sleigh. He is back the next game morning.
//
// THE PRIZES: every win a Big Gift Sack (use it: toys, treats and Ant Points). The FIRST win also the
// Santa Hat for your ant (use it to put it on or take it off) and a Christmas Stocking for your nest
// (hang it up: Santa fills it with one toy or treat every game morning).
// TOYS: tap your queen holding one and it goes into the colony's toy box - the baby ants love it (Ant Points).
//
// How a workshop gets into the world: like the Rich Guy's Mansion, no world generation. The Overworld is
// cut into squares (SPOTS.cell blocks wide) and most squares have one spot. When a player first comes within
// S.BUILD_NEAR blocks of a spot, this file looks at the ground there and at a few places round it and
// builds the house from the plan in scripts/santa_table.js (made by tools/ants/santa_gen.py).
//
// Saved in the world:   ants:workshops (JSON: for every spot that was looked at, the corner of the house, its
//                       floor level, its state, the day Santa flew off and the day the stockings were last
//                       filled - or why there is none), ants:workshops_off (true = no new ones).
// Saved on the player:  ants:naughty (how many naughty things), ants:naughty_at (when the last one was),
//                       ants:santa_took (JSON: what they took from workshops and still owe), ants:santa_wins,
//                       ants:santa_gift (the game day of Santa's last present), ants:santa_hat_on,
//                       ants:santa_caught (how often they were put outside),
//                       ants:nest_stocking (JSON: where their Christmas Stocking hangs), ants:nest_stocking_day.
// Saved on the queen:   ants:toy_box (JSON: how many of each toy the baby ants have).
// Saved on a workshop mob: ants:workshop (which workshop), ants:post ("x,y,z": where it belongs), ants:yaw (the
//                       way an elf looks at its bench), and on Santa ants:hitters (the players who hurt him).
import { world, system, BlockPermutation, BlockVolume, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { NAME, BOSS, SANTA, ELF, GOAL, STOCKING, SHELF, PRESENT, NEST_STOCKING, ITEMS, NAMES, SPOTS, MOBS, TOYS, TREATS, SACK, LOOT, PLAN } from "./santa_table.js";
import { CURRENCY } from "./shop_table.js";
import { tell, actionBar, sound, particle, effect, isAnt, later } from "./util.js";
import { addGuideButton } from "./menu.js";
import { addCommand, addDebug, addDebugCommand } from "./commands.js";
import { queenOf, nestOf, addFoodValues } from "./colony.js";
import { onTap } from "./taps.js";
import { award, first } from "./points.js";

// ---- things you can tune ----------------------------------------------------------------
// (blocks and seconds)
export const S = {
  // ---- where a workshop may stand
  BUILD_NEAR: 64, // a workshop is built when a player first comes this close to the middle of its spot...
  NOT_NEAR_NEST: 64, // ...but never this close to a player's own nest
  SHIFT: 16, // a spot whose ground does not suit looks for better ground this many blocks to every side...
  SHIFT_RINGS: 2, // ...and this many times as far
  PATIENCE: 30, // seconds it waits for land that is not loaded yet before it looks at the next place instead
  SAMPLE: 3, // it looks at the ground every this many blocks
  LEVEL: 0.6, // the floor is put where this share of the ground is at or below it
  WATER: 0.25, // at most this share of the ground may be water...
  DIG: 8, // ...ground up to this much higher than the floor is dug away...
  FILL: 6, // ...and dips up to this deep get a stone foundation...
  ROUGH: 0.1, // ...but at most this share of the ground may be higher or deeper than that
  PER_TICK: 60, // boxes of blocks put down each tick while the house goes up
  SEE: 56, // "You found Santa's Workshop!" when you come this close
  LEASH: 6, // Santa is fetched back when he strays this far outside the yard
  // ---- Santa's rounds
  STAY: 20, // seconds he stays in a room before he walks on to the next
  WALK_MAX: 45, // seconds he may take to walk there; after that he is simply there (he knows every shortcut)
  STRAY: 7, // while he stays in a room he strolls about; this far from his place he turns back
  // ---- naughty or nice
  ELF_SEES: MOBS.elf.sees, // an elf sees a naughty ant this far away (with nothing in between)...
  SANTA_SEES: MOBS.santa.sees, // ...and Santa this far...
  SNEAK: 0.5, // ...times this when the ant is sneaking
  CALL_EVERY: 4, // seconds between two shouts of "SANTAAA!"
  ALARM: 3, // seconds an elf waves its arms and rings its bell
  CATCH: 3, // Santa catches an ant that is this close to him...
  CATCH_CALLED: 6, // ...or this close after an elf called him
  COME_MAX: 12, // seconds after a call until he is simply there (POOF!), if the ant is still in the house
  FORGET: 20, // seconds without anybody seeing the naughty ant before Santa goes back to his rounds
  GREET_EVERY: 30, // seconds between two "Merry Christmas!" for the same ant
  NAUGHTY_DAYS: 1, // game days until naughty things are forgotten
  // ---- the battle
  BUMP_PUSH: 1.3, // the belly bump sends you this hard away from him...
  BUMP_LIFT: 0.45, // ...and this hard up
  SNOW_EVERY: 5, // seconds between two snowball storms
  SNOW_MIN: 4, // he throws at an enemy at least this far away...
  SNOW_MAX: 14, // ...and at most this far
  SNOW_FAN: 5, // snowballs in one storm...
  SNOW_SPREAD: 9, // ...this many degrees apart
  SNOW_SPEED: 0.9, // blocks a snowball flies each tick
  SNOW_HIT: 1.3, // a snowball that comes this close to you has hit you (only one snowball of a storm counts)
  SNOW_DAMAGE: 1, // what a storm's snowball takes (1 = half a heart)
  SNOW_PUSH: 0.45, // ...and how hard it pushes (the elves' soft ones push like this too, and take nothing)
  COAL_EVERY: 8, // seconds between two lumps of coal
  COAL_MIN: 3, // he lobs it at an enemy at least this far away...
  COAL_MAX: 14, // ...and at most this far
  COAL_WARN: 1.2, // seconds you see where it will land before it does
  COAL_RADIUS: 2.2, // everyone this close to where it lands is hit
  COAL_DAMAGE: 4, // ...for this much
  HELP_AT: 0.5, // when Santa is down to this share of his health he calls the elves...
  HELP: 15, // ...and they throw soft snowballs for this many seconds...
  ELF_THROW_EVERY: 1.5, // ...one every this many seconds each...
  ELF_THROWS: 12, // ...at an enemy up to this far away that they can see
  TAUNT_EVERY: 9, // seconds between the things he shouts
  SAY_RANGE: 24, // players this close hear what he and the elves shout
  GIVE_UP: 24, // when no enemy has been this close to him...
  COOL: 8, // ...for this many seconds, he calms down (and is as good as new)
  WIN_AT: 1, // health at which Santa laughs and gives up (he never dies)
  CREDIT: 40, // players who hurt him and are within this many blocks when he gives up get the win
  // ---- caught
  CATCH_AT: 4, // health: a player Santa brings down to this (4 = two hearts) is caught, not beaten...
  HOME_HEAL: 10, // ...and is put outside with at least this much health (10 = five hearts)...
  SPARE: 30, // ...and for this many seconds Santa does not come for them again
  // ---- other things
  BELT: 1, // 1 = the conveyor in the toy workshop runs (0 = it stands still: for tests that look at every block)
  WATCH: 12, // a chest you opened is watched (what did you take?) until you are this far from it
  STOCKING_NEAR: 48, // "Santa has been!" when your nest's stocking is filled and you are this close
};
const FOUNDATION = "minecraft:cobblestone"; // what goes under the house where the ground dips
const TAUNTS = [
  "You are going straight on the NAUGHTY list!",
  "Ho ho ho! Take THAT!",
  "No cookies for naughty ants!",
  "I have wrestled reindeer bigger than you!",
  "Those toys are for good little ants!",
  "You will get nothing but COAL this year!",
];
const NAUGHTY_LINE = "HO HO... NO! Somebody has been NAUGHTY!";
const HELP_LINE = "ELVES! Help me!";
const WIN_LINE = "HO HO HO! What a strong little ant! You win!";
const CAUGHT_LINE = "Ho ho ho! Out you go. Be NICE next time!";
const COOL_LINE = "Hmph! And stay out of my workshop, you naughty ant!";
const ELF_LINE = "SANTAAA! A naughty ant!";
// ground a workshop may stand on: what the world itself is made of (anything else on top of the ground = somebody built there)
const NATURAL = /^minecraft:(grass_block|dirt|coarse_dirt|podzol|mycelium|dirt_with_roots|moss_block|pale_moss_block|mud|muddy_mangrove_roots|sand|red_sand|gravel|suspicious_sand|suspicious_gravel|clay|snow|ice|packed_ice|blue_ice|powder_snow|stone|granite|diorite|andesite|deepslate|tuff|calcite|dripstone_block|sandstone|red_sandstone|terracotta|hardened_clay|[a-z_]+_terracotta|[a-z_]+_ore|basalt|smooth_basalt|blackstone|magma|obsidian|mossy_cobblestone|sulfur|cinnabar|bedrock)$/;
// small plants (they are simply cleared away)...
const SOFT = /(short_grass|tall_grass|fern|flower|tulip|dandelion|poppy|orchid|allium|azure_bluet|daisy|lily_of_the_valley|lilac|peony|bush$|snow_layer|leaf_litter|pink_petals|sapling|mushroom$|dry_grass|sugar_cane|reeds|seagrass|kelp|waterlily|lily_pad|vine|moss_carpet|hanging_moss|dripleaf|deadbush|torchflower|pitcher|wildflowers|cactus_flower|firefly_bush|^ants:.*_(plant|tree)$)/;
// ...and trees and other things that grow: the ground is what is under them
const GROWN = /(leaves|_log$|_wood$|_stem$|mushroom_block$|^minecraft:(bamboo|cactus|bee_nest|pumpkin|melon_block|mangrove_roots|azalea|flowering_azalea|cocoa|web|pointed_dripstone)$)/;
// ---------------------------------------------------------------------------------------

const [BX0, , BZ0, BX1, BY1, BZ1] = PLAN.box;
const [HW, , HD] = PLAN.house;
const OVERWORLD = "minecraft:overworld";
const STATE = { BUILDING: 0, HOME: 1, AWAY: 2 };
const TOY_BY_ID = Object.fromEntries(TOYS.map((t) => [t.id, t]));
const TREAT_BY_ID = Object.fromEntries(TREATS.map((t) => [t.id, t]));
const GOODIES = [...TOYS, ...TREATS]; // what a stocking may hold
addFoodValues(Object.fromEntries(TREATS.map((t) => [t.id, t.food])));

let enabled = true;
// (for the debug dump, so tests can see what a player was told and given)
const lastSaid = new Map(); // player id -> the last chat line from this file
const lastTitle = new Map(); // player id -> the last big title
const lastBar = new Map(); // player id -> the last line over the hotbar
const saidLog = new Map(); // player id -> the last few chat lines and titles, oldest first
function logFor(player, text) {
  const log = saidLog.get(player.id) ?? [];
  saidLog.set(player.id, log);
  log.push(text);
  if (log.length > 12) log.shift();
}
const heard = []; // the last things Santa and the elves shouted
const buildLog = []; // what became of the spots: { key, did }
const stats = { built: 0, badBlocks: [], calls: 0, lastCall: null, santaSaw: 0, shortcuts: 0, poofs: 0, arrivals: 0, presents: 0, greets: 0, fights: 0,
  bumps: 0, storms: 0, snowballs: 0, snowHits: 0, softThrows: 0, softHits: 0, coals: 0, coalHits: 0, lastCoal: null, helps: 0, cooled: 0,
  caught: 0, tookBack: 0, wins: 0, refills: 0, back: 0, respawned: 0, fetched: 0, taken: 0, toys: 0, sacks: 0, stockings: 0, before: null };

// ---- small helpers ----------------------------------------------------------------------
function say(player, text) {
  tell(player, text);
  lastSaid.set(player.id, text);
  logFor(player, text);
}
function bar(player, text) {
  actionBar(player, text);
  lastBar.set(player.id, text);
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
const pick = (list) => list[Math.floor(Math.random() * list.length)];
const number = (thing, name) => {
  try {
    const v = thing.getDynamicProperty(name);
    return typeof v === "number" ? v : 0;
  } catch {
    return 0;
  }
};
const jsonOf = (thing, name, fallback) => {
  try {
    const v = thing.getDynamicProperty(name);
    return typeof v === "string" ? JSON.parse(v) : fallback;
  } catch {
    return fallback;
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
const puff = (dim, loc, n = 10) => {
  for (let i = 0; i < n; i++) particle(dim, "minecraft:snowflake_particle", { x: loc.x + Math.random() * 1.6 - 0.8, y: loc.y + 0.3 + Math.random() * 1.8, z: loc.z + Math.random() * 1.6 - 0.8 });
};

// ---- where things are in a workshop -------------------------------------------------------
// A "site" is { x, y, z }: the HOUSE's north-west corner at the level of the ground floor's own floor blocks
// (you stand at y + 1). The yard reaches out round it (PLAN.box). A workshop is never turned: its door looks south.
const at = (site, p) => ({ x: site.x + p[0], y: site.y + p[1], z: site.z + p[2] });
const standAt = (site, p) => ({ x: site.x + p[0] + 0.5, y: site.y + p[1], z: site.z + p[2] + 0.5 });
const middleOf = (site) => ({ x: site.x + HW / 2, y: site.y + 1, z: site.z + HD / 2 });
const siteAround = (x, y, z) => ({ x: x - Math.floor(HW / 2), y, z: z - Math.floor(HD / 2) });
/** Is this place inside the house (walls and all)? */
const indoors = (site, l) => l.x >= site.x && l.x < site.x + HW && l.z >= site.z && l.z < site.z + HD && l.y >= site.y && l.y < site.y + BY1;
/** ...or anywhere on the workshop's ground, yard and all (and `more` blocks round it)? */
const onGrounds = (site, l, more = 0) => l.x >= site.x + BX0 - more && l.x < site.x + BX1 + 1 + more && l.z >= site.z + BZ0 - more && l.z < site.z + BZ1 + 1 + more
  && l.y >= site.y - 3 && l.y < site.y + BY1 + 6;

// ---- the list of workshops this world knows -----------------------------------------------
// { key: [x, y, z, state, day, filled] }  (the site; state: 0 = still being built, 1 = Santa is at home, 2 = he has flown
// off; day = the game day he flew off; filled = the game day the stockings were last filled)   or  { key: { no: "why" } }
// key = "<square x>,<square z>", or "h<x>,<z>" for one made with the "here" command.
let saved;
function all() {
  if (!saved) {
    try {
      saved = JSON.parse(world.getDynamicProperty("ants:workshops") ?? "{}");
    } catch {
      saved = {};
    }
  }
  return saved;
}
function save() {
  let text = JSON.stringify(all());
  while (text.length > 30000) {
    const keys = Object.keys(saved);
    delete saved[keys.find((k) => saved[k].no) ?? keys[0]];
    text = JSON.stringify(saved);
  }
  world.setDynamicProperty("ants:workshops", text);
}
const siteOf = (rec) => ({ x: rec[0], y: rec[1], z: rec[2] });
/** The known workshops near a place (Overworld only), nearest first: [{ key, rec, site, far }, ...] */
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
/** The workshop a block belongs to, and where it is in the plan: { key, rec, site, p: [x, y, z] } or undefined. */
function planPlace(block) {
  if (block.dimension.id !== OVERWORLD) return undefined;
  for (const near of knownNear(block.location, 80)) {
    const p = [block.location.x - near.site.x, block.location.y - near.site.y, block.location.z - near.site.z];
    if (p[0] >= BX0 && p[0] <= BX1 && p[2] >= BZ0 && p[2] <= BZ1 && p[1] >= 0 && p[1] <= BY1) return { ...near, p };
  }
  return undefined;
}
const same = (a, b) => a[0] === b[0] && a[1] === b[1] && a[2] === b[2];

// ---- where workshop spots are (the same sum as in tools/ants/santa_gen.py) ------------------
function scramble(a, b, salt) {
  const t = (a * 223 + b * 449 + salt * 89 + 37) % 547;
  const u = (t * t + a * 61 + b * 101) % 523;
  return (u * u + t * 19 + 13) % 509;
}
/** The spot of square gx, gz (the middle of its house): { key, x, z } or undefined (this square has none). */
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

// ---- looking at the ground (as scripts/mansion.js does) -----------------------------------------
/** What is at x, z: { kind: "ground" | "water" | "built" | "unloaded", h: the level of the ground (or water), by: a built block }. */
function surface(dim, x, z) {
  let top;
  try {
    top = dim.getBlockFromRay({ x: x + 0.5, y: dim.heightRange.max - 1, z: z + 0.5 }, { x: 0, y: -1, z: 0 },
      { maxDistance: dim.heightRange.max - dim.heightRange.min, includeLiquidBlocks: true, includePassableBlocks: false })?.block;
  } catch {}
  if (!top) return { kind: "unloaded" };
  for (let y = top.y; y >= top.y - 60; y--) {
    const block = blockAt(dim, { x, y, z });
    if (!block) return { kind: "unloaded" };
    if (block.isAir) continue;
    if (block.isLiquid) return { kind: "water", h: y };
    const id = block.typeId;
    if (SOFT.test(id) || GROWN.test(id)) continue;
    if (!NATURAL.test(id) || id.includes("glazed")) return { kind: "built", h: y, by: id };
    // (the ray goes straight through water: look what is on top of the ground)
    let h = y;
    while (h - y < 80 && blockAt(dim, { x, y: h + 1, z })?.isLiquid) h++;
    return h > y ? { kind: "water", h } : { kind: "ground", h: y };
  }
  return { kind: "ground", h: top.y - 60 };
}

/** Can a workshop stand at this site? -> { ok: true, y: the level for its floor } or { ok: false, why, by } */
function survey(dim, site) {
  const heights = [];
  let water = 0;
  const steps = (from, to) => {
    const out = [];
    for (let v = from; v < to; v += Math.max(1, S.SAMPLE)) out.push(v);
    return [...out, to];
  };
  for (const x of steps(site.x + BX0 - 1, site.x + BX1 + 1)) {
    for (const z of steps(site.z + BZ0 - 1, site.z + BZ1 + 1)) {
      const s = surface(dim, x, z);
      if (s.kind === "unloaded") return { ok: false, why: "unloaded" };
      if (s.kind === "built") return { ok: false, why: "blocked", by: s.by };
      if (s.kind === "water") water++;
      heights.push(s.h);
    }
  }
  const share = (n) => Math.round((n / heights.length) * 100) / 100;
  if (water > heights.length * S.WATER) return { ok: false, why: "water", detail: { water: share(water) } };
  heights.sort((a, b) => a - b);
  const g = heights[Math.min(heights.length - 1, Math.floor(heights.length * S.LEVEL))];
  const rough = heights.filter((h) => h > g + S.DIG || h < g - S.FILL).length;
  if (rough > heights.length * S.ROUGH || g + BY1 + 2 >= dim.heightRange.max || g - 1 < dim.heightRange.min) {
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
        console.warn(`[ants] workshop: no block ${id} ${JSON.stringify(states)}: ${e}`);
        return BlockPermutation.resolve("minecraft:spruce_planks");
      }
    });
  }
  return perms;
}
const randomToy = () => pick(TOYS);
const randomTreat = () => pick(TREATS);

/** What a chest of this kind holds: [ItemStack, ...] */
function rollLoot(kind) {
  const table = LOOT[kind];
  if (!table) return [];
  const pool = table.items.map((i) => [...i]);
  const out = [];
  for (let n = between(table.rolls[0], table.rolls[1]); n > 0 && pool.length; n--) {
    let roll = Math.random() * pool.reduce((sum, i) => sum + i[3], 0);
    const i = pool.findIndex((it) => (roll -= it[3]) < 0);
    const [what, least, most] = pool.splice(Math.max(0, i), 1)[0]; // (each thing at most once in a chest)
    const id = what === "toy" ? randomToy().id : what === "treat" ? randomTreat().id : what;
    try {
      out.push(new ItemStack(id, between(least, most)));
    } catch (e) {
      console.warn(`[ants] workshop loot: ${id}: ${e}`);
    }
  }
  return out;
}
/** Fill the chests (only the empty ones when `onlyEmpty`). Returns how many were filled. */
function fillChests(dim, site, onlyEmpty = false) {
  let filled = 0;
  for (const [x, y, z, kind] of PLAN.chests) {
    try {
      const box = blockAt(dim, at(site, [x, y, z]))?.getComponent("minecraft:inventory")?.container;
      if (!box || (onlyEmpty && box.emptySlotsCount < box.size)) continue;
      const slots = [...Array(box.size).keys()].sort(() => Math.random() - 0.5);
      for (const item of rollLoot(kind)) box.setItem(slots.pop(), item);
      filled++;
    } catch (e) {
      console.warn(`[ants] workshop chest: ${e}`);
    }
  }
  return filled;
}
/** Santa fills every empty stocking and puts a new toy on every empty shelf. Returns how many things he put out. */
function fillStockings(dim, site) {
  let n = 0;
  for (const [x, y, z, colour] of PLAN.stockings) {
    const block = blockAt(dim, at(site, [x, y, z]));
    if (block?.typeId !== STOCKING || block.permutation.getState("ants:full")) continue;
    block.setPermutation(BlockPermutation.resolve(STOCKING, { "ants:full": true, "ants:colour": colour }));
    n++;
  }
  for (const [x, y, z, toy] of PLAN.shelves) {
    const block = blockAt(dim, at(site, [x, y, z]));
    if (block?.typeId !== SHELF || block.permutation.getState("ants:toy")) continue;
    block.setPermutation(BlockPermutation.resolve(SHELF, { "ants:toy": toy }));
    n++;
  }
  return n;
}

/** Everyone who belongs to this workshop and is around right now. */
function mobsOf(dim, site, key) {
  try {
    return dim.getEntities({ tags: ["ants_workshop"], location: middleOf(site), maxDistance: 100 }).filter((e) => e.getDynamicProperty("ants:workshop") === key);
  } catch {
    return [];
  }
}
function bring(dim, site, key, type, place, yaw) {
  const mob = dim.spawnEntity(type, standAt(site, place));
  mob.addTag("ants_workshop");
  mob.setDynamicProperty("ants:workshop", key);
  mob.setDynamicProperty("ants:post", place.join(","));
  if (yaw !== undefined) {
    mob.setDynamicProperty("ants:yaw", yaw);
    try {
      mob.setRotation({ x: 0, y: yaw });
    } catch {}
  }
  return mob;
}
const bringSanta = (dim, site, key) => bring(dim, site, key, SANTA, PLAN.posts.workshop);
const bringElf = (dim, site, key, e) => bring(dim, site, key, ELF, [e[0], e[1], e[2]], e[3]);
/** Santa and his elves move in (anyone of this workshop who is still around goes first). */
function populate(dim, site, key) {
  for (const old of mobsOf(dim, site, key)) old.remove();
  clearGoal(dim, site, key);
  for (const e of PLAN.elves) bringElf(dim, site, key, e);
  bringSanta(dim, site, key);
  minds.delete(key);
}

/**
 * The work of building one workshop, cut into small steps (one step a tick): clear the place, lay the
 * foundation, put the plan's boxes down, fill the chests, bring the people. Throws when part of the land
 * goes away half way (the builder then starts again when a player is near).
 */
function* buildSteps(dim, site, key) {
  const top = Math.min(site.y + BY1, dim.heightRange.max - 1);
  // 1. clear the place (and one block round it): trees, hills, anything in the way
  for (let y = site.y + 1; y <= top; y += 8) {
    dim.fillBlocks(new BlockVolume({ x: site.x + BX0 - 1, y, z: site.z + BZ0 - 1 }, { x: site.x + BX1 + 1, y: Math.min(top, y + 7), z: site.z + BZ1 + 1 }), "minecraft:air");
    yield;
  }
  // 2. a foundation where the ground dips under the house or its yard
  const found = BlockPermutation.resolve(FOUNDATION);
  let n = 0;
  for (let x = site.x + BX0; x <= site.x + BX1; x++) {
    for (let z = site.z + BZ0; z <= site.z + BZ1; z++) {
      for (let d = 1; d <= S.FILL; d++) {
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
  // 3. the house and its yard: walls and floors first, then what hangs or stands on them
  const blocks = palette();
  n = 0;
  for (const list of [PLAN.first, PLAN.late]) {
    for (let i = 0; i < list.length; i += 7) {
      const a = at(site, [list[i + 1], list[i + 2], list[i + 3]]), b = at(site, [list[i + 4], list[i + 5], list[i + 6]]);
      if (a.x === b.x && a.y === b.y && a.z === b.z) {
        const block = dim.getBlock(a);
        if (!block) throw new Error("not loaded");
        block.setPermutation(blocks[list[i]]);
      } else dim.fillBlocks(new BlockVolume(a, b), blocks[list[i]]);
      if (++n % S.PER_TICK === 0) yield;
    }
    yield;
  }
  // 4. things in the chests, and the people who live here
  fillChests(dim, site);
  yield;
  populate(dim, site, key);
  const rec = all()[key];
  if (Array.isArray(rec)) {
    rec[3] = STATE.HOME;
    rec[5] = day();
    save();
  }
  stats.built++;
  note(key, "built");
}

const jobs = new Map(); // key -> { steps, since } : the workshops going up right now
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
  all()[key] = [site.x, site.y, site.z, state, 0, day()];
  save();
}

/** Take a workshop away again: its people leave and the house is cleared (its floor and the snow stay). */
function unbuild(dim, site, key) {
  jobs.delete(key);
  endFight(key);
  for (const mob of mobsOf(dim, site, key)) mob.remove();
  clearGoal(dim, site, key);
  minds.delete(key);
  const top = Math.min(site.y + BY1, dim.heightRange.max - 1);
  for (let y = site.y + 1; y <= top; y += 8) {
    try {
      dim.fillBlocks(new BlockVolume({ x: site.x + BX0, y, z: site.z + BZ0 }, { x: site.x + BX1, y: Math.min(top, y + 7), z: site.z + BZ1 }), "minecraft:air");
    } catch {}
  }
  delete all()[key];
  save();
}

// ---- workshop spots: built when a player comes near -------------------------------------------------
function note(key, did, by) {
  buildLog.push(by ? { key, did, by } : { key, did });
  if (buildLog.length > 30) buildLog.shift();
}
function notNearNests(spot) {
  for (const p of world.getAllPlayers()) {
    try {
      const nest = nestOf(p);
      if (nest && nest.dimension.id === OVERWORLD && flat(nest.location, spot) < S.NOT_NEAR_NEST) return false;
    } catch {}
  }
  return true;
}
function shiftsOf() {
  const out = [[0, 0]];
  for (let ring = 1; ring <= S.SHIFT_RINGS; ring++) {
    for (let i = -ring; i <= ring; i++) {
      for (let j = -ring; j <= ring; j++) {
        if (Math.max(Math.abs(i), Math.abs(j)) === ring) out.push([i * S.SHIFT, j * S.SHIFT]);
      }
    }
  }
  return out;
}
const searching = new Map(); // spot key -> { i: the next shift to try, whys: { why: how often }, by, waits, skipped }
const tries = []; // (for the tests' printout) every place that did not suit: { key, at: [x, z], why, by }

/** A spot wakes up: build the workshop if the ground allows (or remember why not). One place is looked at each call. */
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
      if (++st.waits < S.PATIENCE) return;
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
  const why = Object.entries(st.whys).sort((a, b) => b[1] - a[1])[0]?.[0] ?? "bumpy";
  saved[spot.key] = { no: why };
  note(spot.key, why, st.by);
  save();
}

// ---- naughty or nice -------------------------------------------------------------------------------------
/** How many naughty things this player has done lately (they are forgotten after S.NAUGHTY_DAYS game days). */
export function naughtyOf(player) {
  const n = number(player, "ants:naughty");
  if (!n) return 0;
  if (world.getAbsoluteTime() - number(player, "ants:naughty_at") >= S.NAUGHTY_DAYS * 24000) {
    forgive(player);
    return 0;
  }
  return n;
}
/** Everything is forgiven: not naughty any more, and what they took is theirs. */
function forgive(player) {
  player.setDynamicProperty("ants:naughty", undefined);
  player.setDynamicProperty("ants:naughty_at", undefined);
  player.setDynamicProperty("ants:santa_took", undefined);
  watched.delete(player.id);
}
function naughty(player, n = 1) {
  const now = naughtyOf(player) + n;
  player.setDynamicProperty("ants:naughty", now);
  player.setDynamicProperty("ants:naughty_at", world.getAbsoluteTime());
  return now;
}
const tookOf = (player) => jsonOf(player, "ants:santa_took", {});
/** Remember that this player took n of a thing from a workshop (it is taken back if Santa catches them). */
function noteTook(player, id, n = 1) {
  const took = tookOf(player);
  took[id] = (took[id] ?? 0) + n;
  player.setDynamicProperty("ants:santa_took", JSON.stringify(took));
  stats.taken += n;
}
/** Take back what this player took (as far as they still carry it). Returns how many things. */
function takeBack(player) {
  const took = tookOf(player);
  const inv = player.getComponent("minecraft:inventory")?.container;
  let back = 0;
  if (inv) {
    for (let slot = 0; slot < inv.size; slot++) {
      const item = inv.getItem(slot);
      const owe = item ? took[item.typeId] ?? 0 : 0;
      if (owe <= 0) continue;
      const n = Math.min(owe, item.amount);
      took[item.typeId] = owe - n;
      back += n;
      if (n >= item.amount) inv.setItem(slot, undefined);
      else {
        item.amount -= n;
        inv.setItem(slot, item);
      }
    }
  }
  player.setDynamicProperty("ants:santa_took", undefined);
  stats.tookBack += back;
  return back;
}

/** Can somebody at `eye` see the place `to`? (Nothing solid in between: walls, shut windows and furniture hide you.) */
function clearLine(dim, eye, to) {
  const d = { x: to.x - eye.x, y: to.y - eye.y, z: to.z - eye.z };
  const far = Math.hypot(d.x, d.y, d.z);
  if (far < 0.8) return true;
  try {
    // (Measured in the game: the ray can miss a block well inside maxDistance - a slanting ray from an elf up
    // through the ceiling to an ant 6 blocks away found nothing with maxDistance 7.5 and the floor with 9.
    // So cast it far past the ant and look at WHERE it met the first block.)
    const hit = dim.getBlockFromRay(eye, { x: d.x / far, y: d.y / far, z: d.z / far }, { maxDistance: far * 2 + 8, includePassableBlocks: false, includeLiquidBlocks: false });
    if (!hit) return true;
    // (not the middle of the block: a ray that climbs up through the floor right in front of an ant upstairs
    // meets the floor less than a block before the ant, and must not see it)
    const b = hit.block.location;
    const f = hit.faceLocation;
    // (faceLocation.y on the top of a full block reads 0, measured: that is 1)
    const met = f ? { x: b.x + f.x, y: b.y + (hit.face === "Up" && f.y === 0 ? 1 : f.y), z: b.z + f.z } : { x: b.x + 0.5, y: b.y + 0.5, z: b.z + 0.5 };
    return far3(met, eye) > far - 0.3;
  } catch {
    return false;
  }
}
const bodyOf = (player) => ({ x: player.location.x, y: player.location.y + (isAnt(player) ? 0.25 : 0.9), z: player.location.z });
const eyeOf = (mob, up) => ({ x: mob.location.x, y: mob.location.y + up, z: mob.location.z });
/** Does this elf (or Santa) see that player right now? -> { far, range, clear, sees } */
function looks(mob, player) {
  const santa = mob.typeId === SANTA;
  const range = (santa ? S.SANTA_SEES : S.ELF_SEES) * (player.isSneaking ? S.SNEAK : 1);
  const eye = eyeOf(mob, santa ? 1.7 : 0.9), body = bodyOf(player);
  const far = far3(eye, body);
  const clear = far <= range ? clearLine(mob.dimension, eye, body) : false;
  return { far: Math.round(far * 100) / 100, range, clear, sees: far <= range && clear };
}

// ---- what Santa is doing -------------------------------------------------------------------------------
// minds: workshop key -> { mode: "rounds" | "coming" | "fight", leg, goal: [x, y, z] in the plan, since, stayUntil,
//                          target (player id), called (an elf called him), lastSeen, belt, missing, elfMissing }
const minds = new Map();
const fights = new Map(); // workshop key -> { hitters: Set of player ids, lastSnow, lastCoal, nextTaunt, helpUntil, helped, lastNear, nextElf: Map }
const greeted = new Map(); // player id -> the tick of the last "Merry Christmas!"
const lastCall = new Map(); // workshop key -> the tick of the last "SANTAAA!"
const alarmed = new Map(); // elf id -> the tick its alarm ends
function mindOf(key) {
  let m = minds.get(key);
  if (!m) {
    m = { mode: "rounds", leg: 0, goal: undefined, since: system.currentTick, stayUntil: system.currentTick + 60, belt: 0, missing: 0, elfMissing: 0, fresh: true };
    minds.set(key, m);
  }
  return m;
}
function shout(dim, where, who, line) {
  heard.push(`${who}: ${line}`);
  if (heard.length > 14) heard.shift();
  for (const p of dim.getPlayers({ location: where, maxDistance: S.SAY_RANGE })) say(p, `${who === BOSS ? "§c" : "§a"}<${who}>§r ${line}`);
}
function goalsOf(dim, site, key) {
  try {
    return dim.getEntities({ type: GOAL, location: middleOf(site), maxDistance: 120 }).filter((e) => e.getDynamicProperty("ants:workshop") === key);
  } catch {
    return [];
  }
}
/** Santa walks to this place (he heads for a thing nobody sees, which is put there). */
function setGoal(dim, site, key, loc) {
  const goals = goalsOf(dim, site, key);
  let goal = goals.shift();
  for (const extra of goals) extra.remove();
  const where = { x: loc.x, y: loc.y + 0.1, z: loc.z };
  if (goal) goal.teleport(where);
  else {
    goal = dim.spawnEntity(GOAL, where);
    goal.setDynamicProperty("ants:workshop", key);
  }
  return goal;
}
function clearGoal(dim, site, key) {
  for (const goal of goalsOf(dim, site, key)) goal.remove();
}
function isCross(santa) {
  try {
    return santa.matches({ families: ["monster"] });
  } catch {
    return false;
  }
}

/**
 * The next place Santa heads for on his way to `dest` (a place in the world). Measured in the game: a mob finds its way
 * through doors on its own floor, but not to another floor (it stops right under or over where it wants to be).
 * So when `dest` is on the other floor he first heads for his end of the stairs, then for their other end.
 */
const stairWay = new Map(); // Santa's id -> the end of the stairs he set off for ("head" / "foot") from the other end
function nextStep(site, santa, dest) {
  const up = (l) => l.y - site.y > PLAN.floor_height * 0.7;
  const here = santa.location;
  if (up(here) === up(dest)) {
    stairWay.delete(santa.id);
    return dest;
  }
  // Once he has set off from his end of the stairs he keeps going to the other end while he is anywhere near the
  // stairs (measured: a Santa a step or two down, sent back to the top "because he is still upstairs", went up and
  // down for ever).
  const { foot, head } = PLAN.stairs;
  const want = up(dest) ? "head" : "foot";
  const rx = here.x - site.x, ry = here.y - site.y, rz = here.z - site.z;
  const nearStairs = rx >= Math.min(foot[0], head[0]) - 1 && rx <= Math.max(foot[0], head[0]) + 2 && rz >= Math.min(foot[2], head[2]) - 1 && rz <= Math.max(foot[2], head[2]) + 2;
  const onStairs = nearStairs && ry > foot[1] + 0.3 && ry < head[1] - 0.1;
  if (onStairs || (nearStairs && stairWay.get(santa.id) === want)) return standAt(site, PLAN.stairs[want]);
  const mine = standAt(site, up(here) ? head : foot);
  if (flat(here, mine) > 1.6 || Math.abs(here.y - mine.y) > 1.2) return mine;
  stairWay.set(santa.id, want);
  return standAt(site, PLAN.stairs[want]);
}

/** Santa's rounds: toy workshop, stocking hall, office, stocking hall... he stays a while in each. */
function rounds(dim, site, key, santa, m) {
  const now = system.currentTick;
  if (m.hold) return; // (a test asked him to stay where he is)
  if (!m.goal) {
    if (now < m.stayUntil) {
      // (strolling about he may wander off: back to the room he is meant to be in)
      const room = PLAN.posts[PLAN.round[m.leg]];
      if (far3(santa.location, standAt(site, room)) > S.STRAY) {
        m.goal = room;
        m.since = now;
        m.back = true;
        setGoal(dim, site, key, nextStep(site, santa, standAt(site, room)));
      }
      return;
    }
    m.leg = (m.leg + 1) % PLAN.round.length;
    m.goal = PLAN.posts[PLAN.round[m.leg]];
    m.since = now;
    setGoal(dim, site, key, nextStep(site, santa, standAt(site, m.goal)));
    return;
  }
  const post = standAt(site, m.goal);
  setGoal(dim, site, key, nextStep(site, santa, post));
  const there = flat(santa.location, post) < 2.5 && Math.abs(santa.location.y - post.y) < 1.5;
  if (!there && now - m.since < S.WALK_MAX * 20) return;
  if (!there) {
    santa.teleport(post); // (he knows every shortcut in his own house)
    stats.shortcuts++;
  } else if (!m.back) stats.arrivals++;
  clearGoal(dim, site, key);
  m.goal = undefined;
  if (!m.back) m.stayUntil = now + S.STAY * 20;
  m.back = false;
}
function backToRounds(dim, site, key, m) {
  m.mode = "rounds";
  m.target = undefined;
  m.called = false;
  m.goal = undefined;
  m.stayUntil = system.currentTick + 40;
  clearGoal(dim, site, key);
}
/** Santa heads for a naughty ant (an elf called him, or he saw the ant himself). */
function comeFor(dim, site, key, m, player, called) {
  if (m.mode === "fight") return;
  if (m.mode !== "coming" || m.target !== player.id) m.since = system.currentTick;
  m.mode = "coming";
  m.target = player.id;
  m.called = m.called || called;
  m.lastSeen = system.currentTick;
  m.goal = undefined;
}
function coming(dim, site, key, santa, m) {
  const now = system.currentTick;
  const player = world.getAllPlayers().find((p) => p.id === m.target);
  if (!player || player.dimension.id !== dim.id || !fighter(player) || !naughtyOf(player) || !onGrounds(site, player.location, 4) || now - m.lastSeen > S.FORGET * 20) {
    backToRounds(dim, site, key, m);
    return;
  }
  if (now - m.since > S.COME_MAX * 20 && indoors(site, player.location) && far3(santa.location, player.location) > S.CATCH) {
    // POOF! He is simply there (two blocks from the ant, on the side he came from)
    const d = { x: santa.location.x - player.location.x, z: santa.location.z - player.location.z };
    const l = Math.hypot(d.x, d.z) || 1;
    let spot = { x: player.location.x + (d.x / l) * 2, y: player.location.y, z: player.location.z + (d.z / l) * 2 };
    if (!blockAt(dim, spot)?.isAir || !blockAt(dim, { ...spot, y: spot.y + 1 })?.isAir) spot = { ...player.location };
    puff(dim, santa.location);
    santa.teleport(spot);
    puff(dim, spot, 16);
    sound(santa, "mob.endermen.portal", { pitch: 1.6, volume: 0.5 });
    stats.poofs++;
    m.since = now;
  }
  setGoal(dim, site, key, nextStep(site, santa, player.location));
}

/** Santa meets an ant: a present for a nice one, the battle for a naughty one. */
function meet(dim, site, key, santa, m) {
  const reachFor = (p) => (m.called && m.target === p.id ? S.CATCH_CALLED : S.CATCH);
  for (const p of dim.getPlayers({ location: santa.location, maxDistance: S.CATCH_CALLED + 1 })) {
    if (!fighter(p) || Math.abs(p.location.y - santa.location.y) > 2.5 || far3(p.location, santa.location) > reachFor(p)) continue;
    if (naughtyOf(p) > 0) {
      startFight(dim, site, key, santa, m, p);
      return;
    }
    const now = system.currentTick;
    if (number(p, "ants:santa_gift") < day() + 1) {
      p.setDynamicProperty("ants:santa_gift", day() + 1); // (the day + 1, so that 0 means "never")
      const toy = randomToy(), treat = randomTreat();
      give(p, new ItemStack(toy.id, 1));
      give(p, new ItemStack(treat.id, 1));
      stats.presents++;
      greeted.set(p.id, now);
      sound(santa, "random.levelup", { pitch: 1.3, volume: 0.6 });
      puff(dim, p.location, 6);
      shout(dim, santa.location, BOSS, "Ho ho ho! A nice little ant! Here is a present for you.");
      say(p, `§aSanta gave you a ${toy.name} and a ${treat.name}!§r §7(One present every day, for ants who take nothing.)`);
    } else if (now - (greeted.get(p.id) ?? -1e9) >= S.GREET_EVERY * 20) {
      greeted.set(p.id, now);
      stats.greets++;
      shout(dim, santa.location, BOSS, "Ho ho ho! Merry Christmas!");
    }
  }
}

/** Once a second: do the elves or Santa see a naughty ant? */
function watchOut(dim, site, key, santa, elves, m) {
  const now = system.currentTick;
  for (const p of dim.getPlayers({ location: middleOf(site), maxDistance: 60 })) {
    if (!fighter(p) || isSpared(p) || !onGrounds(site, p.location) || !naughtyOf(p)) continue;
    if (santa && looks(santa, p).sees) {
      if (m.mode !== "coming" || m.target !== p.id) stats.santaSaw++;
      comeFor(dim, site, key, m, p, false);
    }
    for (const elf of elves) {
      const look = looks(elf, p);
      if (!look.sees) continue;
      if (m.mode === "coming" && m.target === p.id) m.lastSeen = now;
      if (now - (lastCall.get(key) ?? -1e9) < S.CALL_EVERY * 20) break;
      lastCall.set(key, now);
      stats.calls++;
      stats.lastCall = { elf: elf.id, player: p.name, far: look.far, tick: now };
      alarmed.set(elf.id, now + S.ALARM * 20);
      try {
        elf.setProperty("ants:mood", 1);
      } catch {}
      sound(elf, "note.bell", { pitch: 1.6, volume: 1 });
      later(6, () => sound(elf, "note.bell", { pitch: 2.0, volume: 1 }));
      shout(dim, elf.location, "Elf", ELF_LINE);
      bar(p, "§cAn elf saw you! Santa is coming!");
      if (santa) comeFor(dim, site, key, m, p, true);
      break;
    }
  }
}

// ---- the battle ---------------------------------------------------------------------------------------
const spared = new Map(); // player id -> the tick until which Santa leaves them alone (he has just put them outside)
const isSpared = (p) => (spared.get(p.id) ?? 0) > system.currentTick;
const scripted = new Map(); // victim id -> the tick a snowball or a lump of coal hit them (so the belly bump's push is not added)
function startFight(dim, site, key, santa, m, player) {
  if (m.mode === "fight") return;
  m.mode = "fight";
  m.target = undefined;
  m.called = false;
  m.goal = undefined;
  clearGoal(dim, site, key);
  const now = system.currentTick;
  let hitters = [];
  try {
    hitters = String(santa.getDynamicProperty("ants:hitters") ?? "").split(",").filter(Boolean);
  } catch {}
  // (the first storm comes after 6/10 of S.SNOW_EVERY - three seconds into the battle - and the first lump of
  // coal after 7/10 of S.COAL_EVERY - five and a half; a move whose EVERY is huge never comes)
  fights.set(key, { hitters: new Set(hitters), lastSnow: now - Math.round(S.SNOW_EVERY * 20 * 0.4), lastCoal: now - Math.round(S.COAL_EVERY * 20 * 0.3), nextTaunt: now + 100, helpUntil: 0, helped: false,
    lastNear: now, nextElf: new Map() });
  santa.triggerEvent("ants:get_cross");
  stats.fights++;
  shout(dim, santa.location, BOSS, NAUGHTY_LINE);
  for (const p of dim.getPlayers({ location: santa.location, maxDistance: S.SAY_RANGE })) {
    title(p, "§cSanta is VERY cross!", p.id === player?.id ? "You have been NAUGHTY - now you have to battle him!" : "Somebody has been naughty...");
    try {
      p.playSound("note.bell", { pitch: 0.5 });
    } catch {}
  }
}
function endFight(key) {
  fights.delete(key);
}
/** Santa calms down: no more battle, and he is as good as new. */
function calmDown(dim, site, key, santa, m, line) {
  endFight(key);
  try {
    santa.triggerEvent("ants:calm_down");
    santa.setDynamicProperty("ants:hitters", undefined);
    santa.getComponent("minecraft:health")?.resetToMaxValue();
    knownHp.delete(santa.id);
  } catch {}
  for (const elf of mobsOf(dim, site, key)) {
    if (elf.typeId === ELF) {
      try {
        elf.setProperty("ants:mood", 0);
      } catch {}
    }
  }
  stats.cooled++;
  if (line) shout(dim, santa.location, BOSS, line);
  backToRounds(dim, site, key, m);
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
const victim = (e) => (e.typeId === "minecraft:player" ? fighter(e) : e.typeId === "ants:ant" && e.hasTag("ants_colony"));

// snowballs in the air: id -> { ball, soft, by, until, storm }
const flying = new Map();
const stormHit = new Map(); // "<storm>|<victim id>" -> the tick: a storm hits each enemy only once
let storms = 0;
/** Throw one snowball from a place towards a point. soft = it only pushes (the elves'). storm = which throw it belongs to. */
function throwSnow(dim, from, to, by, soft, turn = 0, storm = ++storms) {
  const d = { x: to.x - from.x, y: to.y - from.y, z: to.z - from.z };
  const farFlat = Math.hypot(d.x, d.z) || 0.01;
  const a = Math.atan2(d.z, d.x) + (turn * Math.PI) / 180;
  const ticks = Math.max(1, farFlat / S.SNOW_SPEED);
  const v = { x: Math.cos(a) * S.SNOW_SPEED, y: d.y / ticks + 0.015 * ticks, z: Math.sin(a) * S.SNOW_SPEED };
  try {
    const ball = dim.spawnEntity("minecraft:snowball", from);
    const proj = ball.getComponent("minecraft:projectile");
    if (proj) {
      try {
        proj.owner = by;
      } catch {}
      proj.shoot(v);
    } else ball.applyImpulse(v);
    flying.set(ball.id, { ball, soft, by, until: system.currentTick + 60, storm });
    if (soft) stats.softThrows++;
    else stats.snowballs++;
  } catch (e) {
    console.warn(`[ants] workshop snowball: ${e}`);
  }
}
function snowHit(info, e) {
  const once = `${info.storm}|${e.id}`;
  if (stormHit.has(once)) return;
  stormHit.set(once, system.currentTick);
  if (stormHit.size > 200) for (const [k, t] of stormHit) if (system.currentTick - t > 200) stormHit.delete(k);
  const from = info.by?.isValid ? info.by.location : e.location;
  const d = { x: e.location.x - from.x, z: e.location.z - from.z };
  const l = Math.hypot(d.x, d.z) || 1;
  if (info.soft) stats.softHits++;
  else {
    stats.snowHits++;
    scripted.set(e.id, system.currentTick);
    e.applyDamage(S.SNOW_DAMAGE, info.by?.isValid ? { cause: "entityAttack", damagingEntity: info.by } : { cause: "entityAttack" });
  }
  try {
    e.applyKnockback({ x: (d.x / l) * S.SNOW_PUSH, z: (d.z / l) * S.SNOW_PUSH }, 0.15);
  } catch {}
  particle(e.dimension, "minecraft:snowflake_particle", { x: e.location.x, y: e.location.y + 0.5, z: e.location.z });
  try {
    e.dimension.playSound("hit.snow", e.location, { pitch: 1.2, volume: 0.7 });
  } catch {}
}
// every tick while snowballs fly: one that comes close to an enemy has hit it
system.runInterval(() => {
  if (!flying.size) return;
  const now = system.currentTick;
  for (const [id, info] of flying) {
    try {
      if (!info.ball.isValid) {
        // (it has hit something: the game tells us what a moment later - see projectileHitEntity below)
        info.gone ??= now;
        if (now - info.gone > 5) flying.delete(id);
        continue;
      }
      if (now > info.until) {
        flying.delete(id);
        info.ball.remove();
        continue;
      }
      const loc = info.ball.location;
      const hit = info.ball.dimension.getEntities({ location: loc, maxDistance: S.SNOW_HIT + 1 }).find((e) => victim(e) && far3({ x: e.location.x, y: e.location.y + 0.3, z: e.location.z }, loc) <= S.SNOW_HIT);
      if (!hit) continue;
      flying.delete(id);
      info.ball.remove();
      snowHit(info, hit);
    } catch (e) {
      flying.delete(id);
    }
  }
}, 1);
world.afterEvents.projectileHitEntity.subscribe((ev) => {
  try {
    const info = flying.get(ev.projectile?.id);
    if (!info) return;
    flying.delete(ev.projectile.id);
    const e = ev.getEntityHit()?.entity;
    if (e?.isValid && victim(e)) snowHit(info, e);
  } catch {}
});

/** The Snowball Storm: a fan of snowballs at one enemy. */
function storm(santa, target) {
  stats.storms++;
  try {
    santa.setProperty("ants:throw", true);
  } catch {}
  later(14, () => santa.setProperty("ants:throw", false));
  sound(santa, "random.bow", { pitch: 0.8 });
  const from = eyeOf(santa, 1.5);
  const to = { x: target.location.x, y: target.location.y + (target.typeId === "minecraft:player" && !isAnt(target) ? 0.9 : 0.3), z: target.location.z };
  const d = { x: to.x - from.x, z: to.z - from.z };
  const l = Math.hypot(d.x, d.z) || 1;
  const start = { x: from.x + (d.x / l) * 0.8, y: from.y, z: from.z + (d.z / l) * 0.8 };
  const half = (S.SNOW_FAN - 1) / 2;
  const storm = ++storms;
  for (let i = 0; i < S.SNOW_FAN; i++) throwSnow(santa.dimension, start, to, santa, false, (i - half) * S.SNOW_SPREAD, storm);
}

/** The Lump of Coal: everyone sees where it will land (a ring of snowflakes); a moment later it bursts there. */
function coal(santa, target) {
  const dim = santa.dimension;
  const aim = { x: target.location.x, y: target.location.y, z: target.location.z };
  stats.coals++;
  stats.lastCoal = { at: [aim.x, aim.y, aim.z].map((n) => Math.round(n * 100) / 100), tick: system.currentTick, hit: null };
  const mine = stats.lastCoal;
  try {
    santa.setProperty("ants:throw", true);
  } catch {}
  later(14, () => santa.setProperty("ants:throw", false));
  sound(santa, "random.bow", { pitch: 0.5 });
  const ring = () => {
    for (let i = 0; i < 14; i++) {
      const a = (i / 14) * Math.PI * 2;
      particle(dim, "minecraft:snowflake_particle", { x: aim.x + Math.cos(a) * S.COAL_RADIUS, y: aim.y + 0.2, z: aim.z + Math.sin(a) * S.COAL_RADIUS });
    }
  };
  ring();
  const warn = Math.max(1, Math.round(S.COAL_WARN * 20));
  for (let t = 8; t < warn; t += 8) system.runTimeout(ring, t);
  for (const p of dim.getPlayers({ location: aim, maxDistance: S.COAL_RADIUS + 2 })) bar(p, "§eA big lump of coal is coming down - MOVE!");
  system.runTimeout(() => {
    try {
      dim.playSound("random.explode", aim, { pitch: 1.6, volume: 0.5 });
      for (let i = 0; i < 12; i++) particle(dim, "minecraft:basic_smoke_particle", { x: aim.x + Math.random() * 2 - 1, y: aim.y + 0.3 + Math.random(), z: aim.z + Math.random() * 2 - 1 });
      particle(dim, "minecraft:large_explosion", { x: aim.x, y: aim.y + 0.5, z: aim.z });
      let hit = 0;
      for (const e of dim.getEntities({ location: aim, maxDistance: S.COAL_RADIUS, excludeTags: ["ants_workshop"] })) {
        if (!victim(e)) continue;
        scripted.set(e.id, system.currentTick);
        e.applyDamage(S.COAL_DAMAGE, santa.isValid ? { cause: "entityAttack", damagingEntity: santa } : { cause: "entityAttack" });
        hit++;
      }
      stats.coalHits += hit;
      mine.hit = hit;
    } catch (e) {
      console.warn(`[ants] workshop coal: ${e}`);
    }
  }, warn);
}

/** Who Santa is after right now (the game's own choice, or the nearest enemy). */
function targetOf(santa) {
  try {
    const t = santa.target;
    if (t?.isValid && t.typeId !== GOAL && victim(t)) return t;
  } catch {}
  let best, bestFar = S.SNOW_MAX;
  for (const p of santa.dimension.getPlayers({ location: santa.location, maxDistance: S.SNOW_MAX })) {
    const far = far3(p.location, santa.location);
    if (fighter(p) && far < bestFar) [best, bestFar] = [p, far];
  }
  return best;
}

/** Once a second while the battle is on: his moves, the elves' help, calming down. */
function fightTick(dim, site, key, santa, elves, m) {
  const f = fights.get(key);
  const now = system.currentTick;
  if (!f) {
    calmDown(dim, site, key, santa, m);
    return;
  }
  // nobody to fight any more? He calms down.
  const near = dim.getPlayers({ location: santa.location, maxDistance: S.GIVE_UP }).some((p) => fighter(p) && !isSpared(p) && onGrounds(site, p.location, 4));
  if (near) f.lastNear = now;
  else if (now - f.lastNear > S.COOL * 20) {
    calmDown(dim, site, key, santa, m, COOL_LINE);
    return;
  }
  const hp = healthOf(santa);
  if (!f.helped && hp.now <= hp.max * S.HELP_AT) {
    f.helped = true;
    f.helpUntil = now + S.HELP * 20;
    stats.helps++;
    shout(dim, santa.location, BOSS, HELP_LINE);
    for (const p of dim.getPlayers({ location: santa.location, maxDistance: S.SAY_RANGE })) bar(p, "§bThe elves are throwing snowballs! (Soft ones: they only push.)");
  }
  // the elves: soft snowballs while Santa needs help
  for (const elf of elves) {
    const helping = now < f.helpUntil;
    try {
      const mood = elf.getProperty("ants:mood");
      if (helping && mood !== 2) elf.setProperty("ants:mood", 2);
      if (!helping && mood === 2) elf.setProperty("ants:mood", 0);
    } catch {}
    if (!helping || now < (f.nextElf.get(elf.id) ?? 0)) continue;
    let aim, aimFar = S.ELF_THROWS;
    for (const p of dim.getPlayers({ location: elf.location, maxDistance: S.ELF_THROWS })) {
      const far = far3(p.location, elf.location);
      if (fighter(p) && far < aimFar && far > 1.2 && clearLine(dim, eyeOf(elf, 0.9), bodyOf(p))) [aim, aimFar] = [p, far];
    }
    if (!aim) continue;
    f.nextElf.set(elf.id, now + Math.round(S.ELF_THROW_EVERY * 20 * (0.8 + Math.random() * 0.4)));
    const from = eyeOf(elf, 1.0);
    const d = { x: aim.location.x - from.x, z: aim.location.z - from.z };
    const l = Math.hypot(d.x, d.z) || 1;
    throwSnow(dim, { x: from.x + (d.x / l) * 0.6, y: from.y, z: from.z + (d.z / l) * 0.6 }, bodyOf(aim), elf, true);
  }
  const target = targetOf(santa);
  if (target) {
    const far = far3(target.location, santa.location);
    if (now - f.lastSnow >= S.SNOW_EVERY * 20 && far >= S.SNOW_MIN && far <= S.SNOW_MAX) {
      f.lastSnow = now;
      storm(santa, target);
    } else if (now - f.lastCoal >= S.COAL_EVERY * 20 && far >= S.COAL_MIN && far <= S.COAL_MAX) {
      f.lastCoal = now;
      coal(santa, target);
    }
  }
  if (now >= f.nextTaunt) {
    f.nextTaunt = now + S.TAUNT_EVERY * 20;
    shout(dim, santa.location, BOSS, pick(TAUNTS));
  }
}

/** Find the workshop a mob belongs to: { key, rec, site } or undefined. */
function homeOf(mob) {
  try {
    const key = mob.getDynamicProperty("ants:workshop");
    const rec = all()[key];
    return Array.isArray(rec) ? { key, rec, site: siteOf(rec) } : undefined;
  } catch {
    return undefined;
  }
}

/** This player has won the battle with Santa (cheat / test: `/scriptevent ants:santa win`). Returns their wins. */
export function win(player) {
  const wins = number(player, "ants:santa_wins") + 1;
  player.setDynamicProperty("ants:santa_wins", wins);
  stats.wins++;
  forgive(player);
  award(player, "santa_won");
  const sack = new ItemStack(ITEMS.sack, 1);
  sack.setLore(["§r§7Use it to open it: toys, treats", `§r§7and ${CURRENCY}!`]);
  give(player, sack);
  try {
    player.playSound("random.levelup", { pitch: 0.9 });
    player.playSound("random.toast", { pitch: 1.0 });
  } catch {}
  if (wins === 1) {
    const hat = new ItemStack(ITEMS.hat, 1);
    hat.keepOnDeath = true;
    hat.setLore(["§r§cA prize from Santa", "§r§7Use it to put it on (or take it off)."]);
    give(player, hat);
    const stocking = new ItemStack(NEST_STOCKING, 1);
    stocking.keepOnDeath = true;
    stocking.setLore(["§r§cA prize from Santa", "§r§7Hang it in your nest: Santa fills it", "§r§7every morning."]);
    give(player, stocking);
    title(player, "§aYou won the battle with Santa!", `A ${NAMES.sack}, the ${NAMES.hat} and a ${NAMES.stocking}!`, 90);
    say(player, `§a★ You won the battle with Santa!§r He gave you a §l${NAMES.sack}§r (use it to open it), the §l${NAMES.hat}§r for your ant (use it to put it on) and a §l${NAMES.stocking}§r: hang it in your nest and Santa fills it every morning. And you may keep what you took!`);
  } else {
    title(player, "§aYou won the battle with Santa!", `That makes ${wins}! Another ${NAMES.sack} for you.`);
    say(player, `§a★ You won the battle with Santa again!§r Here is another §l${NAMES.sack}§r. §7(${wins} wins.)`);
  }
  return wins;
}

/** Santa gives up: everybody who fought gets the win, and he flies off in his sleigh until the next morning. */
function beaten(santa, dead = false) {
  const home = homeOf(santa);
  if (!home) return;
  const { key, rec, site } = home;
  const m = mindOf(key);
  if (m.beatenAt && system.currentTick - m.beatenAt < 200) return;
  m.beatenAt = system.currentTick;
  let dim, where;
  try {
    dim = santa.dimension;
    where = { ...santa.location };
  } catch {
    dim = world.getDimension(OVERWORLD);
    where = middleOf(site);
  }
  const f = fights.get(key);
  let hitters = f ? [...f.hitters] : [];
  try {
    hitters = hitters.concat(String(santa.getDynamicProperty("ants:hitters") ?? "").split(",").filter(Boolean));
  } catch {}
  endFight(key);
  rec[3] = STATE.AWAY;
  rec[4] = day();
  save();
  const winners = world.getAllPlayers().filter((p) => hitters.includes(p.id) && p.dimension.id === dim.id && far3(p.location, where) <= S.CREDIT);
  shout(dim, where, BOSS, WIN_LINE);
  for (const p of winners) win(p);
  for (const p of dim.getPlayers({ location: where, maxDistance: S.SAY_RANGE })) {
    if (!winners.includes(p)) say(p, "§aSanta laughs, jumps in his sleigh and flies off!§r He will be back in the morning.");
  }
  for (const elf of mobsOf(dim, site, key)) {
    if (elf.typeId !== ELF) continue;
    try {
      elf.setProperty("ants:mood", 0);
    } catch {}
  }
  clearGoal(dim, site, key);
  m.mode = "rounds";
  const fly = () => {
    // up and away: a trail of snow and sparkles
    for (let i = 0; i < 24; i++) particle(dim, i % 2 ? "minecraft:snowflake_particle" : "minecraft:totem_particle", { x: where.x + Math.random() * 2 - 1, y: where.y + i * 0.35, z: where.z + Math.random() * 2 - 1 });
    try {
      dim.playSound("note.bell", where, { pitch: 1.2, volume: 1 });
      dim.playSound("firework.launch", where, { pitch: 0.8, volume: 0.8 });
    } catch {}
    try {
      if (santa.isValid) santa.remove();
    } catch {}
  };
  if (dead) fly();
  else {
    try {
      santa.triggerEvent("ants:calm_down");
      effect(santa, "slowness", 60, 255);
      effect(santa, "resistance", 60, 4);
    } catch {}
    system.runTimeout(fly, 30);
  }
}

const knownHp = new Map(); // Santa's id -> his health as it was after the last hit (and at the last look, once a second)
// He never dies: a hit that would finish him only brings him down to his last bit of health (where he gives up).
try {
  world.beforeEvents.entityHurt.subscribe((ev) => {
    try {
      const santa = ev.hurtEntity;
      if (santa?.typeId !== SANTA) return;
      // (measured in the game: in this event his health already has the hit taken off, so remember what it was before)
      const hp = knownHp.get(santa.id) ?? healthOf(santa).max;
      stats.before = "seen";
      if (ev.damage < hp - S.WIN_AT) {
        knownHp.set(santa.id, hp - ev.damage);
        return;
      }
      const left = Math.max(0, hp - S.WIN_AT);
      knownHp.set(santa.id, hp - left);
      try {
        ev.damage = left;
        stats.before = "clamped";
      } catch {
        ev.cancel = true;
        stats.before = "cancelled";
      }
      const by = playerBehind(ev.damageSource?.damagingEntity);
      system.run(() => {
        try {
          if (!santa.isValid) return;
          if (by) addHitter(santa, by);
          if (stats.before === "cancelled") santa.getComponent("minecraft:health")?.setCurrentValue(S.WIN_AT);
          beaten(santa);
        } catch (e) {
          console.warn(`[ants] workshop: Santa's last hit failed: ${e}`);
        }
      });
    } catch {}
  });
} catch {
  stats.before = "none"; // (this version of the game has no such event: see entityDie below)
}
function addHitter(santa, player) {
  const home = homeOf(santa);
  const f = home ? fights.get(home.key) : undefined;
  let list = [];
  try {
    list = String(santa.getDynamicProperty("ants:hitters") ?? "").split(",").filter(Boolean);
  } catch {}
  if (!list.includes(player.id)) {
    list.push(player.id);
    santa.setDynamicProperty("ants:hitters", list.join(","));
  }
  f?.hitters.add(player.id);
}
world.afterEvents.entityHurt.subscribe((ev) => {
  try {
    const santa = ev.hurtEntity;
    if (santa?.typeId !== SANTA || !santa.isValid) return;
    const home = homeOf(santa);
    if (!home) return;
    knownHp.set(santa.id, healthOf(santa).now);
    const by = ev.damageSource?.damagingEntity;
    const player = playerBehind(by);
    const m = mindOf(home.key);
    if (player) {
      if (m.mode !== "fight" && by.typeId === "minecraft:player" && fighter(player) && home.rec[3] === STATE.HOME && !m.beatenAt) {
        // biting Santa is VERY naughty
        naughty(player);
        startFight(santa.dimension, home.site, home.key, santa, m, player);
      }
      addHitter(santa, player);
    }
    if (healthOf(santa).now <= S.WIN_AT + 0.01 && home.rec[3] === STATE.HOME) beaten(santa);
  } catch (e) {
    console.warn(`[ants] workshop hurt: ${e}`);
  }
});
world.afterEvents.entityDie.subscribe((ev) => {
  try {
    if (ev.deadEntity?.typeId !== SANTA) return;
    const home = homeOf(ev.deadEntity);
    if (!home || home.rec[3] !== STATE.HOME) return;
    const killer = playerBehind(ev.damageSource?.damagingEntity);
    if (killer) addHitter(ev.deadEntity, killer);
    beaten(ev.deadEntity, true);
  } catch (e) {
    console.warn(`[ants] workshop: Santa's end failed: ${e}`);
  }
});

// the belly bump sends you flying; and an ant brought down to two hearts is caught, not beaten
world.afterEvents.entityHurt.subscribe((ev) => {
  try {
    const hurt = ev.hurtEntity;
    const by = ev.damageSource?.damagingEntity;
    if (!by?.isValid || by.typeId !== SANTA || !hurt?.isValid || !victim(hurt)) return;
    const now = system.currentTick;
    if (ev.damageSource.cause === "entityAttack" && now - (scripted.get(hurt.id) ?? -10) > 1) {
      stats.bumps++;
      const from = { ...by.location };
      later(1, () => {
        if (!hurt.isValid) return;
        const d = { x: hurt.location.x - from.x, z: hurt.location.z - from.z };
        const l = Math.hypot(d.x, d.z) || 1;
        effect(hurt, "slow_falling", 50, 0);
        hurt.applyKnockback({ x: (d.x / l) * S.BUMP_PUSH, z: (d.z / l) * S.BUMP_PUSH }, S.BUMP_LIFT);
      });
      if (hurt.typeId === "minecraft:player") bar(hurt, "§cBELLY BUMP!");
    }
    if (hurt.typeId !== "minecraft:player") return;
    const h = healthOf(hurt);
    if (h.now <= 0 || h.now > S.CATCH_AT) return;
    const home = homeOf(by);
    later(1, () => {
      if (hurt.isValid && healthOf(hurt).now > 0 && home) sendHome(hurt, home.key);
    });
  } catch (e) {
    console.warn(`[ants] workshop catch: ${e}`);
  }
});

/** Caught: the player is put outside the front door, healed a little; what they took is taken back; a Lump of Coal for them. */
function sendHome(player, key) {
  const rec = all()[key];
  if (!Array.isArray(rec) || player.dimension.id !== OVERWORLD) return false;
  const site = siteOf(rec);
  const dim = player.dimension;
  player.teleport(standAt(site, PLAN.front), { dimension: dim });
  try {
    const h = player.getComponent("minecraft:health");
    if (h.currentValue < S.HOME_HEAL) h.setCurrentValue(Math.min(h.effectiveMax, S.HOME_HEAL));
    player.extinguishFire();
  } catch {}
  const back = takeBack(player);
  forgive(player);
  const lump = new ItemStack(ITEMS.coal, 1);
  lump.setLore(["§r§7You were naughty!"]);
  give(player, lump);
  player.setDynamicProperty("ants:santa_caught", number(player, "ants:santa_caught") + 1);
  stats.caught++;
  puff(dim, standAt(site, PLAN.front), 14);
  try {
    player.playSound("random.door_close", { pitch: 0.7 });
  } catch {}
  // Santa leaves them alone now; with nobody else to battle he calms down at once
  spared.set(player.id, system.currentTick + S.SPARE * 20);
  const santa = mobsOf(dim, site, key).find((e) => e.typeId === SANTA);
  const m = mindOf(key);
  if (santa && m.mode === "fight") {
    const others = dim.getPlayers({ location: santa.location, maxDistance: S.GIVE_UP }).some((p) => p.id !== player.id && fighter(p) && !isSpared(p) && onGrounds(site, p.location, 4));
    if (!others) calmDown(dim, site, key, santa, m, CAUGHT_LINE);
  }
  title(player, "§cCAUGHT!", "Santa put you out in the snow");
  say(player, `§cSanta caught you!§r He put you outside in the snow${back ? ` and took back the ${back === 1 ? "thing" : `${back} things`} you took` : ""}. Here is a §8${NAMES.coal}§r for a naughty ant. Nothing else is lost, and you feel a bit better. §7(You are not naughty any more.)`);
  return true;
}

// ---- stockings, toy shelves, chests, presents, the Naughty & Nice List -------------------------------------
const watched = new Map(); // player id -> [{ dim, pos, snap: { item: how many } }]: the workshop chests they opened
function chestCounts(dim, pos) {
  const box = blockAt(dim, pos)?.getComponent("minecraft:inventory")?.container;
  if (!box) return undefined;
  const o = {};
  for (let i = 0; i < box.size; i++) {
    const it = box.getItem(i);
    if (it) o[it.typeId] = (o[it.typeId] ?? 0) + it.amount;
  }
  return o;
}
/** What is gone from the chests this player opened since the last look goes on their list. */
function checkChests(player, drop = false) {
  const list = watched.get(player.id);
  if (!list) return;
  for (const w of [...list]) {
    const now = chestCounts(w.dim, w.pos);
    if (now) {
      for (const [id, n] of Object.entries(w.snap)) {
        const gone = n - (now[id] ?? 0);
        if (gone > 0) noteTook(player, id, gone);
      }
      w.snap = now;
    }
    if (drop || !now || player.dimension.id !== w.dim.id || far3(player.location, w.pos) > S.WATCH) list.splice(list.indexOf(w), 1);
  }
  if (!list.length) watched.delete(player.id);
}

function takeStocking(player, block) {
  if (!block.permutation.getState("ants:full")) {
    bar(player, "§7This stocking is empty. Santa fills it again in the morning.");
    return;
  }
  const home = planPlace(block);
  const mine = home && PLAN.stockings.some((s) => same(s, home.p));
  const thing = pick(GOODIES);
  block.setPermutation(block.permutation.withState("ants:full", false));
  give(player, new ItemStack(thing.id, 1));
  sound(player, "random.pop", { pitch: 1.2 });
  if (mine && fighter(player)) {
    noteTook(player, thing.id);
    const n = naughty(player);
    say(player, `§eYou took a ${thing.name} out of the stocking.§r That was NAUGHTY! §7(${n} naughty thing${n === 1 ? "" : "s"}. Don't let an elf or Santa see you...)`);
  } else bar(player, `§aA ${thing.name}!`);
}
function takeToy(player, block) {
  const n = block.permutation.getState("ants:toy") ?? 0;
  const toy = TOYS[n - 1];
  if (!toy) {
    bar(player, "§7This shelf is empty. The elves make a new toy by the morning.");
    return;
  }
  const home = planPlace(block);
  const mine = home && PLAN.shelves.some((s) => same(s, home.p));
  block.setPermutation(block.permutation.withState("ants:toy", 0));
  give(player, new ItemStack(toy.id, 1));
  sound(player, "random.pop", { pitch: 1.0 });
  if (mine && fighter(player)) {
    noteTook(player, toy.id);
    const count = naughty(player);
    say(player, `§eYou took the ${toy.name} off the shelf.§r That was NAUGHTY! §7(${count} naughty thing${count === 1 ? "" : "s"}. Don't let an elf or Santa see you...)`);
  } else bar(player, `§aA ${toy.name}!`);
}
const opened = new Map(); // "<player id>|x,y,z" -> the tick they last opened that chest
function openChest(player, block) {
  const home = planPlace(block);
  if (!home || !PLAN.chests.some((c) => same(c, home.p)) || !fighter(player)) return;
  const id = `${player.id}|${block.location.x},${block.location.y},${block.location.z}`;
  const now = system.currentTick;
  const list = watched.get(player.id) ?? [];
  watched.set(player.id, list);
  if (!list.some((w) => w.pos.x === block.location.x && w.pos.y === block.location.y && w.pos.z === block.location.z)) {
    list.push({ dim: block.dimension, pos: { ...block.location }, snap: chestCounts(block.dimension, block.location) ?? {} });
  }
  if (now - (opened.get(id) ?? -1e9) < 200) return; // (the same chest again straight away is the same naughty thing)
  opened.set(id, now);
  const n = naughty(player);
  say(player, `§eYou opened one of Santa's chests.§r That was NAUGHTY! §7(${n} naughty thing${n === 1 ? "" : "s"}. Don't let an elf or Santa see you...)`);
}
/** The Naughty & Nice List on the lectern in Santa's office. */
function readList(player) {
  const n = naughtyOf(player);
  const lines = world.getAllPlayers().map((p) => {
    const k = naughtyOf(p);
    return k ? `§c✘ ${p.name}: NAUGHTY (${k})§r` : `§a✔ ${p.name}: nice§r`;
  });
  say(player, `§6The Naughty & Nice List§r\n${lines.join("\n")}\n§7${n ? "Oh dear. Naughty things are forgotten after a day... or when Santa catches you." : "Nice ants get a present from Santa, once a day."}`);
}
function tapNestStocking(player, block) {
  if (!block.permutation.getState("ants:full")) {
    bar(player, "§7Your stocking is empty. Santa fills it every morning.");
    return;
  }
  const thing = pick(GOODIES);
  block.setPermutation(block.permutation.withState("ants:full", false));
  give(player, new ItemStack(thing.id, 1));
  stats.stockings++;
  sound(player, "random.pop", { pitch: 1.3 });
  say(player, `§aSanta left you a ${thing.name}!§r §7(He fills your stocking again tomorrow morning.)`);
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const id = ev.block?.typeId;
  if (id !== STOCKING && id !== SHELF && id !== PRESENT && id !== NEST_STOCKING && id !== "minecraft:chest" && id !== "minecraft:lectern") return;
  const { player, block } = ev;
  if (id === "minecraft:chest") {
    if (!ev.isFirstEvent) return;
    system.run(() => {
      try {
        if (player.isValid && block.isValid) openChest(player, block);
      } catch (e) {
        console.warn(`[ants] workshop chest tap failed: ${e}`);
      }
    });
    return;
  }
  if (id === "minecraft:lectern") {
    const home = planPlace(block);
    if (!home || !same(PLAN.lectern, home.p) || !ev.isFirstEvent) return;
    ev.cancel = true;
    system.run(() => readList(player));
    return;
  }
  // (a Christmas Stocking in the hand is being hung up next to this one: let the game place it)
  if (id === NEST_STOCKING && ev.itemStack?.typeId === NEST_STOCKING) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  system.run(() => {
    try {
      if (!player.isValid || !block.isValid) return;
      if (id === STOCKING) takeStocking(player, block);
      else if (id === SHELF) takeToy(player, block);
      else if (id === NEST_STOCKING) tapNestStocking(player, block);
      else {
        sound(player, "random.click", { pitch: 0.7 });
        bar(player, "§7Rattle, rattle... what could it be? §8(It is for somebody else.)");
      }
    } catch (e) {
      console.warn(`[ants] workshop tap failed: ${e}`);
    }
  });
});

// ---- the prizes: the Santa Hat, the Big Gift Sack, the Christmas Stocking, toys for the baby ants -------------
/** The Santa Hat: on or off. (An ant wears one hat at a time: the mansion's Top Hat comes off.) */
function wearHat(player, on) {
  player.setDynamicProperty("ants:santa_hat_on", on ? true : undefined);
  try {
    player.setProperty("ants:santa_hat", !!on);
    if (on && player.getDynamicProperty("ants:hat_on") === true) {
      player.setDynamicProperty("ants:hat_on", undefined);
      player.setProperty("ants:hat", false);
    }
  } catch (e) {
    console.warn(`[ants] santa hat: ${e}`);
  }
}
const hatOn = (player) => player.getDynamicProperty("ants:santa_hat_on") === true;
function useOne(player, id) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  const held = inv?.getItem(player.selectedSlotIndex);
  if (held?.typeId !== id) return false;
  if (held.amount > 1) {
    held.amount -= 1;
    inv.setItem(player.selectedSlotIndex, held);
  } else inv.setItem(player.selectedSlotIndex, undefined);
  return true;
}
function openSack(player) {
  if (!useOne(player, ITEMS.sack)) return;
  const got = {};
  const add = (thing) => {
    got[thing.id] = (got[thing.id] ?? 0) + 1;
  };
  for (let n = between(SACK.toys[0], SACK.toys[1]); n > 0; n--) add(randomToy());
  for (let n = between(SACK.treats[0], SACK.treats[1]); n > 0; n--) add(randomTreat());
  for (const [id, n] of Object.entries(got)) give(player, new ItemStack(id, n));
  stats.sacks++;
  lastSack.set(player.id, got);
  award(player, "sack_opened");
  sound(player, "random.pop", { pitch: 0.8 });
  puff(player.dimension, player.location, 8);
  const count = Object.values(got).reduce((a, b) => a + b, 0);
  say(player, `§aYou opened the ${NAMES.sack}!§r ${count} toys and treats tumble out. §7(Give the toys to your queen for the baby ants.)`);
}
const lastSack = new Map(); // player id -> what the last sack held (for the debug dump)
world.afterEvents.itemUse.subscribe((ev) => {
  const id = ev.itemStack?.typeId;
  const player = ev.source;
  if (player?.typeId !== "minecraft:player") return;
  try {
    if (id === ITEMS.hat) {
      if (!isAnt(player)) {
        say(player, "§eOnly an ant can wear this little hat. Choose an ant in the Ant Guide first.");
        return;
      }
      wearHat(player, !hatOn(player));
      sound(player, "armor.equip_leather", { pitch: 1.3 });
      say(player, hatOn(player) ? "§cYou put your Santa Hat on.§r Ho ho ho! (Use it again to take it off.)" : "§7You took your Santa Hat off.");
    } else if (id === ITEMS.sack) openSack(player);
    else if (id === "ants:top_hat") {
      // (the mansion's Top Hat was put on: the Santa Hat comes off)
      later(1, () => {
        if (player.getDynamicProperty("ants:hat_on") === true && hatOn(player)) wearHat(player, false);
      });
    }
  } catch (e) {
    console.warn(`[ants] workshop item ${id} failed: ${e}`);
  }
});
// a player who comes back (or is an ant again) gets their hat back on
world.afterEvents.playerSpawn.subscribe((ev) => {
  try {
    if (hatOn(ev.player)) later(20, () => wearHat(ev.player, true));
  } catch {}
});
// Hot Cocoa warms you up
world.afterEvents.itemCompleteUse.subscribe((ev) => {
  const treat = TREAT_BY_ID[ev.itemStack?.typeId];
  if (!treat?.drink) return;
  effect(ev.source, treat.effect, treat.seconds * 20, treat.level - 1);
  bar(ev.source, `§6${treat.say}`);
});

// toys for the baby ants: tap your queen holding one
const toyBox = (queen) => jsonOf(queen, "ants:toy_box", {});
onTap("ants:queen", (player, queen) => {
  if (queen.hasTag("ants_rival")) return;
  const held = player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex);
  const toy = TOY_BY_ID[held?.typeId];
  if (!toy) return;
  if (queenOf(player)?.id !== queen.id) {
    bar(player, "§7This is not your queen. Take the toy to your own nest!");
    return;
  }
  if (!useOne(player, toy.id)) return;
  const box = toyBox(queen);
  box[toy.key] = (box[toy.key] ?? 0) + 1;
  queen.setDynamicProperty("ants:toy_box", JSON.stringify(box));
  stats.toys++;
  award(player, "toy_given");
  first(player, toy.first);
  const total = Object.values(box).reduce((a, b) => a + b, 0);
  sound(queen, "random.pop", { pitch: 1.4 });
  for (let i = 0; i < 6; i++) particle(queen.dimension, "minecraft:heart_particle", { x: queen.location.x + Math.random() * 2 - 1, y: queen.location.y + 0.6 + Math.random(), z: queen.location.z + Math.random() * 2 - 1 });
  say(player, `§aThe ${toy.name} goes in the colony's toy box.§r The baby ants love it! §7(${total} ${total === 1 ? "toy" : "toys"} in the toy box.)`);
});

// the Christmas Stocking for your nest: Santa fills it every game morning
world.afterEvents.playerPlaceBlock.subscribe((ev) => {
  try {
    if (ev.block?.typeId !== NEST_STOCKING) return;
    const l = ev.block.location;
    ev.player.setDynamicProperty("ants:nest_stocking", JSON.stringify({ d: ev.block.dimension.id, x: l.x, y: l.y, z: l.z }));
    say(ev.player, "§aYou hung up your Christmas Stocking.§r Santa fills it with a toy or a treat every morning. Tap it to look inside!");
    tendStocking(ev.player);
  } catch (e) {
    console.warn(`[ants] nest stocking: ${e}`);
  }
});
function tendStocking(player) {
  const at_ = jsonOf(player, "ants:nest_stocking");
  if (!at_ || number(player, "ants:nest_stocking_day") >= day() + 1) return;
  let dim;
  try {
    dim = world.getDimension(at_.d);
  } catch {
    return;
  }
  const block = blockAt(dim, at_);
  if (block?.typeId !== NEST_STOCKING) return; // (not loaded right now, or it was taken down)
  player.setDynamicProperty("ants:nest_stocking_day", day() + 1);
  if (block.permutation.getState("ants:full")) return;
  block.setPermutation(block.permutation.withState("ants:full", true));
  if (player.dimension.id === dim.id && far3(player.location, at_) <= S.STOCKING_NEAR) {
    say(player, "§aSanta has been!§r Your Christmas Stocking is full. Tap it!");
    sound(player, "note.bell", { pitch: 1.4, volume: 0.6 });
  }
}

// ---- looking after the workshops near players -------------------------------------------------------------
function morning(dim, site, key, rec, quiet = false) {
  const n = fillStockings(dim, site) + fillChests(dim, site, true);
  rec[5] = day();
  stats.refills++;
  if (rec[3] === STATE.AWAY && day() > (rec[4] ?? 0)) {
    rec[3] = STATE.HOME;
    bringSanta(dim, site, key);
    minds.delete(key);
    stats.back++;
    if (!quiet) for (const p of dim.getPlayers({ location: middleOf(site), maxDistance: S.SEE })) say(p, "§aJingle, jingle!§r Santa is back in his workshop.");
  }
  save();
  return n;
}

/** Keep a workshop's people where they belong, run Santa's rounds and the battle, fill the stockings in the morning. */
function tend(dim, key, rec) {
  const site = siteOf(rec);
  if (!blockAt(dim, at(site, PLAN.posts.workshop)) || !blockAt(dim, at(site, PLAN.front)) || !blockAt(dim, at(site, [BX1, 0, BZ0])) || !blockAt(dim, at(site, [BX0, 0, BZ1]))) return;
  const m = mindOf(key);
  if (day() > (rec[5] ?? 0)) morning(dim, site, key, rec);
  let santa;
  const elves = [];
  for (const mob of mobsOf(dim, site, key)) {
    if (mob.typeId === SANTA) santa = mob;
    else if (mob.typeId === ELF) elves.push(mob);
  }
  const now = system.currentTick;
  // the elves stay at their benches
  const posts = new Set(PLAN.elves.map((e) => `${e[0]},${e[1]},${e[2]}`));
  for (const elf of elves) {
    const post = String(elf.getDynamicProperty("ants:post") ?? "");
    posts.delete(post);
    const p = post.split(",").map(Number);
    if (p.length === 3 && p.every(Number.isFinite) && far3(elf.location, standAt(site, p)) > 1.2) {
      elf.teleport(standAt(site, p));
      stats.fetched++;
    }
    const until = alarmed.get(elf.id);
    if (until !== undefined && now >= until) {
      alarmed.delete(elf.id);
      try {
        if (elf.getProperty("ants:mood") === 1) elf.setProperty("ants:mood", 0);
      } catch {}
    }
    // back to the bench: an elf with nothing else to do looks at its work
    try {
      if (elf.getProperty("ants:mood") === 0 && !dim.getPlayers({ location: elf.location, maxDistance: 5 }).length) elf.setRotation({ x: 0, y: number(elf, "ants:yaw") });
    } catch {}
  }
  if (posts.size) {
    // (an elf is missing: after a few looks a new one is at the bench)
    if (++m.elfMissing >= 4) {
      m.elfMissing = 0;
      for (const e of PLAN.elves) {
        if (posts.has(`${e[0]},${e[1]},${e[2]}`)) {
          bringElf(dim, site, key, e);
          stats.respawned++;
        }
      }
    }
  } else m.elfMissing = 0;
  // the conveyor runs
  if (S.BELT) {
    m.belt = (m.belt + 1) % PLAN.belt.blocks.length;
    PLAN.belt.cells.forEach((c, i) => {
      const want = PLAN.belt.blocks[mod(i - m.belt, PLAN.belt.blocks.length)];
      const block = blockAt(dim, at(site, c));
      if (block && block.typeId !== want && PLAN.belt.blocks.includes(block.typeId)) block.setType(want);
    });
  }
  if (rec[3] !== STATE.HOME) {
    if (santa && !(m.beatenAt && now - m.beatenAt < 200)) santa.remove(); // (he is out with his sleigh)
    return;
  }
  if (!santa) {
    if (m.beatenAt && now - m.beatenAt < 200) return;
    if (++m.missing >= 4) {
      m.missing = 0;
      bringSanta(dim, site, key);
      endFight(key);
      minds.delete(key);
      stats.respawned++;
    }
    return;
  }
  m.missing = 0;
  knownHp.set(santa.id, healthOf(santa).now);
  if (m.fresh) {
    // (the scripts were just loaded: a Santa left cross from before calms down, old goals go)
    m.fresh = false;
    clearGoal(dim, site, key);
    if (isCross(santa) && !fights.has(key)) calmDown(dim, site, key, santa, m);
  }
  if (!onGrounds(site, santa.location, S.LEASH)) {
    santa.teleport(standAt(site, PLAN.posts.workshop));
    stats.fetched++;
  }
  if (m.mode === "fight") {
    fightTick(dim, site, key, santa, elves, m);
    return;
  }
  watchOut(dim, site, key, santa, elves, m);
  if (m.mode === "coming") coming(dim, site, key, santa, m);
  if (m.mode === "rounds") rounds(dim, site, key, santa, m);
  if (m.mode !== "fight") meet(dim, site, key, santa, m);
}

// Every second: build the workshops of spots near players, look after the ones near players, tell players who come close.
const found = new Map(); // player id -> Set of workshops they have been told about
system.runInterval(() => {
  const tended = new Set();
  for (const player of world.getAllPlayers()) {
    try {
      checkChests(player);
      tendStocking(player);
      const dim = player.dimension;
      if (dim.id !== OVERWORLD) continue;
      const loc = player.location;
      if (enabled) {
        for (const spot of spotsNear(loc)) {
          if (spot.far > S.BUILD_NEAR + S.SHIFT * S.SHIFT_RINGS) break;
          if (!all()[spot.key] && spot.far <= S.BUILD_NEAR) wakeSpot(dim, spot);
        }
      }
      const told = found.get(player.id) ?? new Set();
      found.set(player.id, told);
      for (const { key, rec, site, far } of knownNear(loc, S.SEE + 40)) {
        if (!tended.has(key)) {
          tended.add(key);
          if (rec[3] === STATE.BUILDING) {
            if (!jobs.has(key) && system.currentTick >= (retryAt.get(key) ?? 0)) startBuild(dim, site, key); // (it was stopped half way)
          } else tend(dim, key, rec);
        }
        if (far > S.SEE) {
          told.delete(key);
          continue;
        }
        if (told.has(key) || rec[3] === STATE.BUILDING) continue;
        told.add(key);
        say(player, `§cYou found ${NAME}!§r Elves make toys and bake treats in there, and Santa fills the stockings over the fireplace. Be NICE and Santa gives you a present. Take things and you are NAUGHTY: don't let an elf see you, or you will have to battle Santa!`);
        title(player, `§c${NAME}`, "Naughty or nice?", 60);
        try {
          player.playSound("note.bell", { pitch: 1.0 });
        } catch {}
      }
    } catch (e) {
      console.warn(`[ants] workshop look-out failed: ${e}`);
    }
  }
}, 20);

function readSwitch() {
  enabled = world.getDynamicProperty("ants:workshops_off") !== true;
}
world.afterEvents.worldLoad.subscribe(readSwitch);
try {
  readSwitch(); // (when the scripts are loaded again with /reload the world is already there)
} catch {}

// ---- finding one -------------------------------------------------------------------------------------------
/** The nearest workshop, and the nearest place where one MAY be: { known, maybe } (each { x, z, far } or undefined). */
function nearest(loc) {
  const k = knownNear(loc)[0];
  const maybe = spotsNear(loc, 2).find((s) => !all()[s.key]);
  return { known: k ? { ...middleOf(k.site), far: Math.round(k.far), away: k.rec[3] === STATE.AWAY } : undefined, maybe };
}
function findText(player) {
  if (player.dimension.id !== OVERWORLD) return `${NAME} only stands in the normal world (the Overworld).`;
  const n = nearest(player.location);
  const lines = [];
  if (n.known) lines.push(`§cThe nearest ${NAME}§r is ${whereText(player.location, n.known)}.${n.known.away ? " §7(Santa is out with his sleigh until the morning.)§r" : ""}`);
  if (n.maybe && (!n.known || n.maybe.far < n.known.far)) {
    lines.push(`${n.known ? "People say there is another one" : `§cPeople say ${NAME} is§r`} ${whereText(player.location, n.maybe)}. (It is built when you come near - if the ground there suits.)`);
  }
  if (!lines.length) lines.push(`Nobody knows of ${NAME} near here. Travel on and ask again.`);
  return lines.join("\n");
}

// ---- the Ant Guide page ------------------------------------------------------------------------------------
async function guidePage(player) {
  const wins = number(player, "ants:santa_wins");
  const n = naughtyOf(player);
  const form = new ActionFormData()
    .title(NAME)
    .body(
      [
        findText(player),
        "",
        "§lThe house§r stands in a patch of magic snow: red walls, a snowy roof, candy-cane posts by the door. Elves make toys in the workshop and bake in the kitchen; Santa fills the §lstockings§r over the fireplace every morning.",
        "§lNice:§r take nothing, walk up to Santa, and he gives you a present - a toy and a treat, once a day.",
        "§lNaughty:§r taking the thing out of a stocking, a toy off a shelf or opening one of his chests is NAUGHTY. Don't be seen! An elf sees 10 blocks (5 if you sneak, and never through a wall) and shouts for Santa.",
        "§lThe battle:§r a naughty ant that Santa catches has to battle him. He bumps you with his belly, throws snowballs, and lobs lumps of coal: when you see the ring of snowflakes, MOVE. Half beaten, he calls the elves - their snowballs are soft and only push.",
        "§lCaught:§r at two hearts Santa puts you out in the snow. What you took is taken back and you get a Lump of Coal. Nothing else is lost.",
        `§lWin§r and Santa gives you a ${NAMES.sack} (toys, treats, ${CURRENCY}). The first time also the §l${NAMES.hat}§r for your ant and a §l${NAMES.stocking}§r for your nest: Santa fills it every morning!`,
        "§lToys:§r tap your queen holding a toy and it goes in the colony's toy box. The baby ants love it!",
        "",
        `You have won ${wins} battle${wins === 1 ? "" : "s"} with Santa. Right now you are ${n ? `§cNAUGHTY§r (${n})` : "§anice§r"}.`,
      ].join("\n"),
    )
    .button("OK");
  await form.show(player);
}
addGuideButton({
  label: NAME,
  icon: "textures/ants/items/santa",
  run: (player) => guidePage(player).catch((e) => console.warn(`[ants] workshop page failed: ${e}`)),
});

// ---- commands ---------------------------------------------------------------------------------------
// /scriptevent ants:santa here        build one right in front of you (north of you; its front door looks at you)
// /scriptevent ants:santa find        where the nearest one is (or where one may be)
// /scriptevent ants:santa win         as if you had just won the battle with Santa (the prizes)
// /scriptevent ants:santa morning     as if a new morning had come: stockings, shelves and empty chests are filled, Santa is back
// /scriptevent ants:santa naughty <n> set how naughty you are (0 = nice again)
// /scriptevent ants:santa catch       be caught: put outside the workshop you are at
// /scriptevent ants:santa remove      take the one you are at away again
// /scriptevent ants:santa on | off    new workshops turn up by themselves / no new ones
addCommand("santa", (player, words) => {
  const dim = player.dimension;
  const near = dim.id === OVERWORLD ? knownNear(player.location, 100)[0] : undefined;
  if (words[0] === "here") {
    const px = Math.floor(player.location.x), pz = Math.floor(player.location.z);
    const site = { x: px - Math.floor(HW / 2), y: Math.floor(player.location.y + 0.01) - 1, z: pz - 2 - BZ1 };
    if (!blockAt(dim, at(site, [BX0, 0, BZ0])) || !blockAt(dim, at(site, [BX1, 0, BZ1])) || !blockAt(dim, at(site, [BX1, 0, BZ0])) || !blockAt(dim, at(site, [BX0, 0, BZ1]))) {
      say(player, "§eThat part of the world is not ready yet.§r Try again in a moment.");
      return;
    }
    if (site.y - 1 < dim.heightRange.min || site.y + BY1 + 2 >= dim.heightRange.max) {
      say(player, "§eNot here: the workshop would not fit between the bottom and the top of the world.");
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
    say(player, `§c${NAME}!§r It is going up right in front of you (to the north). The front door looks your way.`);
  } else if (words[0] === "find") {
    say(player, findText(player));
  } else if (words[0] === "win") {
    win(player);
  } else if (words[0] === "morning") {
    if (!near) say(player, `There is no ${NAME} right here.`);
    else {
      near.rec[4] = Math.min(near.rec[4] ?? 0, day() - 1);
      const n = morning(dim, near.site, near.key, near.rec);
      say(player, `§7A new morning in the workshop: ${n} stockings, shelves and chests filled.`);
    }
    player.setDynamicProperty("ants:nest_stocking_day", undefined);
    player.setDynamicProperty("ants:santa_gift", undefined);
    tendStocking(player);
  } else if (words[0] === "naughty") {
    const n = Math.max(0, Math.floor(Number(words[1] ?? 1) || 0));
    if (n) {
      player.setDynamicProperty("ants:naughty", n);
      player.setDynamicProperty("ants:naughty_at", world.getAbsoluteTime());
    } else forgive(player);
    say(player, n ? `§7You are naughty now (${n}).` : "§7You are nice again.");
  } else if (words[0] === "catch") {
    if (!near || !sendHome(player, near.key)) say(player, `There is no ${NAME} right here.`);
  } else if (words[0] === "remove") {
    if (!near) say(player, `There is no ${NAME} right here.`);
    else {
      unbuild(dim, near.site, near.key);
      say(player, `${NAME} is gone.`);
    }
  } else if (words[0] === "on" || words[0] === "off") {
    enabled = words[0] === "on";
    world.setDynamicProperty("ants:workshops_off", !enabled);
    tell(player, enabled ? `New ${NAME}s turn up by themselves.` : `No new ${NAME}s turn up by themselves.`);
  } else {
    tell(player, "santa: here | find | win | morning | naughty <n> | catch | remove | on | off");
  }
});

// for tests:  /scriptevent ants:debug santaset SNOW_EVERY 2      change one of the S numbers above until the world is closed
addDebugCommand("santaset", (player, words) => {
  if (words[0] in S && Number.isFinite(Number(words[1]))) S[words[0]] = Number(words[1]);
});
// for tests:  /scriptevent ants:debug santahold 1 | 0     Santa stays where he is (no rounds) / goes his rounds again
addDebugCommand("santahold", (player, words) => {
  const near = knownNear(player.location, 100)[0];
  if (!near) return;
  const m = mindOf(near.key);
  m.hold = Number(words[0]) > 0;
  if (m.mode !== "rounds") return;
  m.goal = undefined;
  m.back = false;
  m.stayUntil = system.currentTick + 40;
  clearGoal(player.dimension, near.site, near.key);
});
// for tests:  /scriptevent ants:debug santago hall | office | workshop     Santa walks there now
addDebugCommand("santago", (player, words) => {
  const near = knownNear(player.location, 100)[0];
  if (!near || !PLAN.posts[words[0]]) return;
  const m = mindOf(near.key);
  if (m.mode !== "rounds") return;
  m.leg = Math.max(0, PLAN.round.indexOf(words[0]));
  m.goal = PLAN.posts[words[0]];
  m.since = system.currentTick;
  m.back = false;
});

addDebug("santa", (player) => {
  const dim = player.dimension;
  const round = (n) => Math.round(n * 100) / 100;
  const near = dim.id === OVERWORLD ? knownNear(player.location, 100)[0] : undefined;
  const queen = queenOf(player);
  let people = null, mind = null, eyes = null;
  if (near) {
    const mobs = mobsOf(dim, near.site, near.key);
    people = mobs.map((e) => ({
      id: e.id, kind: e.typeId === SANTA ? "santa" : "elf", at: [round(e.location.x), round(e.location.y), round(e.location.z)],
      hp: healthOf(e).now, max: healthOf(e).max, post: e.getDynamicProperty("ants:post") ?? null,
      mood: e.typeId === ELF ? e.getProperty("ants:mood") : null, cross: e.typeId === SANTA ? isCross(e) : null, yaw: round(e.getRotation().y),
    }));
    eyes = mobs.map((e) => ({ id: e.id, kind: e.typeId === SANTA ? "santa" : "elf", ...looks(e, player) }));
    const m = minds.get(near.key);
    const f = fights.get(near.key);
    mind = m ? { mode: m.mode, hold: !!m.hold, leg: PLAN.round[m.leg], goal: m.goal ?? null, target: m.target ?? null, called: !!m.called,
      goals: goalsOf(dim, near.site, near.key).map((g) => [round(g.location.x), round(g.location.y), round(g.location.z)]),
      fight: f ? { hitters: [...f.hitters].length, helped: f.helped, help: Math.max(0, f.helpUntil - system.currentTick) } : null } : null;
  }
  return {
    S, on: enabled, naughty: naughtyOf(player), took: tookOf(player), wins: number(player, "ants:santa_wins"), hat: hatOn(player),
    gift: number(player, "ants:santa_gift"), caught: number(player, "ants:santa_caught"), day: day(),
    nestStocking: jsonOf(player, "ants:nest_stocking", null), nestStockingDay: number(player, "ants:nest_stocking_day"),
    toyBox: queen ? toyBox(queen) : null, sack: lastSack.get(player.id) ?? null, watching: (watched.get(player.id) ?? []).length,
    known: knownNear(player.location).length, find: dim.id === OVERWORLD ? nearest(player.location) : null, findText: findText(player),
    spots: spotsNear(player.location).slice(0, 4).map((s) => ({ ...s, rec: all()[s.key] ?? null })),
    log: buildLog.slice(-12), tries: tries.slice(-30), stats, jobs: [...jobs.keys()], heard: heard.slice(-8), flying: flying.size,
    said: lastSaid.get(player.id) ?? null, title: lastTitle.get(player.id) ?? null, bar: lastBar.get(player.id) ?? null,
    told: saidLog.get(player.id) ?? [],
    site: near
      ? { key: near.key, ...near.site, state: near.rec[3], day: near.rec[4] ?? 0, filled: near.rec[5] ?? 0, far: round(near.far), middle: middleOf(near.site),
          indoors: indoors(near.site, player.location), people, mind, eyes }
      : null,
  };
});
