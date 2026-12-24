// The winter park's land. When the Lodge's kit is used the builders look the place over, make a flat square of it (WINTER.HALF
// blocks each way from the Lodge's entrance, sloped at the edges), cover it with snow and only then build the Lodge.
// When the Lodge is packed up the snow turns back into grass (what was flattened stays flat).
//   saved   state().winter.land = { x, z, y, top, done }, state().winter.melt = { x, z, y }: a game closed in the middle goes on with it.
import { system, world, BlockPermutation, BlockVolume } from "@minecraft/server";
import { OW, actionBar, tell } from "./util.js";
import { WINTER } from "./winter_table.js";
import { saveState } from "./state.js";
import { column, piece, slope, loaded } from "./land.js";
import { markDirty } from "./grid.js";
import { addDebug } from "./commands.js";
import { own, lodge } from "./winter.js";

const H = WINTER.HALF;
const E = WINTER.EDGE;
const SIZE = 25; // the square is done in tiles this big, from the middle outward
let busy = ""; // what the builders are doing
export const winterLandBusy = () => !!busy;

function tiles(p) {
  const out = [];
  for (let x = p.x - H; x <= p.x + H; x += SIZE)
    for (let z = p.z - H; z <= p.z + H; z += SIZE) out.push([x, z, Math.min(x + SIZE - 1, p.x + H), Math.min(z + SIZE - 1, p.z + H)]);
  const far = ([x0, z0, x1, z1]) => Math.max(Math.abs((x0 + x1) / 2 - p.x), Math.abs((z0 + z1) / 2 - p.z));
  return out.sort((a, b) => far(a) - far(b));
}

/** Keep the place loaded while fn works on it, with words for the players. */
async function withLand(p, words, fn) {
  if (busy) throw new Error("the builders are busy already");
  busy = words;
  const tellAll = system.runInterval(() => {
    for (const pl of world.getAllPlayers()) actionBar(pl, `§b§l${words}§r §7(just a moment)`);
  }, 20);
  const R = H + E + 2;
  try {
    OW().runCommand(`tickingarea add ${p.x - R} 0 ${p.z - R} ${p.x + R} 0 ${p.z + R} parksnow`);
    if (!(await loaded(p, 1200, R))) return "That place did not load. Try again in a moment.";
    return await fn();
  } finally {
    system.clearRun(tellAll);
    try {
      OW().runCommand("tickingarea remove parksnow");
    } catch {}
    busy = "";
  }
}

/** Look the place over. -> { why } or { y: the ground's height, top, flat } */
async function look(p) {
  const dim = OW();
  const ys = [];
  const water = [];
  let top = -1000;
  let plain = true;
  let n = 0;
  for (let x = p.x - H - E; x <= p.x + H + E; x += 3) {
    for (let z = p.z - H - E; z <= p.z + H + E; z += 3) {
      const k = column(dim, x, z);
      if (!k) continue;
      n++;
      if (k.built) return { why: "Something is built there already. The winter park needs a place of its own." };
      if (k.wet !== undefined) water.push(k.wet);
      ys.push(k.wet !== undefined ? Math.max(k.wet, k.y) : k.y);
      top = Math.max(top, k.top, k.wet ?? -1000);
      if (k.top !== k.y || k.wet !== undefined) plain = false;
    }
    if (x % 2) await system.waitTicks(1);
  }
  if (!n) return { why: "That place did not load. Try again in a moment." };
  ys.sort((a, b) => a - b);
  water.sort((a, b) => a - b);
  const part = (list, q) => list[Math.min(list.length - 1, Math.floor(list.length * q))];
  if (water.length / n > 0.3) return { why: "There is too much water there. The winter park needs land." };
  if (part(ys, 0.9) - part(ys, 0.1) > 24) return { why: "It is too steep there. Find a flatter place for the winter park." };
  let y = part(ys, 0.5);
  if (water.length) y = Math.max(y, part(water, 0.5) + 1);
  return { y, top, flat: plain && ys[0] === ys[ys.length - 1] };
}

/** Swap one kind of block for another in the square's top layer. */
async function swap(p, from, to) {
  const perm = BlockPermutation.resolve(to);
  for (const [x0, z0, x1, z1] of tiles(p)) {
    OW().fillBlocks(new BlockVolume({ x: x0, y: p.y, z: z0 }, { x: x1, y: p.y, z: z1 }), perm, { blockFilter: { includeTypes: from }, ignoreChunkBoundErrors: true });
    await system.waitTicks(3);
  }
}
const GRASSY = ["minecraft:grass_block", "minecraft:dirt", "minecraft:podzol", "minecraft:mycelium", "minecraft:sand", "minecraft:red_sand", "minecraft:gravel", "minecraft:stone",
  "minecraft:coarse_dirt", "minecraft:moss_block", "minecraft:mud", "minecraft:clay", "minecraft:grass_path"];

/** Make the snowy square round the Lodge's entrance e. -> { why } or { y: the height of its ground } */
export async function makeWinterLand(e) {
  const w = own();
  const p = { x: e.x, z: e.z };
  if (w.land?.done && w.land.x === p.x && w.land.z === p.z) return { y: w.land.y };
  let out;
  const why = await withLand(p, "Snow is on its way...", async () => {
    // (closed in the middle: go on at the height that was chosen then)
    const old = w.land && !w.land.done && w.land.x === p.x && w.land.z === p.z ? w.land : undefined;
    const k = old ?? (await look(p));
    if (k.why) return k.why;
    p.y = k.y;
    w.land = { x: p.x, z: p.z, y: k.y, top: k.top, flat: !!k.flat, done: false };
    w.melt = undefined;
    saveState();
    const q = { ...p, top: k.top };
    if (!k.flat) {
      for (const t of tiles(p)) {
        piece(q, ...t);
        await system.waitTicks(2);
      }
      let n = 0;
      for (let i = 1; i <= E; i++) {
        const r = H + i;
        for (let j = -r; j <= r; j++) {
          slope(q, p.x + j, p.z - r, i);
          slope(q, p.x + j, p.z + r, i);
          if (Math.abs(j) < r) {
            slope(q, p.x - r, p.z + j, i);
            slope(q, p.x + r, p.z + j, i);
          }
          if (++n % 20 === 0) await system.waitTicks(1);
        }
      }
    }
    await swap(p, GRASSY, "minecraft:snow");
    // (nobody stands buried in the new ground)
    for (const pl of world.getAllPlayers()) {
      const l = pl.location;
      if (pl.dimension.id === "minecraft:overworld" && Math.abs(l.x - p.x) <= H + 1 && Math.abs(l.z - p.z) <= H + 1 && l.y < p.y + 1) pl.teleport({ x: l.x, y: p.y + 1, z: l.z });
    }
    w.land.done = true;
    saveState();
    markDirty();
    out = { y: p.y };
    return "";
  });
  return out ?? { why: why || "The builders could not make the snow." };
}

/** The Lodge is gone: grass again. */
export async function meltWinterLand() {
  const w = own();
  const p = w.melt ?? w.land;
  if (!p) return;
  w.melt = { x: p.x, z: p.z, y: p.y };
  w.land = undefined;
  saveState();
  await withLand(p, "The snow is melting...", async () => {
    await swap(p, ["minecraft:snow"], "minecraft:grass_block");
    w.melt = undefined;
    saveState();
    markDirty();
    return "";
  });
}

// a game that was closed while the snow was melting: go on when somebody is there
system.runInterval(() => {
  const w = own();
  if (busy || !w.melt || lodge()) return;
  const near = world.getAllPlayers().some((p) => p.dimension.id === "minecraft:overworld" && Math.abs(p.location.x - w.melt.x) < 200 && Math.abs(p.location.z - w.melt.z) < 200);
  if (near) meltWinterLand().catch((e) => console.warn(`[bounce] melting: ${e}`));
}, 200);

export const sayBusy = (player) => tell(player, "§eThe builders are busy with the snow. Just a moment!");
addDebug("winterland", () => ({ busy, land: own().land ?? null, melt: own().melt ?? null }));
