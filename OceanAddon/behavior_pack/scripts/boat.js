// The Old Boat Port and the boats (see OceanAddon/design/boat.md).
//
// Use an Old Boat Port at the water's edge, facing the sea: a small old wooden dock is built out over the
// water, with the Boat Port Post at the land end and the Old Boat (four seats, slow) moored at the far end.
// Tap the post: a menu with "Call the boat back" (brings it back to the dock, or a new one if it is lost), the
// Boat Shop (buy other boats with Sand Dollars: canoes, rafts, fishing boats - boats_table.js) and "Change boat"
// (pick which of your boats waits at this port). Ports and bought boats are remembered in world dynamic properties.
// Some boats have a perk: the motor raft putt-putts and smokes, the rescue raft pulls players out of the water,
// the fishing boats' nets catch net creatures while you sail at sea.
// Boat Upgrades (the post's menu, paid from the shack's money jar, for every boat and everyone): Fix Up the Old Boat
// (levels 2-6 for every Old Boat: a rusty motor, a lamp that lights up at night with a real light block, a clean
// propeller, a clean boat, two steel propellers and a net), Faster Engine (every boat faster on water), Fish Finder
// (luckier fishing from a boat, and a sonar ping over deep or warm water) and Bigger Nets (the nets catch more
// often). Speeds: entity events ocean:speed_<boat level>_<engine level>.
// The Boat Port grows with the Old Boat: every Old Boat level also builds something new at every port (PORT_STEPS:
// mended boards and a second lantern, a lamp post that lights itself at night, fresh boards and clean stilts, a
// gate, a steel walkway and a harbour bell). A port that is far away (not loaded) catches up when someone comes near.
// Every dock has ladders down into the water: they are checked (and hung again if missing) at every port level, and
// a dock from before there were ladders gets them the first time it is loaded (hangLadders).
//
// Other files use: boatOf(entity) -> any of our boats that entity is riding (or undefined); boatKind(boat) -> its
// row in boats_table.js (key, name, seats, perk...); oldBoatOf = boatOf (the old name).
//
// Cheats (for grown-ups and tests):
//   /scriptevent ocean:boat here         build a port in front of you (no item needed)
//   /scriptevent ocean:boat call         call the boat of the nearest port back
//   /scriptevent ocean:boat menu         open the nearest port's menu
//   /scriptevent ocean:boat buy <key>    buy a boat with the shack's Sand Dollars (keys: see boats_table.js)
//   /scriptevent ocean:boat use <key>    put one of your boats at the nearest port
//   /scriptevent ocean:boat own <key>    have a boat without paying;   own none: forget every bought boat
//   /scriptevent ocean:boat netevery <s> fishing boats' nets catch every <s> seconds of sailing (0 = as the table;
//                                        Bigger Nets still divide it)
//   /scriptevent ocean:boat buyup <up>   buy the next level of a Boat Upgrade (up: engine, finder, nets)
//   /scriptevent ocean:boat upgrade <up> [level]   set a Boat Upgrade's level for free (no level: one more)
//   /scriptevent ocean:boat forget       forget every port and take every port's boat away
import { world, system, BlockPermutation, GameMode } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { addCommand, addDebug, reply } from "./commands.js";
import { tell, tellAll, title, sound, ding, actionBar, particle, blockAt, isWater, isNight, load, save, flat2, floorV } from "./util.js";
import { BOATS, BOAT_BY_ID, BOAT_BY_KEY, BOAT_UPGRADES, BOAT_UPGRADE, PORT_LEVELS } from "./boats_table.js";
import { spend, money, upgradeLevel, setUpgrade, $ } from "./state.js";
import { showForm } from "./ui.js";
import { contextAt, rollCatch, landCatch } from "./catch.js";

const ITEM = "ocean:old_boat_port";
const POST = "ocean:boat_port";
const FIRST = "old_boat"; // the boat every port comes with (free)
const KEY = "ocean:boat_ports"; // world property: [{id, dim, x, y, z (post), f (facing), bx, by, bz (Old Boat spot), yaw, boat, type, lv (level built)}]
const OWNED = "ocean:boats_owned"; // world property: keys of the boats bought in the Boat Shop
const PORT_OF_BOAT = "ocean:port"; // dynamic property on each boat: its port's id
const FAMILY = { families: ["ocean_boat"] };
const DIMS = ["overworld", "nether", "the_end"];

// ---- numbers to tweak
const DOCK_LONG = 5; // planks out over the water (shorter if the water is small)
const DOCK_MIN = 2; // a shorter dock than this is not worth it: "this water is too small"
const REACH = 5; // the water may start this many blocks in front of you
const AT_DOCK = 2.5; // a boat this close to its spot counts as "at the dock"

const RESCUE_RANGE = 7; // the rescue raft reaches players splashing this close
const RESCUE_AFTER = 40; // ticks in the water before the ring comes
const RESCUE_PAUSE = 200; // ticks after getting out of a boat before you can be "rescued" again
const STEP_ASHORE = 6; // getting out of a boat this close to a dock's end puts you on the dock
const FINDER_PAUSE = 200; // ticks between two Fish Finder pings of one boat
const FINDER_MOVE = 8; // ... and it must have sailed this far (blocks) from where it last pinged

/** Any of our boats an entity (player or worker) is sitting in, or undefined. Its type: boatKind(boat). */
export function boatOf(entity) {
  try {
    const boat = entity.getComponent("minecraft:riding")?.entityRidingOn;
    return boat && BOAT_BY_ID[boat.typeId] ? boat : undefined;
  } catch {
    return undefined;
  }
}
/** The old name of boatOf (every boat counts now, not only the Old Boat). */
export const oldBoatOf = boatOf;
/** Which boat this is: its row in boats_table.js ({key, id, name, seats, perk, ...}), or undefined. */
export const boatKind = (boat) => BOAT_BY_ID[boat?.typeId];

// ---------------------------------------------------------------- directions
// facing: 0 = the dock points +z (south), 1 = -x (west), 2 = -z (north), 3 = +x (east)
const OUT = [
  [0, 1],
  [-1, 0],
  [0, -1],
  [1, 0],
];
const DIR_NAMES = ["south", "west", "north", "east"];
const YAWS = [0, 90, 180, 270]; // an entity facing that way

function facingOf(player) {
  const v = player.getViewDirection();
  if (Math.abs(v.x) > Math.abs(v.z)) return v.x > 0 ? 3 : 1;
  return v.z > 0 ? 0 : 2;
}

const center = (b) => ({ x: b.x + 0.5, y: b.y, z: b.z + 0.5 });

/** The block `along` squares out and `right` squares to the right of `base`, `up` higher. */
function at(base, f, along, right, up = 0) {
  const [ox, oz] = OUT[f];
  const [rx, rz] = [-oz, ox];
  return { x: base.x + ox * along + rx * right, y: base.y + up, z: base.z + oz * along + rz * right };
}

// ---------------------------------------------------------------- what is where
const SOFT = new Set([
  "minecraft:air",
  "minecraft:short_grass",
  "minecraft:tall_grass",
  "minecraft:fern",
  "minecraft:large_fern",
  "minecraft:deadbush",
  "minecraft:snow_layer",
  "minecraft:waterlily",
  "minecraft:seagrass",
  "minecraft:kelp",
]);
const WET_PLANTS = new Set(["minecraft:seagrass", "minecraft:kelp"]);

/** Air or a little plant: a dock plank may go there. */
const isSoft = (b) => !!b && (b.isAir || SOFT.has(b.typeId));
/** Water (or a plant growing in water). */
const isWet = (b) => {
  if (!b) return false;
  if (isWater(b) || WET_PLANTS.has(b.typeId)) return true;
  try {
    return b.isWaterlogged && !b.isAir;
  } catch {
    return false;
  }
};

/** The top of the water in one column, looking from `top` down to `bottom`; undefined if land comes first. */
function waterTop(dim, x, z, top, bottom) {
  for (let y = top; y >= bottom; y--) {
    const b = blockAt(dim, { x, y, z });
    if (!b) return undefined;
    if (isWet(b)) return y;
    if (!isSoft(b)) return undefined; // land
  }
  return undefined;
}

// ---------------------------------------------------------------- the ports (saved)
let portsCache; // loaded on first use (world properties cannot be read before the world has loaded)
const allPorts = () => (portsCache ??= load(KEY, []));
const savePorts = () => save(KEY, allPorts());
const state = { last: null, lastMenu: null, lastCall: null };

const portAt = (dimId, pos) => allPorts().find((p) => p.dim === dimId && p.x === pos.x && p.y === pos.y && p.z === pos.z);

function nearestPort(player) {
  let best, bestD = Infinity;
  for (const p of allPorts()) {
    if (p.dim !== player.dimension.id) continue;
    const d = flat2(p, player.location);
    if (d < bestD) [best, bestD] = [p, d];
  }
  return best;
}

/** The port's boat if it is loaded somewhere, else undefined. */
function portBoat(port) {
  try {
    const boat = port.boat ? world.getEntity(port.boat) : undefined;
    return boat?.isValid && BOAT_BY_ID[boat.typeId] ? boat : undefined;
  } catch {
    return undefined;
  }
}

function ridersOf(boat) {
  try {
    return boat.getComponent("minecraft:rideable")?.getRiders() ?? [];
  } catch {
    return [];
  }
}

/** Which boat waits at this port (its row in boats_table.js). */
const kindOf = (port) => BOAT_BY_KEY[port.type] ?? BOAT_BY_KEY[FIRST];

/** Where a boat waits at a port: `moor` blocks past the end of the dock (bx/bz is the Old Boat's spot). */
function spotOf(port, kind = kindOf(port)) {
  const [ox, oz] = OUT[port.f];
  const k = kind.moor - BOAT_BY_KEY[FIRST].moor;
  return { x: port.bx + ox * k, y: port.by, z: port.bz + oz * k };
}

/** Is there water all round where this kind of boat would wait? (big boats need more) */
function roomFor(port, kind) {
  const dim = world.getDimension(port.dim);
  const c = spotOf(port, kind);
  const [ox, oz] = OUT[port.f];
  const [rx, rz] = [-oz, ox];
  const surface = Math.round(port.by - 0.75);
  const side = Math.round(kind.half - 0.2);
  for (let a = -kind.back + 0.3; a <= kind.front - 0.3 + 1e-9; a += 0.5) {
    for (let r = -side; r <= side; r++) {
      const x = Math.floor(c.x + ox * a + rx * r);
      const z = Math.floor(c.z + oz * a + rz * r);
      if (!isWet(blockAt(dim, { x, y: surface, z })) || !isSoft(blockAt(dim, { x, y: surface + 1, z }))) return false;
    }
  }
  return true;
}

function newBoat(port) {
  const dim = world.getDimension(port.dim);
  const kind = kindOf(port);
  const boat = dim.spawnEntity(kind.id, spotOf(port));
  try {
    boat.setRotation({ x: 0, y: port.yaw });
  } catch {}
  boat.setDynamicProperty(PORT_OF_BOAT, port.id);
  tune(boat);
  port.boat = boat.id;
  savePorts();
  return boat;
}

// ---------------------------------------------------------------- Boat Upgrades (every boat, everyone)
const FIXUP = BOAT_UPGRADE.fixup;
const ENGINE = BOAT_UPGRADE.engine;
const FINDER = BOAT_UPGRADE.finder;
const NETS = BOAT_UPGRADE.nets;
const TUNED = "ocean:tuned"; // dynamic property on each boat: "<boat level>_<engine level>" it has been given
const OLD_NET_LEVEL = 6; // the Old Boat gets its net at this level
const LAMP_LEVEL = 3; // ... and its lamp

const engineLevel = () => upgradeLevel(ENGINE.key);
/** Every Old Boat's level (1 = as it comes, up to 6 with Fix Up the Old Boat). */
export const oldBoatLevel = () => FIXUP.base + upgradeLevel(FIXUP.key);
const levelOf = (kind) => (kind.levels.length > 1 ? Math.min(oldBoatLevel(), kind.levels.length) : 1);
/** A kind of boat's speed on water now (blocks/s, with its level and the Faster Engine). */
const speedNow = (kind) => Math.round(kind.levels[levelOf(kind) - 1] * (ENGINE.faster[engineLevel() - 1] ?? 1) * 10) / 10;
/** Does this kind of boat have a net now (the fishing boats; the Old Boat from level 6)? */
const hasNet = (kind) => kind.perk === "net" || (kind.level_net > 0 && levelOf(kind) >= OLD_NET_LEVEL);
/** Seconds of sailing between two catches of a boat's net (Bigger Nets make it shorter). */
const netSeconds = (kind) => (perks.netEvery || kind.net || kind.level_net) / (NETS.more[upgradeLevel(NETS.key) - 1] ?? 1);
/** The picture of a kind of boat as it is now (the Old Boat's changes with its level). */
const iconOf = (kind) => (levelOf(kind) > 1 ? `${kind.icon}_l${levelOf(kind)}` : kind.icon);
const upgradeOf = (name) => BOAT_UPGRADE[name] ?? BOAT_UPGRADES.find((u) => u.key === name);

/** Give a boat its speed (entity event ocean:speed_<level>_<engine>) and, for the Old Boat, its level (the entity
 * property ocean:level: which parts and skin show) unless it has them already. */
function tune(boat) {
  try {
    const kind = boatKind(boat);
    const level = levelOf(kind);
    const want = `${level}_${engineLevel()}`;
    const many = kind.levels.length > 1;
    if (boat.getDynamicProperty(TUNED) === want && (!many || boat.getProperty("ocean:level") === level)) return false;
    boat.triggerEvent(`ocean:speed_${want}`);
    if (many) boat.setProperty("ocean:level", level);
    boat.setDynamicProperty(TUNED, want);
    return true;
  } catch {
    return false;
  }
}
const tuneAll = () => DIMS.forEach((d) => boatsIn(d).forEach(tune));

function setBoatUpgrade(up, level) {
  setUpgrade(up.key, Math.max(0, Math.min(level, up.prices.length)));
  if (up === ENGINE || up === FIXUP) tuneAll();
  if (up === FIXUP) raisePorts();
  return upgradeLevel(up.key);
}

/** "Faster Engine 2", "Fish Finder", "Old Boat level 3" (level = the upgrade's level after buying). */
const upName = (up, level) =>
  up === FIXUP ? `Old Boat level ${level + FIXUP.base}` : up.prices.length > 1 ? `${up.name} ${level}` : up.name;

/** Buy the next level of a Boat Upgrade with the shack's Sand Dollars (the menu and the cheat use this).
 * -> {ok: true, key, level, price, money} or {ok: false, why: "unknown" | "max" | "money", ...} */
function buyBoatUpgrade(name, player) {
  const up = upgradeOf(name);
  if (!up) return { ok: false, why: "unknown", key: name };
  const level = upgradeLevel(up.key);
  if (level >= up.prices.length) {
    if (player) tell(player, `§7${up.name} is already as good as it gets!`);
    return { ok: false, why: "max", key: up.short, level };
  }
  const price = up.prices[level];
  if (!spend(price)) {
    if (player) tell(player, `§cNot enough Sand Dollars.§r ${upName(up, level + 1)} costs ${$(price)}; the shack has ${$(money())}.`);
    return { ok: false, why: "money", key: up.short, level, price, money: money() };
  }
  setBoatUpgrade(up, level + 1);
  if (player) {
    title(player, `§a${upName(up, level + 1)}!`, "§fBoat upgrade bought", 50);
    ding(player, "random.levelup", 1.1);
  }
  tellAll(`§a${player?.name ?? "Someone"} bought §l${upName(up, level + 1)}§r§a for the boats!§r ${up.says[level]}`);
  if (up === FIXUP && PORT_LEVELS[level]) tellAll(`§bEvery Boat Port got better too:§r ${PORT_LEVELS[level].says}`);
  return { ok: true, key: up.short, level: level + 1 + (up.base ?? 0), price, money: money() };
}

// ---------------------------------------------------------------- bought boats (shared by everyone in the world)
let ownedCache;
const owned = () => (ownedCache ??= load(OWNED, []));
const owns = (key) => key === FIRST || owned().includes(key);

/** Buy a boat with the shack's Sand Dollars. -> {ok, why?: "have" | "money" | "unknown", key} */
function buyBoat(key) {
  const kind = BOAT_BY_KEY[key];
  if (!kind) return { ok: false, why: "unknown", key };
  if (owns(key)) return { ok: false, why: "have", key };
  if (!spend(kind.price)) return { ok: false, why: "money", key, price: kind.price, money: money() };
  owned().push(key);
  save(OWNED, owned());
  return { ok: true, key, money: money() };
}

/** Put one of your boats at a port: the boat waiting there now is taken away (if empty).
 * -> "changed", "same", "busy" (someone is in the boat), "small" (not enough water), "notyours", "gone" */
function changeBoat(port, key, player) {
  const kind = BOAT_BY_KEY[key];
  if (!port) return "gone";
  if (!kind || !owns(key)) return "notyours";
  const old = portBoat(port);
  if (port.type === key || (!port.type && key === FIRST)) {
    if (old) return "same";
  }
  if (old && ridersOf(old).length) {
    if (player) tell(player, `§eSomeone is sitting in the ${kindOf(port).name}! It can only go when it is empty.`);
    return "busy";
  }
  if (!roomFor(port, kind)) {
    if (player) tell(player, `§eThe water at this dock is too small for the ${kind.name}. Build a port by bigger water!`);
    return "small";
  }
  if (old) {
    particle(old.dimension, "minecraft:water_splash_particle_manual", old.location);
    old.remove();
  }
  port.type = key;
  const boat = newBoat(port);
  sound(boat.dimension, "random.splash", boat.location);
  if (player) tell(player, `§aThe ${kind.name} is waiting at the dock!§r Tap it to get in.`);
  return "changed";
}

// ---------------------------------------------------------------- building a port
const lastUse = new Map(); // player id -> tick (one tap fires more than one event)

function once(player, what) {
  const key = player.id + what;
  const now = system.currentTick;
  if (now - (lastUse.get(key) ?? -99) < 10) return false;
  lastUse.set(key, now);
  return true;
}

const SAY = {
  nowater: "§eThe Old Boat Port goes at the edge of the water. Stand on the shore and face the sea!",
  small: "§eThis water is too small for the Old Boat. Find a bigger lake, or the sea!",
  room: "§eThere is no room for the dock here. Try a clear bit of shore!",
  taken: "§eAnother Old Boat is moored right here. Build your dock a bit further along the shore!",
};

/** Where a dock would go if this player built one now: {ok, why, ...plan}. Changes nothing. */
function planPort(player) {
  const dim = player.dimension;
  const f = facingOf(player);
  const foot = floorV(player.location);
  // 1. the first water in front of you
  let start, surface;
  for (let d = 1; d <= REACH && start === undefined; d++) {
    const c = at(foot, f, d, 0);
    const y = waterTop(dim, c.x, c.z, foot.y + 1, foot.y - 4);
    if (y !== undefined) [start, surface] = [d, y];
  }
  if (start === undefined) return { ok: false, why: "nowater" };
  const deck = surface + 1; // the dock's planks lie just above the water
  if (deck > foot.y + 1) return { ok: false, why: "nowater" };
  const base = at(foot, f, start, 0); // the dock's first square (middle)
  base.y = deck;
  // 2. how far out the water goes (the dock, then room for the boat)
  let run = 0;
  for (let a = 0; a < DOCK_LONG + 3; a++) {
    const w = at(base, f, a, 0, -1);
    if (!isWet(blockAt(dim, w)) || !isSoft(blockAt(dim, at(base, f, a, 0)))) break;
    run++;
  }
  const long = Math.min(DOCK_LONG, run - 3);
  if (long < DOCK_MIN) return { ok: false, why: "small" };
  // 3. room for the post at the land end (right side, else left)
  const side = [1, -1].find((r) => isSoft(blockAt(dim, at(base, f, 0, r, 1))));
  if (side === undefined) return { ok: false, why: "room" };
  // 4. not over another port's boat (its mooring spot), nor mooring right next to one
  const spot = at(base, f, long + 1, 0);
  const mine = [{ x: spot.x + 0.5, z: spot.z + 0.5, near: 2.5 }];
  for (let a = 0; a < long; a++) for (const r of [-1, 0, 1]) mine.push({ ...center(at(base, f, a, r)), near: 2 });
  for (const p of allPorts()) {
    if (p.dim !== dim.id) continue;
    const there = spotOf(p);
    const reach = Math.max(0, kindOf(p).front - 1.5);
    if (mine.some((m) => flat2(m, there) < (m.near + reach) ** 2)) return { ok: false, why: "taken" };
  }
  return { ok: true, dim, f, base, long, side, surface };
}

// the dock's planks: mostly spruce, some old dark boards, a few sun-bleached ones, a few sunken half boards
const PLANKS = [
  ["minecraft:spruce_planks", 60],
  ["minecraft:dark_oak_planks", 22],
  ["minecraft:pale_oak_planks", 9],
  ["slab", 9],
];

function perm(id, states) {
  try {
    return BlockPermutation.resolve(id, states);
  } catch {
    return BlockPermutation.resolve("minecraft:spruce_planks");
  }
}

function plankFor(n) {
  let x = ((n * 2654435761) >>> 0) % 100;
  for (const [id, w] of PLANKS) {
    if ((x -= w) < 0) {
      return id === "slab" ? perm("minecraft:spruce_slab", { "minecraft:vertical_half": "bottom" }) : perm(id);
    }
  }
  return perm("minecraft:spruce_planks");
}

function put(dim, pos, permutation, onlyIf = isSoft) {
  const b = blockAt(dim, pos);
  if (!b || !onlyIf(b)) return false;
  try {
    b.setPermutation(permutation);
    return true;
  } catch {
    return false;
  }
}

/** Which square of a dock (counted from the land end) has the ladders: one before the end (the end has fence
 * posts in the way). -1 = the dock is too short for ladders. */
const ladderSquare = (long) => (long >= 3 ? long - 2 : -1);

/** Hang the ladders down into the water on both sides of a dock, each on its own stilt - wherever one is missing
 * and there is room for it (air, water or a little plant: nothing a player built is touched). A dock built before
 * docks had ladders gets them this way, and so does one whose ladder was knocked off. A sunken half board where a
 * ladder hangs is made whole (a slab can't hold a ladder). clean: stripped stilts (port level 4 and up).
 * -> how many ladder blocks were hung */
function hangLadders(dim, base, f, long, clean = false) {
  const ladderAt = ladderSquare(long);
  if (ladderAt < 0) return 0;
  const log = perm(clean ? "minecraft:stripped_spruce_log" : "minecraft:spruce_log", { pillar_axis: "y" });
  const holds = (b) => !!b && !b.isAir && !b.isLiquid && !isSoft(b) && !isWet(b) && !b.typeId.endsWith("_slab");
  const [ox, oz] = OUT[f];
  let hung = 0;
  for (const r of [-1, 1]) {
    swap(dim, at(base, f, ladderAt, r), DECK_SLAB, perm("minecraft:spruce_planks"));
    for (let dy = -1; dy >= -12; dy--) {
      if (!put(dim, at(base, f, ladderAt, r, dy), log, (b) => isWet(b) || b.isAir)) break;
    }
    // the ladder faces away from the dock: to the right (r = 1) or the left (r = -1)
    const [vx, vz] = [-oz * r, ox * r];
    const facing = vz === -1 ? 2 : vz === 1 ? 3 : vx === -1 ? 4 : 5;
    const ladder = perm("minecraft:ladder", { facing_direction: facing });
    for (const dy of [0, -1]) {
      if (!holds(blockAt(dim, at(base, f, ladderAt, r, dy)))) continue; // nothing to hang on
      if (put(dim, at(base, f, ladderAt, 2 * r, dy), ladder, (b) => isSoft(b) || isWet(b))) hung++;
    }
  }
  return hung;
}

const raisedHooks = [];
/** onPortsChanged(() => ...) - after a Boat Port was raised a level or had its ladders seen to (shack.js looks
 * after the shack dock's own ladders then). */
export const onPortsChanged = (fn) => raisedHooks.push(fn);

/** Build the dock, the post and the boat. -> the new port */
function buildPort(plan) {
  const { dim, f, base, long, side } = plan;
  const seed = allPorts().length * 31 + base.x * 7 + base.z * 13;
  // the deck: 3 wide (the boards the ladders hang on are always whole planks: a slab can't hold a ladder)
  const ladderAt = ladderSquare(long);
  for (let a = 0; a < long; a++) {
    for (let r = -1; r <= 1; r++) {
      const board = a === ladderAt && r !== 0 ? perm("minecraft:spruce_planks") : plankFor(seed + a * 5 + r + 1);
      put(dim, at(base, f, a, r), board);
    }
  }
  // stilts down into the water at the corners, every other square from the far end
  const log = perm("minecraft:spruce_log", { pillar_axis: "y" });
  for (let a = long - 1; a >= 0; a -= 2) {
    for (const r of [-1, 1]) {
      for (let dy = -1; dy >= -12; dy--) {
        if (!put(dim, at(base, f, a, r, dy), log, (b) => isWet(b) || b.isAir)) break;
      }
    }
  }
  // ladders down into the water on both sides, so you can climb back up after a swim
  hangLadders(dim, base, f, long);
  // posts at the far end with a lantern, and a post opposite the Boat Port Post
  const fence = perm("minecraft:spruce_fence");
  put(dim, at(base, f, long - 1, 1, 1), fence);
  put(dim, at(base, f, long - 1, -1, 1), fence);
  put(dim, at(base, f, long - 1, -side, 2), perm("minecraft:lantern", { hanging: false }));
  put(dim, at(base, f, 0, -side, 1), fence);
  // the Boat Port Post, its sign facing the land
  const postAt = at(base, f, 0, side, 1);
  put(dim, postAt, perm(POST, { "minecraft:cardinal_direction": DIR_NAMES[(f + 2) % 4] }));
  // remember it, and moor a boat at the far end
  const spot = at(base, f, long + 1, 0);
  const port = {
    id: `p${system.currentTick}_${Math.floor(Math.random() * 1e6)}`,
    dim: dim.id,
    ...postAt,
    f,
    bx: spot.x + 0.5,
    by: plan.surface + 0.75,
    bz: spot.z + 0.5,
    yaw: YAWS[f],
    boat: null,
    lv: 1,
  };
  allPorts().push(port);
  raisePort(port, true); // a port built after the Old Boat was fixed up starts at that level
  const boat = newBoat(port);
  sound(dim, "random.splash", boat.location);
  sound(dim, "dig.wood", postAt);
  for (let a = 0; a < long; a += 2) particle(dim, "minecraft:crop_growth_emitter", at(base, f, a, 0, 1));
  return port;
}

/** Build a port at a given place (the Fishing Shack's own one, shack.js): `base` = the dock's first square at deck
 * height, `f` = the way it goes out (0 south, 1 west, 2 north, 3 east), `long` squares, `surface` = the water's top y.
 * A port whose post is already there is kept (its boat called back if it is missing). -> the port */
export function buildPortAt(dim, base, f, long, surface) {
  for (const r of [1, -1]) {
    const old = portAt(dim.id, at(base, f, 0, r, 1));
    if (old && blockAt(dim, old)?.typeId === POST) {
      if (!portBoat(old)) newBoat(old);
      return old;
    }
    if (old) removePort(old, "rebuilt");
  }
  const side = [1, -1].find((r) => isSoft(blockAt(dim, at(base, f, 0, r, 1)))) ?? 1;
  return buildPort({ dim, f, base, long, side, surface });
}

// ---------------------------------------------------------------- the port's own levels (it grows with the Old Boat)
// Every Old Boat level (Fix Up the Old Boat) makes every Boat Port better too: PORT_STEPS[level] builds what that
// level adds (boats_table.js PORT_LEVELS says it in words). A port remembers the level it is built to (lv, 1 if
// it has none). Only the dock's own blocks are changed, and new blocks only go where there is room, so anything a
// player has built on their dock stays.
const DECK_SLAB = new Set(["minecraft:spruce_slab"]);
const DECK_OLD = new Set(["minecraft:dark_oak_planks", "minecraft:pale_oak_planks"]);
const DECK_WOOD = new Set(["minecraft:spruce_planks", ...DECK_SLAB, ...DECK_OLD]);
const STILT = new Set(["minecraft:spruce_log"]);

/** The level every Boat Port should have now: the Old Boat's. */
const portLevel = () => Math.min(oldBoatLevel(), PORT_LEVELS.length + 1);

/** A port's dock, worked out from what is saved: its first square (deck height), its length, the post's side. */
function dockOf(port) {
  const [ox, oz] = OUT[port.f];
  const [rx, rz] = [-oz, ox];
  const [dx, dz] = [port.bx - 0.5 - port.x, port.bz - 0.5 - port.z]; // from the post to the Old Boat's spot
  const long = Math.round(dx * ox + dz * oz) - 1;
  const side = -Math.round(dx * rx + dz * rz) < 0 ? -1 : 1;
  return { base: { x: port.x - rx * side, y: port.y - 1, z: port.z - rz * side }, long, side };
}

function permOrNone(id, states) {
  try {
    return BlockPermutation.resolve(id, states);
  } catch {
    return undefined;
  }
}

/** Change the block at a place if it is one of `from` (one of the dock's own blocks). */
const swap = (dim, pos, from, permutation) => !!permutation && put(dim, pos, permutation, (b) => from.has(b.typeId));
/** Put a new block where there is room. */
const add = (dim, pos, permutation) => !!permutation && put(dim, pos, permutation);

const PORT_STEPS = {
  // 2: the sunken half boards are mended, and a second lantern on the other end post
  2: (dim, { base, long, side }, f) => {
    const planks = permOrNone("minecraft:spruce_planks");
    for (let a = 0; a < long; a++) for (let r = -1; r <= 1; r++) swap(dim, at(base, f, a, r), DECK_SLAB, planks);
    add(dim, at(base, f, long - 1, side, 2), permOrNone("minecraft:lantern", { hanging: false }));
  },
  // 3: a lamp post opposite the Boat Port Post: a redstone lamp with a night sensor on top turns itself on at night
  3: (dim, { base, side }, f) => {
    add(dim, at(base, f, 0, -side, 2), permOrNone("minecraft:spruce_fence"));
    add(dim, at(base, f, 0, -side, 3), permOrNone("minecraft:redstone_lamp"));
    add(dim, at(base, f, 0, -side, 4), permOrNone("minecraft:daylight_detector_inverted"));
  },
  // 4: the old dark and bleached boards become fresh spruce, the stilts clean stripped logs
  4: (dim, { base, long }, f) => {
    const planks = permOrNone("minecraft:spruce_planks");
    const clean = permOrNone("minecraft:stripped_spruce_log", { pillar_axis: "y" });
    for (let a = 0; a < long; a++) {
      for (let r = -1; r <= 1; r++) {
        swap(dim, at(base, f, a, r), DECK_OLD, planks);
        if (r === 0) continue;
        for (let dy = -1; dy >= -12; dy--) if (!swap(dim, at(base, f, a, r, dy), STILT, clean)) break;
      }
    }
  },
  // 5: a gate over the way onto the dock: a post on the Boat Port Post, and a beam across to the lamp
  5: (dim, { base, side }, f) => {
    const beam = permOrNone("minecraft:stripped_spruce_log", { pillar_axis: OUT[f][0] === 0 ? "x" : "z" });
    add(dim, at(base, f, 0, side, 2), permOrNone("minecraft:spruce_fence"));
    add(dim, at(base, f, 0, side, 3), beam);
    add(dim, at(base, f, 0, 0, 3), beam);
  },
  // 6: a steel walkway down the middle, and a harbour bell on top of the gate (tap it: ding!)
  6: (dim, { base, long }, f) => {
    const steel = permOrNone("minecraft:iron_block");
    for (let a = 0; a < long; a++) swap(dim, at(base, f, a, 0), DECK_WOOD, steel);
    const bell = permOrNone("minecraft:bell", { attachment: "standing", direction: f % 2 ? 0 : 1 }) ?? permOrNone("minecraft:bell");
    add(dim, at(base, f, 0, 0, 4), bell);
  },
};

/** Build what a port is still missing for the level every port should have now. A port that is not loaded is
 * left for later (the 5-second check tries again). quiet: no sound and sparkles. -> the levels built */
function raisePort(port, quiet = false) {
  const want = portLevel();
  const have = port.lv ?? 1;
  if (have >= want && port.lad) return [];
  const dim = world.getDimension(port.dim);
  const dock = dockOf(port);
  if (dock.long < 1 || !blockAt(dim, dock.base) || !blockAt(dim, at(dock.base, port.f, dock.long - 1, 0))) return [];
  const built = [];
  for (let lv = have + 1; lv <= want; lv++) {
    try {
      PORT_STEPS[lv]?.(dim, dock, port.f);
    } catch (e) {
      console.warn(`[ocean] boat port level ${lv}: ${e}`);
    }
    built.push(lv);
  }
  // the ladders: checked after every level, and once for a port from before docks had ladders (port.lad)
  let hung = 0;
  try {
    hung = hangLadders(dim, dock.base, port.f, dock.long, Math.max(have, want) >= 4);
  } catch (e) {
    console.warn(`[ocean] boat port ladders: ${e}`);
  }
  port.lad = 1;
  port.lv = Math.max(have, want);
  savePorts();
  state.lastLadders = { tick: system.currentTick, port: port.id, hung };
  for (const fn of raisedHooks) {
    try {
      fn();
    } catch (e) {
      console.warn(`[ocean] onPortsChanged: ${e}`);
    }
  }
  if (!built.length) return [];
  if (!quiet) {
    sound(dim, "dig.wood", center(at(dock.base, port.f, 0, 0, 1)));
    for (let a = 0; a < dock.long; a++) particle(dim, "minecraft:crop_growth_emitter", at(dock.base, port.f, a, 0, 1));
  }
  state.lastRaise = { tick: system.currentTick, port: port.id, built };
  return built;
}
const raisePorts = () => allPorts().forEach((p) => raisePort(p));

/** Try to build a port in front of the player. free: no item needed (cheat command). -> result for tests */
function placePort(player, free = false) {
  const plan = planPort(player);
  if (!plan.ok) {
    tell(player, SAY[plan.why]);
    state.last = { tick: system.currentTick, player: player.name, ok: false, why: plan.why };
    return state.last;
  }
  if (!free && !takeOne(player)) {
    state.last = { tick: system.currentTick, player: player.name, ok: false, why: "noitem" };
    return state.last;
  }
  const port = buildPort(plan);
  tell(player, "§aYour Old Boat Port is ready!§r The Old Boat is waiting at the end of the dock. Tap the post to call it back.");
  state.last = { tick: system.currentTick, player: player.name, ok: true, port: port.id, long: plan.long };
  return state.last;
}

/** Use up one Old Boat Port from the player's hand (not in Creative). */
function takeOne(player) {
  try {
    if (player.getGameMode() === GameMode.Creative) return true;
    const inv = player.getComponent("minecraft:inventory").container;
    const slot = player.selectedSlotIndex;
    const stack = inv.getItem(slot);
    if (stack?.typeId !== ITEM) return false;
    if (stack.amount > 1) {
      stack.amount -= 1;
      inv.setItem(slot, stack);
    } else inv.setItem(slot, undefined);
    return true;
  } catch {
    return false;
  }
}

// ---------------------------------------------------------------- calling the boat back
/** -> "busy" (someone is in it), "moved" (brought back), "new" (a new boat came) or "gone" (no port) */
function callBoat(port, player) {
  if (!port) return "gone";
  const name = kindOf(port).name;
  let boat = portBoat(port);
  let result;
  if (boat && ridersOf(boat).length) {
    if (player) tell(player, `§eSomeone is sitting in the ${name}! It can only come back when it is empty.`);
    result = "busy";
  } else if (boat) {
    try {
      boat.teleport(spotOf(port), { dimension: world.getDimension(port.dim), rotation: { x: 0, y: port.yaw } });
      boat.clearVelocity();
      result = "moved";
    } catch {
      boat = undefined;
    }
  }
  if (!result) {
    boat = newBoat(port);
    result = "new";
  }
  if (result !== "busy") {
    sound(world.getDimension(port.dim), "random.splash", spotOf(port));
    if (player) tell(player, result === "new" ? `§aA new ${name} has come to the dock!` : `§aThe ${name} is back at the dock!`);
  }
  state.lastCall = { tick: system.currentTick, port: port.id, result, boat: port.boat };
  return result;
}

// ---------------------------------------------------------------- the post's menus
async function openMenu(player, dimId, pos) {
  if (!once(player, "menu")) return;
  const port = portAt(dimId, floorV(pos));
  state.lastMenu = { tick: system.currentTick, player: player.name, port: port?.id ?? null, page: "port" };
  if (!port) {
    tell(player, "§eThis post has no boat. Use an Old Boat Port at the water's edge to build a dock with a boat.");
    return;
  }
  const kind = kindOf(port);
  const boat = portBoat(port);
  let body;
  if (!boat) body = `Your ${kind.name} is not at the dock. Maybe it drifted far away. Call it and it will come back!`;
  else if (ridersOf(boat).length) body = `Someone is sitting in the ${kind.name} right now.`;
  else {
    const d = Math.sqrt(flat2(boat.location, spotOf(port)));
    body = d < AT_DOCK ? `Your ${kind.name} is waiting at the end of the dock.` : `Your ${kind.name} is out on the water, ${Math.round(d)} blocks away.`;
  }
  const lv = port.lv ?? 1;
  body += `\n\nBoat Port level ${lv}.`;
  if (lv <= PORT_LEVELS.length) body += " Fix up the Old Boat (Boat Upgrades) and the port gets better too!";
  const form = new ActionFormData().title("Boat Port").body(body);
  const actions = [];
  form.button(`Call the ${kind.name} back`, iconOf(kind));
  actions.push(() => callBoat(port, player));
  form.button("Boat Shop", "textures/ocean/items/old_boat_port");
  actions.push(() => openShop(player, port));
  form.button("Boat Upgrades", ENGINE.icon);
  actions.push(() => openUpgrades(player, port));
  if (owned().length) {
    form.button("Change boat", "textures/ocean/items/boat_new_canoe");
    actions.push(() => openChange(player, port));
  }
  form.button("Close");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  await actions[r.selection]?.();
}

async function openShop(player, port) {
  state.lastMenu = { tick: system.currentTick, player: player.name, port: port.id, page: "shop" };
  const list = BOATS.filter((b) => b.price > 0);
  const form = new ActionFormData()
    .title("Boat Shop")
    .body(`The shack has ${$(money())}.\nA boat you buy is yours for ever, and can wait at any Boat Port.`);
  for (const b of list) {
    const line = owns(b.key) ? "§2Yours! Tap to use it here" : `§6${b.price} Sand Dollars`;
    form.button(`${b.name}\n${line}`, b.icon);
  }
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const b = list[r.selection];
  if (!b) return openMenu(player, port.dim, port);
  if (owns(b.key)) return changeBoat(port, b.key, player);
  const ask = new MessageFormData()
    .title(b.name)
    .body(`${b.blurb}\n\nSpeed: ${speedNow(b)} blocks a second\nSeats: ${b.seats}\nPrice: ${$(b.price)}\nThe shack has: ${$(money())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return openShop(player, port);
  const got = buyBoat(b.key);
  if (!got.ok) {
    tell(player, `§eThe shack needs ${$(b.price)} for the ${b.name}, but has ${$(money())}. Catch and sell more fish!`);
    return;
  }
  title(player, `§b${b.name}!`, "It's yours", 50);
  tell(player, `§aYou bought the ${b.name}!`);
  changeBoat(port, b.key, player);
}

async function openUpgrades(player, port) {
  state.lastMenu = { tick: system.currentTick, player: player.name, port: port.id, page: "upgrades" };
  const form = new ActionFormData()
    .title("Boat Upgrades")
    .body(`The shack has ${$(money())}.\nBoat Upgrades work on every boat, for everyone.`);
  for (const up of BOAT_UPGRADES) {
    const level = upgradeLevel(up.key);
    const base = up.base ?? 0;
    const levels = up.prices.length > 1 ? ` (${level + base}/${up.prices.length + base})` : level ? " (bought)" : "";
    const line = level >= up.prices.length ? "§2all done!" : `§8${up.prices[level]} Sand Dollars`;
    // Fix Up the Old Boat shows the Old Boat as the next level will make it
    const icon = up === FIXUP ? `${BOAT_BY_KEY[FIRST].icon}_l${Math.min(level + base + 1, up.prices.length + base)}` : up.icon;
    form.button(`${up.name}${levels}\n${line}`, icon);
  }
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const up = BOAT_UPGRADES[r.selection];
  if (!up) return openMenu(player, port.dim, port);
  const level = upgradeLevel(up.key);
  if (level >= up.prices.length) {
    tell(player, `§7${up.name} is already as good as it gets!§r ${up.says[level - 1]}`);
    return openUpgrades(player, port);
  }
  const now = level ? `Now: ${up.says[level - 1]}\n\nNext: ` : "";
  const forPort = up === FIXUP && PORT_LEVELS[level] ? `\n\nEvery Boat Port gets better too: ${PORT_LEVELS[level].says}` : "";
  const ask = new MessageFormData()
    .title(upName(up, level + 1))
    .body(`${now}${up.says[level]}${forPort}\n\nPrice: ${$(up.prices[level])}\nThe shack has: ${$(money())}`)
    .button1("Buy it!")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return openUpgrades(player, port);
  buyBoatUpgrade(up.short, player);
}

async function openChange(player, port) {
  state.lastMenu = { tick: system.currentTick, player: player.name, port: port.id, page: "change" };
  const list = BOATS.filter((b) => owns(b.key));
  const here = kindOf(port).key;
  const form = new ActionFormData().title("Change boat").body("Which of your boats should wait at this dock?");
  for (const b of list) {
    const line = b.key === here ? "§2(here now)" : `§7${b.seats} seats, ${speedNow(b)} blocks a second`;
    form.button(`${b.name}\n${line}`, b.icon);
  }
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined || !list[r.selection]) return;
  changeBoat(port, list[r.selection].key, player);
}

/** A port is gone: forget it, and take its boat away if nobody is in it. */
function removePort(port, why) {
  portsCache = allPorts().filter((p) => p !== port);
  savePorts();
  const boat = portBoat(port);
  if (boat && !ridersOf(boat).length) {
    particle(boat.dimension, "minecraft:water_splash_particle_manual", boat.location);
    boat.remove();
  }
  state.last = { tick: system.currentTick, removed: port.id, why };
}

// ---------------------------------------------------------------- events
// Tapping a block (or the water: the item is liquid_clipped) with the Old Boat Port, or tapping the post.
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (!ev.isFirstEvent) return;
  const { player, block } = ev;
  if (block.typeId === POST) {
    ev.cancel = true; // don't put a held block against the post
    const dimId = block.dimension.id;
    const pos = { ...block.location };
    system.run(() => openMenu(player, dimId, pos).catch((e) => console.warn(`[ocean] boat menu: ${e}`)));
    return;
  }
  if (ev.itemStack?.typeId === ITEM) {
    // only take the tap over when a dock can go here (so a door or chest still opens with the item in hand)
    try {
      if (planPort(player).ok) ev.cancel = true;
    } catch {}
    system.run(() => once(player, "place") && placePort(player));
  }
});

// Using the item in the air (looking out over the water).
world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== ITEM) return;
  if (once(ev.source, "place")) placePort(ev.source);
});

// The post's own "tap me" component (gives touch screens an interact button).
system.beforeEvents.startup.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent("ocean:boat_port_post", {
    onPlayerInteract: (e) => {
      if (e.player) openMenu(e.player, e.dimension.id, e.block.location).catch((err) => console.warn(`[ocean] boat menu: ${err}`));
    },
  });
});

world.afterEvents.playerBreakBlock.subscribe((ev) => {
  if (ev.brokenBlockPermutation.type.id !== POST) return;
  const port = portAt(ev.dimension.id, ev.block.location);
  if (port) removePort(port, "broken");
});

/** Every one of our boats in a dimension. */
function boatsIn(dimId) {
  try {
    return world.getDimension(dimId).getEntities(FAMILY).filter((b) => BOAT_BY_ID[b.typeId]);
  } catch {
    return [];
  }
}

// Every 5 seconds: boats whose port is gone, or whose port has a newer boat (made while this one was far away
// and not loaded, or after "Change boat"), are taken away if empty; with someone in them they become free boats.
// Ports whose post has disappeared (and is loaded) are forgotten.
system.runInterval(() => {
  for (const port of [...allPorts()]) {
    const b = blockAt(world.getDimension(port.dim), port);
    if (b && b.typeId !== POST) removePort(port, "post missing");
    else if (b) raisePort(port); // a port that was far away when the Old Boat was fixed up
  }
  for (const dimId of DIMS) {
    for (const boat of boatsIn(dimId)) {
      tune(boat); // a boat that was far away (not loaded) when the Faster Engine was bought
      const id = boat.getDynamicProperty(PORT_OF_BOAT);
      if (id === undefined) continue; // a free boat (summoned, or set free)
      const port = allPorts().find((p) => p.id === id);
      if (port && port.boat === boat.id) continue;
      if (ridersOf(boat).length) boat.setDynamicProperty(PORT_OF_BOAT, undefined);
      else boat.remove();
    }
  }
}, 100);

// A boat that comes into the world (summoned, or loaded again when someone comes near): the Faster Engine's speed.
for (const signal of [world.afterEvents.entitySpawn, world.afterEvents.entityLoad]) {
  signal.subscribe((ev) => {
    const boat = ev.entity;
    if (BOAT_BY_ID[boat?.typeId]) system.run(() => boat.isValid && tune(boat));
  });
}

// Every second: the front seat steers, so a player should sit there. If a worker got in first and a player
// sits behind it, the workers get out and straight back in (they take the seats after the players).
system.runInterval(() => {
  for (const boat of boatsIn("overworld")) {
    const riders = ridersOf(boat);
    if (riders.length < 2 || riders[0].typeId === "minecraft:player") continue;
    if (!riders.some((r) => r.typeId === "minecraft:player")) continue;
    const rideable = boat.getComponent("minecraft:rideable");
    const others = riders.filter((r) => r.typeId !== "minecraft:player");
    try {
      for (const r of others) rideable.ejectRider(r);
      for (const r of others) rideable.addRider(r);
    } catch {}
  }
}, 20);

// ---------------------------------------------------------------- perks (every half second)
const perks = { puffs: 0, rescues: [], nets: [], netEvery: 0, ashore: [], pings: [] };
const motion = new Map(); // boat id -> { x, z, sailed (seconds of sailing at sea, for the net), turn }
const wetSince = new Map(); // player id -> tick they were first seen splashing in the water
const noRescue = new Map(); // player id -> no rescue before this tick (they just got out of a boat)
let ridingBefore = new Set();

const inWater = (p) => {
  const l = p.location;
  return isWater(blockAt(p.dimension, floorV(l))) || isWater(blockAt(p.dimension, floorV({ x: l.x, y: l.y + 0.9, z: l.z })));
};

function behind(boat, kind, back, up) {
  const v = boat.getViewDirection();
  const l = boat.location;
  return { x: l.x - v.x * back, y: l.y + up, z: l.z - v.z * back };
}

/** The raft throws its ring: players splashing close by get pulled onto a free seat. */
function rescueNear(boat, kind, riders, now) {
  let free = kind.seats - riders.length;
  if (free <= 0) return;
  // (measured flat: someone sinking to the bottom right next to the raft still counts)
  for (const p of boat.dimension.getPlayers({ location: boat.location, maxDistance: RESCUE_RANGE + 16 })) {
    if (free <= 0) break;
    if (flat2(p.location, boat.location) > RESCUE_RANGE ** 2 || p.location.y > boat.location.y + 3) continue;
    if (boatOf(p) || (noRescue.get(p.id) ?? 0) > now) continue;
    const since = wetSince.get(p.id);
    if (since === undefined || now - since < RESCUE_AFTER) continue;
    try {
      if (!boat.getComponent("minecraft:rideable").addRider(p)) continue;
    } catch {
      continue;
    }
    free--;
    wetSince.delete(p.id);
    title(p, "§bRescued!", "§fThe raft threw you its life ring", 50);
    tell(p, `§bRescued!§r The ${kind.name} pulled you out of the water.`);
    sound(boat.dimension, "random.splash", boat.location);
    particle(boat.dimension, "minecraft:water_splash_particle_manual", p.location);
    perks.rescues.push({ tick: now, player: p.name, boat: boat.id });
  }
}

/** The fishing boat's net: every so many seconds of sailing at sea, a net creature for one of the players aboard. */
function netCatch(boat, kind, riders, m) {
  const players = riders.filter((r) => r.typeId === "minecraft:player");
  if (!players.length) return;
  const ctx = contextAt(boat.dimension, boat.location, players[0]);
  if (!ctx.sea) return;
  m.sailed += 0.5;
  if (m.sailed < netSeconds(kind) - 1e-6) return;
  m.sailed = 0;
  const row = rollCatch("net", ctx);
  if (!row) return;
  const p = players[m.turn++ % players.length];
  tell(p, `§bThe ${kind.name}'s net caught something!`);
  landCatch(p, row, "net");
  particle(boat.dimension, "minecraft:water_splash_particle_manual", behind(boat, kind, 0, 0.5));
  perks.nets.push({ tick: system.currentTick, key: row.key, player: p.name, boat: boat.id });
}

/** The Fish Finder: when the captain stops over deep or warm water, a sonar ping and a hint on the action bar.
 * Gentle: once per stop, at most every FINDER_PAUSE ticks, and only after sailing FINDER_MOVE blocks on. */
function fishFinder(boat, riders, m, now) {
  const l = boat.location;
  if (m.ping && (now - m.ping.tick < FINDER_PAUSE || flat2(l, m.ping) < FINDER_MOVE ** 2)) return;
  const ctx = contextAt(boat.dimension, l, riders[0]);
  const what = ctx.deep && ctx.warm ? "deep, warm water" : ctx.deep ? "deep water" : ctx.warm ? "warm water" : null;
  if (!what) return;
  m.ping = { tick: now, x: l.x, z: l.z };
  const hint = ctx.deep ? "Big fish swim down there." : "Colourful fish love it here.";
  for (const p of riders) {
    if (p.typeId !== "minecraft:player") continue;
    actionBar(p, `§bFish Finder:§r ${what} here! §7${hint}`);
    ding(p, "note.pling", 1.8, 0.6);
    system.runTimeout(() => p.isValid && ding(p, "note.pling", 1.5, 0.25), 6);
  }
  perks.pings.push({ tick: now, what, boat: boat.id, player: riders[0].name });
}

// ---- the Old Boat's lamp (Fix Up level 3+): lit at night, and it really lights up the water round the boat with an
// invisible light block in the air where the lamp is. Every light block put down is remembered (world property), and
// taken away when day comes, when the boat sails on (a new one goes where it is now), or when the boat is gone - also
// after the world was closed and opened again. Only air is ever replaced, and only light blocks are taken away.
const LIGHTS = "ocean:boat_lights"; // world property: [{dim, x, y, z, boat}]
let lightsCache;
const lights = () => (lightsCache ??= load(LIGHTS, []));
const isLightBlock = (b) => !!b && b.typeId.startsWith("minecraft:light_block");
let lightPerm; // the lamp's light block (resolved once: the name changed between game versions)
function lampLight() {
  if (lightPerm !== undefined) return lightPerm;
  lightPerm = null;
  for (const [id, states] of [["minecraft:light_block_15"], ["minecraft:light_block", { block_light_level: 15 }]]) {
    try {
      lightPerm = BlockPermutation.resolve(id, states);
      break;
    } catch {}
  }
  return lightPerm;
}

/** Take a lamp's light block away (if its place is loaded). -> true when it is gone (or was never there). */
function unlight(rec) {
  const b = blockAt(world.getDimension(rec.dim), rec);
  if (!b) return false;
  try {
    if (isLightBlock(b)) b.setPermutation(BlockPermutation.resolve("minecraft:air"));
  } catch {
    return false;
  }
  return true;
}

/** Where the lamp's light goes: the air just above the lamp's post, a block in front of the boat's middle. */
function lampSpot(boat) {
  const v = boat.getViewDirection();
  const l = boat.location;
  return floorV({ x: l.x + v.x, y: l.y + 1.5, z: l.z + v.z });
}

/** Switch an Old Boat's lamp on at night (off by day) and move its light block along with it. */
function lampOf(boat, lit) {
  const dark = isNight();
  if (boat.getProperty("ocean:lamp") !== dark) boat.setProperty("ocean:lamp", dark);
  lit.add(boat.id);
  const list = lights();
  const cur = list.find((r) => r.boat === boat.id);
  const want = dark ? lampSpot(boat) : null;
  if (!cur && !want) return;
  if (cur && want && cur.dim === boat.dimension.id && cur.x === want.x && cur.z === want.z && Math.abs(cur.y - want.y) <= 1) {
    const b = blockAt(boat.dimension, cur);
    if (!b || isLightBlock(b)) return; // still there (or not loaded: leave it)
    // somebody built over the light: forget it (and look for air again below)
  }
  if (cur && unlight(cur)) list.splice(list.indexOf(cur), 1);
  if (want && lampLight()) {
    for (const y of [want.y, want.y + 1]) {
      const b = blockAt(boat.dimension, { ...want, y });
      if (!b?.isAir) continue;
      try {
        b.setPermutation(lampLight());
        list.push({ dim: boat.dimension.id, x: want.x, y, z: want.z, boat: boat.id });
      } catch {}
      break;
    }
  }
  save(LIGHTS, list);
}

/** Light blocks whose boat wasn't seen with its lamp just now (gone, unloaded, fixed down): take them away. */
function sweepLights(lit) {
  const list = lights();
  const keep = list.filter((r) => lit.has(r.boat) || !unlight(r));
  if (keep.length !== list.length) {
    lightsCache = keep;
    save(LIGHTS, keep);
  }
}

/** Someone just got out of a boat next to a Boat Port: put them on the end of its dock, not in the water. */
function stepAshore(player) {
  if (!player.isValid || boatOf(player)) return;
  const l = player.location;
  for (const port of allPorts()) {
    if (port.dim !== player.dimension.id) continue;
    const [ox, oz] = OUT[port.f];
    // the dock's last square: two squares back from where the Old Boat waits (the post's height = standing height)
    const end = { x: port.bx - 2 * ox, y: port.y, z: port.bz - 2 * oz };
    if (flat2(l, end) > STEP_ASHORE ** 2 || Math.abs(l.y - end.y) > 4 || l.y >= end.y - 0.2) continue;
    const feet = blockAt(player.dimension, floorV(end));
    const head = blockAt(player.dimension, floorV({ x: end.x, y: end.y + 1, z: end.z }));
    if (!feet?.isAir || !head?.isAir) continue; // something is standing in the way
    try {
      player.teleport(end, { facingLocation: { x: end.x - ox * 5, y: end.y + 1.5, z: end.z - oz * 5 } });
    } catch {
      return;
    }
    sound(player.dimension, "random.splash", l, { volume: 0.4 });
    perks.ashore.push({ tick: system.currentTick, player: player.name, port: port.id });
    return;
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  const ridingNow = new Set();
  const lit = new Set(); // Old Boats whose lamp was looked after just now
  for (const p of world.getAllPlayers()) {
    if (!boatOf(p) && inWater(p)) {
      if (!wetSince.has(p.id)) wetSince.set(p.id, now);
    } else wetSince.delete(p.id);
  }
  for (const dimId of DIMS) {
    for (const boat of boatsIn(dimId)) {
      const kind = boatKind(boat);
      const riders = ridersOf(boat);
      for (const r of riders) ridingNow.add(r.id);
      const l = boat.location;
      const m = motion.get(boat.id) ?? { x: l.x, z: l.z, sailed: 0, turn: 0 };
      const moving = (l.x - m.x) ** 2 + (l.z - m.z) ** 2 > 0.25 * 0.25; // more than 0.5 blocks/s
      m.x = l.x;
      m.z = l.z;
      motion.set(boat.id, m);
      try {
        if (kind.perk === "rescue") rescueNear(boat, kind, riders, now);
        if (kind.levels.length > 1 && levelOf(kind) >= LAMP_LEVEL) lampOf(boat, lit);
        if (!moving && riders[0]?.typeId === "minecraft:player" && upgradeLevel(FINDER.key) > 0) fishFinder(boat, riders, m, now);
        if (!moving || !riders.length) continue;
        if (kind.perk === "motor") {
          particle(boat.dimension, "minecraft:basic_smoke_particle", behind(boat, kind, kind.back - 0.1, 1.0));
          sound(boat.dimension, "note.bd", l, { volume: 0.5, pitch: perks.puffs % 2 ? 0.7 : 0.9 });
          perks.puffs++;
        }
        if (hasNet(kind)) netCatch(boat, kind, riders, m);
      } catch (e) {
        console.warn(`[ocean] boat perk: ${e}`);
      }
    }
  }
  try {
    sweepLights(lit);
  } catch (e) {
    console.warn(`[ocean] boat lights: ${e}`);
  }
  // got out of a boat just now: not "rescued" straight back in, and if it's at a dock, step onto the dock
  for (const id of ridingBefore) {
    if (ridingNow.has(id)) continue;
    noRescue.set(id, now + RESCUE_PAUSE);
    try {
      const p = world.getEntity(id);
      if (p?.typeId === "minecraft:player") stepAshore(p);
    } catch {}
  }
  ridingBefore = ridingNow;
  if (motion.size > 200) motion.clear();
  for (const list of [perks.rescues, perks.nets, perks.ashore, perks.pings]) if (list.length > 50) list.splice(0, list.length - 20);
}, 10);

// ---------------------------------------------------------------- cheats and the test dump
addCommand("boat", (player, words) => {
  const what = words[0] ?? "here";
  if (what === "here") return reply(placePort(player, true));
  if (what === "call") return reply(callBoat(nearestPort(player), player));
  if (what === "menu") {
    const port = nearestPort(player);
    if (port) openMenu(player, port.dim, port).catch(() => {});
    return reply(state.lastMenu);
  }
  if (what === "buy") return reply(buyBoat(words[1]));
  if (what === "use") return reply(changeBoat(nearestPort(player), words[1], player));
  if (what === "own") {
    if (words[1] === "none") ownedCache = [];
    else if (BOAT_BY_KEY[words[1]] && !owns(words[1])) owned().push(words[1]);
    save(OWNED, owned());
    return reply(owned());
  }
  if (what === "netevery") {
    perks.netEvery = Number(words[1]) || 0;
    return reply(perks.netEvery);
  }
  if (what === "buyup") return reply(buyBoatUpgrade(words[1], player));
  if (what === "upgrade") {
    const up = upgradeOf(words[1]);
    if (!up) return reply({ ok: false, why: "unknown", key: words[1] ?? null });
    // (for Fix Up the Old Boat the number is the Old Boat's level, 1-6)
    const base = up.base ?? 0;
    const level = setBoatUpgrade(up, words[2] === undefined ? upgradeLevel(up.key) + 1 : (Number(words[2]) || 0) - base);
    return reply({ ok: true, key: up.short, level: level + base });
  }
  if (what === "forget") {
    for (const port of [...allPorts()]) removePort(port, "forget");
    return reply(allPorts().length);
  }
  tell(player, "§e/scriptevent ocean:boat here | call | menu | buy <boat> | use <boat> | own <boat> | buyup <upgrade> | upgrade <upgrade> [level] | forget");
});

/** A boat's minecraft:underwater_movement now (its speed on water), or null. */
function waterSpeedOf(boat) {
  try {
    const v = boat.getComponent("minecraft:underwater_movement")?.currentValue;
    return v === undefined ? null : Math.round(v * 10000) / 10000;
  } catch {
    return null;
  }
}

addDebug("boat", (player) => {
  const boats = [];
  for (const dimId of DIMS) {
    for (const b of boatsIn(dimId)) {
      const l = b.location;
      boats.push({
        id: b.id,
        type: boatKind(b).key,
        at: [l.x, l.y, l.z].map((n) => Math.round(n * 100) / 100),
        yaw: Math.round(b.getRotation().y),
        port: b.getDynamicProperty(PORT_OF_BOAT) ?? null,
        riders: ridersOf(b).map((r) => r.name || r.typeId),
        engine: Number(String(b.getDynamicProperty(TUNED) ?? "1_0").split("_")[1]),
        level: boatKind(b).levels.length > 1 ? b.getProperty("ocean:level") : null,
        lamp: boatKind(b).levels.length > 1 ? b.getProperty("ocean:lamp") : null,
        water: waterSpeedOf(b),
      });
    }
  }
  return {
    ports: allPorts(),
    boats,
    owned: owned(),
    last: state.last,
    lastMenu: state.lastMenu,
    lastCall: state.lastCall,
    perks: { puffs: perks.puffs, rescues: perks.rescues.slice(-10), nets: perks.nets.slice(-10), netEvery: perks.netEvery, ashore: perks.ashore.slice(-10), pings: perks.pings.slice(-10) },
    upgrades: Object.fromEntries(BOAT_UPGRADES.map((u) => [u.short, upgradeLevel(u.key)])),
    netSeconds: Object.fromEntries(BOATS.filter((b) => b.net || b.level_net).map((b) => [b.key, Math.round(netSeconds(b) * 100) / 100])),
    oldBoatLevel: oldBoatLevel(),
    portLevel: portLevel(),
    lastRaise: state.lastRaise ?? null,
    lastLadders: state.lastLadders ?? null,
    lights: lights(),
    riding: player ? boatOf(player)?.id ?? null : null,
    ridingType: player ? boatKind(boatOf(player))?.key ?? null : null,
  };
});
