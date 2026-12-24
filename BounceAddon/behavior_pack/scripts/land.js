// Room to build. When somebody joins a brand-new world for the first time, the builders make a big flat field of
// grass (PARK.LAND blocks each way from its middle), the players start in the middle of it, and the world's spawn
// is moved there. The edges slope up or down into the land around.
//
//   where    round the world's start. If a village (or anything else that was built) is there, or it is mostly sea
//            or steep mountains, the places next to it are looked at too and the best one is taken. Nothing that
//            was built is ever cleared away: if every place has buildings, the land stays as it is.
//   when     only in a world younger than PARK.LAND_NEW ticks with no park in it. An older world is left alone;
//            /scriptevent bounce:land makes the field round the player who asks (not if a park or a building is there).
//   saved    state().land = { x, z, y, done }: a game closed in the middle goes on with it next time.
import { system, world, BlockPermutation, BlockVolume } from "@minecraft/server";
import { OW, blockAt, tell, actionBar, title, sound } from "./util.js";
import { PARK } from "./park_table.js";
import { state, saveState, things } from "./state.js";
import { WINTER } from "./winter_table.js";
import { isSoft } from "./build.js";
import { addCommand, addDebug, addDebugCommand, reply } from "./commands.js";

const FLAT = PARK.LAND; // the field: this many blocks each way from the middle
const EDGE = 7; // rows of slope round it
const HALF = 88; // 11 chunks across are loaded: middle - 88 .. middle + 87
const STEP = 4; // the land is looked at every 4 blocks
const BUILT =
  /planks|stairs|door|fence|_path|hay_block|farmland|(?<!mossy_)cobblestone|wool|bed$|glass|(?<!moss_)carpet|bell|brick|smooth_(?!basalt)|cut_|chiseled|polished|_slab|crafting|furnace|chest|barrel|torch$|lantern|concrete|^(?!minecraft:)/;
const NEXT = [[0, 0], [192, 0], [0, 192], [-192, 0], [0, -192]]; // places to look at (whole chunks apart)

let job; // the promise of the land being made now
let now = ""; // what the builders are doing (tests, and the words players see)
let error = "";
export const landBusy = () => !!job;

const B = (id) => BlockPermutation.resolve(id);
const middle = (n) => Math.floor(n / 16) * 16 + 8; // (a chunk's middle, so the loaded square is whole chunks)

// ------------------------------------------------------------------------------- loading
// (a ticking area may be 100 chunks at most, so the 121 chunks are two of them)
const halves = (c) => [
  [c.x - HALF, c.z - HALF, c.x + HALF - 1, c.z + 7],
  [c.x - HALF, c.z + 8, c.x + HALF - 1, c.z + HALF - 1],
];
function hold(c, name) {
  halves(c).forEach(([x0, z0, x1, z1], i) => OW().runCommand(`tickingarea add ${x0} 0 ${z0} ${x1} 0 ${z1} ${name}${i}`));
}
function letGo(name) {
  for (const i of [0, 1]) {
    try {
      OW().runCommand(`tickingarea remove ${name}${i}`);
    } catch {}
  }
}
/** Wait until every chunk is there. (One still being made answers with air all the way down: look for its floor.) */
export async function loaded(c, ticks = 2400, HALF = 88) {
  const dim = OW();
  const y = dim.heightRange.min;
  let left = [];
  for (let x = c.x - HALF; x < c.x + HALF; x += 16) for (let z = c.z - HALF; z < c.z + HALF; z += 16) left.push({ x: Math.min(x + 8, c.x + HALF - 1), y, z: Math.min(z + 8, c.z + HALF - 1) });
  const end = system.currentTick + ticks;
  while (left.length && system.currentTick < end) {
    left = left.filter((p) => blockAt(dim, p)?.isAir !== false);
    if (left.length) await system.waitTicks(5);
  }
  return !left.length;
}

/** While somebody is near the park all of it stays loaded, however far off its other end is (or guests and rides
 *  there would stop). site: the square in the middle of the park, or undefined when everybody has gone. */
export function keepPark(site) {
  const s = state();
  const want = site ? `${site.x},${site.z}` : "";
  if ((s.area ?? "") === want) return;
  if (s.area) letGo("bounceopen");
  s.area = want;
  saveState();
  if (!site) return;
  const R = PARK.GRID;
  const cut = middle(site.z) + 7;
  const area = (z0, z1, i) => OW().runCommand(`tickingarea add ${site.x - R} 0 ${z0} ${site.x + R} 0 ${z1} bounceopen${i}`).successCount;
  if (!area(site.z - R, cut, 0) || !area(cut + 1, site.z + R, 1)) console.warn("[bounce] no ticking area left: the far end of the park may stand still");
}

/** The same for the winter park (one area is enough). site: the Lodge's entrance, or undefined. */
export function keepWinter(site) {
  const w = state().winter;
  const want = site ? `${site.x},${site.z}` : "";
  if ((w?.area ?? "") === want) return;
  if (w.area) {
    try {
      OW().runCommand("tickingarea remove bouncewinter");
    } catch {}
  }
  w.area = want;
  saveState();
  if (!site) return;
  const R = WINTER.GRID;
  if (!OW().runCommand(`tickingarea add ${site.x - R} 0 ${site.z - R} ${site.x + R} 0 ${site.z + R} bouncewinter`).successCount) console.warn("[bounce] no ticking area left for the winter park");
}

// ------------------------------------------------------------------------------- looking
/** The ground of one column: { top: the highest block's y, y: the ground's y, wet: the water's top y, built } */
export function column(dim, x, z) {
  let b;
  try {
    b = dim.getTopmostBlock({ x, z });
  } catch {}
  if (!b) return undefined;
  const top = b.location.y;
  let built = BUILT.test(b.typeId);
  let wet;
  try {
    let w = b.above();
    if (w?.isLiquid) {
      while (w?.isLiquid) {
        wet = w.location.y;
        w = w.above();
      }
    }
    for (let i = 0; i < 48 && b && isSoft(b); i++) {
      if (b.isLiquid && wet === undefined) wet = b.location.y;
      b = b.below();
    }
  } catch {}
  if (!b) return undefined;
  if (BUILT.test(b.typeId)) built = true;
  return { top, y: b.location.y, wet, built };
}
const at = (list, part) => list[Math.min(list.length - 1, Math.floor(list.length * part))];

/** Look a place over. -> { x, z, y (the field's height), top, built, wet, steep, flat } */
async function look(c) {
  const dim = OW();
  const ys = [];
  const water = [];
  let built = 0;
  let top = -1000;
  let n = 0;
  let plain = true;
  for (let x = c.x - HALF; x < c.x + HALF; x += STEP) {
    for (let z = c.z - HALF; z < c.z + HALF; z += STEP) {
      const k = column(dim, x, z);
      if (!k) continue;
      n++;
      if (k.built) built++;
      if (k.wet !== undefined) water.push(k.wet);
      ys.push(k.wet !== undefined ? Math.max(k.wet, k.y) : k.y);
      top = Math.max(top, k.top, k.wet ?? -1000);
      if (k.top !== k.y || k.wet !== undefined) plain = false;
    }
    await system.waitTicks(1);
  }
  if (!n) return undefined;
  ys.sort((a, b) => a - b);
  water.sort((a, b) => a - b);
  let y = at(ys, 0.5);
  if (water.length) y = Math.max(y, at(water, 0.5) + 1); // (never lower than the sea beside it)
  return { ...c, y, top, built, wet: water.length / n, steep: at(ys, 0.9) - at(ys, 0.1), flat: plain && ys[0] === ys[ys.length - 1] };
}

// ------------------------------------------------------------------------------- making the field
export function fill(x0, y0, z0, x1, y1, z1, id) {
  if (y1 < y0) return;
  const tall = Math.max(1, Math.floor(32768 / ((x1 - x0 + 1) * (z1 - z0 + 1)))); // (32768 blocks at a time at most)
  for (let y = y0; y <= y1; y += tall) OW().fillBlocks(new BlockVolume({ x: x0, y, z: z0 }, { x: x1, y: Math.min(y1, y + tall - 1), z: z1 }), B(id));
}
/** One piece of the field: grass on dirt on stone, and open sky above. */
export function piece(p, x0, z0, x1, z1) {
  const low = OW().heightRange.min + 1;
  fill(x0, p.y + 1, z0, x1, p.top + 12, z1, "minecraft:air");
  fill(x0, Math.max(low, p.y - 7), z0, x1, p.y - 4, z1, "minecraft:stone");
  fill(x0, Math.max(low, p.y - 3), z0, x1, p.y - 1, z1, "minecraft:dirt");
  fill(x0, p.y, z0, x1, p.y, z1, "minecraft:grass_block");
}
/** One column of the slope, k rows outside the field: at most k blocks higher or lower than it. */
export function slope(p, x, z, k) {
  const dim = OW();
  const c = column(dim, x, z);
  if (!c) return;
  if (c.top > p.y + k) fill(x, p.y + k + 1, z, x, c.top, z, "minecraft:air");
  if (c.y > p.y + k) dim.getBlock({ x, y: p.y + k, z })?.setPermutation(B("minecraft:grass_block"));
  else if (c.y < p.y - k) {
    fill(x, Math.max(c.y + 1, p.y - k - 40), z, x, p.y - k - 1, z, "minecraft:dirt");
    dim.getBlock({ x, y: p.y - k, z })?.setPermutation(B("minecraft:grass_block"));
  }
}
const inside = (p, l, grow = 0) => Math.abs(l.x - p.x) <= FLAT + EDGE + grow && Math.abs(l.z - p.z) <= FLAT + EDGE + grow;

/** Everybody waits in the middle, on the first finished piece. */
function gather(p) {
  for (const pl of world.getAllPlayers()) {
    try {
      pl.addEffect("resistance", 100, { amplifier: 255, showParticles: false }); // (moved in the middle of a fall: no harm done)
      pl.teleport({ x: p.x + 0.5, y: p.y + 1, z: p.z + 0.5 }, { dimension: OW() });
    } catch {}
  }
}
/** Animals that were on the land stand on the new grass (not buried in it, and no long fall). */
function animals(p) {
  for (const e of OW().getEntities()) {
    try {
      const l = e.location;
      if (e.typeId === "minecraft:player") continue;
      if (e.typeId === "minecraft:item") {
        if (inside(p, l, 3)) e.remove(); // (seeds and saplings of the plants that were cleared)
      } else if (inside(p, l, -EDGE) && l.y > p.y - 8 && Math.abs(l.y - p.y - 1) > 0.6) e.teleport({ x: l.x, y: p.y + 1, z: l.z });
    } catch {}
  }
}

async function make(p) {
  now = "making the field";
  const size = 23;
  const tiles = [];
  for (let x = p.x - FLAT; x <= p.x + FLAT; x += size)
    for (let z = p.z - FLAT; z <= p.z + FLAT; z += size) {
      const t = [x, z, Math.min(x + size - 1, p.x + FLAT), Math.min(z + size - 1, p.z + FLAT)];
      tiles.push([Math.max(Math.abs((t[0] + t[2]) / 2 - p.x), Math.abs((t[1] + t[3]) / 2 - p.z)), t]);
    }
  tiles.sort((a, b) => a[0] - b[0]); // from the middle outward
  for (let i = 0; i < tiles.length; i++) {
    piece(p, ...tiles[i][1]);
    if (i === 0) gather(p);
    if (i % 4 === 3) animals(p);
    await system.waitTicks(2);
  }
  now = "making the slopes";
  let n = 0;
  for (let k = 1; k <= EDGE; k++) {
    const r = FLAT + k;
    for (let i = -r; i <= r; i++) {
      slope(p, p.x + i, p.z - r, k);
      slope(p, p.x + i, p.z + r, k);
      if (Math.abs(i) < r) {
        slope(p, p.x - r, p.z + i, k);
        slope(p, p.x + r, p.z + i, k);
      }
      if (++n % 24 === 0) await system.waitTicks(1);
    }
  }
  animals(p);
  await system.waitTicks(40); // (what was still popping off)
  animals(p);
}

async function work(from, moveOn) {
  const s = state();
  const words = system.runInterval(() => {
    for (const pl of world.getAllPlayers()) actionBar(pl, "§b§lGetting your land ready...§r §7(just a moment)");
  }, 20);
  const held = [];
  try {
    let best;
    if (s.land && !s.land.done) {
      // the game was closed in the middle: go on with the same place
      best = { ...s.land };
      now = "loading";
      hold(best, "parkland");
      held.push("parkland");
      if (!(await loaded(best))) return "the land did not load";
    } else {
      const c0 = { x: middle(from.x), z: middle(from.z) };
      const good = (p) => !p.built && p.wet <= 0.3 && p.steep <= 20;
      const bad = (p) => p.wet * 40 + p.steep;
      for (let i = 0; i < (moveOn ? NEXT.length : 1); i++) {
        const c = { x: c0.x + NEXT[i][0], z: c0.z + NEXT[i][1] };
        const name = `parkland${"abcde"[i]}`;
        now = `loading place ${i + 1}`;
        hold(c, name);
        held.push(name);
        const ok = await loaded(c);
        now = `looking at place ${i + 1}`;
        const p = ok ? await look(c) : undefined;
        if (p) Object.assign(p, { name, first: i === 0 });
        if (p && !p.built && (!best || good(p) || bad(p) < bad(best))) best = p;
        // (keep only the best place loaded)
        for (const h of [...held]) {
          if (h === best?.name) continue;
          letGo(h);
          held.splice(held.indexOf(h), 1);
        }
        if (best && good(best)) break;
      }
      if (!best) return "there are buildings here";
    }
    if (moveOn && !s.land && things().length) {
      // (somebody built while the builders were looking, with a test command: the park stays, nobody is moved)
      s.land = { x: middle(from.x), z: middle(from.z), y: Math.floor(from.y) - 1, done: true, was: "built" };
      saveState();
      return "";
    }
    if (best.flat) {
      s.land = { x: best.x, z: best.z, y: best.y, done: true, was: "flat" };
      saveState();
      if (!best.first) {
        // (buildings at the start: begin next to them)
        world.setDefaultSpawnLocation({ x: best.x, y: best.y + 1, z: best.z });
        gather(best);
      }
      return ""; // (a flat world has all the room there is)
    }
    s.land = { x: best.x, z: best.z, y: best.y, top: best.top, done: false };
    saveState();
    await make(best);
    world.setDefaultSpawnLocation({ x: best.x, y: best.y + 1, z: best.z });
    s.land = { x: best.x, z: best.z, y: best.y, done: true };
    saveState();
    gather(best);
    for (const pl of world.getAllPlayers()) {
      title(pl, "§aYour land is ready!", "§fSo much room for a trampoline park", 60);
      sound(pl, "random.levelup", undefined, { volume: 0.6 });
    }
    return "";
  } finally {
    system.clearRun(words);
    for (const h of held) letGo(h);
    now = "";
  }
}

function start(from, moveOn) {
  error = "";
  job ??= work(from, moveOn)
    .catch((e) => {
      console.warn(`[bounce] land: ${e}`);
      return `${e}`;
    })
    .then((why) => {
      error = why;
      job = undefined;
      return why;
    });
  return job;
}

/** A player's first time here: make the land if this is a new world. Resolves when there is nothing left to wait for. */
export async function newWorldLand(player) {
  if (job) return void (await job);
  const s = state();
  const goOn = s.land && !s.land.done;
  if (!goOn && (s.land || s.kits || things().length || world.getAbsoluteTime() > PARK.LAND_NEW)) return;
  if (player.dimension.id !== "minecraft:overworld") return;
  await start(player.location, true);
}

// ------------------------------------------------------------------------------- cheats and tests
addCommand("land", async (player) => {
  if (!player) return;
  if (job) return tell(player, "§eThe builders are already at work.");
  if (things().length) return tell(player, "§cYou already have a park. Its land stays as it is.");
  state().land = undefined;
  const why = await start(player.location, false);
  if (why && player.isValid) tell(player, `§cThe land stays as it is: ${why}.`);
});
addDebug("land", () => ({ busy: !!job, now, error, land: state().land ?? null, age: world.getAbsoluteTime() }));
addDebugCommand("column", (player, words) => reply(column(OW(), Number(words[0]), Number(words[1]))));
