// How guests find their way. The park keeps a map of every square a guest can stand on (the "walk map"): it is
// found by spreading out from the Check-In Station's entrance, one step at a time, up or down one block at most.
// Squares covered by a ride are not on the map (guests inside a ride are moved by the ride), except a thing's
// "walk" squares (an archway).
//
// To walk somewhere, a guest follows a "field": for one goal square, how many steps every square of the map is from
// it. Fields are cheap (no block is looked at) and shared by every guest going to the same place.
//
// The map is made again when blocks change near the park (a ride is built, a player places or breaks a block),
// a little at a time so the game never stutters.
import { system, world } from "@minecraft/server";
import { OW, blockAt } from "./util.js";
import { PARK } from "./park_table.js";
import { things, defOf, siteThing } from "./state.js";
import { rectOf, enterOf, at } from "./build.js";
import { addDebug } from "./commands.js";

export const FAR = 65535; // a field's number for "you can't get there"
const STEPS = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];

// ---- what a block is, for walking
const PASS =
  /^minecraft:(short_grass|tall_grass|fern|large_fern|dandelion|poppy|blue_orchid|allium|azure_bluet|\w+_tulip|oxeye_daisy|cornflower|lily_of_the_valley|sunflower|lilac|rose_bush|peony|torchflower|pink_petals|wildflowers|leaf_litter|\w+_sapling|deadbush|dead_bush|bush|firefly_bush|short_dry_grass|tall_dry_grass|\w*carpet|snow_layer|\w*torch|\w+_button|\w+_pressure_plate|\w*rail|vine|glow_lichen|sugar_cane|reeds|\w*mushroom|\w*_sign|lever|redstone_wire|light_block\w*|\w+_roots|flower_pot|wheat|carrots|potatoes|beetroot|structure_void)$|^park:(sprinkler|ride_sign)$/;
const NO_FLOOR = /fence|wall$|_wall|pane|iron_bars|gate|leaves|cactus|magma|fire|door|bamboo|chain|lantern|banner|bed$|cake|hopper|anvil|chest|ladder|scaffolding|honey|slime|powder_snow|web|berry|flower_pot/;
// 0 open, 1 a floor, 2 in the way, 3 liquid, 4 a low slab (a floor half a block high), 5 not loaded
function classify(b) {
  if (!b) return 5;
  if (b.isAir) return 0;
  if (b.isLiquid) return 3;
  const id = b.typeId;
  if (PASS.test(id)) return 0;
  if (NO_FLOOR.test(id)) return 2;
  if (id.includes("slab") && !id.includes("double")) {
    try {
      if (b.permutation.getState("minecraft:vertical_half") === "bottom") return 4;
    } catch {}
  }
  return 1;
}

const maps = []; // every walk map there is

/** A walk map of its own: R = how far it reaches from the middle, theSite() = the thing whose entrance is the middle,
 *  mine(def) = is this one of the things its guests go to? */
export function makeGrid(R, theSite, mine) {
  const N = 2 * R + 1;
  let G = null; // { cx, cz, H: Float32Array (the height you stand at; NaN = not on the map), L: Int16Array, ver, cells }
  let dirty = true;
  let making = false;
  let lastMade = -1000;
  let version = 0;
  const fields = new Map(); // "x,z" -> { ver: the map it was made for, F }
  let slowest = 0; // the longest a field took when somebody had to wait for it (ms; tests)

  /** The blocks near the park changed: make the map again soon. */
  function markDirty() {
    dirty = true;
  }
  const gridVersion = () => version;
  const gridReady = () => !!G;

  /** The map's number for a world square, or -1 if it is outside the map. */
  function cellIndex(x, z) {
    if (!G) return -1;
    const ix = x - G.cx + R;
    const iz = z - G.cz + R;
    return ix < 0 || iz < 0 || ix >= N || iz >= N ? -1 : iz * N + ix;
  }
  const onMap = (i) => i >= 0 && !!G && !Number.isNaN(G.H[i]);
  /** The middle of a map square, at standing height. */
  function standAt(i) {
    return { x: G.cx - R + (i % N) + 0.5, y: G.H[i], z: G.cz - R + Math.floor(i / N) + 0.5 };
  }

  /** Squares covered by things (1 = guests can't walk there). */
  function blocked(cx, cz) {
    const B = new Uint8Array(N * N);
    const mark = (r, v) => {
      for (let z = Math.max(r.z0, cz - R); z <= Math.min(r.z1, cz + R); z++)
        for (let x = Math.max(r.x0, cx - R); x <= Math.min(r.x1, cx + R); x++) B[(z - cz + R) * N + (x - cx + R)] = v;
    };
    for (const th of things()) {
      const def = defOf(th);
      if (!def) continue;
      mark(rectOf(th, def), 1);
      for (const [x0, z0, x1, z1] of def.walk ?? []) {
        const a = at(th, x0, 0, z0);
        const b = at(th, x1, 0, z1);
        mark({ x0: Math.min(a.x, b.x), x1: Math.max(a.x, b.x), z0: Math.min(a.z, b.z), z1: Math.max(a.z, b.z) }, 0);
      }
    }
    return B;
  }

  function* makeJob(site) {
    const dim = OW();
    const start = enterOf(site);
    const cx = start.x;
    const cz = start.z;
    const B = blocked(cx, cz);
    const H = new Float32Array(N * N).fill(NaN);
    const L = new Int16Array(N * N).fill(-32768);
    const kinds = new Map();
    const kind = (x, y, z) => {
      const k = (x - cx + R) + N * ((z - cz + R) + N * (y + 128));
      let v = kinds.get(k);
      if (v === undefined) {
        v = classify(blockAt(dim, { x, y, z }));
        kinds.set(k, v);
      }
      return v;
    };
    // -> the height you stand at with your feet in block y, or undefined
    const stand = (x, y, z) => {
      const feet = kind(x, y, z);
      if (feet === 4) return kind(x, y + 1, z) === 0 && kind(x, y + 2, z) === 0 ? y + 0.5 : undefined;
      if (feet !== 0 || kind(x, y + 1, z) !== 0) return undefined;
      const floor = kind(x, y - 1, z);
      return floor === 1 ? y : floor === 4 ? y - 0.5 : undefined;
    };
    // where to begin: the entrance square, or the nearest square you can stand on
    let first = -1;
    search: for (let r = 0; r <= 3; r++)
      for (let dz = -r; dz <= r; dz++)
        for (let dx = -r; dx <= r; dx++) {
          if (Math.max(Math.abs(dx), Math.abs(dz)) !== r) continue;
          for (const dy of [1, 2, 0]) {
            const h = stand(cx + dx, start.y + dy, cz + dz);
            const i = (dz + R) * N + (dx + R);
            if (h === undefined || B[i]) continue;
            H[i] = h;
            L[i] = start.y + dy;
            first = i;
            break search;
          }
        }
    let cells = 0;
    if (first >= 0) {
      const queue = new Int32Array(N * N);
      let qn = 0;
      queue[qn++] = first;
      for (let qi = 0; qi < qn; qi++) {
        const c = queue[qi];
        const ix = c % N;
        const iz = (c - ix) / N;
        const y = L[c];
        cells++;
        for (let k = 0; k < 4; k++) {
          const nx = ix + (k === 0 ? 1 : k === 1 ? -1 : 0);
          const nz = iz + (k === 2 ? 1 : k === 3 ? -1 : 0);
          if (nx < 0 || nz < 0 || nx >= N || nz >= N) continue;
          const n = nz * N + nx;
          if (B[n] || L[n] !== -32768) continue;
          for (const ny of [y, y + 1, y - 1]) {
            const h = stand(cx - R + nx, ny, cz - R + nz);
            if (h === undefined || Math.abs(h - H[c]) > 1.01) continue;
            H[n] = h;
            L[n] = ny;
            queue[qn++] = n;
            break;
          }
        }
        if (qi % 12 === 0) yield;
      }
    }
    // which of STEPS can be taken from each square (one bit for each)
    const W = new Uint8Array(N * N);
    for (let i = 0; i < N * N; i++) {
      if (i % 200 === 0) yield;
      if (L[i] !== -32768) W[i] = stepsFrom(H, i);
    }
    // (if nothing changed the old map is kept)
    const same = G && G.cx === cx && G.cz === cz;
    if (!same || !G.H.every((h, i) => h === H[i] || (h !== h && H[i] !== H[i]))) {
      if (!same) fields.clear();
      G = { cx, cz, H, L, W, cells };
      version++;
    }
    yield* refresh();
  }

  /** Bring the fields up to date with the map, one after another, a little at a time. Until its turn comes guests use
   *  a field of the map before (nextStep only takes steps the new map allows), so nobody has to wait for sixty of them. */
  function* refresh() {
    const goals = [];
    for (const th of things()) {
      const def = defOf(th);
      const e = def && mine(def) && enterOf(th, def);
      if (e && !fields.has(`${e.x},${e.z}`)) goals.push(`${e.x},${e.z}`); // (something new comes first)
    }
    for (const [key, f] of fields) if (f.ver !== version) goals.push(key);
    const made = version;
    for (const key of goals) {
      if (fields.get(key)?.ver === made) continue;
      const goal = cellIndex(...key.split(",").map(Number));
      if (!onMap(goal)) {
        fields.delete(key);
        continue;
      }
      const F = yield* spread(goal);
      if (version !== made) return;
      fields.set(key, { ver: made, F });
      if (dirty) return; // (something was built meanwhile: the map first)
    }
  }

  /** Called every second while the park is running: makes the map again when it is needed. */
  function gridTick() {
    const site = theSite();
    if (!site) {
      G = null;
      return;
    }
    const now = system.currentTick;
    if (making) return;
    const moved = G && (G.cx !== enterOf(site).x || G.cz !== enterOf(site).z);
    if (!G || moved || (dirty && now - lastMade >= 30) || now - lastMade >= 1200) {
      if (moved) G = null;
      dirty = false;
      making = true;
      system.runJob(
        (function* () {
          try {
            yield* makeJob(site);
          } catch (e) {
            console.warn(`[bounce] walk map: ${e}`);
          } finally {
            making = false;
            lastMade = system.currentTick;
          }
        })()
      );
    }
  }

  const OFF = STEPS.map(([dx, dz]) => dx + dz * N);
  /** Can a guest step from map square i to the square (dx, dz) away? -> its number, or -1 */
  function stepTo(H, i, dx, dz) {
    const ix = (i % N) + dx;
    const iz = Math.floor(i / N) + dz;
    if (ix < 0 || iz < 0 || ix >= N || iz >= N) return -1;
    const n = iz * N + ix;
    if (Number.isNaN(H[n]) || Math.abs(H[n] - H[i]) > 1.01) return -1;
    if (dx && dz) {
      // a slanting step: both squares beside it must be free too (no cutting corners through a wall)
      const a = i + dx;
      const b = i + dz * N;
      if (Number.isNaN(H[a]) || Number.isNaN(H[b]) || Math.abs(H[a] - H[i]) > 0.51 || Math.abs(H[b] - H[i]) > 0.51) return -1;
    }
    return n;
  }

  function stepsFrom(H, i) {
    let bits = 0;
    for (let k = 0; k < 8; k++) if (stepTo(H, i, STEPS[k][0], STEPS[k][1]) >= 0) bits |= 1 << k;
    return bits;
  }
  /** Work out the field of a goal square, a part at a time. */
  function* spread(goal) {
    const W = G.W;
    const F = new Uint16Array(N * N).fill(FAR);
    const queue = new Int32Array(N * N);
    let qn = 0;
    F[goal] = 0;
    queue[qn++] = goal;
    for (let qi = 0; qi < qn; qi++) {
      const c = queue[qi];
      const d = F[c] + 1;
      const w = W[c];
      for (let k = 0; k < 8; k++) {
        if (!(w & (1 << k))) continue;
        const n = c + OFF[k];
        if (F[n] <= d) continue;
        F[n] = d;
        queue[qn++] = n;
      }
      if (qi % 500 === 499) yield;
    }
    return F;
  }

  /** How many steps every square is from the world square (x, z). undefined if that square is not on the map. */
  function fieldTo(x, z) {
    const goal = cellIndex(x, z);
    if (!onMap(goal)) return undefined;
    const key = `${x},${z}`;
    const had = fields.get(key);
    if (had) return had.F;
    if (fields.size > 140) fields.clear();
    const t0 = Date.now();
    const work = spread(goal);
    let step = work.next();
    while (!step.done) step = work.next();
    const F = step.value;
    slowest = Math.max(slowest, Date.now() - t0);
    fields.set(key, { ver: version, F });
    return F;
  }

  /** The next square to step to from square i, following a field. -1 = nowhere to go. */
  function nextStep(F, i) {
    let best = -1;
    let low = F[i];
    const w = G.W[i];
    for (let k = 0; k < 8; k++) {
      if (!(w & (1 << k))) continue;
      const n = i + OFF[k];
      if (F[n] >= low) continue;
      // straight steps first when they are as good (it looks calmer)
      low = F[n];
      best = n;
    }
    return best;
  }

  /** The map square nearest to a world point (within r squares), or -1. */
  function nearestCell(x, z, r = 3) {
    const fx = Math.floor(x);
    const fz = Math.floor(z);
    let best = -1;
    let bd = 1e9;
    for (let dz = -r; dz <= r; dz++)
      for (let dx = -r; dx <= r; dx++) {
        const i = cellIndex(fx + dx, fz + dz);
        if (!onMap(i)) continue;
        const d = dx * dx + dz * dz;
        if (d < bd) {
          bd = d;
          best = i;
        }
      }
    return best;
  }

  /** A random square whose number in field F is between lo and hi (or the farthest there is, if none is that far). */
  function cellAtSteps(F, lo, hi) {
    const good = [];
    let far = -1;
    let farD = 0;
    for (let i = 0; i < F.length; i++) {
      const d = F[i];
      if (d === FAR) continue;
      if (d >= lo && d <= hi) good.push(i);
      if (d > farD && d <= hi) {
        farD = d;
        far = i;
      }
    }
    return good.length ? good[Math.floor(Math.random() * good.length)] : far;
  }

  const grid = {
    gridVersion, gridReady, cellIndex, onMap, standAt, gridTick, fieldTo, nextStep, nearestCell, cellAtSteps,
    markDirty,
    /** A block changed at b: is it near enough to matter? */
    touched: (b) => {
      if (G && theSite() && Math.abs(b.x - G.cx) <= R + 1 && Math.abs(b.z - G.cz) <= R + 1) dirty = true;
    },
    about: () => (G ? { cx: G.cx, cz: G.cz, cells: G.cells, ver: version, fields: fields.size, stale: [...fields.values()].filter((f) => f.ver !== version).length, slowest, making } : { making }),
  };
  maps.push(grid);
  return grid;
}

/** The trampoline park's walk map (the winter park has one of its own: winterGrid in guests.js). */
export const waterGrid = makeGrid(PARK.GRID, siteThing, (def) => def.zone !== "winter");
export const gridVersion = waterGrid.gridVersion;
export const gridReady = waterGrid.gridReady;
export const cellIndex = waterGrid.cellIndex;
export const onMap = waterGrid.onMap;
export const standAt = waterGrid.standAt;
export const gridTick = waterGrid.gridTick;
export const fieldTo = waterGrid.fieldTo;
export const nextStep = waterGrid.nextStep;
export const nearestCell = waterGrid.nearestCell;
export const cellAtSteps = waterGrid.cellAtSteps;
/** Blocks changed: make every map again soon. */
export const markDirty = () => maps.forEach((g) => g.markDirty());

// blocks placed or broken by players near a park: make its map again
const changed = (ev) => maps.forEach((g) => g.touched(ev.block.location));
world.afterEvents.playerPlaceBlock.subscribe(changed);
world.afterEvents.playerBreakBlock.subscribe(changed);

addDebug("grid", () => waterGrid.about());
