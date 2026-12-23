// Hired workers (see OceanAddon/design/workers.md).
//
// Hire them at the Shack Desk ("Hire a worker"). A new worker needs a Fishing Kit (ocean:fishing_kit): you buy it
// at the desk for Sand Dollars, carry it, and hiring uses it up. Each worker gets a name and a look, walks out to
// their own fishing spot on the dock and fishes. About once a minute they catch something
// (the Better Rod upgrade makes it rarer, the Lighthouse makes them catch 50% more). The catch goes into the Crew
// Barrel in the cabin; if the barrel is full it is sold straight into the money jar. Tap a worker for a menu:
// "Come with me" (they follow you, and hop into your Old Boat with you: from the boat they can catch boat-only
// creatures), "Go back to fishing", "Let them go home".
// Tools: every worker fishes with a rod, a Harpoon or a Crab Trap ("Change tool" in their menu; the shack needs the
// Harpoon / Crab Traps upgrade). Each tool brings up its own creatures from the catch table (how: rod / harpoon /
// trap). A harpoon worker spears a sea creature swimming close by if there is one.
// The Crew Boat (a Shack Desk upgrade): a rowing boat only workers sit in, tied up by the dock's end. Workers told
// "Go out on the Crew Boat" walk to the dock's end and step in; the script rows it out to sea (crewBoatCheck /
// stepCrewBoat), they fish there with their tool - boat-only creatures bite out there - and it comes back to the
// dock to pick workers up or let them off.
// Workers can't be hurt. One that goes missing turns up at the shack again a little later.
// Everything about them is saved in a world dynamic property (JSON), so they keep working after a reload.
//
// The mob itself (model, skins, animations, behavior) is made by tools/ocean/workers_gen.py, which also writes
// workers_table.js (the names and looks).
import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { NAMES, LOOKS, SAYS, MODES, TOOLS, CREW_BOAT } from "./workers_table.js";
import { HIRE, UPGRADE } from "./upgrades_table.js";
import { BY_KEY } from "./catch_table.js";
import { HARPOON } from "./dive_table.js";
import { harpoonKey } from "./dive.js";
import { G as GEAR } from "./gear.js";
import { money, spend, addMoney, upgradeLevel, learnKinds, $ } from "./state.js";
import { rollCatch, contextAt, recordCrewCatch, rollSize, fmtSize, named, C as CATCH } from "./catch.js";
import { priceOf } from "./market.js";
import { shackSite, isShackBuilt, spot, fishingSpots, at, onShackBuilt, shackBounds } from "./shack.js";
import { addDeskButton, onUpgrade } from "./desk.js";
import { oldBoatOf } from "./boat.js";
import { OW, tell, tellAll, actionBar, ding, particle, sound, load, save, blockAt, isWater, flat2, pick, rand, giveItem, countItem, takeItem, turn } from "./util.js";
import { showForm } from "./ui.js";
import { addDebug, addDebugCommand, reply } from "./commands.js";
import { placeLuck } from "./luck.js";
import { trainingPace } from "./perks.js";
import { isChumVisitor } from "./chum.js";

const WORKER = "ocean:worker";
const KEY = "ocean:workers"; // world property: {list: [record], pending: [catch key], next, since}
const WID = "ocean:wid"; // dynamic property on each worker mob: its record's id
const KIT = "ocean:fishing_kit"; // a new worker needs one (bought at the desk, used up by hiring)

// ---- numbers to tweak (tests change some of them with /scriptevent ocean:debug workers set NAME value)
export const W = {
  CATCH_EVERY: 60, // seconds between two catches of one worker (give or take a quarter)
  LIGHTHOUSE: 1.5, // with the Lighthouse they catch this many times as much
  WALK: 2.5, // blocks a second when walking to their spot
  HOP: 8, // a worker following you hops into your Old Boat when this close to it
  FAR: 24, // a worker following you who is further away than this is brought to you
  SUMMARY_EVERY: 300, // seconds between two "your crew caught ..." messages in chat
  RARE_SHOUT: 4, // catches this rare (4 epic, 5 legendary) are told to everyone at once
  COMEBACK: 30, // seconds a missing worker stays missing before they turn up at the shack again
  CATCHUP: 5, // most catches made "while you were away" (nobody near the shack: the game stops it)
  PENDING: 64, // catches kept for the Crew Barrel while it is far away (more are sold)
  REEL: 30, // ticks the "got one!" animation lasts
  SPEAR: 9, // a harpoon worker spears a sea creature swimming this close (blocks) to where they aim
  BOLT: 1.6, // how fast a worker's harpoon flies (blocks a tick)
  BOAT_SPEED: CREW_BOAT.speed, // blocks a second the Crew Boat is rowed
  BOAT_OUT: CREW_BOAT.out, // how far out to sea it goes at most (blocks from its mooring)
  BOAT_DEEP: CATCH.DEEP, // ... it stops over water this deep if it can (deep-water creatures bite there)
  BOAT_NEAR: 6, // ... as near as this many blocks out, if the water is deep there
  BOAT_WAIT: 2, // seconds it waits at the dock after the last worker stepped in
  BOAT_GONE: 15, // seconds the boat can't be found before a new one is tied up at the dock
  STUCK: 90, // seconds a worker waits in the boat to be let off before they just hop ashore
};

// what a worker fishes with (rec.tool) and where (rec.place: "dock" or "boat")
const TOOL = Object.fromEntries(TOOLS.map((t) => [t.key, t]));
const toolOf = (rec) => TOOL[rec.tool] ?? TOOL.rod;
/** Does the shack have what this tool needs (its Shack Desk upgrade)? */
export const hasTool = (tool) => !tool.needs || upgradeLevel(tool.needs) > 0;
export const hasCrewBoat = () => upgradeLevel(CREW_BOAT.upgrade) > 0;
/** Should this worker be out in the Crew Boat? */
const onBoatJob = (rec) => rec.mode === "work" && rec.place === "boat" && hasCrewBoat();

// other places a worker can be sent to work instead of fishing (scripts/cafe.js: the Aquarium Café)
const PLACES = new Map(); // key -> {name, stand, status, button, can?, sent?}
/** addWorkerPlace(key, place) - a job away from the dock, saved as the worker's place (rec.place = key). place:
 *   name                   what it is called ("Aquarium Café")
 *   stand(rec)             -> {x, y, z, yaw, mode?} where they stand (mode: a MODES name, default "walk"), or
 *                          undefined (no such place now: they fish from their spot on the dock instead)
 *   status(rec, walking)   -> what their menu says they are doing
 *   button(rec)            -> {label, icon} on the worker's menu (pressed: sent there, or back to the dock if
 *                          they are there already), or null for no button
 *   can?(rec)              -> why they can't go there (or null)
 *   sent?(rec)             -> what to tell the player once sent (it may send others away) */
export const addWorkerPlace = (key, place) => PLACES.set(key, place);
/** The job place a worker is at (only while at work). */
const jobOf = (rec) => (rec.mode === "work" ? PLACES.get(rec.place) : undefined);

// ------------------------------------------------------------------------------- the saved list
let data; // loaded on first use (world properties can't be read before the world has loaded)
const D = () => (data ??= { list: [], pending: [], next: 1, since: newSince(), ...load(KEY, {}) });
const saveD = () => save(KEY, D());
function newSince() {
  return { n: 0, barrel: 0, sold: 0, cash: 0, best: null, noBarrel: false, tick: system.currentTick };
}
const workers = () => D().list;
/** The crew's records (for other scripts: read them, change them only through the functions here). */
export const crew = () => workers();

// things only remembered while the world runs: walking, the next catch, missing since...
const live = new Map(); // wid -> {next, walk, reelUntil, missingSince}
const liveOf = (rec) => {
  let lv = live.get(rec.wid);
  if (!lv) live.set(rec.wid, (lv = { next: 0, walk: null, reelUntil: 0, missingSince: 0 }));
  return lv;
};
/** Is this worker walking somewhere (to their spot, their job)? */
export const workerWalking = (rec) => !!live.get(rec.wid)?.walk;
const log = []; // the last catches, for tests: {wid, key, size, where, paid, boat, luck}
let lastMenu = null;
let lastSummary = null;

/** The biggest crew there can be, how many Fishing Kits a player carries, and what the next worker costs. */
export const most = () => HIRE.most;
export const kitsOf = (player) => (player ? countItem(player, KIT) : 0);
export const hirePrice = () => HIRE.price + HIRE.more_each * workers().length;

// ------------------------------------------------------------------------------- small helpers
const r2 = (v) => [v.x, v.y, v.z].map((n) => Math.round(n * 100) / 100);
const floorV = (v) => ({ x: Math.floor(v.x), y: Math.floor(v.y), z: Math.floor(v.z) });
const cellMid = (c) => ({ x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
/** yaw: 0 = +z (south), 90 = -x (west), 180 = -z, -90 = +x */
const dirOf = (yaw) => ({ x: Math.round(-Math.sin((yaw * Math.PI) / 180)), z: Math.round(Math.cos((yaw * Math.PI) / 180)) });
const yawTo = (dx, dz) => (Math.atan2(-dx, dz) * 180) / Math.PI;
const angleDiff = (a, b) => ((((a - b) % 360) + 540) % 360) - 180;
const players = () => world.getAllPlayers();
const playerById = (id) => (id ? players().find((p) => p.id === id) : undefined);

function entityOf(rec) {
  try {
    const e = rec.eid ? world.getEntity(rec.eid) : undefined;
    return e?.isValid && e.typeId === WORKER ? e : undefined;
  } catch {
    return undefined;
  }
}

/** A worker's mob (undefined: not loaded, or missing). */
export const workerMob = (rec) => entityOf(rec);

function setMode(e, name) {
  try {
    if (e.getProperty("ocean:mode") !== MODES[name]) e.setProperty("ocean:mode", MODES[name]);
  } catch {}
}

function setToolLook(e, rec) {
  try {
    const id = toolOf(rec).id;
    if (e.getProperty("ocean:tool") !== id) e.setProperty("ocean:tool", id);
  } catch {}
}

/** The Crew Boat a worker sits in, or undefined. */
function crewBoatOf(e) {
  try {
    const boat = e.getComponent("minecraft:riding")?.entityRidingOn;
    return boat?.typeId === CREW_BOAT.id ? boat : undefined;
  } catch {
    return undefined;
  }
}
/** Any boat a worker sits in: a player's, or the Crew Boat. */
const rideOf = (e) => oldBoatOf(e) ?? crewBoatOf(e);

function ridersOf(boat) {
  try {
    return boat.getComponent("minecraft:rideable")?.getRiders() ?? [];
  } catch {
    return [];
  }
}

function getOut(e) {
  const boat = rideOf(e);
  if (!boat) return;
  try {
    boat.getComponent("minecraft:rideable").ejectRider(e);
  } catch {}
}

// ------------------------------------------------------------------------------- where workers can stand
const PASS = /carpet|torch|short_grass|tall_grass|fern|snow_layer|pressure_plate|button|_sign|banner|ladder|vine|light_block|_door$/;
const passable = (b) => !!b && (b.isAir || PASS.test(b.typeId));
const floorOk = (b) => !!b && !b.isAir && !b.isLiquid && !PASS.test(b.typeId) && !/fence|wall|_gate|bed|lantern/.test(b.typeId);
const up = (c, n) => ({ x: c.x, y: c.y + n, z: c.z });

export function standable(dim, c) {
  return floorOk(blockAt(dim, up(c, -1))) && passable(blockAt(dim, c)) && passable(blockAt(dim, up(c, 1)));
}

/** Is there open water this way from a square (over the edge of the dock, nothing in the way)? */
function waterThisWay(dim, c, yaw) {
  const d = dirOf(yaw);
  for (let i = 1; i <= 3; i++) {
    const p = { x: c.x + d.x * i, y: c.y, z: c.z + d.z * i };
    if (!passable(blockAt(dim, p))) return false; // a fence or a wall in the way
    if (floorOk(blockAt(dim, up(p, -1)))) continue; // still dock
    for (let y = p.y - 1; y >= p.y - 3; y--) {
      const b = blockAt(dim, { x: p.x, y, z: p.z });
      if (isWater(b)) return true;
      if (b && !b.isAir) return false;
    }
    return false;
  }
  return false;
}

// squares to try round a spot that is blocked: itself, the four sides, the corners, then two away
const RING = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1], [2, 0], [-2, 0], [0, 2], [0, -2]];
let spotCache = null; // {tick, spots}

/** The fishing spots ({x, y, z, yaw}), each checked in the world: a spot where something stands (a fence post)
 * moves to the nearest free square with open water in front. */
export function workSpots() {
  const now = system.currentTick;
  if (spotCache && now - spotCache.tick < 1200) return spotCache.spots;
  const raw = fishingSpots();
  const dim = OW();
  const cells = raw.map((s) => ({ x: Math.floor(s.x), y: s.y, z: Math.floor(s.z) }));
  if (!cells.length || cells.some((c) => !blockAt(dim, c))) return raw; // not loaded: no checking now
  const taken = new Set(cells.filter((c) => standable(dim, c)).map((c) => `${c.x},${c.z}`));
  const out = raw.map((s, i) => {
    const c = cells[i];
    const yaws = [s.yaw, s.yaw + 90, s.yaw - 90, s.yaw + 180];
    for (const [dx, dz] of RING) {
      const n = { x: c.x + dx, y: c.y, z: c.z + dz };
      const k = `${n.x},${n.z}`;
      if ((dx || dz) && taken.has(k)) continue;
      if (!standable(dim, n)) continue;
      const yaw = yaws.find((y) => waterThisWay(dim, n, y));
      if (yaw === undefined) continue;
      taken.add(k);
      return { ...cellMid(n), yaw: ((yaw + 540) % 360) - 180, moved: !!(dx || dz) };
    }
    return s;
  });
  spotCache = { tick: now, spots: out };
  return out;
}
onShackBuilt(() => (spotCache = null));

// ---- walking round the shack: the shortest way over the deck, the dock and the bridge (squares at deck height)
function shackBox() {
  return shackBounds(); // the shack, its bridge and its yard
}

/** The shortest way from one square to another, all at one height: `level` = the world y you stand at (the deck's
 * standing height unless given: the Aquarium's other floors pass their own). -> [squares], or undefined */
export function findPath(dim, from, to, level) {
  const box = shackBox();
  const y = level ?? box.y;
  const inBox = (c) => c.x >= box.x0 && c.x <= box.x1 && c.z >= box.z0 && c.z <= box.z1;
  if (from.y !== y || !inBox(from) || !inBox(to)) return undefined;
  const ok = new Map();
  const free = (x, z) => {
    const k = `${x},${z}`;
    if (!ok.has(k)) ok.set(k, standable(dim, { x, y, z }));
    return ok.get(k);
  };
  const prev = new Map([[`${from.x},${from.z}`, null]]);
  const queue = [from];
  for (let qi = 0; qi < queue.length; qi++) {
    const c = queue[qi];
    if (c.x === to.x && c.z === to.z) {
      const path = [];
      for (let k = `${c.x},${c.z}`; k; k = prev.get(k)) {
        const [x, z] = k.split(",").map(Number);
        path.unshift({ x, y, z });
      }
      return path;
    }
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const n = { x: c.x + dx, y: c.y, z: c.z + dz };
      const k = `${n.x},${n.z}`;
      if (prev.has(k) || !inBox(n) || !free(n.x, n.z)) continue;
      prev.set(k, `${c.x},${c.z}`);
      queue.push(n);
    }
  }
  return undefined;
}

/** Where a worker should stand: their fishing spot, or (for the Crew Boat) the end of the dock, looking out to sea,
 * or their job's place (addWorkerPlace: job: true). */
function standOf(rec) {
  const job = jobOf(rec);
  if (job) {
    let s;
    try {
      s = job.stand(rec);
    } catch {}
    if (s) return { ...s, job: true }; // (no such place now: their own spot on the dock)
  }
  if (onBoatJob(rec)) {
    const p = spot("dock_end");
    const plan = boatPlan();
    if (p && plan) return { ...p, yaw: plan.yaw, boarding: true };
  }
  return workSpots()[rec.spot];
}

/** Send a worker walking to their fishing spot (if they can't get there on foot, they hurry back to the cabin first). */
function startWalk(rec, e) {
  const target = standOf(rec);
  if (!target) return;
  const dim = e.dimension;
  const goal = floorV(target);
  const p0 = e.location;
  const from = { x: Math.floor(p0.x), y: Math.floor(p0.y + 0.2), z: Math.floor(p0.z) };
  let path = dim.id === "minecraft:overworld" ? findPath(dim, from, goal) : undefined;
  if (!path) {
    const home = spot("arrive");
    try {
      getOut(e);
      e.teleport(home, { dimension: OW() });
    } catch {
      return;
    }
    particle(OW(), "minecraft:villager_happy", up(home, 1));
    path = findPath(OW(), floorV(home), goal);
    if (!path) {
      // no way on foot (the dock is broken?): straight there
      try {
        e.teleport(target, { dimension: OW(), rotation: { x: 0, y: target.yaw } });
      } catch {}
      return;
    }
    liveOf(rec).walk = { pts: path.slice(1).map(cellMid), i: 0, pos: { ...home }, y: home.y };
  } else {
    const p = e.location;
    liveOf(rec).walk = { pts: path.slice(1).map(cellMid), i: 0, pos: { x: p.x, y: path[0].y, z: p.z }, y: path[0].y };
  }
  const w = liveOf(rec).walk;
  w.pts.push({ x: target.x, y: target.y, z: target.z }); // the exact spot at the end
  setMode(e, "stroll");
}

/** A worker walking through a doorway opens the door, and shuts it again a moment later. */
const openedDoors = new Map(); // "x,y,z" of a door's bottom half -> tick to close it
export function openDoorFor(dim, pos) {
  const c = floorV(pos);
  let b = blockAt(dim, c);
  if (!b?.typeId.endsWith("_door")) return;
  try {
    if (b.permutation.getState("upper_block_bit")) b = blockAt(dim, up(c, -1));
    const key = `${b.x},${b.y},${b.z}`;
    if (!b.permutation.getState("open_bit")) {
      b.setPermutation(b.permutation.withState("open_bit", true));
      sound(dim, "open.wooden_door", b.location);
      openedDoors.set(key, system.currentTick + 25);
    } else if (openedDoors.has(key)) openedDoors.set(key, system.currentTick + 25);
  } catch {}
}
system.runInterval(() => {
  const now = system.currentTick;
  for (const [key, when] of openedDoors) {
    if (when > now) continue;
    openedDoors.delete(key);
    const [x, y, z] = key.split(",").map(Number);
    const dim = OW();
    const b = blockAt(dim, { x, y, z });
    try {
      if (b?.typeId.endsWith("_door") && b.permutation.getState("open_bit")) {
        b.setPermutation(b.permutation.withState("open_bit", false));
        sound(dim, "close.wooden_door", b.location);
      }
    } catch {}
  }
}, 5);

function stepWalk(rec, e, lv) {
  const w = lv.walk;
  let left = W.WALK / 20;
  let yaw;
  while (left > 0 && w.i < w.pts.length) {
    const t = w.pts[w.i];
    const dx = t.x - w.pos.x,
      dz = t.z - w.pos.z;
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
    if (w.i >= w.pts.length) {
      lv.walk = null;
      const target = standOf(rec);
      e.teleport(target, { rotation: { x: 0, y: target.yaw } });
      setMode(e, target.job ? (target.mode ?? "walk") : target.boarding ? "walk" : "fish"); // (at the dock's end they wait for the Crew Boat)
      return;
    }
    e.teleport(w.pos, yaw === undefined ? undefined : { rotation: { x: 0, y: yaw } });
    openDoorFor(e.dimension, w.pos);
  } catch {
    lv.walk = null; // (not loaded any more: they carry on when they are found again)
  }
}

// ------------------------------------------------------------------------------- hiring
const offers = new Map(); // player id -> the name they were offered
const inUse = (name) => workers().some((r) => r.name === name);

/** The next person you could hire: a name nobody has, in the look the crew has least of. */
function offerFor(player) {
  const last = offers.get(player?.id);
  if (last && !inUse(last.name)) return last;
  const free = NAMES.filter((n) => !inUse(n.name));
  if (!free.length) return NAMES[Math.floor(Math.random() * NAMES.length)];
  const count = (look) => workers().filter((r) => r.look === look).length;
  const fewest = Math.min(...free.map((n) => count(n.look)));
  const offer = pick(free.filter((n) => count(n.look) === fewest));
  if (player) offers.set(player.id, offer);
  return offer;
}

/** Buy a Fishing Kit with the shack's Sand Dollars. -> {ok, why?, cost, kits} */
export function buyKit(player) {
  if (!player) return { ok: false, why: "nobody to give it to" };
  if (!spend(HIRE.kit)) return { ok: false, why: `§cNot enough Sand Dollars.§r A Fishing Kit costs ${$(HIRE.kit)}; the shack has ${$(money())}.` };
  giveItem(player, new ItemStack(KIT, 1));
  ding(player, "random.pop", 0.9);
  tell(player, `§bYou bought a Fishing Kit.§r Now you can hire a worker: they will use it to fish.`);
  return { ok: true, cost: HIRE.kit, kits: kitsOf(player) };
}

/** Why this player can't hire anyone now (or null). */
function hireBlocked(player) {
  if (!isShackBuilt()) return "§cThe Fishing Shack isn't built yet.";
  if (workers().length >= most()) return `§eYou have ${most()} workers - that's a full crew!`;
  if (!kitsOf(player)) return `§eA new worker needs a Fishing Kit.§r Buy one at the §lShack Desk§r for ${$(HIRE.kit)} and keep it in your bag.`;
  if (money() < hirePrice()) return `§cNot enough Sand Dollars.§r A new worker costs ${$(hirePrice())}; the shack has ${$(money())}.`;
  return null;
}

function freeSpot() {
  const used = new Set(workers().map((r) => r.spot));
  const n = Math.max(1, fishingSpots().length);
  for (let i = 0; i < n; i++) if (!used.has(i)) return i;
  return workers().length % n;
}

function tameTo(e, player) {
  if (!player) return false;
  try {
    const tc = e.getComponent("minecraft:tameable");
    if (!tc) return false;
    if ((tc.tamedToPlayerId ?? tc.tamedToPlayer?.id) === player.id) return true;
    tc.tame(player);
    return (tc.tamedToPlayerId ?? tc.tamedToPlayer?.id) === player.id;
  } catch {
    return false;
  }
}

function spawnWorker(rec, where, dim = OW(), owner) {
  const e = dim.spawnEntity(WORKER, where);
  try {
    e.setProperty("ocean:look", rec.look);
  } catch {}
  setToolLook(e, rec);
  e.nameTag = rec.name;
  e.setDynamicProperty(WID, rec.wid);
  rec.eid = e.id;
  tameTo(e, owner);
  saveD();
  return e;
}

/** Hire the next worker for a player. -> {ok, why?, name, cost, wid} */
export function hire(player) {
  const why = hireBlocked(player);
  if (why) return { ok: false, why };
  const offer = offerFor(player);
  const cost = hirePrice();
  if (!takeItem(player, KIT, 1)) return { ok: false, why: hireBlocked(player) ?? "kit" };
  if (!spend(cost)) {
    giveItem(player, new ItemStack(KIT, 1)); // (the money went this very moment: kit back)
    return { ok: false, why: "money" };
  }
  const d = D();
  const rec = { wid: `w${d.next++}`, name: offer.name, look: offer.look, eid: null, spot: freeSpot(), mode: "work", tool: "rod", place: "dock", leader: null, owner: player?.id ?? null, caught: 0, best: null };
  d.list.push(rec);
  offers.delete(player?.id);
  saveD();
  try {
    const e = spawnWorker(rec, spot("arrive"), OW(), player);
    particle(OW(), "minecraft:villager_happy", up(e.location, 2));
    startWalk(rec, e);
  } catch (err) {
    console.warn(`[ocean] could not bring ${rec.name}: ${err}`); // (they turn up later, like a missing worker)
  }
  if (player) {
    ding(player, "random.levelup", 1.2);
    tell(player, `§a${rec.name} joined your crew!§r They will fish from the dock and put their catch in the §lCrew Barrel§r in the cabin. Tap them to talk.`);
  }
  for (const p of players()) if (p.id !== player?.id) tell(p, `§a${player?.name ?? "Someone"} hired ${rec.name} for the shack!`);
  return { ok: true, name: rec.name, cost, wid: rec.wid, look: rec.look, spot: rec.spot };
}

/** Let a worker go home. -> true */
export function fire(rec) {
  const e = entityOf(rec);
  if (e) {
    try {
      particle(e.dimension, "minecraft:villager_happy", up(e.location, 1));
      e.dimension.playSound("random.pop", e.location);
      e.remove();
    } catch {}
  }
  const d = D();
  d.list = d.list.filter((r) => r !== rec);
  live.delete(rec.wid);
  saveD();
  tellAll(`§e${rec.name} waves goodbye and heads home§r (with their Fishing Kit). There is room for someone new.`);
  return true;
}

/** "Come with me" -> what happened */
export function follow(rec, player) {
  let e = entityOf(rec);
  if (!e) return "missing";
  if (!tameTo(e, player)) {
    // already following someone else: a fresh copy that follows this player instead
    const where = e.location;
    const dim = e.dimension;
    getOut(e);
    try {
      e.remove();
    } catch {}
    e = spawnWorker(rec, where, dim, player);
  }
  if (crewBoatOf(e)) {
    // out in the Crew Boat: they hop ashore at the dock's end and come to you from there
    getOut(e);
    try {
      e.teleport(spot("dock_end") ?? player.location, { dimension: OW() });
    } catch {}
  }
  rec.mode = "follow";
  rec.leader = player.id;
  saveD();
  const lv = liveOf(rec);
  lv.walk = null;
  lv.next = 0;
  try {
    e.triggerEvent("ocean:follow");
  } catch {}
  setMode(e, "follow");
  tell(player, `§b${rec.name}:§r "Right behind you!"`);
  return "following";
}

/** "Go back to fishing" -> what happened */
export function backToWork(rec) {
  rec.mode = "work";
  rec.leader = null;
  saveD();
  const e = entityOf(rec);
  if (!e) return "missing";
  if (oldBoatOf(e)) getOut(e);
  try {
    e.triggerEvent("ocean:work");
  } catch {}
  liveOf(rec).next = 0;
  if (crewBoatOf(e)) return "in the boat"; // (the Crew Boat lets them off at the dock, or takes them out)
  startWalk(rec, e);
  return "walking";
}

/** Give a worker a tool ("rod", "harpoon", "trap"). -> {ok, why?} */
export function setTool(rec, key, player) {
  const tool = TOOL[key];
  if (!tool) return { ok: false, why: `no such tool: ${key}` };
  if (!hasTool(tool)) {
    return { ok: false, why: `§eThe shack has no ${tool.name} yet.§r Buy the §l${UPGRADE[tool.needs]?.name ?? tool.name}§r upgrade at the Shack Desk first.` };
  }
  rec.tool = key;
  saveD();
  liveOf(rec).next = 0;
  const e = entityOf(rec);
  if (e) {
    setToolLook(e, rec);
    particle(e.dimension, "minecraft:villager_happy", up(e.location, 2));
  }
  if (player) {
    ding(player, "random.pop", 1.1);
    tell(player, `§b${rec.name}§r picks up the §l${tool.name}§r: "${tool.key === "rod" ? "Back to the good old rod!" : tool.key === "harpoon" ? "Watch this - I never miss!" : "Crabs, here I come!"}"`);
  }
  return { ok: true, tool: key };
}

/** Send a worker out in the Crew Boat ("boat"), back to their spot on the dock ("dock"), or to a job place
 * (addWorkerPlace). -> {ok, why?} */
export function setPlace(rec, place, player) {
  const job = PLACES.get(place);
  if (place !== "boat" && place !== "dock" && !job) return { ok: false, why: `no such place: ${place}` };
  const not = job?.can?.(rec);
  if (not) return { ok: false, why: not };
  if (place === "boat" && !hasCrewBoat()) {
    return { ok: false, why: `§eThe shack has no Crew Boat yet.§r Buy the §lCrew Boat§r upgrade at the Shack Desk first (${$(UPGRADE[CREW_BOAT.upgrade]?.prices[0] ?? 0)}).` };
  }
  rec.place = place;
  saveD();
  const how = backToWork(rec);
  let said = null;
  try {
    said = job?.sent?.(rec) ?? null;
  } catch (e) {
    console.warn(`[ocean] worker place ${place}: ${e}`);
  }
  if (player) {
    ding(player, "random.pop", 1.1);
    if (job) tell(player, said ?? `§b${rec.name}§r goes to the ${job.name}.`);
    else if (place === "boat") tell(player, `§b${rec.name}§r heads for the §lCrew Boat§r: "Out to sea we go!" The boat rows out once everyone is aboard.`);
    else tell(player, `§b${rec.name}§r comes back to the dock${how === "in the boat" ? " - the Crew Boat is bringing them in" : ""}.`);
  }
  return { ok: true, place, how };
}

// ------------------------------------------------------------------------------- catching
// (the Lighthouse and Crew Training - perks.js - both make the workers faster)
const baseInterval = (rec) =>
  Math.max(1, Math.round((W.CATCH_EVERY * 20 * (rec ? toolOf(rec).pace : 1)) / (upgradeLevel("lighthouse") > 0 ? W.LIGHTHOUSE : 1) / trainingPace()));
const interval = (rec) => Math.max(1, Math.round(baseInterval(rec) * rand(0.75, 1.25)));

/** The Crew Barrel's inventory; undefined if the shack is not loaded, null if the barrel is gone. */
function barrel() {
  const p = spot("crew_barrel");
  if (!p) return null;
  const b = blockAt(OW(), floorV(p));
  if (!b) return undefined;
  if (b.typeId !== "minecraft:barrel") return null;
  try {
    return b.getComponent("minecraft:inventory")?.container ?? null;
  } catch {
    return null;
  }
}

function sell(row) {
  const cash = priceOf(row);
  addMoney(cash);
  learnKinds([row.key]); // sold: its price is on everyone's price list now
  const s = D().since;
  s.sold++;
  s.cash += cash;
  return cash;
}

/** Put a catch in the Crew Barrel (or keep it for later, or sell it). -> ["barrel" | "pending" | "sold", Sand Dollars] */
function deliver(row) {
  const c = barrel();
  if (c === undefined) {
    if (D().pending.length < W.PENDING) {
      D().pending.push(row.key);
      return ["pending", 0];
    }
    return ["sold", sell(row)];
  }
  if (c === null) {
    D().since.noBarrel = true;
    return ["sold", sell(row)];
  }
  try {
    if (!c.addItem(new ItemStack(row.item, 1))) {
      D().since.barrel++;
      return ["barrel", 0];
    }
  } catch {}
  return ["sold", sell(row)];
}

function deliverPending() {
  const d = D();
  if (!d.pending.length) return;
  const c = barrel();
  if (c === undefined) return;
  for (const key of d.pending.splice(0)) {
    const row = BY_KEY[key];
    if (!row) continue;
    let left = true;
    try {
      left = c ? !!c.addItem(new ItemStack(row.item, 1)) : true;
    } catch {}
    if (left) sell(row);
    else d.since.barrel++;
  }
  saveD();
}

/** Where the line goes into the water: `reach` blocks in front of a place (the water's top block). */
function waterAhead(dim, from, yaw, reach) {
  const d = { x: -Math.sin((yaw * Math.PI) / 180), z: Math.cos((yaw * Math.PI) / 180) };
  const x = Math.floor(from.x + d.x * reach),
    z = Math.floor(from.z + d.z * reach);
  for (let y = Math.floor(from.y); y >= Math.floor(from.y) - 4; y--) {
    const b = blockAt(dim, { x, y, z });
    if (isWater(b)) return { x: x + 0.5, y: y + 0.9, z: z + 0.5 };
  }
  return { x: x + 0.5, y: from.y - 1, z: z + 0.5 };
}

/** A worker's harpoon flies off to where they aimed (only for show: landCatch has already worked out the catch). */
function throwBolt(e, to) {
  try {
    const dim = e.dimension;
    const head = e.getHeadLocation();
    const d = { x: to.x - head.x, y: to.y - head.y, z: to.z - head.z };
    const len = Math.hypot(d.x, d.y, d.z) || 1;
    const start = { x: head.x + (d.x / len) * 0.9, y: head.y + (d.y / len) * 0.9, z: head.z + (d.z / len) * 0.9 };
    const bolt = dim.spawnEntity(HARPOON.bolt, start);
    const proj = bolt.getComponent("minecraft:projectile");
    proj.owner = e;
    proj.shoot({ x: (d.x / len) * W.BOLT, y: (d.y / len) * W.BOLT, z: (d.z / len) * W.BOLT }, { uncertainty: 0 });
    dim.playSound("item.trident.throw", start, { volume: 0.6, pitch: 1.2 });
    system.runTimeout(() => {
      try {
        if (bolt.isValid) bolt.remove();
      } catch {}
    }, 25);
    return true;
  } catch {
    return false;
  }
}

const spearedNow = new Set(); // sea creatures a worker's harpoon is on its way to
/** The nearest sea creature a harpoon catches (not somebody's named pet) swimming near a place, or undefined. */
function swimmerNear(dim, where) {
  let best;
  let bestD = W.SPEAR * W.SPEAR;
  try {
    for (const m of dim.getEntities({ location: where, maxDistance: W.SPEAR })) {
      const key = harpoonKey(m);
      if (!key || !BY_KEY[key] || m.nameTag || spearedNow.has(m.id) || isChumVisitor(m)) continue; // (a Chum Bucket visitor is the players')
      const l = m.location;
      const d = (l.x - where.x) ** 2 + (l.y - where.y) ** 2 + (l.z - where.z) ** 2;
      if (d < bestD) [best, bestD] = [m, d];
    }
  } catch {}
  return best;
}

/** One catch for a worker, right now, with their tool. -> what happened (for tests) */
function landCatch(rec, e, boat) {
  const dim = e.dimension;
  const tool = toolOf(rec);
  const crew = boat?.typeId === CREW_BOAT.id;
  const yaw = e.getRotation().y;
  // (in the Crew Boat they sit facing the water on their own side; in your boat the line goes over the bow)
  const wp = crew ? waterAhead(dim, e.location, yaw, 1.7) : waterAhead(dim, boat ? boat.location : e.location, yaw, boat ? 1.2 : 2);
  const ctx = contextAt(dim, wp, e);
  ctx.boat = !!boat;
  ctx.luck = upgradeLevel("rod") + placeLuck(ctx);
  let row;
  let target;
  let bolt = false;
  if (tool.key === "harpoon") {
    // a sea creature swimming close by is speared; with none in sight, one from the table that lives here
    target = swimmerNear(dim, wp);
    row = target ? BY_KEY[harpoonKey(target)] : rollCatch("harpoon", ctx);
    bolt = throwBolt(e, target ? target.location : { x: wp.x, y: wp.y - 1.6, z: wp.z });
    if (target) {
      const prey = target;
      spearedNow.add(prey.id);
      system.runTimeout(() => {
        spearedNow.delete(prey.id);
        try {
          if (!prey.isValid) return;
          particle(prey.dimension, "minecraft:water_splash_particle_manual", prey.location);
          prey.remove();
        } catch {}
      }, 5);
    }
  } else if (tool.key === "trap") {
    ctx.deep = ctx.deep || ctx.depth >= GEAR.TRAP_DEEP; // (crab traps count the water as deep sooner: gear.js)
    row = rollCatch("trap", ctx);
  }
  row ??= rollCatch("rod", ctx) ?? BY_KEY.cod; // (nothing for this tool lives here: a plain fish)
  const size = rollSize(row);
  recordCrewCatch(row);
  rec.caught = (rec.caught ?? 0) + 1;
  if (!rec.best || row.rarity > rec.best.rarity || (row.rarity === rec.best.rarity && size > rec.best.size)) {
    rec.best = { key: row.key, size, rarity: row.rarity };
  }
  const [where, paid] = deliver(row);
  const s = D().since;
  s.n++;
  if (!s.best || row.rarity > s.best.rarity || (row.rarity === s.best.rarity && size > s.best.size)) {
    s.best = { key: row.key, size, rarity: row.rarity, who: rec.name };
  }
  saveD();
  // a splash, a happy sound, and the "got one!" pose for a moment
  particle(dim, "minecraft:water_splash_particle_manual", wp);
  particle(dim, "minecraft:villager_happy", up(e.location, 2.2));
  try {
    dim.playSound("random.splash", wp, { volume: 0.6, pitch: 1.2 });
  } catch {}
  liveOf(rec).reelUntil = system.currentTick + W.REEL;
  setMode(e, "reel");
  const line = `${named(row)} §7(${fmtSize(size)})§r`;
  if (row.rarity >= W.RARE_SHOUT && row.rarity < 6) // (6+: catch.js tells everyone itself)
    tellAll(`§b${rec.name}§r caught a ${line}! It's in the Crew Barrel.`);
  if (boat) {
    for (const r of ridersOf(boat)) if (r.typeId === "minecraft:player") actionBar(r, `§b${rec.name}§r caught a ${line}`);
  }
  const out = { wid: rec.wid, key: row.key, size, where, paid, boat: ctx.boat, luck: ctx.luck, sea: ctx.sea, tick: system.currentTick };
  Object.assign(out, { tool: tool.key, crew: !!crew, deep: !!ctx.deep, speared: target?.typeId ?? null, bolt });
  log.push(out);
  if (log.length > 40) log.shift();
  return out;
}

/** Is a boat floating on water? */
function onWater(boat) {
  const p = floorV(boat.location);
  for (let y = p.y; y >= p.y - 1; y--) if (isWater(blockAt(boat.dimension, { x: p.x, y, z: p.z }))) return true;
  return false;
}

// ------------------------------------------------------------------------------- every second
/** A worker in the Crew Boat looks out over the water on their own side of it. */
function faceOverboard(e, boat) {
  try {
    const b = boat.location;
    const p = e.location;
    const yaw = boat.getRotation().y;
    const right = { x: -Math.cos((yaw * Math.PI) / 180), z: -Math.sin((yaw * Math.PI) / 180) };
    const side = (p.x - b.x) * right.x + (p.z - b.z) * right.z >= 0 ? 1 : -1;
    const want = yawTo(right.x * side, right.z * side);
    if (Math.abs(angleDiff(e.getRotation().y, want)) > 4) e.setRotation({ x: 0, y: want });
  } catch {}
}

function workCheck(rec, e, lv) {
  if (lv.walk) return false;
  const ride = crewBoatOf(e);
  if (ride) {
    if (onBoatJob(rec)) {
      lv.stuckSince = 0;
      if (cb.fishing) faceOverboard(e, ride);
      return cb.fishing; // out at sea: fishing; on the way: just sitting
    }
    // told to come back to the dock: the boat lets them off there (crewBoatCheck). If it never does, they hop ashore.
    lv.stuckSince ||= system.currentTick;
    if (system.currentTick - lv.stuckSince < W.STUCK * 20) return false;
    getOut(e);
  }
  lv.stuckSince = 0;
  const target = standOf(rec);
  if (!target) return false;
  if (oldBoatOf(e)) {
    getOut(e);
    startWalk(rec, e);
    return false;
  }
  const p = e.location;
  if (e.dimension.id !== "minecraft:overworld" || flat2(p, target) > 0.36 || Math.abs(p.y - target.y) > 0.9) {
    startWalk(rec, e);
    return false;
  }
  try {
    if (Math.abs(angleDiff(e.getRotation().y, target.yaw)) > 4) e.setRotation({ x: 0, y: target.yaw });
  } catch {}
  if (target.job) {
    setMode(e, target.mode ?? "walk"); // at work somewhere else (the Aquarium Café): not fishing
    return false;
  }
  if (target.boarding) {
    setMode(e, "walk"); // at the dock's end, waiting for the Crew Boat
    return false;
  }
  return true; // at the spot: fishing
}

function followCheck(rec, e, lv) {
  const leader = playerById(rec.leader);
  if (!leader || leader.dimension.id !== e.dimension.id) {
    backToWork(rec); // you left (or went through a portal): they go back to fishing
    return undefined;
  }
  const lb = oldBoatOf(leader);
  let wb = oldBoatOf(e);
  if (wb && wb.id !== lb?.id) {
    // you got out of the boat: they get out too, next to you
    getOut(e);
    try {
      e.teleport(leader.location);
    } catch {}
    wb = undefined;
  }
  if (lb && !wb) {
    const riders = ridersOf(lb);
    const seats = lb.getComponent("minecraft:rideable")?.seatCount ?? 4;
    if (riders.length < seats && flat2(e.location, lb.location) < W.HOP * W.HOP) {
      try {
        if (lb.getComponent("minecraft:rideable").addRider(e)) {
          wb = lb;
          e.dimension.playSound("random.splash", lb.location, { volume: 0.4, pitch: 1.4 });
        }
      } catch {}
    }
  }
  if (!wb && flat2(e.location, leader.location) > W.FAR * W.FAR) {
    try {
      e.teleport(leader.location); // too far behind: caught up with you
    } catch {}
  }
  if (!wb) setMode(e, "follow");
  return wb;
}

function fishCheck(rec, e, lv, fishing) {
  const now = system.currentTick;
  if (!fishing) {
    lv.next = 0;
    if (rec.mode === "follow") setMode(e, "follow");
    else if (!lv.walk && crewBoatOf(e)) setMode(e, "walk"); // sitting in the Crew Boat while it is rowed
    return;
  }
  setMode(e, lv.reelUntil > now ? "reel" : "fish");
  // (a wait longer than the time between catches allows now - the Lighthouse was just built - starts again)
  if (!lv.next || lv.next - now > baseInterval(rec) * 1.25 + 1) {
    lv.next = now + interval(rec);
    return;
  }
  if (now < lv.next) return;
  // more than one if the shack was not loaded for a while ("while you were away")
  const n = Math.min(W.CATCHUP, 1 + Math.floor((now - lv.next) / baseInterval(rec)));
  const boat = rideOf(e);
  for (let i = 0; i < n; i++) landCatch(rec, e, boat);
  lv.next = now + interval(rec);
}

// ------------------------------------------------------------------------------- the Crew Boat
// D().boat = the boat's entity id. Everything else is worked out again each second from where things are.
const cb = { target: null, plan: null, planTick: -1e9, fishing: false, leaveAt: 0, goneSince: 0, restY: null, lastMove: 0, moving: false, state: "none" };

function crewBoat() {
  try {
    const id = D().boat;
    const b = id ? world.getEntity(id) : undefined;
    return b?.isValid && b.typeId === CREW_BOAT.id ? b : undefined;
  } catch {
    return undefined;
  }
}

/** Where the Crew Boat waits and where it rows to: {moor, ground, out, yaw, top, deep}; undefined = no shack, or the
 * place can't be seen now (nobody near). The way out is looked at again every half minute, and before each trip. */
function boatPlan(fresh = false) {
  const now = system.currentTick;
  if (!fresh && cb.plan && now - cb.planTick < 600) return cb.plan;
  const site = shackSite();
  if (!site?.built) return undefined;
  const dim = OW();
  const [ox, oz] = turn(0, 1, site.facing); // out to sea
  const [sx, sz] = [-oz, ox]; // across
  // The mooring: CREW_BOAT.moor, or - if something is in the way there (an island, something you built) - the same
  // place on the other side of the dock, or straight off its end. It needs water with a clear square all round.
  const [m0, m1] = CREW_BOAT.moor;
  let c, top;
  for (const [mx, mz] of [[m0, m1], [-m0, m1], [0, m1 + 1], [m0, m1 + 3], [-m0, m1 + 3]]) {
    const q = at(site, mx, 0, mz);
    let t;
    for (let y = site.y + 1; y >= site.y - 4 && t === undefined; y--) {
      const b = blockAt(dim, { x: q.x, y, z: q.z });
      if (!b) return cb.plan ?? undefined; // (can't be seen now)
      if (isWater(b)) t = y;
    }
    if (t === undefined) continue;
    const open = [-1, 0, 1].every((i) => [-1, 0, 1].every((j) => {
      const b = blockAt(dim, { x: q.x + i, y: t, z: q.z + j });
      return !!b && isWater(b) && passable(blockAt(dim, { x: q.x + i, y: t + 1, z: q.z + j }));
    }));
    if (!open) continue;
    [c, top] = [q, t];
    break;
  }
  if (!c) return cb.plan ?? undefined; // (no open water by the dock's end at all)
  const wet = (x, z) => {
    const b = blockAt(dim, { x, y: top, z });
    return !!b && isWater(b) && passable(blockAt(dim, { x, y: top + 1, z }));
  };
  const depthAt = (x, z) => {
    let n = 0;
    for (let y = top; n < 16; y--, n++) {
      const b = blockAt(dim, { x, y, z });
      if (!b || !(isWater(b) || b.isWaterlogged || /seagrass|kelp/.test(b.typeId))) break;
    }
    return n;
  };
  // open water straight out from the mooring, three squares wide (and room left for the bow)
  let far = 0;
  while (far < W.BOAT_OUT + 3 && [-1, 0, 1].every((k) => wet(c.x + ox * (far + 1) + sx * k, c.z + oz * (far + 1) + sz * k))) far++;
  far = Math.max(0, far - 3);
  // Where to stop: over deep water if there is any on the way (deep-water creatures bite there). "Deep" = deep
  // where all six lines go in: two squares either side of the boat, at each of its three benches.
  const deepAt = (k) => [-1, 0, 1].every((i) => [-2, 2].every((j) => depthAt(c.x + ox * (k + i) + sx * j, c.z + oz * (k + i) + sz * j) >= W.BOAT_DEEP));
  let out;
  // ... the first deep place at least BOAT_NEAR out; or, if the sea gets shallow further out, the last deep place
  // before that; or, in a shallow sea, as far out as it can go
  for (let k = W.BOAT_NEAR; k <= far && out === undefined; k++) if (deepAt(k)) out = k;
  for (let k = Math.min(W.BOAT_NEAR - 1, far); k >= 2 && out === undefined; k--) if (deepAt(k)) out = k;
  const deep = out !== undefined;
  out ??= far;
  const mid = (k) => ({ x: c.x + 0.5 + ox * k, z: c.z + 0.5 + oz * k });
  cb.plan = { moor: mid(0), ground: mid(out), out, far, yaw: Math.round(yawTo(ox, oz)), top, deep };
  cb.planTick = now;
  return cb.plan;
}

function setRowing(boat, on) {
  try {
    if (boat.getProperty("ocean:rowing") !== on) boat.setProperty("ocean:rowing", on);
  } catch {}
}

/** Every second: who steps in, who is let off, and where the boat should be. */
function crewBoatCheck() {
  cb.fishing = false;
  cb.target = null;
  cb.state = "none";
  if (!hasCrewBoat() || !isShackBuilt()) return;
  let plan = boatPlan();
  if (!plan) return;
  const now = system.currentTick;
  let boat = crewBoat();
  if (!boat) {
    // lost (or just bought): a new one is tied up at the dock - only while the dock can be seen
    cb.state = "missing";
    cb.goneSince ||= now;
    if (now - cb.goneSince < W.BOAT_GONE * 20) return;
    // (and its fishing ground: a boat out there may just not have come into view yet)
    if ([plan.moor, plan.ground].some((q) => !blockAt(OW(), { x: Math.floor(q.x), y: plan.top, z: Math.floor(q.z) }))) return;
    try {
      boat = OW().spawnEntity(CREW_BOAT.id, { x: plan.moor.x, y: plan.top + 0.9, z: plan.moor.z });
      boat.setRotation({ x: 0, y: plan.yaw });
    } catch {
      return;
    }
    D().boat = boat.id;
    saveD();
    cb.restY = null;
    cb.lastMove = now;
  }
  cb.goneSince = 0;
  const rideable = boat.getComponent("minecraft:rideable");
  const aboard = new Map(); // record -> the worker sitting in the boat
  for (const r of ridersOf(boat)) {
    const rec = workers().find((w) => w.wid === r.getDynamicProperty(WID));
    if (rec && rec.eid === r.id) aboard.set(rec, r);
  }
  const pos = boat.location;
  const atMoor = flat2(pos, plan.moor) < 0.09;
  if (atMoor) {
    // let off the ones who should not be out here (told to come back, to follow someone...)
    const ashore = spot("dock_end");
    for (const [rec, e] of [...aboard]) {
      if (onBoatJob(rec)) continue;
      try {
        rideable.ejectRider(e);
        if (ashore) e.teleport(ashore, { rotation: { x: 0, y: plan.yaw + 180 } });
      } catch {}
      aboard.delete(rec);
      liveOf(rec).stuckSince = 0;
    }
    // ... and the ones waiting at the dock's end step in
    for (const rec of workers()) {
      if (!onBoatJob(rec) || aboard.has(rec)) continue;
      const e = entityOf(rec);
      if (!e || liveOf(rec).walk || flat2(e.location, pos) > CREW_BOAT.board ** 2) continue;
      try {
        if (!rideable.addRider(e)) continue;
        aboard.set(rec, e);
        setMode(e, "walk");
        e.dimension.playSound("random.splash", pos, { volume: 0.4, pitch: 1.4 });
        cb.leaveAt = now + W.BOAT_WAIT * 20;
      } catch {}
    }
    // (the height it floats at by itself: kept while it is rowed)
    if (now - cb.lastMove > 60) cb.restY = pos.y;
  }
  const letOff = [...aboard.keys()].some((rec) => !onBoatJob(rec));
  const pickUp = workers().some((rec) => onBoatJob(rec) && !aboard.has(rec) && entityOf(rec));
  const atDock = letOff || pickUp || !aboard.size || (atMoor && now < cb.leaveAt);
  if (!atDock && atMoor) plan = boatPlan(true) ?? plan; // setting off: look at the way out again
  cb.target = atDock ? plan.moor : plan.ground;
  const there = flat2(pos, cb.target) < 0.09;
  cb.fishing = !atDock && there;
  cb.state = atDock ? (there ? "moored" : "coming in") : there ? "fishing" : "rowing out";
  cb.aboard = aboard.size;
}

// (just bought: the boat is tied up at the dock at once)
onUpgrade((key) => {
  if (key === CREW_BOAT.upgrade) cb.goneSince = 1;
});

/** Every tick: row the boat a little closer to where it should be. */
function stepCrewBoat() {
  const t = cb.target;
  if (!t) return;
  const boat = crewBoat();
  if (!boat) return;
  try {
    const pos = boat.location;
    const dx = t.x - pos.x,
      dz = t.z - pos.z;
    const d = Math.hypot(dx, dz);
    if (d < 0.02) {
      if (!cb.moving) return;
      cb.moving = false;
      setRowing(boat, false);
      boat.teleport({ x: t.x, y: cb.restY ?? pos.y, z: t.z }, { rotation: { x: 0, y: cb.plan?.yaw ?? 0 } }); // bow out to sea again
      return;
    }
    const step = Math.min(d, W.BOAT_SPEED / 20);
    const yaw = d > 0.3 ? yawTo(dx, dz) : boat.getRotation().y;
    boat.teleport({ x: pos.x + (dx / d) * step, y: cb.restY ?? pos.y, z: pos.z + (dz / d) * step }, { rotation: { x: 0, y: yaw } });
    cb.lastMove = system.currentTick;
    if (!cb.moving) {
      cb.moving = true;
      setRowing(boat, true);
    }
  } catch {}
}

/** A worker who can't be found: after a while they turn up at the shack again (or next to you, if following). */
function noteMissing(rec, lv) {
  const now = system.currentTick;
  const leader = rec.mode === "follow" ? playerById(rec.leader) : undefined;
  if (rec.mode === "follow" && !leader) {
    rec.mode = "work";
    rec.leader = null;
    saveD();
  }
  const home = spot("arrive");
  const where = leader ? leader.location : home;
  const dim = leader ? leader.dimension : OW();
  const probe = leader ? leader.location : workSpots()[rec.spot];
  // nobody near the place they should be: nothing can be seen there, so nothing to do now
  if (!where || !probe || !blockAt(dim, floorV(where)) || !blockAt(dim, floorV(probe))) return;
  // (out on the Crew Boat: its fishing ground must be in view too, or they may just be out of sight)
  const plan = !leader && onBoatJob(rec) ? boatPlan() : undefined;
  if (plan && !blockAt(dim, { x: Math.floor(plan.ground.x), y: plan.top, z: Math.floor(plan.ground.z) })) return;
  if (!lv.missingSince) lv.missingSince = now;
  if (now - lv.missingSince < W.COMEBACK * 20) return;
  lv.missingSince = 0;
  lv.walk = null;
  try {
    const e = spawnWorker(rec, where, dim, leader ?? playerById(rec.owner));
    particle(dim, "minecraft:villager_happy", up(e.location, 2));
    if (leader) {
      e.triggerEvent("ocean:follow");
      setMode(e, "follow");
      tell(leader, `§b${rec.name}§r caught up with you!`);
    } else {
      tellAll(`§b${rec.name}§r is back at the shack!`);
      startWalk(rec, e);
    }
  } catch {}
}

function checkAll() {
  try {
    crewBoatCheck();
  } catch (err) {
    console.warn(`[ocean] crew boat: ${err}`);
  }
  if (!workers().length) return;
  for (const rec of workers()) {
    const lv = liveOf(rec);
    try {
      const e = entityOf(rec);
      if (!e) {
        noteMissing(rec, lv);
        continue;
      }
      lv.missingSince = 0;
      setToolLook(e, rec);
      let fishing = false;
      if (rec.mode === "follow") {
        const boat = followCheck(rec, e, lv);
        fishing = !!boat && onWater(boat);
      } else fishing = workCheck(rec, e, lv);
      fishCheck(rec, e, lv, fishing);
    } catch (err) {
      console.warn(`[ocean] worker ${rec.name}: ${err}`);
    }
  }
  deliverPending();
  summary();
}

/** Now and then: what the crew caught since last time (only if they caught something). */
function summary() {
  const s = D().since;
  if (system.currentTick - (s.tick ?? 0) < W.SUMMARY_EVERY * 20) return;
  if (s.n > 0 && players().length) {
    let text = `§b~ Crew report ~§r Your workers caught §l${s.n}§r fish and sea creature${s.n > 1 ? "s" : ""}`;
    const parts = [];
    if (s.barrel) parts.push(`${s.barrel} in the Crew Barrel`);
    if (s.sold) parts.push(`${s.sold} sold for ${$(s.cash)}${s.noBarrel ? " (there's no Crew Barrel!)" : " (the barrel was full)"}`);
    if (parts.length) text += `: ${parts.join(", ")}`;
    const best = s.best && BY_KEY[s.best.key];
    if (best && s.best.rarity >= 2) text += `. Best: ${s.best.who}'s ${named(best)} §7(${fmtSize(s.best.size)})§r`;
    tellAll(text + ".");
    lastSummary = text;
  }
  D().since = newSince();
  saveD();
}

/** Workers whose record is gone (let go) or who were replaced by a newer copy are taken away; a worker summoned by
 * hand (no record id) is left alone. */
function cleanup() {
  const d = D();
  for (const dimId of ["overworld", "nether", "the_end"]) {
    let mobs = [];
    try {
      mobs = world.getDimension(dimId).getEntities({ type: WORKER });
    } catch {}
    for (const e of mobs) {
      const wid = e.getDynamicProperty(WID);
      if (wid === undefined) continue;
      const rec = d.list.find((r) => r.wid === wid);
      try {
        if (!rec || (rec.eid && rec.eid !== e.id)) e.remove();
        else if (!rec.eid) {
          rec.eid = e.id;
          saveD();
        }
      } catch {}
    }
    // a Crew Boat that is not THE Crew Boat (an old copy that was far away when a new one was tied up)
    let boats = [];
    try {
      boats = world.getDimension(dimId).getEntities({ type: CREW_BOAT.id });
    } catch {}
    for (const b of boats) {
      try {
        if (b.id !== d.boat) b.remove();
      } catch {}
    }
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const rec of workers()) {
    const lv = live.get(rec.wid);
    if (!lv?.walk) continue;
    const e = entityOf(rec);
    if (e) stepWalk(rec, e, lv);
  }
  stepCrewBoat();
  if (now % 20 === 0) checkAll();
  if (now % 100 === 50) cleanup();
}, 1);

// ------------------------------------------------------------------------------- tapping a worker
// The game tells script WHO tapped in one event and THAT the tap worked in another, so the two are joined here.
// (Test players only send the second one; then it is the nearest player.)
const tapSeen = new Map(); // mob id -> {player, tick}
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target?.typeId === WORKER) tapSeen.set(ev.target.id, { player: ev.player, tick: system.currentTick });
});
world.afterEvents.dataDrivenEntityTrigger.subscribe(
  (ev) => {
    const mob = ev.entity;
    if (mob?.typeId !== WORKER) return;
    const seen = tapSeen.get(mob.id);
    tapSeen.delete(mob.id);
    let player = seen && system.currentTick - seen.tick <= 2 ? seen.player : undefined;
    player ??= mob.dimension.getPlayers({ location: mob.location, maxDistance: 8, closest: 1 })[0];
    const wid = mob.getDynamicProperty(WID);
    const rec = workers().find((r) => r.wid === wid);
    if (!player || !rec) return;
    system.run(() => workerMenu(player, rec));
  },
  { eventTypes: ["ocean:worker_tapped"] }
);

function statusOf(rec, player) {
  const e = entityOf(rec);
  if (!e) return "on the way back to the shack";
  const does = toolOf(rec).does;
  if (rec.mode === "follow") {
    if (oldBoatOf(e)) return `${does} from the boat`;
    return rec.leader === player?.id ? "following you" : `following ${playerById(rec.leader)?.name ?? "someone"}`;
  }
  if (crewBoatOf(e)) {
    if (!onBoatJob(rec)) return "coming back in the Crew Boat";
    return cb.fishing ? `${does} from the Crew Boat` : "rowing the Crew Boat";
  }
  const job = jobOf(rec);
  if (job) {
    try {
      const s = job.status?.(rec, !!liveOf(rec).walk);
      if (s) return s;
    } catch {}
  }
  if (liveOf(rec).walk) return onBoatJob(rec) ? "walking to the Crew Boat" : "walking to the dock";
  return onBoatJob(rec) ? "waiting for the Crew Boat" : `${does} at the dock`;
}

/** What a worker is doing now, in words ("fishing at the dock", "serving treats at the Aquarium Café"...). */
export const workerStatus = (rec, player) => statusOf(rec, player);

const bestText = (rec) => {
  const row = rec.best && BY_KEY[rec.best.key];
  return row ? `Best catch: ${named(row)} §7(${fmtSize(rec.best.size)})§r` : "No catch yet - give them a minute!";
};

async function workerMenu(player, rec) {
  lastMenu = { tick: system.currentTick, player: player.name, wid: rec.wid, name: rec.name };
  const acts = [];
  const form = new ActionFormData()
    .title(rec.name)
    .body(`§o"${pick(SAYS)}"§r\n\nCaught for the shack: §l${rec.caught ?? 0}§r\n${bestText(rec)}\nTool: ${toolOf(rec).name}\nNow: ${statusOf(rec, player)}`);
  if (!(rec.mode === "follow" && rec.leader === player.id)) {
    form.button("Come with me", "textures/items/lead");
    acts.push(() => follow(rec, player));
  }
  if (rec.mode !== "work") {
    form.button(PLACES.has(rec.place) ? `Go back to the ${PLACES.get(rec.place).name}` : "Go back to fishing", "textures/items/fishing_rod_uncast");
    acts.push(() => backToWork(rec));
  }
  form.button(`Change tool\n§8now: ${toolOf(rec).name}`, toolOf(rec).icon);
  acts.push(() => toolPage(player, rec));
  if (rec.place === "boat" && hasCrewBoat()) {
    form.button("Come back to the dock", "textures/blocks/planks_spruce");
    acts.push(() => setPlace(rec, "dock", player));
  } else {
    form.button(hasCrewBoat() ? "Go out on the Crew Boat" : "Go out on the Crew Boat\n§8needs the Crew Boat upgrade", "textures/ocean/items/crew_boat");
    acts.push(() => {
      const r = setPlace(rec, "boat", player);
      if (!r.ok) tell(player, r.why);
    });
  }
  for (const [key, job] of PLACES) {
    let b = null;
    try {
      b = job.button?.(rec) ?? null;
    } catch {}
    if (!b) continue;
    form.button(b.label, b.icon);
    acts.push(() => {
      const r = setPlace(rec, rec.place === key ? "dock" : key, player);
      if (!r.ok) tell(player, r.why);
    });
  }
  form.button("Let them go home", "textures/items/door_wood");
  acts.push(() => askFire(player, rec));
  form.button("Close");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  await acts[r.selection]?.();
}

/** "Change tool": the fishing rod, the Harpoon or the Crab Trap (the last two need their Shack Desk upgrade). */
async function toolPage(player, rec) {
  const form = new ActionFormData()
    .title(`${rec.name}'s tool`)
    .body(`What should ${rec.name} fish with? Each tool catches different creatures.\n\nNow: §l${toolOf(rec).name}§r`);
  for (const tool of TOOLS) {
    const lock = hasTool(tool) ? "" : `\n§8needs the ${UPGRADE[tool.needs]?.name ?? tool.name} upgrade`;
    form.button(`${tool.name}${rec.tool === tool.key || (!rec.tool && tool.key === "rod") ? " §2(now)§r" : ""}${lock || `\n§8${tool.says}`}`, tool.icon);
  }
  form.button("Back");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const tool = TOOLS[r.selection];
  if (!tool) return workerMenu(player, rec);
  if (!workers().includes(rec)) return;
  const out = setTool(rec, tool.key, player);
  if (!out.ok) tell(player, out.why);
}

async function askFire(player, rec) {
  const ask = new MessageFormData()
    .title(`Let ${rec.name} go home?`)
    .body(`${rec.name} will pack up their rod and go home. They have caught §l${rec.caught ?? 0}§r for the shack.\n\nThey take their Fishing Kit with them: a new worker needs a new one.`)
    .button1("Yes, goodbye!")
    .button2(`No, stay!`);
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return;
  if (workers().includes(rec)) fire(rec);
}

// ------------------------------------------------------------------------------- at the Shack Desk
async function kitAsk(player) {
  const ask = new MessageFormData()
    .title("Fishing Kit")
    .body(
      `A new worker needs a §lFishing Kit§r: a rod, a float and a box of hooks.\n\n` +
        `You get the kit in your bag. Hiring a worker uses it up.\n\n` +
        `Price: ${$(HIRE.kit)}\nThe shack has: ${$(money())}\nKits in your bag: §l${kitsOf(player)}§r`
    )
    .button1("Buy a Fishing Kit")
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return false;
  const r = buyKit(player);
  if (!r.ok) tell(player, r.why);
  return r.ok;
}

/** Ask a player to hire the next worker (a Fishing Kit first, if they have none). -> hire()'s answer, or undefined */
export async function hireAsk(player) {
  if (isShackBuilt() && workers().length < most() && !kitsOf(player)) {
    if (!(await kitAsk(player))) return; // no kit yet: offer one first
  }
  const why = hireBlocked(player);
  if (why) {
    tell(player, why);
    return crewPage(player);
  }
  const offer = offerFor(player);
  const price = hirePrice();
  const ask = new MessageFormData()
    .title("Hire a worker")
    .body(
      `Meet §l${offer.name}§r! They wear ${LOOKS[offer.look]?.label ?? "their fishing clothes"}.\n\n` +
        `${offer.name} will fish from the dock all day and put what they catch in the Crew Barrel.\n\n` +
        `Price: ${$(price)} and 1 Fishing Kit (you have ${kitsOf(player)})\nThe shack has: ${$(money())}`
    )
    .button1(`Hire ${offer.name}!`)
    .button2("Not now");
  const a = await showForm(player, ask);
  if (!a || a.canceled || a.selection !== 0) return;
  const r = hire(player);
  if (!r.ok) tell(player, r.why === "money" ? hireBlocked(player) ?? "§cNot enough Sand Dollars." : r.why);
  return r;
}

async function crewPage(player) {
  const list = workers();
  const form = new ActionFormData()
    .title("Hired Workers")
    .body(
      `Workers fish from the dock and put their catch in the §lCrew Barrel§r. Crew: §l${list.length}/${most()}§r\n` +
        `A new worker needs a §lFishing Kit§r. Kits in your bag: §l${kitsOf(player)}§r` +
        `\nYour crew has caught §l${list.reduce((n, r) => n + (r.caught ?? 0), 0)}§r.`
    );
  const acts = [];
  if (list.length < most()) {
    form.button(`Hire a worker\n§8${hirePrice()} Sand Dollars + a Fishing Kit`, "textures/items/fishing_rod_uncast");
    acts.push(() => hireAsk(player));
    form.button(`Buy a Fishing Kit\n§8${HIRE.kit} Sand Dollars`, "textures/ocean/items/fishing_kit");
    acts.push(async () => {
      await kitAsk(player);
      return crewPage(player);
    });
  }
  for (const rec of list) {
    form.button(`${rec.name}\n§8${rec.caught ?? 0} caught - ${statusOf(rec, player)}`);
    acts.push(() => workerMenu(player, rec));
  }
  form.button("Close");
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  await acts[r.selection]?.();
}

addDeskButton({
  label: () => `Hire a worker\n§8${workers().length}/${most()} - needs a Fishing Kit + ${hirePrice()} Sand Dollars`,
  icon: "textures/items/fishing_rod_uncast",
  open: (player) => (workers().length ? crewPage(player) : hireAsk(player)),
});

// ------------------------------------------------------------------------------- tests and cheats
// /scriptevent ocean:debug workers <what> [who] ...   (who = a number from 0, a record id like w3, or a first name)
function findRec(who) {
  const list = workers();
  if (who === undefined) return list[0];
  if (/^\d+$/.test(who)) return list[Number(who)];
  const plain = (s) => s.toLowerCase().replace(/[^a-z]/g, "");
  return list.find((r) => r.wid === who) ?? list.find((r) => plain(r.name).startsWith(plain(who)));
}

addDebugCommand("workers", (player, words) => {
  const [what, who, extra] = words;
  if (what === "hire") return reply(hire(player));
  if (what === "kit") return reply(buyKit(player));
  if (what === "set") {
    if (who in W) W[who] = Number(extra);
    return reply(W);
  }
  if (what === "check") {
    checkAll();
    return reply(true);
  }
  if (what === "plan") return reply(boatPlan(true) ?? null); // look at the Crew Boat's way out again, now
  if (what === "spots") {
    spotCache = null; // look at the spots again now
    return reply(workSpots());
  }
  const rec = findRec(who);
  if (!rec) return reply(null);
  if (what === "fire") return reply(fire(rec));
  if (what === "tool") return reply(setTool(rec, extra, player));
  if (what === "place") return reply(setPlace(rec, extra, player));
  if (what === "follow") return reply(follow(rec, player));
  if (what === "work") return reply(backToWork(rec));
  if (what === "tap") {
    workerMenu(player, rec);
    return reply(lastMenu);
  }
  if (what === "fish") {
    const e = entityOf(rec);
    if (!e) return reply(null);
    const out = [];
    for (let i = 0; i < (Number(extra) || 1); i++) out.push(landCatch(rec, e, rideOf(e)));
    return reply(out);
  }
  reply(`no such workers command: ${what}`);
});

addDebug("workers", (player) => {
  const now = system.currentTick;
  return {
    list: workers().map((rec) => {
      const e = entityOf(rec);
      const lv = live.get(rec.wid);
      let owner = null;
      try {
        owner = e?.getComponent("minecraft:tameable")?.tamedToPlayer?.name ?? null;
      } catch {}
      return {
        ...rec,
        at: e ? r2(e.location) : null,
        yaw: e ? Math.round(e.getRotation().y) : null,
        mode: e ? e.getProperty("ocean:mode") : null,
        lookProp: e ? e.getProperty("ocean:look") : null,
        tag: e ? e.nameTag : null,
        boat: e ? oldBoatOf(e)?.id ?? null : null,
        crewBoat: e ? !!crewBoatOf(e) : null,
        toolProp: e ? e.getProperty("ocean:tool") : null,
        status: statusOf(rec, player),
        walking: !!lv?.walk,
        next: lv?.next ? lv.next - now : null,
        health: e ? e.getComponent("minecraft:health")?.currentValue ?? null : null,
        owner,
      };
    }),
    spots: workSpots(),
    most: most(),
    kit: HIRE.kit,
    kits: kitsOf(player),
    price: hirePrice(),
    interval: baseInterval(),
    intervals: Object.fromEntries(TOOLS.map((t) => [t.key, baseInterval({ tool: t.key })])),
    crewBoat: (() => {
      const b = crewBoat();
      return {
        have: hasCrewBoat(),
        id: b?.id ?? null,
        at: b ? r2(b.location) : null,
        yaw: b ? Math.round(b.getRotation().y) : null,
        rowing: b ? b.getProperty("ocean:rowing") : null,
        riders: b ? ridersOf(b).map((r) => r.nameTag) : [],
        state: cb.state,
        fishing: cb.fishing,
        plan: cb.plan,
      };
    })(),
    pending: D().pending.length,
    since: D().since,
    log: log.slice(-16),
    lastMenu,
    lastSummary,
  };
});
