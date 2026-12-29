// Building: where a thing's own squares are in the world, whether a thing fits somewhere, putting its blocks up
// and taking them away again. The plans come from things_table.js (written by tools/park/plan.py).
//
// A thing record (state.js) has x, y, z = the world square of its own square (0, 0, 0) and f = its turn.
// Its own x runs across, z from the front row to the back, y up from the ground (y 0 = the ground's top layer).
import { system, BlockPermutation, BlockVolume } from "@minecraft/server";
import { OW, blockAt, turn } from "./util.js";
import { PARK } from "./park_table.js";
import { SPECS } from "./things_table.js";
import { things, defOf, siteThing } from "./state.js";
import { winterSquare, overlap } from "./winter.js";
import { WINTER } from "./winter_table.js";

// ------------------------------------------------------------------------------- where things are
/** The world square of a thing's own square. */
export function at(th, lx, ly, lz) {
  const [dx, dz] = turn(lx, lz, th.f);
  return { x: th.x + dx, y: th.y + ly, z: th.z + dz };
}
/** The world point of a thing's own point ((3.5, 1, 3.5) = the middle of square (3, 3), standing on the ground).
 *  (In a pool that had to be built shallower, a point under its floor comes out on the floor: see lowOf.) */
export function pt(th, x, y, z) {
  const [dx, dz] = turn(x - 0.5, z - 0.5, th.f);
  if (y < 0) {
    const def = defOf(th);
    if (def && def.deep > 0) {
      const low = lowOf(th, def);
      if (low !== -def.deep) y = Math.max(y, low + 1);
    }
  }
  return { x: th.x + 0.5 + dx, y: th.y + y, z: th.z + 0.5 + dz };
}
// Thin ground. A flat world's ground is only 3 blocks thick, and a plan can't dig below the bottom of the world.
// There a deep pool is built shallower: its bottom layer (the floor) goes on the lowest layer of the world, the
// layers that don't fit are left out, and everything above stays as planned.
let bottomY;
const worldBottom = () => (bottomY ??= OW().heightRange.min);
const THIN = 3; // a dug thing needs this many layers of ground at least (or all it digs, if that is less)
/** A thing's lowest layer in its own squares: -def.deep, or higher where the ground is too thin for that. */
export const lowOf = (th, def = defOf(th)) => Math.max(-def.deep, worldBottom() - th.y);
/** A box of a plan as it is built when the lowest layer is `low`: [] or [box] or [floor part, upper part]. */
function squash(box, deep, low) {
  if (low === -deep) return [box];
  const [x0, y0, z0, x1, y1, z1] = box;
  const out = [];
  if (y0 === -deep) out.push([x0, low, z0, x1, low, z1]);
  const from = Math.max(y0, low + 1);
  if (from <= y1) out.push([x0, from, z0, x1, y1, z1]);
  return out;
}
/** A thing's own yaw (0 = looking toward its back, 180 = toward its front) as a world yaw. */
export const yawOf = (th, yaw) => ((yaw + th.f * 90 + 540) % 360) - 180;
const VEC = { "+x": [1, 0], "-x": [-1, 0], "+z": [0, 1], "-z": [0, -1] };
/** A thing's own direction ("+x", "-z"...) as a world direction ("north", "east"...). */
export function worldDir(th, local) {
  const [dx, dz] = turn(...VEC[local], th.f);
  return dx > 0 ? "east" : dx < 0 ? "west" : dz > 0 ? "south" : "north";
}
/** The world squares a thing covers: { x0, x1, z0, z1 }, made `grow` bigger all round. */
export function rectOf(th, def = defOf(th), grow = 0) {
  const a = at(th, 0, 0, 0);
  const b = at(th, def.size[0] - 1, 0, def.size[1] - 1);
  return { x0: Math.min(a.x, b.x) - grow, x1: Math.max(a.x, b.x) + grow, z0: Math.min(a.z, b.z) - grow, z1: Math.max(a.z, b.z) + grow };
}
/** The world square guests walk to (and the place a kit is tapped on). */
export const enterOf = (th, def = defOf(th)) => at(th, def.enter[0], 0, def.enter[1]);
/** Where a thing's own square (0, 0, 0) goes when its entrance is on `tapped` and it is turned f. */
export function originFor(def, tapped, f) {
  const [dx, dz] = turn(def.enter[0], def.enter[1], f);
  return { x: tapped.x - dx, y: tapped.y, z: tapped.z - dz, f };
}
/** The thing that covers a block, if any. */
export function thingAt(pos) {
  for (const th of things()) {
    const def = defOf(th);
    if (!def) continue;
    const r = rectOf(th, def);
    if (pos.x >= r.x0 && pos.x <= r.x1 && pos.z >= r.z0 && pos.z <= r.z1 && pos.y >= th.y - 6 && pos.y <= th.y + def.high) return th;
  }
  return undefined;
}

// ------------------------------------------------------------------------------- what may be cleared away
const PLANT = /log$|leaves|_wood$|grass$|fern|flower|bush|vine|mushroom|bamboo|cactus|sugar_cane|reeds|snow_layer|sapling|propagule|azalea|dandelion|poppy|orchid|allium|tulip|daisy|cornflower|lily_of_the_valley|rose|peony|lilac|sunflower|berry|pumpkin|melon|bee_nest|moss_carpet|petals|leaf_litter|cocoa|hanging_roots|torchflower|pitcher|lichen|wildflowers|cactus_flower|web|seagrass|kelp|waterlily|lily_pad/;
const GROUND = /dirt|grass_block|podzol|mycelium|sand$|sandstone$|gravel|clay|stone$|andesite|diorite|granite|deepslate|tuff|calcite|terracotta|mud$|moss_block|snow$|ice$|_ore|basalt|grass_path|farmland/;
/** Air, water or a plant: nothing that matters is lost by building over it. */
export const isSoft = (b) => b.isAir || b.isLiquid || PLANT.test(b.typeId);
const isNatural = (b) => GROUND.test(b.typeId) && !/polished|smooth|cut_|chiseled|brick|slab|stairs|wall/.test(b.typeId);
const nice = (id) => id.replace(/^[a-z_]+:/, "").replace(/_/g, " ");

/** Why the Winter Lodge can't go there ("" = it can): its whole snowy square must be clear of the trampoline park. */
function lodgePlace(def, o, site) {
  if (!site) return "Build the Check-In Station first.";
  const e = enterOf(o, def);
  const c = enterOf(site);
  const far = Math.max(Math.abs(e.x - c.x), Math.abs(e.z - c.z));
  if (far > WINTER.FAR) return `Too far from the Check-In Station. Build the ${def.name} within ${WINTER.FAR} blocks of it.`;
  const all = { x0: e.x - WINTER.HALF, x1: e.x + WINTER.HALF, z0: e.z - WINTER.HALF, z1: e.z + WINTER.HALF };
  for (const th of things()) {
    const od = defOf(th);
    if (od && overlap(all, rectOf(th, od), WINTER.EDGE + 2)) return `The ${od.name} is in the way. The winter park needs a place of its own, ${WINTER.HALF} blocks clear each way.`;
  }
  return "";
}

/** Does this block belong to a thing? Its footprint, and the parts of its plan that stick out past it (a sign, a roof, leaves). */
function ownsBlock(th, def, p) {
  if (p.y > th.y + def.high) return false;
  const r = rectOf(th, def);
  if (p.x >= r.x0 && p.x <= r.x1 && p.z >= r.z0 && p.z <= r.z1) return p.y > th.y || (def.floor && p.y >= th.y - def.deep);
  const [dx, dz] = turn(p.x - th.x, p.z - th.z, (4 - th.f) & 3);
  const dy = p.y - th.y;
  const [w, d] = def.size;
  return def.blocks.some(([, x0, y0, z0, x1, y1, z1]) => (x0 < 0 || z0 < 0 || x1 >= w || z1 >= d) && dx >= x0 && dx <= x1 && dy >= y0 && dy <= y1 && dz >= z0 && dz <= z1);
}

/** Would this thing fit with its own square (0, 0, 0) at o = { x, y, z, f }?  -> { ok: true } or { ok: false, why, by }
 *  (by: the id of the thing that is in the way, if it is one of ours)
 *  ignoreId: a thing that is being rebuilt as this one;  hostId: the thing it is built right against (a ride's gift shop);
 *  gone: things that will be packed up first (makeRoom) */
export function canPlace(def, o, ignoreId, hostId, gone = []) {
  const dim = OW();
  const site = siteThing();
  const [w, d] = def.size;
  const r = rectOf(o, def);
  // (a park has one Main Gate and one X-ray Machine: things with the same ONLY word)
  if (def.ONLY) {
    const other = things().find((th) => th.id !== ignoreId && defOf(th)?.ONLY === def.ONLY);
    if (other) return { ok: false, why: `Your park already has a ${defOf(other).name}.` };
  }
  if (def.brain === "checkin") {
    if (site && site.id !== ignoreId) return { ok: false, why: "Your park already has a Check-In Station." };
    const snow = winterSquare();
    if (snow && overlap(r, snow, 1)) return { ok: false, why: `That is in ${WINTER.NAME}. Trampoline things stay outside the snow.` };
  } else if (def.brain === "lodge") {
    const no = ignoreId === undefined ? lodgePlace(def, o, site) : "";
    if (no) return { ok: false, why: no };
  } else if (def.zone === "winter") {
    const snow = winterSquare();
    if (!snow) return { ok: false, why: "Winter things go in the winter park. Build the Winter Lodge first." };
    if (r.x0 < snow.x0 || r.x1 > snow.x1 || r.z0 < snow.z0 || r.z1 > snow.z1) return { ok: false, why: `Winter things stay on the snow of ${WINTER.NAME}.` };
  } else {
    if (!site) return { ok: false, why: "Build the Check-In Station first." };
    const snow = winterSquare();
    if (snow && overlap(r, snow, 1)) return { ok: false, why: `Too much snow! Trampoline things stay outside ${WINTER.NAME}.` };
    const c = enterOf(site);
    const far = Math.max(Math.abs(r.x0 - c.x), Math.abs(r.x1 - c.x), Math.abs(r.z0 - c.z), Math.abs(r.z1 - c.z));
    if (far > PARK.RADIUS) return { ok: false, why: `Too far from the Check-In Station. Build within ${PARK.RADIUS} blocks of it.` };
  }
  // (a pool is dug into the ground: there must be ground to dig, and sky for a tall ride)
  const tall = dim.heightRange;
  const room = o.y - tall.min; // layers of ground under the top one
  if (def.deep > room && room < THIN) return { ok: false, why: "The ground is too thin here: this needs to dig down. Try higher ground." };
  if (o.y + def.high + 1 >= tall.max) return { ok: false, why: "That is too high up for this. Try lower ground." };
  const e = at(o, def.enter[0], 0, def.enter[1]);
  for (const th of things()) {
    if (th.id === ignoreId || th.id === hostId || gone.includes(th)) continue;
    const od = defOf(th);
    if (!od) continue;
    const g = rectOf(th, od, PARK.GAP);
    const tooClose = r.x0 <= g.x1 && r.x1 >= g.x0 && r.z0 <= g.z1 && r.z1 >= g.z0;
    const q = rectOf(th, od);
    const onEntrance = e.x >= q.x0 && e.x <= q.x1 && e.z >= q.z0 && e.z <= q.z1;
    if (tooClose || onEntrance) return { ok: false, by: th.id, why: `Too close to the ${od.name}. Leave a gap so guests can walk between.` };
  }
  // a thing being rebuilt bigger (ignoreId): its own blocks are not in the way
  const self = ignoreId === undefined ? undefined : things().find((th) => th.id === ignoreId);
  const selfRect = self && defOf(self) ? rectOf(self, defOf(self)) : undefined;
  // (and neither is what hangs over its edge: a sign on its front, the parts its plan calls `over`)
  const edge = self && defOf(self) ? Math.max(1, defOf(self).over ?? 0) : 0;
  const own = (p) =>
    !!selfRect && p.x >= selfRect.x0 - edge && p.x <= selfRect.x1 + edge && p.z >= selfRect.z0 - edge && p.z <= selfRect.z1 + edge && p.y > self.y;
  // (what is packed up first leaves flat ground behind, on its own level)
  const going = gone.map((th) => ({ th, def: defOf(th), r: rectOf(th) }));
  const cleared = (p) => going.some((g) => ownsBlock(g.th, g.def, p));
  const block = (p, id) => {
    inWay ??= id;
    by ??= things().find((th) => th.id !== ignoreId && !gone.includes(th) && defOf(th) && ownsBlock(th, defOf(th), p))?.id;
  };
  let bumpy = 0;
  let inWay, by;
  for (let lz = 0; lz < d; lz++) {
    for (let lx = 0; lx < w; lx++) {
      const g = at(o, lx, 0, lz);
      const flat = going.find(({ def: gd, r: q }) => gd.floor && g.x >= q.x0 && g.x <= q.x1 && g.z >= q.z0 && g.z <= q.z1);
      let found = !!flat && Math.abs(flat.th.y - o.y) <= PARK.BUMPY;
      for (let ly = 0; !flat && ly >= -PARK.BUMPY; ly--) {
        const b = blockAt(dim, at(o, lx, ly, lz));
        if (!b) return { ok: false, why: "That place isn't loaded yet. Go a little closer." };
        if (!isSoft(b)) {
          found = true;
          break;
        }
      }
      if (!found) bumpy++;
      for (let ly = 1; ly <= def.high; ly++) {
        const p = at(o, lx, ly, lz);
        const b = blockAt(dim, p);
        if (!b) return { ok: false, why: "That place isn't loaded yet. Go a little closer." };
        if (isSoft(b) || own(p) || (going.length && cleared(p))) continue;
        if (isNatural(b)) {
          if (ly > PARK.BUMPY) bumpy++;
        } else block(p, b.typeId);
      }
    }
  }
  if (def.over && !inWay) {
    for (let lz = -def.over; lz < d + def.over && !inWay; lz++)
      for (let lx = -def.over; lx < w + def.over && !inWay; lx++) {
        if (lx >= 0 && lx < w && lz >= 0 && lz < d) continue;
        for (let ly = 3; ly <= def.high; ly++) {
          const p = at(o, lx, ly, lz);
          const b = blockAt(dim, p);
          if (b && !isSoft(b) && !own(p) && !cleared(p)) {
            block(p, b.typeId);
            break;
          }
        }
      }
  }
  if (inWay) return { ok: false, by, why: `Something is in the way: ${nice(inWay)}.` };
  if (def.brain === "lodge" && ignoreId === undefined) return { ok: true }; // (the builders flatten its land first: winter_land.js)
  if (bumpy) return { ok: false, why: "The ground is too bumpy here. Find a flatter place." };
  return { ok: true };
}

/** Like canPlace, for a building that gets bigger: which of the park's things have to be packed up to make room for it?
 *  -> { ok: true, clear: [things] } or { ok: false, why } (something is in the way that can't be packed up) */
export function makeRoom(def, o, ignoreId) {
  const clear = [];
  for (;;) {
    const res = canPlace(def, o, ignoreId, undefined, clear);
    const th = !res.ok && res.by !== undefined ? things().find((t) => t.id === res.by) : undefined;
    if (!th) return { ...res, clear };
    const od = defOf(th);
    if (od.brain === "checkin" || od.brain === "lodge") return { ok: false, why: `The ${od.name} is in the way, and it can't be packed up just like that.` };
    if (!th.built || isBusy(th)) return { ok: false, why: `The builders are still busy with the ${od.name}.` };
    if (!isLoaded(th, od)) return { ok: false, why: `The ${od.name} is in the way. Go a little closer to it.` };
    clear.push(th);
  }
}

// ------------------------------------------------------------------------------- blocks
const STAIRS = { east: 0, west: 1, south: 2, north: 3 }; // weirdo_direction = the HIGH side
const FACING = { north: 2, south: 3, west: 4, east: 5 }; // facing_direction of ladders and wall signs

function permutation(th, spec) {
  const d = spec.dir ? worldDir(th, spec.dir) : undefined;
  switch (spec.k) {
    case "stairs":
      return BlockPermutation.resolve(spec.id, { weirdo_direction: STAIRS[d], upside_down_bit: !!spec.top });
    case "face":
      return BlockPermutation.resolve(spec.id, { "minecraft:cardinal_direction": d });
    case "log":
      return BlockPermutation.resolve(spec.id, { pillar_axis: (spec.axis === "x") === (th.f % 2 === 0) ? "x" : "z" });
    case "slab":
      return BlockPermutation.resolve(spec.id, { "minecraft:vertical_half": spec.top ? "top" : "bottom" });
    case "lantern":
      return BlockPermutation.resolve(spec.id, { hanging: !!spec.hanging });
    case "ladder":
    case "sign":
      return BlockPermutation.resolve(spec.id, { facing_direction: FACING[d] });
    case "leaves":
      return BlockPermutation.resolve(spec.id, { persistent_bit: true });
    default:
      if (spec.id === "minecraft:barrel") return BlockPermutation.resolve(spec.id, { facing_direction: 1, open_bit: false });
      return BlockPermutation.resolve(spec.id);
  }
}

function fill(dim, a, b, perm) {
  if (a.x === b.x && a.y === b.y && a.z === b.z) {
    dim.getBlock(a)?.setPermutation(perm);
    return;
  }
  const lo = { x: Math.min(a.x, b.x), y: Math.min(a.y, b.y), z: Math.min(a.z, b.z) };
  const hi = { x: Math.max(a.x, b.x), y: Math.max(a.y, b.y), z: Math.max(a.z, b.z) };
  dim.fillBlocks(new BlockVolume(lo, hi), perm);
}

function placeBox(dim, th, spec, box) {
  const [x0, y0, z0, x1, y1, z1] = box;
  const a = at(th, x0, y0, z0);
  fill(dim, a, at(th, x1, y1, z1), permutation(th, spec));
  if (spec.k === "sign") {
    try {
      const sign = dim.getBlock(a)?.getComponent("minecraft:sign");
      sign?.setText(spec.text);
      sign?.setWaxed(true);
    } catch {}
  }
}

const AIR = () => BlockPermutation.resolve("minecraft:air");

function* buildJob(th, def) {
  const dim = OW();
  const [w, d] = def.size;
  const dirt = BlockPermutation.resolve("minecraft:dirt");
  // make room: the air over the footprint, and firm ground under it
  for (let lz = 0; lz < d; lz++) {
    try {
      fill(dim, at(th, 0, 1, lz), at(th, w - 1, def.high, lz), AIR());
      for (let lx = 0; lx < w; lx++) {
        for (let ly = 0; ly >= -PARK.BUMPY - 1; ly--) {
          const b = blockAt(dim, at(th, lx, ly, lz));
          if (!b || !isSoft(b)) break;
          b.setPermutation(dirt);
        }
      }
    } catch (e) {
      console.warn(`[bounce] making room for ${def.key}: ${e}`);
    }
    yield;
  }
  let n = 0;
  const low = lowOf(th, def);
  for (const [si, ...box] of def.blocks) {
    try {
      for (const part of squash(box, def.deep, low)) placeBox(dim, th, SPECS[si], part);
    } catch (e) {
      console.warn(`[bounce] building ${def.key}: ${e}`);
    }
    if (++n % PARK.BUILD_PER_TICK === 0) yield;
  }
}

function* clearJob(th, def) {
  const dim = OW();
  const [w, d] = def.size;
  // what the ground round it is made of
  let ground = "minecraft:grass_block";
  const beside = blockAt(dim, at(th, -1, 0, 0)) ?? blockAt(dim, at(th, w, 0, d - 1));
  if (beside && isNatural(beside)) ground = beside.typeId;
  try {
    // parts of the plan that stick out past the footprint (a roof, leaves)
    for (const [si, x0, y0, z0, x1, y1, z1] of def.blocks) {
      if (x0 >= 0 && z0 >= 0 && x1 < w && z1 < d) continue;
      if (SPECS[si].id === "minecraft:air") continue;
      fill(dim, at(th, x0, y0, z0), at(th, x1, y1, z1), AIR());
    }
  } catch (e) {
    console.warn(`[bounce] packing up ${def.key}: ${e}`);
  }
  yield;
  for (let lz = 0; lz < d; lz++) {
    try {
      fill(dim, at(th, 0, 1, lz), at(th, w - 1, def.high, lz), AIR());
      if (def.floor) {
        if (def.deep > 0) {
          const low = lowOf(th, def);
          fill(dim, at(th, 0, low, lz), at(th, w - 1, -1, lz), BlockPermutation.resolve("minecraft:dirt"));
          // (a floor on the very bottom of the world took the bedrock's place: put that back)
          if (th.y + low === worldBottom()) fill(dim, at(th, 0, low, lz), at(th, w - 1, low, lz), BlockPermutation.resolve("minecraft:bedrock"));
        }
        fill(dim, at(th, 0, 0, lz), at(th, w - 1, 0, lz), BlockPermutation.resolve(ground));
      }
    } catch (e) {
      console.warn(`[bounce] packing up ${def.key}: ${e}`);
    }
    yield;
  }
}

const busy = new Set(); // ids of things being built or taken down
export const isBusy = (th) => busy.has(th.id);

/** Is all the ground a thing stands on loaded? */
export function isLoaded(th, def = defOf(th)) {
  const dim = OW();
  const [w, d] = def.size;
  return [at(th, 0, 0, 0), at(th, w - 1, 0, 0), at(th, 0, 0, d - 1), at(th, w - 1, 0, d - 1)].every((p) => !!blockAt(dim, p));
}

function run(th, job, then) {
  if (busy.has(th.id)) return false;
  busy.add(th.id);
  system.runJob(
    (function* () {
      try {
        yield* job;
      } finally {
        busy.delete(th.id);
      }
      try {
        then?.();
      } catch (e) {
        console.warn(`[bounce] after building: ${e}`);
      }
    })()
  );
  return true;
}

/** Put a thing's blocks up (in the background); then() when done. */
export const buildThing = (th, then) => run(th, buildJob(th, defOf(th)), then);
/** Take a thing's blocks away and put the ground back; then() when done. `def`: its plan (it may have changed). */
export const clearThing = (th, then, def = defOf(th)) => run(th, clearJob({ ...th }, def), then);
