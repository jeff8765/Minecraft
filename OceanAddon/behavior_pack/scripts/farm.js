// The Sea Garden (a Shack Desk upgrade): sea plants you grow on the sea floor.
//
// Take free cuttings from the Seed Box at the Tool Stand, swim down and tap the sea floor holding one: it is planted
// (under water - except Sea Beans, which go on the beach right by the water). A plant grows through four looks (a
// new cutting, young, growing, ripe) in a few minutes. Tap a ripe plant to pick it: the crop goes in your bag and the
// plant grows back. Tap one that isn't ripe to see how long it still needs. Break a plant and you get its cutting
// back (and its crop too if it was ripe). The Fish Crate (market.js) buys the crops; the Catch Book has a Sea Garden
// page. The crop table: tools/ocean/farm_gen.py (-> farm_table.js).
//
// Growing: every plant remembers WHEN it was planted on the garden clock - seconds the world has been running, saved
// in the world - as a world dynamic property "ocean:farm:x,y,z" = "<clock when planted>,<speed>". How grown a plant
// is comes from the clock, so it keeps growing while nobody is near; while its chunk is loaded, its block tick
// (every 2-3 s) only brings its look up to date. Taps and breaks always work it out from the clock first.
//
// WILD plants (the wild sea gardens, wildgarden.js) are the same blocks with the state ocean:wild = true. They have no
// record and belong to nobody's garden (no cap): they grow one look at a time BY CHANCE on their block tick, only
// while loaded (like the game's own crops), and anybody may pick them.
import { world, system, ItemStack, BlockPermutation } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { CROPS, KELP, GARDEN, FARM, WILD, STAGES, STAGE_NAMES, STALK, CROP_BY_KEY, CROP_BY_BLOCK, CROP_BY_CUTTING } from "./farm_table.js";
import { contextAt } from "./catch.js";
import { upgradeLevel, me, saveMe, addMoney, $ } from "./state.js";
import { onCropSale } from "./market.js";
import { OW, tell, actionBar, title, sound, ding, particle, blockAt, isWater, giveItem, countItem, heldItem, randInt } from "./util.js";
import { showForm } from "./ui.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

export const F = {
  SPEED: 1, // garden-clock seconds per real second (tests speed it up: debug farm fast 60)
  WILD_SPEED: 1, // wild plants grow this many times faster (tests: debug farm wildfast 30)
};

// ------------------------------------------------------------------------------- the garden clock
const CLOCK = "ocean:farm_clock";
let clock; // seconds the garden has been growing (counted only while the world runs)
export function clockNow() {
  if (clock === undefined) {
    const saved = world.getDynamicProperty(CLOCK); // (throws before the world has loaded: nothing is cached then)
    clock = typeof saved === "number" ? saved : 0;
  }
  return clock;
}
function tickClock(seconds) {
  try {
    clock = clockNow() + seconds;
    world.setDynamicProperty(CLOCK, clock);
  } catch {}
}
system.runInterval(() => tickClock(F.SPEED), 20);

// ------------------------------------------------------------------------------- the upgrade
export const gardenLevel = () => Math.min(upgradeLevel("garden"), GARDEN.length - 1);
/** How many sea plants the shack may have planted at once. */
export const plantsAllowed = () => GARDEN[gardenLevel()].plants;
const gardenSpeed = () => GARDEN[gardenLevel()].speed;

// ------------------------------------------------------------------------------- each plant's record
const PREFIX = "ocean:farm:";
const posKey = (p) => `${PREFIX}${p.x},${p.y},${p.z}`;
function getRec(pos) {
  const raw = world.getDynamicProperty(posKey(pos));
  if (typeof raw !== "string") return undefined;
  const [t, speed] = raw.split(",").map(Number);
  return { t, speed: speed || 1 };
}
const setRec = (pos, rec) => world.setDynamicProperty(posKey(pos), `${Math.round(rec.t * 10) / 10},${rec.speed}`);
const delRec = (pos) => world.setDynamicProperty(posKey(pos), undefined);

/** Every planted spot the world remembers: [{x, y, z}, ...]. */
function plantSpots() {
  return world
    .getDynamicPropertyIds()
    .filter((k) => k.startsWith(PREFIX))
    .map((k) => {
      const [x, y, z] = k.slice(PREFIX.length).split(",").map(Number);
      return { x, y, z };
    });
}

/** How many plants are in the ground (forgets any whose block is gone; an unloaded spot keeps its plant). */
export function plantsPlaced() {
  let n = 0;
  for (const p of plantSpots()) {
    const b = blockAt(OW(), p);
    if (b && (!CROP_BY_BLOCK[b.typeId] || isWild(b))) delRec(p);
    else n++;
  }
  return n;
}

// ------------------------------------------------------------------------------- growing
const secsToRipe = (crop, rec) => (crop.grow * 60) / (rec.speed * gardenSpeed());
/** How grown a plant is: 0 = just planted, 1 or more = ripe. */
const growth = (crop, rec) => Math.max(0, (clockNow() - rec.t) / secsToRipe(crop, rec));
export function stageOf(g) {
  let s = 0;
  for (let i = 0; i < STAGES.length; i++) if (g >= STAGES[i]) s = i;
  return s;
}
const RIPE = STAGES.length - 1;
const stateOf = (block) => block.permutation.getState("ocean:stage") ?? 0;
/** A plant of a wild sea garden (no record; grows by chance). */
export const isWild = (block) => block.permutation.getState("ocean:wild") === true;

// ------------------------------------------------------------------------------- wild plants
const GROWS = CROPS.map((c) => c.grow);
const MEAN_TICK = (FARM.check[0] + FARM.check[1]) / 2 / 20; // seconds between two block ticks, on average
/** Minutes a picked wild plant takes to be ripe again, on average: WILD.regrow, quickest kind .. slowest kind. */
export function wildRegrow(crop) {
  const lo = Math.min(...GROWS),
    hi = Math.max(...GROWS);
  const f = hi > lo ? (crop.grow - lo) / (hi - lo) : 0;
  return WILD.regrow[0] + f * (WILD.regrow[1] - WILD.regrow[0]);
}
/** The chance, on one block tick, that a wild plant grows one look (picked = "young": 2 looks to ripe). */
export const wildChance = (crop) => Math.min(1, ((RIPE - 1) * MEAN_TICK * F.WILD_SPEED) / (wildRegrow(crop) * 60));

/** A wild plant's block tick: maybe one look more. */
function growWild(block, crop) {
  let s = stateOf(block);
  if (s < RIPE && Math.random() < wildChance(crop)) {
    s++;
    block.setPermutation(block.permutation.withState("ocean:stage", s));
  }
  if (crop.where.includes("tall")) setStalks(block, s);
  return s;
}

/** Put a wild plant (a wild sea garden's) at a spot, at a look; it is in the water. */
export function placeWild(block, crop, stage) {
  block.setPermutation(BlockPermutation.resolve(crop.block, { "ocean:stage": stage, "ocean:wild": true }));
  waterlog(block);
  if (crop.where.includes("tall")) setStalks(block, stage);
}

/** A plant nobody wrote down (placed by a command, or its record got lost): it starts from the look it has now. */
function adopt(block, crop) {
  const rec = { t: 0, speed: speedAt(crop, block.dimension, block.location) };
  rec.t = clockNow() - STAGES[stateOf(block)] * secsToRipe(crop, rec);
  setRec(block.location, rec);
  return rec;
}

/** Bring a plant's look up to date with the clock. Returns its stage. */
export function refresh(block) {
  const crop = CROP_BY_BLOCK[block?.typeId];
  if (!crop) return -1;
  if (isWild(block)) {
    // (no record: its look IS how grown it is)
    const s = stateOf(block);
    if (crop.where.includes("tall")) setStalks(block, s);
    return s;
  }
  const rec = getRec(block.location) ?? adopt(block, crop);
  const want = stageOf(growth(crop, rec));
  if (want !== stateOf(block)) block.setPermutation(block.permutation.withState("ocean:stage", want));
  if (crop.where.includes("tall")) setStalks(block, want);
  return want;
}

/** "about 3 minutes" - how long until a plant is ripe. */
function timeLeft(crop, rec) {
  const secs = Math.max(0, (1 - growth(crop, rec)) * secsToRipe(crop, rec));
  if (secs < 50) return "less than a minute";
  const min = Math.ceil(secs / 60);
  return `about ${min} minute${min === 1 ? "" : "s"}`;
}

// ------------------------------------------------------------------------------- Giant Kelp grows tall
const KELP_BASE = CROPS.find((c) => c.where.includes("tall"))?.block;
const MOST_STALKS = FARM.tall - 1; // the base + this many stalk blocks = FARM.tall blocks of kelp

function waterlog(block) {
  try {
    if (!block.isWaterlogged) block.setWaterlogged(true);
  } catch {}
}

/** Giant Kelp's stem: one stalk block above the base for each look after the first; the ripe one gets its crown. */
function setStalks(base, stage) {
  // the water (or stalks) above it: something in the way (the dock, a block) and it stops growing taller there
  const room = [];
  for (let i = 1; i <= MOST_STALKS; i++) {
    const b = blockAt(base.dimension, { x: base.location.x, y: base.location.y + i, z: base.location.z });
    if (!b || !(b.typeId === STALK || isWater(b))) break;
    room.push(b);
  }
  const want = Math.min(stage, room.length);
  room.forEach((b, j) => {
    if (j < want) {
      const top = stage >= RIPE && j === want - 1; // the ripe plant's crown, on its highest stalk
      if (b.typeId !== STALK) {
        b.setPermutation(BlockPermutation.resolve(STALK, { "ocean:top": top }));
        waterlog(b);
      } else if (b.permutation.getState("ocean:top") !== top) b.setPermutation(b.permutation.withState("ocean:top", top));
    } else if (b.typeId === STALK) b.setType("minecraft:water");
  });
}

/** A stalk whose plant is gone turns back into water. */
function refreshStalk(block) {
  if (block.typeId !== STALK) return;
  const below = blockAt(block.dimension, { x: block.location.x, y: block.location.y - 1, z: block.location.z });
  if (below && below.typeId !== STALK && below.typeId !== KELP_BASE) block.setType("minecraft:water");
}

/** The Giant Kelp base under a stalk. */
function baseOf(block) {
  let b = block;
  for (let i = 0; i < FARM.tall && b?.typeId === STALK; i++) b = blockAt(b.dimension, { x: b.location.x, y: b.location.y - 1, z: b.location.z });
  return b?.typeId === KELP_BASE ? b : undefined;
}

// ------------------------------------------------------------------------------- where plants grow
// the sea floor a holdfast can hold on to (whole blocks: not slabs, stairs or walls)
const FLOOR = /[:_](sand|gravel|dirt|mud|clay|stone|cobblestone|andesite|diorite|granite|deepslate|tuff|calcite|sandstone|grass_block|podzol|mycelium|moss_block|coral_block|prismarine)$/;
const SHORE_FLOOR = /[:_](sand|gravel|dirt|mud|clay|grass_block|podzol)$/;
// plants in the way that a cutting may take the place of
const REPLACE = /^minecraft:(seagrass|tall_seagrass)$/;
const WET = /^minecraft:(water|flowing_water|kelp|kelp_plant|seagrass|tall_seagrass|sea_pickle|bubble_column)$/;
const isFloor = (b) => !!b && FLOOR.test(b.typeId);
const isWet = (b) => !!b && (WET.test(b.typeId) || b.isWaterlogged || b.typeId === STALK);
const below = (p) => ({ x: p.x, y: p.y - 1, z: p.z });

/** Blocks of water from a spot up to the surface (the spot itself counts). */
export function waterAbove(dim, at) {
  let n = 0;
  for (let y = at.y; n < 40; y++) {
    const b = blockAt(dim, { x: at.x, y, z: at.z });
    if (!(isWet(b) || (n === 0 && b && REPLACE.test(b.typeId)))) break;
    n++;
  }
  return n;
}

/** Is there sea water right next to a spot on the beach (2 blocks round it, from its height to 2 below)? */
function seaNextTo(dim, at) {
  for (let dy = -2; dy <= 0; dy++)
    for (let dx = -2; dx <= 2; dx++)
      for (let dz = -2; dz <= 2; dz++) if (isWater(blockAt(dim, { x: at.x + dx, y: at.y + dy, z: at.z + dz }))) return true;
  return false;
}

/** How fast a plant grows at a spot: faster in the kind of sea it likes. */
function speedAt(crop, dim, at) {
  if (!crop.likes) return 1;
  const ctx = contextAt(dim, { x: at.x + 0.5, y: at.y + 0.5, z: at.z + 0.5 });
  return ctx[crop.likes] ? FARM.likes : 1;
}

/** Where a plant grows, in words ("in any sea", "in cold seas" ...). */
export function whereWords(crop) {
  if (crop.vanilla) return "it grows by itself under water, as tall as the sea is deep";
  const w = crop.where;
  if (w.includes("shore")) return "on the beach, right next to the sea water";
  const parts = ["under water on the sea floor"];
  if (w.includes("cold")) parts.push("in a cold or frozen sea");
  else if (w.includes("warm")) parts.push("in a warm sea");
  else parts.push("in any sea");
  if (w.includes("deep")) parts.push(`with at least ${FARM.deep} blocks of water above it`);
  if (w.includes("tall")) parts.push(`where the water is at least ${FARM.tall} blocks deep`);
  let text = parts.join(", ");
  if (crop.likes) text += ` (it grows faster in ${crop.likes} seas)`;
  return text;
}

/** A few words for a button: "any sea", "cold seas only"... */
function shortWhere(crop) {
  const w = crop.where;
  if (w.includes("shore")) return "on the beach, by the sea";
  if (w.includes("cold")) return "cold seas only";
  if (w.includes("warm")) return "warm seas only";
  if (w.includes("deep")) return `deep water (${FARM.deep}+ blocks)`;
  if (w.includes("tall")) return `any sea, ${FARM.tall}+ blocks deep`;
  return "any sea";
}

/** Can this plant go at this spot? -> {ok: true, speed} or {ok: false, why}. */
export function checkSpot(crop, dim, at) {
  const no = (why) => ({ ok: false, why });
  if (dim.id !== "minecraft:overworld") return no("§7Sea plants only grow in the sea.");
  const spot = blockAt(dim, at);
  const floor = blockAt(dim, below(at));
  if (!spot || !floor) return no("§7You can't plant there.");
  const name = crop.name;
  if (crop.where.includes("shore")) {
    if (isWet(spot) || REPLACE.test(spot.typeId)) return no(`§7${name} grow on the beach, not under water. Plant them on the sand right next to the sea!`);
    if (!spot.isAir) return no("§7There's no room there.");
    if (!SHORE_FLOOR.test(floor.typeId)) return no(`§7Plant ${name} on sand, gravel, dirt or mud.`);
    if (!seaNextTo(dim, at)) return no(`§7${name} need the sea right next to them. Plant them at the water's edge!`);
  } else {
    if (spot.isAir) return no(`§7${name}: that's a sea plant! It grows under water. Swim down and plant it on the sea floor.`);
    if (!(isWater(spot) || REPLACE.test(spot.typeId))) return no("§7There's no room there.");
    if (!isFloor(floor)) return no("§7Plant it on the sea floor: on sand, gravel, dirt, clay, mud or stone.");
  }
  const ctx = contextAt(dim, { x: at.x + 0.5, y: at.y + 0.5, z: at.z + 0.5 });
  if (!ctx.sea) return no(`§7${name} needs salty sea water. Rivers, lakes and ponds won't do - plant it in the sea!`);
  if (crop.where.includes("cold") && !ctx.cold) return no(`§7${name} only grows in cold seas. Try a cold or frozen ocean!`);
  if (crop.where.includes("warm") && !ctx.warm) return no(`§7${name} only grows in warm seas. Try a warm ocean!`);
  const deep = waterAbove(dim, at);
  if (crop.where.includes("deep") && deep < FARM.deep)
    return no(`§7${name} grows in deep water: plant it where there are at least ${FARM.deep} blocks of water above it (here: ${deep}).`);
  if (crop.where.includes("tall") && deep < FARM.tall)
    return no(`§7${name} grows tall: plant it where the water is at least ${FARM.tall} blocks deep (here: ${deep}).`);
  const allowed = plantsAllowed();
  if (!allowed) return no("§7Buy the Sea Garden upgrade at the Shack Desk to plant sea plants.");
  if (plantsPlaced() >= allowed)
    return no(`§7Your Sea Garden is full: ${allowed} plants. Break one to move it${gardenLevel() < GARDEN.length - 1 ? ", or buy a bigger Sea Garden at the Shack Desk" : ""}.`);
  return { ok: true, speed: speedAt(crop, dim, at) };
}

// ------------------------------------------------------------------------------- planting, picking, breaking
let last = null; // what the last tap did (for tests)
const stats = { planted: 0, refused: 0, picked: 0, broken: 0, adopted: 0 };
const note = (what, extra = {}) => (last = { tick: system.currentTick, what, ...extra });

/** Plant a cutting at a spot (a player holding it tapped there). Returns what happened. */
export function plant(player, crop, at) {
  const dim = player.dimension;
  const ok = checkSpot(crop, dim, at);
  if (!ok.ok) {
    stats.refused++;
    actionBar(player, ok.why);
    ding(player, "note.bass", 0.8, 0.5);
    return note("refused", { key: crop.key, why: ok.why.replace(/§./g, "") });
  }
  const spot = blockAt(dim, at);
  const wet = !crop.where.includes("shore");
  spot.setPermutation(BlockPermutation.resolve(crop.block, { "ocean:stage": 0 }));
  if (wet) waterlog(spot);
  setRec(at, { t: clockNow(), speed: ok.speed });
  // one cutting is used up (from the hand; nothing in Creative)
  const inv = player.getComponent("minecraft:inventory")?.container;
  const slot = player.selectedSlotIndex;
  const held = inv?.getItem(slot);
  if (player.getGameMode?.() !== "Creative") {
    if (held?.typeId === crop.cutting) {
      if (held.amount > 1) {
        held.amount -= 1;
        inv.setItem(slot, held);
      } else inv.setItem(slot, undefined);
    }
  }
  stats.planted++;
  const c = { x: at.x + 0.5, y: at.y + 0.3, z: at.z + 0.5 };
  sound(dim, wet ? "bucket.empty_water" : "dig.grass", c, { volume: 0.6, pitch: 1.3 });
  particle(dim, "minecraft:villager_happy", c);
  const rec = getRec(at);
  actionBar(player, `§aPlanted ${crop.name}!§r It will be ripe in ${timeLeft(crop, rec)}.${ok.speed > 1 ? " §b(It loves this sea: it grows faster here!)" : ""}`);
  return note("planted", { key: crop.key, at, speed: ok.speed });
}

/** Write a picking in the player's Sea Garden page; the first of a kind pays a bonus. */
function countPicked(player, crop, n) {
  const rec = me(player);
  rec.garden ??= {};
  const first = !rec.garden[crop.key];
  rec.garden[crop.key] = (rec.garden[crop.key] ?? 0) + n;
  saveMe(player, rec);
  if (first) {
    addMoney(FARM.new_bonus);
    title(player, "§aNew sea plant!", crop.name, 50);
    tell(player, `§a§lNew sea plant!§r ${crop.name} is on the Sea Garden page of your Catch Book. +${$(FARM.new_bonus)}`);
  }
  return first;
}

/** Pick a ripe plant: its crop goes in the bag, and it grows back from "young". Returns how many were picked. */
function pick(player, block, crop) {
  const n = randInt(crop.crop[0], crop.crop[1]);
  giveItem(player, new ItemStack(crop.item, n));
  if (!isWild(block)) {
    const rec = getRec(block.location) ?? adopt(block, crop);
    rec.t = clockNow() - STAGES[1] * secsToRipe(crop, rec);
    setRec(block.location, rec);
  }
  block.setPermutation(block.permutation.withState("ocean:stage", 1));
  if (crop.where.includes("tall")) setStalks(block, 1);
  stats.picked++;
  const c = { x: block.location.x + 0.5, y: block.location.y + 0.6, z: block.location.z + 0.5 };
  sound(block.dimension, "random.pop", c, { volume: 0.8, pitch: 1.1 });
  particle(block.dimension, "minecraft:villager_happy", c);
  const first = countPicked(player, crop, n);
  actionBar(player, `§aYou picked ${n} ${crop.name}!${first ? "  §e§lNEW!" : ""}§r It will grow back.`);
  return n;
}

/** A player taps a plant (or Giant Kelp's stem): pick it if it's ripe, else say how long it needs. */
export function tapPlant(player, block) {
  if (block.typeId === STALK) block = baseOf(block) ?? block;
  const crop = CROP_BY_BLOCK[block.typeId];
  if (!crop) return note("not a plant");
  const stage = refresh(block);
  if (stage < RIPE && isWild(block)) {
    actionBar(player, `§aWild ${crop.name}§r is still growing - come back later!`);
    ding(player, "random.click", 1.4, 0.4);
    return note("growing", { key: crop.key, stage, wild: true });
  }
  if (stage < RIPE) {
    const rec = getRec(block.location);
    actionBar(player, `§a${crop.name}§r is ${STAGE_NAMES[stage]}. Ripe in ${timeLeft(crop, rec)} - come back then!`);
    ding(player, "random.click", 1.4, 0.4);
    return note("growing", { key: crop.key, stage });
  }
  const wild = isWild(block);
  const n = pick(player, block, crop);
  return note("picked", { key: crop.key, n, wild });
}

world.afterEvents.playerBreakBlock.subscribe((ev) => {
  const id = ev.brokenBlockPermutation.type.id;
  if (id === STALK) return; // (a stalk grows back)
  const crop = CROP_BY_BLOCK[id];
  if (!crop) return;
  try {
    const at = ev.block.location;
    const ripe = (ev.brokenBlockPermutation.getState("ocean:stage") ?? 0) >= RIPE;
    delRec(at);
    stats.broken++;
    if (crop.where.includes("tall")) {
      for (let i = 1; i <= MOST_STALKS; i++) {
        const b = blockAt(ev.dimension, { x: at.x, y: at.y + i, z: at.z });
        if (b?.typeId !== STALK) break;
        b.setType("minecraft:water");
      }
    }
    let n = 0;
    if (ripe) {
      n = randInt(crop.crop[0], crop.crop[1]);
      giveItem(ev.player, new ItemStack(crop.item, n));
      countPicked(ev.player, crop, n);
      actionBar(ev.player, `§aYou picked ${n} ${crop.name}§r - and got the cutting back to plant again.`);
    } else actionBar(ev.player, `§7You got the ${crop.cuttingName} back. Plant it again!`);
    note("broken", { key: crop.key, ripe, n });
  } catch (e) {
    console.warn(`[ocean] sea plant broken: ${e}`);
  }
});

// the game's kelp, sold at the Fish Crate, counts on the Sea Garden page
onCropSale((player, row, n) => {
  if (row.vanilla && n > 0) countPicked(player, row, n);
});

// ------------------------------------------------------------------------------- taps
const lastTap = new Map(); // player id -> tick (a tap can arrive twice: the event and the block's own interact)
function tapOnce(player, fn) {
  const t = lastTap.get(player.id);
  if (t !== undefined && system.currentTick - t < 3) return;
  lastTap.set(player.id, system.currentTick);
  try {
    fn();
  } catch (e) {
    console.warn(`[ocean] sea garden: ${e}`);
  }
}

/** Where a cutting goes when a player taps a block with it: the spot in front of the face they tapped. */
function spotFor(block, face) {
  const p = block.location;
  if (REPLACE.test(block.typeId)) return p; // seagrass: the cutting takes its place
  const d = { Up: [0, 1, 0], Down: [0, -1, 0], North: [0, 0, -1], South: [0, 0, 1], East: [1, 0, 0], West: [-1, 0, 0] }[face];
  return d ? { x: p.x + d[0], y: p.y + d[1], z: p.z + d[2] } : undefined;
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const { block, player } = ev;
  if (CROP_BY_BLOCK[block.typeId] || block.typeId === STALK) {
    ev.cancel = true;
    if (!ev.isFirstEvent) return;
    system.run(() => block.isValid && tapOnce(player, () => tapPlant(player, block)));
    return;
  }
  const crop = CROP_BY_CUTTING[ev.itemStack?.typeId];
  if (!crop) return;
  // only a tap on the ground (sea floor, beach, seagrass) plants: a chest or a door still opens as usual
  if (!(isFloor(block) || REPLACE.test(block.typeId))) return;
  const at = spotFor(block, ev.blockFace);
  if (!at) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  system.run(() => player.isValid && tapOnce(player, () => plant(player, crop, at)));
});

system.beforeEvents.startup.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent("ocean:sea_crop", {
    onTick: ({ block }) => {
      try {
        const crop = CROP_BY_BLOCK[block.typeId];
        if (crop && isWild(block)) growWild(block, crop);
        else refresh(block);
      } catch {}
    },
    // a tap with an empty hand (the event above may not come then)
    onPlayerInteract: ({ block, player }) => {
      if (player) tapOnce(player, () => tapPlant(player, block));
    },
  });
  ev.blockComponentRegistry.registerCustomComponent("ocean:kelp_stalk", {
    onTick: ({ block }) => {
      try {
        refreshStalk(block);
      } catch {}
    },
    onPlayerInteract: ({ block, player }) => {
      if (player) tapOnce(player, () => tapPlant(player, block));
    },
  });
});

// ------------------------------------------------------------------------------- the Seed Box (at the Tool Stand)
/** Take free cuttings of one kind from the Seed Box. Returns what to say (grey = nothing given). */
export function takeCuttings(player, key) {
  const level = gardenLevel();
  if (!level) return "§7Buy the Sea Garden upgrade at the Shack Desk first.";
  const crop = CROP_BY_KEY[key];
  if (!crop || crop.vanilla) return "§7The Seed Box has no cuttings like that.";
  if (crop.stand > level) return `§7${crop.name} cuttings come with Sea Garden ${crop.stand}. Buy it at the Shack Desk!`;
  const room = FARM.cuttings - countItem(player, crop.cutting);
  if (room <= 0) return `§7You already have ${FARM.cuttings} ${crop.cuttingName}s. Plant them first!`;
  giveItem(player, new ItemStack(crop.cutting, room));
  return `§bYou took ${room} ${crop.cuttingName}${room > 1 ? "s" : ""}.§r Plant ${room > 1 ? "them" : "it"} ${whereWords(crop)}.`;
}

export async function openSeedBox(player) {
  const level = gardenLevel();
  if (!level) return tell(player, "§7Buy the Sea Garden upgrade at the Shack Desk first.");
  const form = new ActionFormData()
    .title("Seed Box")
    .body(
      `Free cuttings for your Sea Garden! Your garden has §l${plantsPlaced()}§r of ${plantsAllowed()} plants.\n\n` +
        "Swim down and tap the sea floor holding a cutting to plant it. Tap a ripe plant to pick it - it grows back!"
    );
  for (const c of CROPS) {
    if (c.stand <= level) form.button(`${c.cuttingName}\n§8${shortWhere(c)}`, `textures/ocean/items/${c.key}_cutting`);
    else form.button(`§8${c.name}\n§8(Sea Garden ${c.stand})`, `textures/ocean/items/shadow_${c.key}`);
  }
  const r = await showForm(player, form);
  if (!r || r.canceled || r.selection === undefined) return;
  const say = takeCuttings(player, CROPS[r.selection].key);
  tell(player, say);
  if (!say.startsWith("§7")) ding(player, "random.pop", 0.9);
}

// ------------------------------------------------------------------------------- the Catch Book's Sea Garden page
const ALL = [...CROPS, KELP];
/** [how many kinds this player has grown, how many there are]. */
export function gardenFound(player) {
  const g = me(player).garden ?? {};
  return [ALL.filter((c) => g[c.key]).length, ALL.length];
}

/** What the Sea Garden page shows for one plant: {label, icon, title, text}. */
export function gardenEntry(crop, rec) {
  const n = (rec.garden ?? {})[crop.key] ?? 0;
  const icon = crop.vanilla ? "textures/items/kelp" : `textures/ocean/items/${crop.key}`;
  const shadow = `textures/ocean/items/shadow_${crop.key}`;
  const sells = crop.per > 1 ? `${$(crop.price)} for ${crop.per}` : `${$(crop.price)} each`;
  const did = crop.vanilla ? "You sold" : "You picked";
  if (n) {
    return {
      label: `§2${crop.name}§r\n§8${did.toLowerCase().replace("you ", "")} ${n}`,
      icon,
      title: crop.name,
      text:
        `§2§l${crop.name}§r\n\n${did}: §l${n}§r\nWhere: ${whereWords(crop)}\n` +
        (crop.vanilla ? "" : `Ripe in: about ${crop.grow} minutes, then it grows back\nOne picking: ${crop.crop[0]}-${crop.crop[1]}\n`) +
        `Sells for: ${sells}\n\n§o${crop.fact}§r`,
    };
  }
  return {
    label: `§8???\n§8not grown yet`,
    icon: shadow,
    title: "???",
    text: crop.vanilla
      ? "§l???§r\n\nThe game's own kelp grows by itself under water. Sell some at the Fish Crate and it goes on this page!"
      : `§l???§r\n\nYou haven't grown this one yet!\n\nHint: ${crop.stand > 1 ? `its cuttings come with Sea Garden ${crop.stand}; ` : ""}it grows ${whereWords(crop)}.`,
  };
}

// wildgarden.js tells the page where the nearest wild sea garden is (it imports this file, not the other way round)
let wildHint = () => "";
/** fn(player) -> a line for the Sea Garden page about the nearest wild sea garden ("" = none known). */
export const onWildHint = (fn) => (wildHint = fn);

/** The Sea Garden page (from the Catch Book). back(player) opens the book again. */
export async function gardenPage(player, back) {
  const rec = me(player);
  const [found, all] = gardenFound(player);
  let hint = "";
  try {
    hint = wildHint(player) || "";
  } catch {}
  const form = new ActionFormData()
    .title("Sea Garden")
    .body(
      `Sea plants you have grown: §l${found}§r of ${all}. Your garden: §l${plantsPlaced()}§r of ${plantsAllowed()} plants.\n\n` +
        (gardenLevel()
          ? "Take cuttings from the Seed Box at the Tool Stand and plant them on the sea floor."
          : "Buy the §lSea Garden§r upgrade at the Shack Desk to grow sea plants!") +
        (hint ? `\n\n${hint}` : "")
    );
  for (const c of ALL) {
    const e = gardenEntry(c, rec);
    form.button(e.label, e.icon);
  }
  form.button("Back");
  const a = await showForm(player, form);
  if (!a || a.canceled || a.selection === undefined) return;
  if (a.selection >= ALL.length) return back?.(player);
  const e = gardenEntry(ALL[a.selection], me(player));
  await showForm(player, new ActionFormData().title(e.title).body(e.text).button("Back"));
  return gardenPage(player, back);
}

// ------------------------------------------------------------------------------- cheats and tests
/** Bring every loaded plant's look up to date now. Returns how many there are. */
function refreshAll() {
  let n = 0;
  for (const p of plantSpots()) {
    const b = blockAt(OW(), p);
    if (b && refresh(b) >= 0) n++;
  }
  return n;
}

// /scriptevent ocean:garden grow     every plant is ripe at once
// /scriptevent ocean:garden seeds    4 cuttings of every kind (even without the upgrade)
// /scriptevent ocean:garden list     how many plants there are, and what you have grown
addCommand("garden", (player, words) => {
  const what = words[0] ?? "list";
  if (what === "grow") {
    for (const p of plantSpots()) {
      const b = blockAt(OW(), p);
      const crop = CROP_BY_BLOCK[b?.typeId];
      const rec = crop && getRec(p);
      if (!rec) continue;
      rec.t = Math.min(rec.t, clockNow() - secsToRipe(crop, rec));
      setRec(p, rec);
    }
    const n = refreshAll();
    tell(player, `§aEvery sea plant is ripe! (${n})`);
    return reply(n);
  }
  if (what === "seeds") {
    for (const c of CROPS) giveItem(player, new ItemStack(c.cutting, FARM.cuttings));
    return reply(CROPS.length);
  }
  const grown = me(player).garden ?? {};
  tell(player, `Sea Garden: ${plantsPlaced()} of ${plantsAllowed()} plants. You have grown: ${ALL.map((c) => `${c.name} ${grown[c.key] ?? "-"}`).join(", ")}`);
  return reply(grown);
});

// /scriptevent ocean:debug farm <what> ...
//   skip <seconds>     move the garden clock on (then every loaded plant updates its look)
//   fast <n>           the clock runs n times faster
//   take <key>         take cuttings from the Seed Box
//   tap x y z          tap a plant (same as a player's tap)
//   info x y z         a plant: its block, look, record, how grown
//   refresh            every loaded plant updates its look now
//   book <key>         what the Sea Garden page shows for one plant
addDebugCommand("farm", (player, words) => {
  const [what, ...rest] = words;
  const pos = () => ({ x: Number(rest[0]), y: Number(rest[1]), z: Number(rest[2]) });
  if (what === "skip") {
    tickClock(Number(rest[0]) || 0);
    return reply({ clock: clockNow(), refreshed: refreshAll() });
  }
  if (what === "fast") {
    F.SPEED = Number(rest[0]) || 1;
    return reply(F.SPEED);
  }
  if (what === "wildfast") {
    F.WILD_SPEED = Number(rest[0]) || 1;
    return reply({ speed: F.WILD_SPEED, chance: Object.fromEntries(CROPS.map((c) => [c.key, Math.round(wildChance(c) * 10000) / 10000])) });
  }
  if (what === "take") return reply(takeCuttings(player, rest[0]));
  if (what === "tap") {
    const b = blockAt(OW(), pos());
    return reply(b ? tapPlant(player, b) : null);
  }
  if (what === "info") {
    const p = pos();
    const b = blockAt(OW(), p);
    const crop = CROP_BY_BLOCK[b?.typeId];
    const rec = getRec(p);
    return reply({
      type: b?.typeId ?? null,
      stage: crop ? stateOf(b) : null,
      top: b?.typeId === STALK ? b.permutation.getState("ocean:top") : null,
      wet: b ? b.isWaterlogged : null,
      wild: crop ? isWild(b) : null,
      rec: rec ?? null,
      growth: crop && rec ? Math.round(growth(crop, rec) * 1000) / 1000 : null,
    });
  }
  if (what === "refresh") return reply(refreshAll());
  if (what === "book") {
    const crop = ALL.find((c) => c.key === rest[0]);
    return reply(crop ? gardenEntry(crop, me(player)) : null);
  }
  if (what === "check") {
    const crop = CROP_BY_KEY[rest[3]];
    return reply(crop ? checkSpot(crop, OW(), pos()) : null);
  }
  reply(null);
});

addDebug("farm", (player) => ({
  clock: clockNow(),
  speed: F.SPEED,
  wildSpeed: F.WILD_SPEED,
  level: gardenLevel(),
  allowed: plantsAllowed(),
  plants: plantsPlaced(),
  spots: plantSpots(),
  last,
  stats,
  grown: player ? me(player).garden ?? {} : null,
  held: player ? heldItem(player)?.typeId ?? null : null,
}));
