// The toys of the Grand Playroom (made in tools/hamster/toys.py). Each stands on a station of 5 x 5 blocks; players only choose which toy.
//   room.toys  [{ s: the station's number, key }]
import { OW, sound, particle } from "./util.js";
import { RULES, HALL, TOYS, PALETTE } from "./table.js";
import { state, saveMap } from "./state.js";
import { ROOM, TOY, corner, fill, hallRoom, onPut, isBusy } from "./build.js";
import { addDebugCommand, reply } from "./commands.js";

const high = HALL.box[4];
/** From a toy's own places to the world: for the station's middle, and mirrored in the south half (a toy's front is toward the middle). */
function place(r, s) {
  const st = HALL.stations[s];
  const o = corner(r.c);
  const m = st.z < 0 ? 1 : -1;
  return { m, x: o.x + 5 + st.x, y: o.y, z: o.z + 5 + st.z, st, o };
}
const turned = (spec, m) => {
  const side = spec.st?.["minecraft:cardinal_direction"];
  return m > 0 || !side ? spec : { ...spec, st: { ...spec.st, "minecraft:cardinal_direction": side === "south" ? "north" : "south" } };
};
function putToy(r, t) {
  const p = place(r, t.s);
  for (const [i, x0, y0, z0, x1, y1, z1] of TOY[t.key].blocks) fill(turned(PALETTE[i], p.m), p.x + x0, p.y + y0, p.z + p.m * z0, p.x + x1, p.y + y1, p.z + p.m * z1);
}
function clearStation(r, s) {
  const p = place(r, s);
  fill("air", p.x - 2, p.y + 1, p.z - 2, p.x + 2, p.y + high - 2, p.z + 2);
  fill("white_concrete", p.x - 2, p.y, p.z - 2, p.x + 2, p.y, p.z + 2);
}
onPut.push((r) => {
  for (const t of r.toys ?? []) putToy(r, t);
});

export const toysOf = () => hallRoom()?.toys ?? [];
/** What one more toy of this kind costs. */
export const toyPrice = (key) => Math.round(TOY[key].price * RULES.SAME_ROOM ** toysOf().filter((t) => t.key === key).length);
const half = (key) => Math.round((TOY[key].price * RULES.SAME_ROOM ** Math.max(0, toysOf().filter((t) => t.key === key).length - 1)) / 2);
export const toyBack = half; // (what you get back for the last one bought)
export const freeStation = () => HALL.stations.findIndex((_, i) => !toysOf().some((t) => t.s === i));
/** -> why not ("" = it stands there) */
export function addToy(key) {
  const r = hallRoom();
  if (!r) return "Build the Grand Playroom first.";
  if (isBusy()) return "The builders are still busy. Just a moment!";
  const s = freeStation();
  if (s < 0) return `The playroom is full: ${HALL.stations.length} toys! Sell one to make space.`;
  const t = { s, key };
  r.toys.push(t);
  saveMap();
  clearStation(r, s);
  putToy(r, t);
  const p = place(r, s);
  sound(OW(), "random.levelup", p, { volume: 1, pitch: 1.4 });
  for (let i = 0; i < 12; i++) particle(OW(), "minecraft:villager_happy", { x: p.x + Math.random() * 5 - 2, y: p.y + 1 + Math.random() * 4, z: p.z + Math.random() * 5 - 2 });
  return "";
}
export function removeToy(s) {
  const r = hallRoom();
  if (!r?.toys.some((t) => t.s === s)) return "That toy is gone already.";
  r.toys = r.toys.filter((t) => t.s !== s);
  saveMap();
  clearStation(r, s);
  return "";
}

const flip = (yaw, m) => (m > 0 ? yaw : 180 - yaw);
/** The places to play in a room's toys: [[key, spot]], the spots in the room's own numbers like those of its table. */
export function toySpots(r) {
  const out = [];
  for (const t of r.toys ?? []) {
    const { m, st } = place(r, t.s);
    const at = ([x, y, z]) => ({ x: 5.5 + st.x + x, y, z: 5.5 + st.z + m * z });
    TOY[t.key].spots.forEach((s, i) => {
      const via = st.via.map(([x, z]) => ({ x: 5.5 + x, y: 1, z: 5.5 + z }));
      out.push([`t${t.s}.${i}`, { ...at([s.x, s.y, s.z]), yaw: flip(s.yaw, m), do: s.do, pose: s.pose, speed: s.speed, loop: s.loop?.map(at), via, joy: TOY[t.key].joy, wash: TOY[t.key].wash }]);
    });
  }
  return out;
}
/** The wheels of a room and its toys: [{ id, type, x, y, z, yaw, goal: who runs in it }] in the world. */
export function propsOf(r) {
  const o = corner(r.c);
  const out = ROOM[r.kind].props.map((p, i) => ({ id: `${r.id}/${i}`, type: p.id, x: o.x + p.x, y: o.y + p.y, z: o.z + p.z, yaw: p.yaw, goal: `${r.id}/s${i}` }));
  for (const t of r.toys ?? []) {
    const { m, st } = place(r, t.s);
    TOY[t.key].props.forEach((p, i) => out.push({ id: `${r.id}/t${t.s}.${i}`, type: p.id, x: o.x + 5.5 + st.x + p.x, y: o.y + p.y, z: o.z + 5.5 + st.z + m * p.z, yaw: p.yaw, goal: `${r.id}/t${t.s}.${i}` }));
  }
  return out;
}
export const aToy = () => {
  const list = toysOf();
  return list.length ? TOY[list[Math.floor(Math.random() * list.length)].key].name : undefined;
};
addDebugCommand("toy", (player, w) => reply(w[0] === "sell" ? removeToy(Number(w[1])) : addToy(w[0])));
// wrongtoys: blocks of toys that are not there (a later block of the same toy may stand in the place of an earlier one)
addDebugCommand("wrongtoys", () => {
  const r = hallRoom();
  const out = [];
  for (const t of toysOf()) {
    const p = place(r, t.s);
    const want = new Map();
    for (const [i, x0, y0, z0, x1, y1, z1] of TOY[t.key].blocks) for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) want.set(`${x},${y},${z}`, PALETTE[i].id ?? PALETTE[i]);
    for (const [key, id] of want) {
      const [x, y, z] = key.split(",").map(Number);
      const got = OW().getBlock({ x: p.x + x, y: p.y + y, z: p.z + p.m * z })?.typeId;
      if (got !== id) out.push([t.key, key, id, got ?? null]);
    }
  }
  reply({ n: out.length, some: out.slice(0, 6) });
});
addDebugCommand("toys", () => reply([toysOf(), TOYS.length, state().rooms.length]));
