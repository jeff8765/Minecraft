// The habitat's map and its blocks. Rooms stand on a grid of cells, 16 blocks apart and 10 blocks per floor; tubes join them.
//
// A room has a hatch in the middle of each wall and one in its roof (hamster:port, the green plus). Tap a hatch: a tube is built outward from
// it. The tube ends in a hatch too: tap that one, and a room is built there. If there is a room already, the tube joins the two at once.
// A tube from a wall can also be a spiral: then it leads to the next cell one floor up or down.
// A room right above another one has a hatch in its floor as well: it joins the two with the same ladder tube, from above.
// The first room has its front door on side home.front; nothing can be built in front of the door (robbers and guests come that way).
import { system, world, BlockPermutation, BlockVolume } from "@minecraft/server";
import { OW, blockAt, sound, particle } from "./util.js";
import { RULES, PALETTE, ROOMS, TUBES, GROW, DOORS, SPIRAL, HALL, TOYS } from "./table.js";
import { state, saveState, saveMap } from "./state.js";
import { addDebugCommand, reply } from "./commands.js";

export const ROOM = Object.fromEntries([...ROOMS, HALL].map((r) => [r.key, r])); // (the Grand Playroom is a room, too: a big one under the first)
export const TOY = Object.fromEntries(TOYS.map((t) => [t.key, t]));
export const TUBE = Object.fromEntries(TUBES.map((t) => [t.key, t]));
export const SIDES = [[0, 0, -1], [1, 0, 0], [0, 0, 1], [-1, 0, 0], [0, 1, 0]];
export const back = (d) => (d + 2) % 4;
const { STEP, UP, SIZE, HIGH, REACH, LEVELS } = RULES;
const MID = 5; // the middle of a wall
const GAP = STEP - SIZE;

const PLANT = /log$|leaves|_wood$|grass$|fern|flower|bush|vine|mushroom|bamboo|cactus|sugar_cane|reeds|snow_layer|sapling|propagule|azalea|dandelion|poppy|orchid|allium|tulip|daisy|cornflower|lily_of_the_valley|rose|peony|lilac|sunflower|berry|pumpkin|melon|bee_nest|moss_carpet|petals|leaf_litter|cocoa|hanging_roots|torchflower|pitcher|lichen|wildflowers|web|seagrass|kelp|waterlily|lily_pad/;
const GROUND = /dirt|grass_block|podzol|mycelium|sand$|sandstone$|gravel|clay|stone$|andesite|diorite|granite|deepslate|tuff|calcite|terracotta|mud$|moss_block|snow$|ice$|_ore|basalt|grass_path|farmland/;
/** Air, water or a plant: nothing that matters is lost by building over it. */
export const isSoft = (b) => b.isAir || b.isLiquid || PLANT.test(b.typeId);
const isNatural = (b) => isSoft(b) || /dripstone|obsidian|amethyst|magma|sculk|basalt|glowstone/.test(b.typeId) || (GROUND.test(b.typeId) && !/polished|smooth|cut_|chiseled|brick|slab|stairs|wall|cobble/.test(b.typeId)) || /bedrock/.test(b.typeId);

// ------------------------------------------------------------------------------- the map
export const same = (a, b) => a[0] === b[0] && a[1] === b[1] && a[2] === b[2];
export const step = (c, d) => [c[0] + SIDES[d][0], c[1] + SIDES[d][1], c[2] + SIDES[d][2]];
// (rooms and tubes by cell and by number, so that a habitat of hundreds of rooms is quick to look through; made again when one is added)
const book = { rooms: new Map(), ids: new Map(), tubes: new Map(), n: -1, m: -1 };
function index() {
  const s = state();
  if (book.n === s.rooms.length && book.m === s.tubes.length) return book;
  Object.assign(book, { n: s.rooms.length, m: s.tubes.length });
  for (const map of [book.rooms, book.ids, book.tubes]) map.clear();
  for (const r of s.rooms) book.rooms.set(`${r.c}`, r), book.ids.set(r.id, r);
  for (const t of s.tubes) book.tubes.set(`${t.a}/${t.d}`, t), book.tubes.set(`${headOf(t)}/${t.d === 4 ? 5 : back(t.d)}`, t);
  return book;
}
export const roomAt = (c) => index().rooms.get(`${c}`);
export const roomById = (id) => index().ids.get(id);
export const homeRoom = () => state().rooms[0];
/** The world square of a cell's corner (its floor). */
export function corner(c) {
  const h = state().home;
  return { x: h.x + c[0] * STEP, y: h.y + c[1] * UP, z: h.z + c[2] * STEP };
}
/** The cell a tube was built toward. (a spiral tube, s = 1 or -1, goes to the next cell AND a floor up or down) */
const headOf = (t) => {
  const n = step(t.a, t.d);
  return t.s ? [n[0], n[1] + t.s, n[2]] : n;
};
/** The tube that leaves cell c on side d (built from either end). d 5 = down */
export const tubeAt = (c, d) => index().tubes.get(`${c}/${d}`);
/** The cell a tube leads to, seen from cell c. */
export const farEnd = (t, c) => (same(t.a, c) ? headOf(t) : t.a);
/** Is this cell in front of the front door? (nothing is built there) */
function frontYard(c) {
  const [dx, , dz] = SIDES[state().home.front];
  return c[1] === 0 && (dx ? c[2] === 0 && c[0] * dx > 0 : c[0] === 0 && c[2] * dz > 0);
}
const inReach = (c) => corner(c).y + UP < OW().heightRange.max && Math.abs(c[0]) <= REACH && Math.abs(c[2]) <= REACH && c[1] >= 0 && c[1] < LEVELS;

// ---- the Grand Playroom: a hall at cell [0, -1, 0], wider than its cell
export const hallRoom = () => roomAt([0, -1, 0]);
function inHall(p) {
  if (!hallRoom()) return false;
  const o = corner([0, -1, 0]);
  const [x0, z0, x1, z1, high] = HALL.box;
  return p.x >= o.x + x0 && p.x < o.x + x1 + 1 && p.z >= o.z + z0 && p.z < o.z + z1 + 1 && p.y >= o.y && p.y < o.y + high;
}
/** What every pay-day brings from one room, its toys included. */
export const roomPay = (r) => ROOM[r.kind].pay + (r.toys ?? []).reduce((n, t) => n + TOY[t.key].pay, 0);

/** The room a place is in (undefined: not in a room). */
export function roomHere(p) {
  if (!state().home) return undefined;
  const h = state().home;
  if (inHall(p)) return hallRoom();
  const c = [Math.floor((p.x - h.x) / STEP), Math.floor((p.y - h.y) / UP), Math.floor((p.z - h.z) / STEP)];
  const o = corner(c);
  return p.x - o.x < SIZE && p.z - o.z < SIZE && p.y - o.y < HIGH ? roomAt(c) : undefined;
}

// ------------------------------------------------------------------------------- setting blocks
const perms = new Map();
export function perm(spec) {
  const key = typeof spec === "string" ? spec : JSON.stringify(spec);
  let p = perms.get(key);
  if (!p) {
    const id = spec.id ?? spec;
    try {
      p = BlockPermutation.resolve(id, spec.st);
    } catch (e) {
      console.warn(`[hamster] no block ${key}: ${e}`);
      p = BlockPermutation.resolve("minecraft:glass");
    }
    perms.set(key, p);
  }
  return p;
}
const M = (id) => (id.includes(":") ? id : `minecraft:${id}`);
export function fill(id, x0, y0, z0, x1 = x0, y1 = y0, z1 = z0) {
  const p = typeof id === "string" ? perm(M(id)) : perm(id);
  const lo = { x: Math.min(x0, x1), y: Math.min(y0, y1), z: Math.min(z0, z1) };
  const hi = { x: Math.max(x0, x1), y: Math.max(y0, y1), z: Math.max(z0, z1) };
  if (lo.x === hi.x && lo.y === hi.y && lo.z === hi.z) OW().getBlock(lo)?.setPermutation(p);
  else OW().fillBlocks(new BlockVolume(lo, hi), p);
}
const LADDER = { id: "minecraft:ladder", st: { facing_direction: 4 } };

/** A place at a wall: how far out from the wall's block (0 = in the wall), how far along it (0..10), how high. */
function wallAt(o, d, out, along, y) {
  if (d === 0) return [o.x + along, o.y + y, o.z - out];
  if (d === 2) return [o.x + along, o.y + y, o.z + SIZE - 1 + out];
  if (d === 1) return [o.x + SIZE - 1 + out, o.y + y, o.z + along];
  return [o.x - out, o.y + y, o.z + along];
}
const fillWall = (id, o, d, out0, a0, y0, out1, a1, y1) => fill(id, ...wallAt(o, d, out0, a0, y0), ...wallAt(o, d, out1, a1, y1));

/** Open or close a room's walls, its roof and floor, as its tubes ask for. */
export function refreshRoom(r) {
  const o = corner(r.c);
  const big = !!ROOM[r.kind].box; // (no hatches in the walls of the hall)
  const color = `${ROOM[r.kind].color}_concrete`;
  for (let d = 0; d < 4 && !big; d++) {
    const door = r.kind === "home" && same(r.c, [0, 0, 0]) && d === state().home.front;
    if (door) {
      // the front door: a golden arch, a path, a sign
      fillWall("gold_block", o, d, 0, 3, 1, 0, 7, 4);
      fillWall("air", o, d, 0, 4, 1, 0, 6, 3);
      fillWall(DOORS[state().door - 1]?.block ?? "gold_block", o, d, 0, MID, 4, 0, MID, 4);
      fillWall("air", o, d, 1, 3, 1, GAP, 7, 5);
      fillWall("orange_concrete", o, d, 1, 4, 0, GAP, 6, 0);
      try {
        const at = wallAt(o, d, 1, MID, 4);
        fill({ id: "minecraft:wall_sign", st: { facing_direction: [2, 5, 3, 4][d] } }, ...at);
        OW().getBlock({ x: at[0], y: at[1], z: at[2] })?.getComponent("minecraft:sign")?.setText("§lHamster\n§lHabitat");
      } catch {}
    } else if (tubeAt(r.c, d)) fillWall("air", o, d, 0, 4, 1, 0, 6, 3);
    else {
      fillWall(`${ROOM[r.kind].color}_stained_glass`, o, d, 0, 4, 1, 0, 6, 3);
      fillWall("hamster:port", o, d, 0, MID, 2, 0, MID, 2);
    }
  }
  // the ladder's corner: up through the roof, and down through the floor
  const up = tubeAt(r.c, 4);
  const down = tubeAt(r.c, 5);
  const [x, z] = [o.x + 9, o.z + 8];
  if (up) {
    fill(color, x + 1, o.y + 1, z, x + 1, o.y + 6, z + 1);
    fill(LADDER, x, o.y + 1, z, x, o.y + 6, z + 1);
  } else fill("hamster:port", x, o.y + 6, z);
  if (down) {
    fill(color, x + 1, o.y, z, x + 1, o.y, z + 1);
    fill(LADDER, x, o.y, z, x, o.y, z + 1);
  } else if (hasBelow(r)) fill("hamster:port", x, o.y, z);
}
/** Is there a room right under this one? (not the Grand Playroom: that one always has its ladder) */
const hasBelow = (r) => r.c[1] > 0 && !!roomAt([r.c[0], r.c[1] - 1, r.c[2]]);

// A spiral tube is a tower in the gap between two rooms, one of them a floor higher: 5 x 5, a lamp post in the middle, and a ramp of slabs
// that winds down round it, half a block a step. All of it is counted from the TOP room's side: out 1..5, along 3..7, y 4..-10.
const RING = [[2, 5], [2, 6], [3, 6], [4, 6], [4, 5], [4, 4], [3, 4], [2, 4]];
const TURNS = UP * 2; // steps from the top (at the upper room's opening) to the bottom (at the lower room's)
/** A tube's floor or its slabs: one kind for all of it, or a list to go through. */
const nth = (one, i) => (Array.isArray(one) ? one[i % one.length] : one);
/** -> the top cell, and the side of it the tower is on */
const topOf = (t) => (t.s < 0 ? { c: t.a, d: t.d } : { c: headOf(t), d: back(t.d) });
function putSpiral(t) {
  const kind = TUBE[t.kind];
  const top = topOf(t);
  const o = corner(top.c);
  const end = roomAt(headOf(t));
  for (let y = 4; y >= -UP; y--) {
    fillWall(y === -UP ? nth(kind.floor, 0) : kind.glass[(4 - y) % GAP], o, top.d, 1, 3, y, GAP, 7, y);
    if (y > -UP && y < 4) fillWall("air", o, top.d, 2, 4, y, 4, 6, y);
  }
  fillWall("sea_lantern", o, top.d, 3, MID, -UP + 1, 3, MID, 3);
  for (let i = 0; i <= TURNS; i++) {
    const [out, along] = RING[i % 8];
    fillWall({ id: M(nth(kind.slab, i)), st: { "minecraft:vertical_half": i % 2 ? "bottom" : "top" } }, o, top.d, out, along, -Math.floor(i / 2), out, along, -Math.floor(i / 2));
  }
  fillWall(nth(kind.floor, 0), o, top.d, 1, 4, 0, 1, 6, 0);
  fillWall("air", o, top.d, 1, 4, 1, 1, 6, 3);
  fillWall("air", o, top.d, GAP, 4, 1 - UP, GAP, 6, 3 - UP);
  if (end) return;
  const [out, y] = t.s < 0 ? [GAP, -UP] : [1, 0];
  fillWall(kind.glass[0], o, top.d, out, 4, y + 1, out, 6, y + 3);
  fillWall("hamster:port", o, top.d, out, MID, y + 2, out, MID, y + 2);
}
/** The middle of every step of a spiral tube, from the top down (or from the bottom up). */
function spiralSteps(t, down) {
  const top = topOf(t);
  const o = corner(top.c);
  const at = (out, along, y) => {
    const [x, , z] = wallAt(o, top.d, out, along, 0);
    return { x: x + 0.5, y: o.y + y, z: z + 0.5 };
  };
  const out = [at(0, MID, 1)];
  for (let i = 0; i <= TURNS; i++) out.push(at(...RING[i % 8], 1 - i / 2));
  out.push(at(GAP + 1, MID, 1 - UP));
  return down ? out : out.reverse();
}
/** Where a spiral tube stands: [x0, y0, z0, x1, y1, z1]. */
function towerBox(t) {
  const top = topOf(t);
  const o = corner(top.c);
  const a = wallAt(o, top.d, 1, 3, -UP);
  const b = wallAt(o, top.d, GAP, 7, 4);
  return [Math.min(a[0], b[0]), a[1], Math.min(a[2], b[2]), Math.max(a[0], b[0]), b[1], Math.max(a[2], b[2])];
}
/** Does a tube between these cells need the same gap as this one? */
function sameGap(t, u) {
  if (t.d > 3 || u.d > 3 || t.d % 2 !== u.d % 2) return false;
  const [a, b, c, d] = [t.a, headOf(t), u.a, headOf(u)];
  const flat = (p, q) => p[0] === q[0] && p[2] === q[2];
  if (!((flat(a, c) && flat(b, d)) || (flat(a, d) && flat(b, c)))) return false;
  return Math.max(Math.min(a[1], b[1]), Math.min(c[1], d[1])) <= Math.min(Math.max(a[1], b[1]), Math.max(c[1], d[1]));
}

function putTube(t) {
  if (t.s) return putSpiral(t);
  const kind = TUBE[t.kind];
  const o = corner(t.a);
  const end = roomAt(step(t.a, t.d));
  if (t.d === 4) {
    const [x, z] = [o.x + 9, o.z + 8];
    for (let i = 0; i < UP - HIGH; i++) {
      const y = o.y + HIGH + i;
      fill(kind.glass[i], x - 1, y, z - 1, x + 1, y, z + 2);
      fill(`${ROOM[roomAt(t.a).kind].color}_concrete`, x + 1, y, z, x + 1, y, z + 1);
      fill(LADDER, x, y, z, x, y, z + 1);
    }
    if (!end) fill("hamster:port", x, o.y + UP, z, x, o.y + UP, z + 1);
    return;
  }
  for (let i = 1; i <= GAP; i++) {
    const glass = kind.glass[i - 1];
    fillWall(nth(kind.floor, i - 1), o, t.d, i, 4, 0, i, 6, 0);
    fillWall(glass, o, t.d, i, 3, 1, i, 7, 3);
    fillWall(glass, o, t.d, i, 4, 4, i, 6, 4);
    fillWall("air", o, t.d, i, 4, 1, i, 6, 3);
  }
  if (!end) {
    fillWall(kind.glass[GAP - 1], o, t.d, GAP, 4, 1, GAP, 6, 3);
    fillWall("hamster:port", o, t.d, GAP, MID, 2, GAP, MID, 2);
  }
}

export const onPut = []; // other files: fn(room), when its blocks have been put there (or mended)
const jobs = new Set(); // rooms being built now
export const isBusy = () => jobs.size > 0;

/** Build a room block by block, from the floor up. now = all in one tick; mend = leave what players put in it */
async function putRoom(r, now = false, mend = false) {
  jobs.add(r.id);
  try {
    const def = ROOM[r.kind];
    const o = corner(r.c);
    const [bx0, bz0, bx1, bz1, high] = def.box ?? [0, 0, SIZE - 1, SIZE - 1, HIGH];
    for (let y = 0; y < high; y++) {
      if (y > 0 && !mend) fill("air", o.x + bx0, o.y + y, o.z + bz0, o.x + bx1, o.y + y, o.z + bz1);
      for (const [p, x0, y0, z0, x1, y1, z1] of def.blocks) if (y0 <= y && y1 >= y) fill(PALETTE[p], o.x + x0, o.y + y, o.z + z0, o.x + x1, o.y + y, o.z + z1);
      if (now) continue;
      const at = { x: o.x + 5.5, y: o.y + y + 0.5, z: o.z + 5.5 };
      sound(OW(), "use.wood", at, { volume: 1, pitch: 0.8 + y * 0.1 });
      for (const [dx, dz] of [[-6, -6], [6, -6], [-6, 6], [6, 6]]) particle(OW(), "minecraft:villager_happy", { x: at.x + dx, y: at.y, z: at.z + dz });
      await system.waitTicks(3);
    }
    if (!def.box) legs(r);
    refreshRoom(r);
    onPut.forEach((fn) => fn(r));
    r.bowls.forEach((_, i) => showBowl(r, i));
    r.grown.forEach((_, i) => showGrow(r, i));
  } catch (e) {
    console.warn(`[hamster] room ${r.id}: ${e}`);
  } finally {
    jobs.delete(r.id);
  }
}
/** A room over a hole or a slope stands on four legs. */
function legs(r) {
  if (r.c[1] > 0 && roomAt([r.c[0], r.c[1] - 1, r.c[2]])) return;
  const o = corner(r.c);
  const low = OW().heightRange.min;
  for (const [x, z] of [[0, 0], [10, 0], [0, 10], [10, 10]]) {
    for (let y = o.y - 1; y > Math.max(low, o.y - 50); y--) {
      const b = blockAt(OW(), { x: o.x + x, y, z: o.z + z });
      if (!b || !isSoft(b)) break;
      b.setPermutation(perm(`minecraft:${ROOM[r.kind].color}_concrete`));
    }
  }
}

// ------------------------------------------------------------------------------- bowls and things that grow
export const spotOf = (r, at) => {
  const o = corner(r.c);
  return { x: o.x + at[0], y: o.y + at[1], z: o.z + at[2] };
};
export function showBowl(r, i) {
  const n = r.bowls[i].length;
  const p = spotOf(r, ROOM[r.kind].bowls[i].at);
  try {
    fill(n === 0 ? "hamster:bowl" : n < RULES.BOWL * 0.6 ? "hamster:bowl_some" : "hamster:bowl_full", p.x, p.y, p.z);
  } catch {}
}
export function showGrow(r, i) {
  const g = ROOM[r.kind].grow[i];
  const p = spotOf(r, g.at);
  const name = `hamster:${GROW[g.what]}${r.grown[i] <= 0 ? "_ripe" : ""}`;
  try {
    fill(g.what === "cheese" ? { id: name, st: { "minecraft:cardinal_direction": g.side ?? "south" } } : name, p.x, p.y, p.z);
  } catch {}
}

// ------------------------------------------------------------------------------- may it be built?
/** Something somebody built in this box? -> its name, "" (free) or undefined (not loaded) */
function inTheWay(x0, y0, z0, x1, y1, z1, own) {
  for (let x = x0; x <= x1; x++)
    for (let z = z0; z <= z1; z++)
      for (let y = y0; y <= y1; y++) {
        const b = blockAt(OW(), { x, y, z });
        if (!b) return undefined;
        if (!isNatural(b) && !own?.(x, y, z)) return b.typeId.replace(/^[a-z_]+:/, "").replace(/_/g, " ");
      }
  return "";
}
const wayWords = (way) => (way === undefined ? "That place isn't loaded yet. Go a little closer." : way ? `Something is in the way: ${way}.` : "");

/** Why no room can be there ("" = it can). */
export function whyNoRoom(c) {
  if (!inReach(c)) return "That is too far from your first room.";
  if (frontYard(c)) return "That would block the way to the front door.";
  if (roomAt(c)) return "There is a room already.";
  const o = corner(c);
  // (the tubes that end here poke into nothing; legs of rooms above are ours)
  return wayWords(inTheWay(o.x, o.y + 1, o.z, o.x + SIZE - 1, o.y + HIGH - 1, o.z + SIZE - 1, (x, y, z) => ours({ x, y, z })));
}
/** s: 0 = straight, 1 = a spiral going up, -1 = a spiral going down */
export function whyNoTube(c, d, s = 0) {
  const t = { a: c, d, s };
  const to = headOf(t);
  if (tubeAt(c, d)) return "There is a tube already.";
  if (s && d > 3) return "A spiral starts at a hatch in a wall.";
  if (s < 0 && c[1] === 0) return "You are on the ground floor already. From here a spiral can only go UP.";
  if (s > 0 && c[1] === LEVELS - 1) return "Your habitat can't go any higher.";
  if (d < 4 && (tubeAt(to, back(d)) || state().tubes.some((u) => sameGap(t, u)))) return "Another tube is in the way there.";
  if (!inReach(to)) return d === 4 ? "Your habitat can't go any higher." : "That is too far from your first room.";
  if (frontYard(to) || (same(c, [0, 0, 0]) && d === state().home.front) || (d < 4 && same(to, [0, 0, 0]) && back(d) === state().home.front)) return "That would block the way to the front door.";
  if (s) return wayWords(inTheWay(...towerBox(t).map((n, i) => (i === 1 ? n + 1 : n)), (x, y, z) => ours({ x, y, z }) === "leg"));
  const o = corner(c);
  if (d === 4) return wayWords(inTheWay(o.x + 8, o.y + HIGH, o.z + 7, o.x + 10, o.y + UP, o.z + 10, (x, y, z) => ours({ x, y, z })));
  const a = wallAt(o, d, 1, 3, 1);
  const b = wallAt(o, d, GAP, 7, 4);
  return wayWords(inTheWay(Math.min(a[0], b[0]), o.y + 1, Math.min(a[2], b[2]), Math.max(a[0], b[0]), o.y + 4, Math.max(a[2], b[2])));
}
export const tubePrice = (key, s = 0) => TUBE[key].price * (s ? SPIRAL : 1);
export const tubePay = (t) => TUBE[t.kind].pay * (t.s ? SPIRAL : 1);
/** What a further room of this kind costs. */
export const roomPrice = (key) => Math.round(ROOM[key].price * RULES.SAME_ROOM ** state().rooms.filter((r) => r.kind === key).length);

/** Which block of the habitat is this? -> "room", "tube", "leg", "path" or undefined */
export function ours(p) {
  const h = state().home;
  if (!h) return undefined;
  const c = [Math.floor((p.x - h.x) / STEP), Math.floor((p.y - h.y) / UP), Math.floor((p.z - h.z) / STEP)];
  const o = corner(c);
  const [x, y, z] = [p.x - o.x, p.y - o.y, p.z - o.z];
  if (inHall(p)) {
    const q = corner([0, -1, 0]);
    const [hx, hy, hz] = [p.x - q.x, p.y - q.y, p.z - q.z];
    const [x0, z0, x1, z1, high] = HALL.box;
    if (hy === 0 || hy === high - 1 || hx === x0 || hx === x1 || hz === z0 || hz === z1) return "room";
    if (hx >= 8 && hx <= 10 && hz >= 7 && hz <= 10 && (hy >= HIGH || (hx >= 9 && hz >= 8 && hz <= 9))) return "tube";
    if ((hallRoom().toys ?? []).some((t) => Math.abs(hx - 5 - HALL.stations[t.s].x) <= 2 && Math.abs(hz - 5 - HALL.stations[t.s].z) <= 2)) return "room";
    return HALL.blocks.some(([, a0, b0, c0, a1, b1, c1]) => hx >= a0 && hx <= a1 && hy >= b0 && hy <= b1 && hz >= c0 && hz <= c1) ? "room" : undefined;
  }
  const r = roomAt(c);
  if (r && x < SIZE && z < SIZE && y < HIGH) {
    if (x === 0 || z === 0 || x === 10 || z === 10 || y === 0 || y === 6) return "room";
    if (x === 9 && z >= 8 && z <= 9 && tubeAt(c, 4)) return "tube";
    return ROOM[r.kind].blocks.some(([, x0, y0, z0, x1, y1, z1]) => x >= x0 && x <= x1 && y >= y0 && y <= y1 && z >= z0 && z <= z1) ? "room" : undefined;
  }
  for (const t of state().tubes) {
    const q = corner(t.a);
    if (t.d === 4) {
      if (p.x >= q.x + 8 && p.x <= q.x + 10 && p.z >= q.z + 7 && p.z <= q.z + 10 && p.y >= q.y + HIGH && p.y <= q.y + UP) return "tube";
      continue;
    }
    if (t.s) {
      const w = towerBox(t);
      if (p.x >= w[0] && p.y >= w[1] && p.z >= w[2] && p.x <= w[3] && p.y <= w[4] && p.z <= w[5]) return "tube";
      continue;
    }
    const a = wallAt(q, t.d, 1, 3, 0);
    const b = wallAt(q, t.d, GAP, 7, 4);
    if (p.x >= Math.min(a[0], b[0]) && p.x <= Math.max(a[0], b[0]) && p.z >= Math.min(a[2], b[2]) && p.z <= Math.max(a[2], b[2]) && p.y >= q.y && p.y <= q.y + 4) return "tube";
  }
  // (legs under a room; the path and the sign in front of the door)
  if ((x === 0 || x === 10) && (z === 0 || z === 10)) for (let k = c[1] + 1; k < LEVELS; k++) if (roomAt([c[0], k, c[2]])) return "leg";
  const a = wallAt(corner([0, 0, 0]), h.front, 1, 4, 0);
  const b = wallAt(corner([0, 0, 0]), h.front, GAP, 6, 0);
  if (p.y === h.y && p.x >= Math.min(a[0], b[0]) && p.x <= Math.max(a[0], b[0]) && p.z >= Math.min(a[2], b[2]) && p.z <= Math.max(a[2], b[2])) return "path";
  const s = wallAt(corner([0, 0, 0]), h.front, 1, MID, 4);
  return p.x === s[0] && p.y === s[1] && p.z === s[2] ? "path" : undefined;
}

/** The tube somebody at this place is inside of (undefined: none). */
export function tubeHere(p) {
  const h = state().home;
  if (!h) return undefined;
  const c = [Math.floor((p.x - h.x) / STEP), Math.floor((p.y - h.y) / UP), Math.floor((p.z - h.z) / STEP)];
  const o = corner(c);
  const [x, y, z] = [p.x - o.x, p.y - o.y, p.z - o.z];
  if (x >= 8 && x < SIZE && z >= 7 && z < SIZE) return y >= HIGH ? tubeAt(c, 4) : undefined;
  const d = x >= SIZE && z >= 3 && z < 8 ? 1 : z >= SIZE && x >= 3 && x < 8 ? 2 : 0;
  if (!d) return undefined;
  // (the tube between this cell and the next, built from either end; a spiral stands in the same gap on both its floors)
  const t = tubeAt(c, d) ?? tubeAt(step(c, d), back(d));
  return t && (t.s || y < 5) ? t : undefined;
}

// ------------------------------------------------------------------------------- building
export const onBuilt = []; // other files: fn(room)
const newRoom = (kind, c) => ({ id: state().next++, kind, c, bowls: ROOM[kind].bowls.map(() => []), grown: ROOM[kind].grow.map(() => 0) });

/** Where the first room would stand if a player looking along side `look` tapped this square: the doorstep. */
export function homeFor(t, look) {
  const front = back(look);
  const at = { 0: [t.x - MID, t.z], 2: [t.x - MID, t.z - 10], 3: [t.x, t.z - MID], 1: [t.x - 10, t.z - MID] }[front];
  return { x: at[0], y: t.y, z: at[1], front };
}
/** -> why not ("" = fine) */
export function whyNoHome(h) {
  const dim = OW();
  if (h.y + LEVELS * UP > dim.heightRange.max - 5 || h.y - 2 < dim.heightRange.min) return "Too high up or too deep down. Find another place.";
  let bumpy = 0;
  for (let x = 0; x < SIZE; x += 2)
    for (let z = 0; z < SIZE; z += 2) {
      let k = 6;
      while (k > -6) {
        const b = blockAt(dim, { x: h.x + x, y: h.y + k, z: h.z + z });
        if (!b) return "That place isn't loaded yet. Go a little closer.";
        if (!isSoft(b)) break;
        k--;
      }
      if (Math.abs(k) > 3) bumpy++;
    }
  if (bumpy > 6) return "The ground is too bumpy here. Find a flatter place.";
  return wayWords(inTheWay(h.x, h.y, h.z, h.x + SIZE - 1, h.y + HIGH - 1, h.z + SIZE - 1));
}
export function buildHome(h, now = false) {
  const why = state().home ? "You already have a habitat." : whyNoHome(h);
  if (why) return why;
  const s = state();
  s.home = h;
  s.floors = 1;
  s.hatches = 1;
  keepLoaded(true);
  const r = newRoom("home", [0, 0, 0]);
  s.rooms.push(r);
  r.bowls[0] = ["carrot", "sunflower", "apple"];
  saveMap();
  putRoom(r, now).then(() => onBuilt.forEach((fn) => fn(r)));
  return "";
}
/** Build a tube. (paying is the menu's business) -> why not ("" = done) */
export function buildTube(c, d, kind, s = 0) {
  const why = !roomAt(c) ? "There is no room here." : whyNoTube(c, d, s);
  if (why) return why;
  const t = { id: state().next++, kind, a: c, d };
  if (s) t.s = s;
  state().tubes.push(t);
  saveMap();
  putTube(t);
  refreshRoom(roomAt(c));
  const end = roomAt(headOf(t));
  if (end) refreshRoom(end);
  const o = corner(c);
  sound(OW(), "random.pop", { x: o.x + 5, y: o.y + 2, z: o.z + 5 }, { volume: 1, pitch: 0.7 });
  return "";
}
export function buildRoom(c, kind, now = false) {
  const why = state().rooms.length >= RULES.MOST_ROOMS ? `Wow, ${RULES.MOST_ROOMS} rooms! Your habitat is as big as it can get!` : whyNoRoom(c);
  if (why) return why;
  if (![0, 1, 2, 3, 5].some((d) => tubeAt(c, d))) return "A room needs a tube that leads to it.";
  const r = newRoom(kind, c);
  state().rooms.push(r);
  saveMap();
  putRoom(r, now).then(() => {
    // (the tubes that ended here are open now)
    for (const d of [0, 1, 2, 3, 5]) {
      const t = tubeAt(c, d);
      if (t) putTube(t);
    }
    refreshRoom(r);
    const above = roomAt(step(c, 4));
    if (above) refreshRoom(above); // (it can be joined from up there now)
    onBuilt.forEach((fn) => fn(r));
  });
  return "";
}

/** Dig the Grand Playroom under the first room. anyway: whatever somebody built down there goes. -> why not ("" = they are digging) */
export function buildHall(anyway = false, now = false) {
  const s = state();
  if (!s.home) return "Build your habitat first.";
  if (hallRoom()) return "You already have a Grand Playroom.";
  const [x0, z0, x1, z1, high] = HALL.box;
  const o = corner([0, -1, 0]);
  if (o.y - 1 < OW().heightRange.min) return "There is not enough ground under your habitat to dig a basement (this world is too flat).";
  if (!anyway) {
    const way = inTheWay(o.x + x0, o.y, o.z + z0, o.x + x1, o.y + high - 1, o.z + z1, (x, y, z) => ours({ x, y, z }) === "leg");
    if (way) return wayWords(way);
  }
  const t = { id: s.next++, kind: "clear", a: [0, -1, 0], d: 4 };
  const r = { ...newRoom("playroom", [0, -1, 0]), toys: [] };
  s.rooms.push(r);
  s.tubes.push(t);
  saveMap();
  putRoom(r, now).then(() => {
    putTube(t);
    refreshRoom(r);
    refreshRoom(homeRoom());
    onBuilt.forEach((fn) => fn(r));
  });
  return "";
}

/** What a hatch at this place is for. -> { c, d, to, what: "tube" | "room" } or undefined. down: it is the one in the floor of room `to`; the tube
 * itself always goes up, from the room below. */
export function hatchAt(p) {
  for (const r of state().rooms) {
    if (ROOM[r.kind].box) continue;
    const o = corner(r.c);
    for (let d = 0; d < 4; d++) {
      const w = wallAt(o, d, 0, MID, 2);
      if (p.x === w[0] && p.y === w[1] && p.z === w[2]) return { c: r.c, d, to: step(r.c, d), what: "tube" };
    }
    if (p.x === o.x + 9 && p.y === o.y + 6 && p.z === o.z + 8) return { c: r.c, d: 4, to: step(r.c, 4), what: "tube" };
    if (p.x === o.x + 9 && p.y === o.y && p.z === o.z + 8 && hasBelow(r)) return { c: [r.c[0], r.c[1] - 1, r.c[2]], d: 4, to: r.c, what: "tube", down: true };
  }
  for (const t of state().tubes) {
    const o = corner(t.a);
    const to = headOf(t);
    if (t.s) {
      const top = topOf(t);
      const w = t.s < 0 ? wallAt(corner(top.c), top.d, GAP, MID, 2 - UP) : wallAt(corner(top.c), top.d, 1, MID, 2);
      if (p.x === w[0] && p.y === w[1] && p.z === w[2]) return { c: t.a, d: t.d, to, what: "room" };
      continue;
    }
    if (t.d === 4) {
      if (p.x === o.x + 9 && p.y === o.y + UP && (p.z === o.z + 8 || p.z === o.z + 9)) return { c: t.a, d: 4, to, what: "room" };
      continue;
    }
    const w = wallAt(o, t.d, GAP, MID, 2);
    if (p.x === w[0] && p.y === w[1] && p.z === w[2]) return { c: t.a, d: t.d, to, what: "room" };
  }
  return undefined;
}

/** Put every block of the habitat back where it belongs. */
export async function mendAll() {
  for (const r of [...state().rooms]) {
    await putRoom(r, true, true);
    await system.waitTicks(2);
  }
  for (const t of [...state().tubes]) putTube(t);
  for (const r of state().rooms) refreshRoom(r);
}

// Rooms built before 2026-12-29 (evening) had floors of sand, which fell out of rooms upstairs. Put the new floors in, once, and take away the
// sand that lies on the roof of a room below. (And the snowman of the Snow Cabin was a real one: he came to life and walked away.)
const SANDY = ["pool", "bath", "pirate", "snow"];
let mending = false;
async function mendSand() {
  const s = state();
  if (mending || s.floors || !homeRoom() || !awake() || isBusy()) return;
  mending = true;
  try {
    for (const r of s.rooms.filter((x) => SANDY.includes(x.kind))) {
      const o = corner(r.c);
      if (!blockAt(OW(), o) || !blockAt(OW(), { x: o.x + SIZE - 1, y: o.y, z: o.z + SIZE - 1 })) return; // (not loaded yet: later)
      if (r.kind === "snow") {
        for (const e of OW().getEntities({ type: "minecraft:snow_golem", location: o, volume: { x: SIZE, y: HIGH, z: SIZE } })) e.remove();
        for (let x = 1; x < SIZE - 1; x++) for (let z = 1; z < SIZE - 1; z++) if (blockAt(OW(), { x: o.x + x, y: o.y + 1, z: o.z + z })?.typeId === "minecraft:snow_layer") fill("air", o.x + x, o.y + 1, o.z + z);
      }
      await putRoom(r, true, true);
      if (roomAt([r.c[0], r.c[1] - 1, r.c[2]])) {
        for (let x = 0; x < SIZE; x++)
          for (let z = 0; z < SIZE; z++)
            for (let y = HIGH - UP; y < 0; y++) {
              const b = blockAt(OW(), { x: o.x + x, y: o.y + y, z: o.z + z });
              if (b?.typeId === "minecraft:sand") b.setType("minecraft:air");
            }
      }
      await system.waitTicks(2);
    }
    s.floors = 1;
    saveState();
  } finally {
    mending = false;
  }
}
system.runInterval(mendSand, 100);

// Rooms built before 2026-12-30 have no hatch in the floor yet: put them in, once.
async function addFloorHatches() {
  const s = state();
  if (mending || s.hatches || !homeRoom() || !awake() || isBusy()) return;
  mending = true;
  try {
    for (const r of s.rooms.filter((x) => hasBelow(x) && !tubeAt(x.c, 5))) {
      const o = corner(r.c);
      if (!blockAt(OW(), { x: o.x + 9, y: o.y, z: o.z + 8 })) return; // (not loaded yet: later)
      fill("hamster:port", o.x + 9, o.y, o.z + 8);
      await system.waitTicks(1);
    }
    s.hatches = 1;
    saveState();
  } finally {
    mending = false;
  }
}
system.runInterval(addFloorHatches, 100);

// ------------------------------------------------------------------------------- ways through the habitat
/** The cells' directions from one room to another, or undefined if no tubes lead there. */
export function route(from, to) {
  if (from.id === to.id) return [];
  const seen = new Map([[from.id, null]]);
  const queue = [from];
  while (queue.length) {
    const r = queue.shift();
    for (const d of [0, 1, 2, 3, 4, 5]) {
      const t = tubeAt(r.c, d);
      const n = t && roomAt(farEnd(t, r.c));
      if (!n || seen.has(n.id)) continue;
      seen.set(n.id, [r, d]);
      if (n.id === to.id) {
        const out = [];
        for (let k = n; seen.get(k.id); k = seen.get(k.id)[0]) out.unshift([k, seen.get(k.id)[1]]);
        return out;
      }
      queue.push(n);
    }
  }
  return undefined;
}
/** The rooms round this one, the nearest first (fewest tubes), at most `most` tubes away. */
export function* roomsAround(from, most = 1e9) {
  const seen = new Set([from.id]);
  let ring = [from];
  for (let n = 0; ring.length && n <= most; n++) {
    const next = [];
    for (const r of ring) {
      yield r;
      for (let d = 0; d < 6; d++) {
        const u = tubeAt(r.c, d);
        const to = u && roomAt(farEnd(u, r.c));
        if (to && !seen.has(to.id)) seen.add(to.id), next.push(to);
      }
    }
    ring = next;
  }
}
/** Points to walk from the middle of a room to the middle of another: [{ x, y, z, room, tube }]. off: how far beside the middle of the way */
export function ways(from, to, off = 0) {
  const legs_ = route(from, to);
  if (!legs_) return undefined;
  const mid = (r) => {
    const o = corner(r.c);
    return { x: o.x + 5.5 + off, y: o.y + 1, z: o.z + 5.5 + off, room: r.id, mid: true };
  };
  const out = [mid(from)];
  let at = from;
  for (const [r, d] of legs_) {
    const t = tubeAt(at.c, d);
    const special = TUBE[t.kind].zoom || TUBE[t.kind].wash || TUBE[t.kind].notes || TUBE[t.kind].fx ? t.kind : undefined; // (tube: on the way to this point it is inside of one that does something)
    if (t.s) {
      const steps = spiralSteps(t, r.c[1] < at.c[1]);
      steps.forEach((p, i) => out.push({ ...p, room: i < steps.length / 2 ? at.id : r.id, tube: i ? special : undefined }));
    }
    if (d >= 4) {
      const a = corner(at.c);
      const b = corner(r.c);
      out.push({ x: a.x + 8.4, y: a.y + 1, z: a.z + 9, room: at.id }, { x: a.x + 9.4, y: a.y + 1.2, z: a.z + 9, room: at.id }, { x: b.x + 9.4, y: b.y + 1.2, z: b.z + 9, room: r.id, tube: special }, { x: b.x + 8.2, y: b.y + 1, z: b.z + 9, room: r.id });
    }
    if (special && d < 4 && !t.s) {
      const [a, b] = [mid(at), mid(r)];
      const [dx, , dz] = SIDES[d];
      out.push({ x: a.x + dx * 5, y: a.y, z: a.z + dz * 5, room: at.id }, { x: b.x - dx * 5, y: b.y, z: b.z - dz * 5, room: r.id, tube: special });
    }
    out.push(mid(r));
    at = r;
  }
  return out;
}
/** Just outside the front door, `out` blocks from it. */
export function doorPoint(out = 1, along = 0) {
  const h = state().home;
  const [x, y, z] = wallAt(corner([0, 0, 0]), h.front, out, MID + along, 1);
  return { x: x + 0.5, y, z: z + 0.5 };
}
export const frontYaw = () => [180, -90, 0, 90][state().home.front]; // looking out of the door

// ------------------------------------------------------------------------------- keeping it loaded
/** While somebody is near, the whole habitat stays loaded (hamsters live at its other end, too). */
export function keepLoaded(on) {
  const s = state();
  if (!s.home || !!s.area === on) return;
  try {
    if (on) {
      const R = REACH * STEP;
      const n = OW().runCommand(`tickingarea add ${s.home.x - R} 0 ${s.home.z - R} ${s.home.x + R + SIZE - 1} 0 ${s.home.z + R + SIZE - 1} hamsterhome`).successCount;
      if (!n) console.warn("[hamster] no ticking area left: the far end of the habitat may stand still");
    } else OW().runCommand("tickingarea remove hamsterhome");
  } catch {}
  s.area = on;
  saveState();
}
/** Is somebody near enough for the habitat to be awake? */
let awakeAt = -1;
let isAwake = false;
export function awake() {
  if (system.currentTick - awakeAt < 20 && awakeAt >= 0) return isAwake;
  awakeAt = system.currentTick;
  const h = state().home;
  isAwake = !!h && world.getAllPlayers().some((p) => {
    try {
      return p.dimension.id === "minecraft:overworld" && (p.location.x - h.x - 5) ** 2 + (p.location.z - h.z - 5) ** 2 < RULES.FAR ** 2;
    } catch {
      return false;
    }
  });
  if (h) keepLoaded(isAwake);
  return isAwake;
}

// ------------------------------------------------------------------------------- tests
addDebugCommand("home", (player, w) => reply(buildHome({ x: Number(w[0]), y: Number(w[1]), z: Number(w[2]), front: Number(w[3] ?? 0) }, w[4] === "now")));
addDebugCommand("dig", (player, w) => reply(buildHall(w[0] === "anyway", true)));
addDebugCommand("tube", (player, w) => reply(buildTube([w[0], w[1], w[2]].map(Number), Number(w[3]), w[4] ?? "clear", Number(w[5] ?? 0))));
addDebugCommand("steps", (player, w) => reply(spiralSteps(state().tubes.filter((t) => t.s)[Number(w[0])], w[1] !== "up").map((p) => [p.x, p.y, p.z])));
addDebugCommand("room", (player, w) => reply(buildRoom([w[0], w[1], w[2]].map(Number), w[3], w[4] === "now")));
// mass <n>: rooms of every kind wherever there is space, until there are n (a few a tick)
addDebugCommand("mass", async (player, w) => {
  const s = state();
  const kinds = ROOMS.filter((r) => r.key !== "home").map((r) => r.key);
  const todo = [...s.rooms];
  let k = 0;
  while (todo.length && s.rooms.length < Number(w[0])) {
    const r = todo.shift();
    for (const d of [4, 1, 2, 3, 0]) {
      const to = step(r.c, d);
      if (s.rooms.length >= Number(w[0]) || whyNoTube(r.c, d) || whyNoRoom(to)) continue;
      buildTube(r.c, d, TUBES[k % TUBES.length].key);
      if (!buildRoom(to, kinds[k++ % kinds.length], true)) todo.push(roomAt(to));
      await system.waitTicks(2);
    }
  }
  reply(s.rooms.length);
});
// wrong: every block inside the rooms that is not what the tables say (something fell, melted, withered...)
addDebugCommand("wrong", () => {
  const out = [];
  for (const r of state().rooms) {
    const def = ROOM[r.kind];
    const o = corner(r.c);
    const want = new Map();
    for (const [p, x0, y0, z0, x1, y1, z1] of def.blocks) for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) want.set(`${x},${y},${z}`, PALETTE[p].id ?? PALETTE[p]);
    for (const b of [...def.bowls, ...def.grow]) want.delete(`${b.at}`);
    const [x0, z0, x1, z1, high] = def.box ?? [0, 0, 10, 10, HIGH];
    for (const [key, id] of want) {
      const [x, y, z] = key.split(",").map(Number);
      if (x <= x0 || z <= z0 || x >= x1 || z >= z1 || y > high - 2 || (x === 9 && z >= 8 && z <= 9)) continue;
      if (y === 0 && (r.toys ?? []).some((t) => Math.abs(x - 5 - HALL.stations[t.s].x) <= 2 && Math.abs(z - 5 - HALL.stations[t.s].z) <= 2)) continue; // (a toy may have its own floor: wrongtoys looks)
      const got = blockAt(OW(), { x: o.x + x, y: o.y + y, z: o.z + z })?.typeId;
      if (got !== id && !(id === "minecraft:grass_block" && got === "minecraft:dirt")) out.push([r.kind, key, id, got ?? null]);
    }
  }
  reply({ n: out.length, some: out.slice(0, 6) });
});
// oldsand <room>: the floor as it was when it fell out
addDebugCommand("oldsand", (player, w) => {
  const o = corner(roomById(Number(w[0])).c);
  fill("air", o.x + 1, o.y, o.z + 1, o.x + 3, o.y, o.z + 3);
  fill("sand", o.x + 1, o.y - 3, o.z + 1, o.x + 3, o.y - 3, o.z + 3);
  const cold = state().rooms.find((r) => r.kind === "snow");
  if (cold) {
    const q = corner(cold.c);
    fill("air", q.x + 1, q.y + 1, q.z + 1, q.x + 1, q.y + 3, q.z + 1);
    fill("snow_layer", q.x + 5, q.y + 1, q.z + 5);
    OW().spawnEntity("minecraft:snow_golem", { x: q.x + 4.5, y: q.y + 1, z: q.z + 4.5 });
  }
  state().floors = 0;
  saveState();
  reply(1);
});
// reach: how many rooms can be walked to from the first one
addDebugCommand("reach", () => reply([...roomsAround(homeRoom())].length));
addDebugCommand("hatch", (player, w) => reply(hatchAt({ x: Number(w[0]), y: Number(w[1]), z: Number(w[2]) }) ?? null));
addDebugCommand("ours", (player, w) => reply(ours({ x: Number(w[0]), y: Number(w[1]), z: Number(w[2]) }) ?? null));
addDebugCommand("fix", async () => {
  await mendAll();
  reply("mended");
});
// oldhatches: the floors as they were before there were hatches in them
addDebugCommand("oldhatches", () => {
  for (const r of state().rooms.filter((x) => hasBelow(x) && !tubeAt(x.c, 5))) fill("glass", corner(r.c).x + 9, corner(r.c).y, corner(r.c).z + 8);
  state().hatches = 0;
  saveState();
  reply(1);
});
addDebugCommand("busy", () => reply(jobs.size));
addDebugCommand("route", (player, w) => reply(route(roomById(Number(w[0])), roomById(Number(w[1])))?.map(([r, d]) => [r.id, d]) ?? null));
// every block the tables name: does the game know it, and is it what we asked for?
addDebugCommand("blocks", () => {
  const bad = [];
  for (const spec of [...PALETTE, LADDER, ...TUBES.flatMap((t) => [...t.glass, t.floor, t.slab].flat().map(M)), ...ROOMS.flatMap((r) => [`minecraft:${r.color}_concrete`, `minecraft:${r.color}_stained_glass`]), ...DOORS.map((d) => d.block)]) {
    try {
      if (BlockPermutation.resolve(spec.id ?? spec, spec.st).type.id !== (spec.id ?? spec)) bad.push(spec);
    } catch (e) {
      bad.push([spec, `${e}`]);
    }
  }
  reply(bad);
});
